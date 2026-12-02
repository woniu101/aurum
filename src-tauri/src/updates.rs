use std::{sync::{Arc, Mutex, atomic::{AtomicBool, Ordering}}, time::Duration};
use serde::Serialize;
use tauri::{Emitter, Manager, State};
use tauri_plugin_updater::{Update, UpdaterExt};
use crate::engine::Engine;

const MANIFEST: &str = "https://woniu101.github.io/aurum/updates/latest.json";
const RELEASES: &str = "https://github.com/woniu101/aurum/releases";
#[derive(Default)]
pub struct Updates { session: Mutex<Option<Session>>, busy: AtomicBool }
struct Session { update: Update, bytes: Option<Vec<u8>> }
struct Busy<'a>(&'a AtomicBool);
impl Drop for Busy<'_> { fn drop(&mut self) { self.0.store(false, Ordering::SeqCst); } }
impl Updates {
    fn begin(&self) -> Result<Busy<'_>, String> {
        self.busy.compare_exchange(false,true,Ordering::SeqCst,Ordering::SeqCst).map_err(|_|"更新操作正在进行".to_string())?;
        Ok(Busy(&self.busy))
    }
}
#[derive(Serialize)]
#[serde(rename_all="camelCase")]
pub struct CheckResult { installed:bool, published:bool, version:Option<String>, notes:Option<String> }
fn main_only(window:&tauri::Window) -> Result<(),String> {
    if window.label() != "main" { return Err("请在主窗口管理更新".into()) } Ok(())
}
fn installed() -> bool {
    std::env::current_exe().ok().and_then(|p|p.parent().map(|p|p.join(".aurum-installed"))).is_some_and(|p|p.is_file())
}
fn trusted_download(url:&str) -> bool {
    reqwest::Url::parse(url).ok().is_some_and(|u|u.scheme()=="https" && u.host_str()==Some("github.com") && u.username().is_empty() && u.password().is_none() && u.query().is_none() && u.fragment().is_none() && u.path().starts_with("/woniu101/aurum/releases/download/") && u.path().ends_with(".exe"))
}
#[tauri::command]
pub async fn update_check(window:tauri::Window,app:tauri::AppHandle,state:State<'_,Updates>) -> Result<CheckResult,String> {
    main_only(&window)?;let _busy=state.begin()?;
    // The initial draft is deliberately not announced as an available public update.
    let response=reqwest::Client::builder().timeout(Duration::from_secs(20)).build().map_err(|_|"无法初始化更新连接")?
        .get(MANIFEST).header("Cache-Control","no-cache").send().await.map_err(|_|"暂时无法连接更新服务，请稍后重试")?;
    if !response.status().is_success(){return Err("更新服务暂不可用，可稍后重试或打开下载页".into())}
    let manifest:serde_json::Value=response.json().await.map_err(|_|"更新清单格式无效")?;
    if manifest["published"]==false {
        *state.session.lock().unwrap()=None;
        return Ok(CheckResult{installed:installed(),published:false,version:None,notes:None})
    }
    let handle=app.clone();
    let updater=app.updater_builder().timeout(Duration::from_secs(30)).on_before_exit(move||{
        if let Some(engine)=handle.try_state::<Arc<Engine>>(){let _=engine.stop_helper();}
    }).build().map_err(|_|"更新配置无效")?;
    let update=updater.check().await.map_err(|_|"检查更新失败，请稍后重试或打开下载页")?;
    let result=CheckResult {installed:installed(),published:true,version:update.as_ref().map(|u|u.version.clone()),notes:update.as_ref().and_then(|u|u.body.clone())};
    if update.as_ref().is_some_and(|u|!trusted_download(u.download_url.as_str())) {return Err("更新包地址不属于 Aurum 官方发行渠道".into())}
    *state.session.lock().unwrap()=update.map(|update|Session{update,bytes:None});
    Ok(result)
}
#[tauri::command]
pub async fn update_download(window:tauri::Window,app:tauri::AppHandle,state:State<'_,Updates>) -> Result<(),String> {
    main_only(&window)?;if !installed(){return Err("便携版请下载便携包更新".into())}let _busy=state.begin()?;
    let mut session=state.session.lock().unwrap().take().ok_or("请先检查更新")?;
    session.update.timeout=Some(Duration::from_secs(300));
    let mut received=0_u64;let mut last=std::time::Instant::now();
    let bytes=session.update.download(|chunk,total|{
        received+=chunk as u64;
        if last.elapsed()>=Duration::from_millis(100){let _=app.emit_to("main","update-progress",serde_json::json!({"received":received,"total":total}));last=std::time::Instant::now();}
    },||{}).await;
    match bytes {
        Ok(bytes)=>{let _=app.emit_to("main","update-progress",serde_json::json!({"received":bytes.len(),"total":bytes.len()}));session.bytes=Some(bytes);*state.session.lock().unwrap()=Some(session);Ok(())},
        Err(_)=>{*state.session.lock().unwrap()=Some(session);Err("下载或签名校验失败，当前版本未更改，请重试或手动下载".into())}
    }
}
#[tauri::command]
pub async fn update_install(window:tauri::Window,app:tauri::AppHandle,state:State<'_,Updates>,engine:State<'_,Arc<Engine>>) -> Result<(),String> {
    main_only(&window)?;if !installed(){return Err("便携版不能运行安装版更新".into())}let _busy=state.begin()?;
    let session=state.session.lock().unwrap().take().ok_or("请先下载更新")?;
    let result=(||{
        let bytes=session.bytes.as_ref().ok_or("请先下载并校验更新")?;
        let backup=engine.dir.join("backups");std::fs::create_dir_all(&backup).map_err(|_|"无法创建数据备份目录")?;
        engine.db.lock().unwrap().backup(&backup.join(format!("before-update-{}.sqlite3",crate::market::now())))?;
        engine.stop_helper()?;
        session.update.install(bytes).map_err(|_|"安装启动失败，可重试或手动安装。数据备份已保留".to_string())
    })();
    if result.is_err(){engine.updating.store(false,Ordering::SeqCst);engine.publish(&app);if engine.snapshot().settings.get("taskbar").and_then(|v|v.as_bool())==Some(true){let _=engine.taskbar(&app,true);}}
    *state.session.lock().unwrap()=Some(session);result
}
#[tauri::command]
pub fn update_open_download(window:tauri::Window,state:State<Updates>) -> Result<(),String> {
    main_only(&window)?;
    let url=if !installed(){state.session.lock().unwrap().as_ref().map(|s|format!("{RELEASES}/download/v{0}/Aurum-{0}-Windows-x64-Portable.zip",s.update.version)).unwrap_or(RELEASES.into())}else{RELEASES.into()};
    #[cfg(windows)] {std::process::Command::new("rundll32.exe").args(["url.dll,FileProtocolHandler",&url]).spawn().map_err(|_|"无法打开浏览器，请手动访问 GitHub Releases")?;}
    Ok(())
}

#[cfg(test)] mod tests {
    use super::*;
    #[test] fn restricts_update_artifacts_to_official_https_release() {
        assert!(trusted_download("https://github.com/woniu101/aurum/releases/download/v1.1.0/Aurum.exe"));
        for bad in ["http://github.com/woniu101/aurum/releases/download/v1/a.exe","https://evil.example/woniu101/aurum/releases/download/a.exe","https://github.com/other/app/releases/download/a.exe","https://github.com/woniu101/aurum/releases/download/a.exe?token=x"]{assert!(!trusted_download(bad));}
    }
    #[test] fn update_operations_are_serial_and_unlock_after_failure() {
        let state=Updates::default();let guard=state.begin().unwrap();assert!(state.begin().is_err());drop(guard);assert!(state.begin().is_ok());
    }
}
