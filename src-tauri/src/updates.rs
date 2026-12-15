use std::{sync::{Arc, Mutex, atomic::{AtomicBool, Ordering}}, time::Duration};
use serde::Serialize;
use tauri::{Emitter, Manager, State};
use tauri_plugin_updater::{Update, UpdaterExt};
use crate::engine::Engine;

const MANIFEST: &str = "https://woniu101.github.io/aurum/updates/latest.json";
const PORTABLE:&str="https://woniu101.github.io/aurum/updates/portable.json";
const RELEASES: &str = "https://github.com/woniu101/aurum/releases";
#[derive(Default)]
pub struct Updates { session: Mutex<Option<Session>>, busy: AtomicBool, cancel:Mutex<Option<tokio::sync::oneshot::Sender<()>>> }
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
fn trusted_download(url:&str, version:&str, setup:bool) -> bool {
    let kind=if setup {"Setup.exe"} else {"Portable.zip"};
    version.split('.').count()==3 && version.split('.').all(|n|n.parse::<u32>().is_ok())
        && url==format!("{RELEASES}/download/v{version}/Aurum-{version}-Windows-x64-{kind}")
}

#[cfg(windows)]
fn apply_portable(bytes:&[u8], version:&str) -> Result<(),String> {
    use std::{io::{Write,BufRead,BufReader},os::windows::process::CommandExt,process::{Command,Stdio}};
    let current=std::env::current_exe().map_err(|_|"无法定位便携版")?;
    let system=std::env::var_os("SystemRoot").ok_or("无法定位系统目录")?;
    let shell=std::path::PathBuf::from(system).join(r"System32\WindowsPowerShell\v1.0\powershell.exe");
    let mut helper=Command::new(shell)
        .current_dir(current.parent().ok_or("无法定位程序目录")?)
        .creation_flags(0x08000000)
        .args(["-NoProfile","-NonInteractive","-Command",include_str!("portable-update.ps1")])
        .env("AURUM_PARENT_PID",std::process::id().to_string()).env("AURUM_TARGET",version)
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null())
        .spawn().map_err(|_|"无法启动便携版更新助手，请手动下载")?;
    helper.stdin.take().unwrap().write_all(bytes).map_err(|_|"无法传输已验证的便携包")?;
    let mut response=String::new();
    BufReader::new(helper.stdout.take().unwrap()).read_line(&mut response).map_err(|_|"更新助手未响应")?;
    if response.trim()!="READY" {return Err("无法准备更新，请检查目录权限或手动下载".into())}
    Ok(())
}
#[cfg(not(windows))]
fn apply_portable(_bytes:&[u8], _version:&str) -> Result<(),String>{Err("仅支持 Windows 便携版".into())}

#[tauri::command]
pub async fn update_check(window:tauri::Window,app:tauri::AppHandle,state:State<'_,Updates>) -> Result<CheckResult,String> {
    main_only(&window)?;let _busy=state.begin()?;
    // The initial draft is deliberately not announced as an available public update.
    let endpoint=if installed(){MANIFEST}else{PORTABLE};
    let response=reqwest::Client::builder().timeout(Duration::from_secs(20)).build().map_err(|_|"无法初始化更新连接")?
        .get(endpoint).header("Cache-Control","no-cache").send().await.map_err(|_|"暂时无法连接更新服务，请稍后重试")?;
    if endpoint==PORTABLE && response.status()==reqwest::StatusCode::NOT_FOUND {
        *state.session.lock().unwrap()=None;
        return Ok(CheckResult{installed:false,published:false,version:None,notes:None})
    }
    if !response.status().is_success(){return Err("更新服务暂不可用，可稍后重试或打开下载页".into())}
    let manifest:serde_json::Value=response.json().await.map_err(|_|"更新清单格式无效")?;
    if manifest["published"]==false {
        *state.session.lock().unwrap()=None;
        return Ok(CheckResult{installed:installed(),published:false,version:None,notes:None})
    }
    let handle=app.clone();
    let updater=app.updater_builder().endpoints(vec![endpoint.parse().map_err(|_|"清单地址无效")?]).map_err(|_|"清单地址无效")?.timeout(Duration::from_secs(30)).on_before_exit(move||{
        if let Some(engine)=handle.try_state::<Arc<Engine>>(){let _=engine.stop_helper();}
    }).build().map_err(|_|"更新配置无效")?;
    let update=updater.check().await.map_err(|_|"检查更新失败，请稍后重试或打开下载页")?;
    let result=CheckResult {installed:installed(),published:true,version:update.as_ref().map(|u|u.version.clone()),notes:update.as_ref().and_then(|u|u.body.clone())};
    if update.as_ref().is_some_and(|u|!trusted_download(u.download_url.as_str(),&u.version,installed())) {return Err("更新包地址不属于 Aurum 官方发行渠道".into())}
    *state.session.lock().unwrap()=update.map(|update|Session{update,bytes:None});
    Ok(result)
}
#[tauri::command]
pub async fn update_download(window:tauri::Window,app:tauri::AppHandle,state:State<'_,Updates>) -> Result<(),String> {
    main_only(&window)?;let _busy=state.begin()?;
    let mut session=state.session.lock().unwrap().take().ok_or("请先检查更新")?;
    session.update.timeout=Some(Duration::from_secs(300));
    let mut received=0_u64;let mut last=std::time::Instant::now();
    let (tx,rx)=tokio::sync::oneshot::channel();
    *state.cancel.lock().unwrap()=Some(tx);
    let bytes=tokio::select! {
        _=rx => None,
        result=session.update.download(|chunk,total|{
        received+=chunk as u64;
        if last.elapsed()>=Duration::from_millis(100){let _=app.emit_to("main","update-progress",serde_json::json!({"received":received,"total":total}));last=std::time::Instant::now();}
    },||{}) => Some(result)
    };
    state.cancel.lock().unwrap().take();
    let Some(bytes)=bytes else {
        *state.session.lock().unwrap()=Some(session);
        return Err("下载已取消".into())
    };
    match bytes {
        Ok(bytes)=>{let _=app.emit_to("main","update-progress",serde_json::json!({"received":bytes.len(),"total":bytes.len()}));session.bytes=Some(bytes);*state.session.lock().unwrap()=Some(session);Ok(())},
        Err(_)=>{*state.session.lock().unwrap()=Some(session);Err("下载或签名校验失败，当前版本未更改，请重试或手动下载".into())}
    }
}
#[tauri::command]
pub fn update_cancel(window:tauri::Window,state:State<Updates>)->Result<(),String>{
    main_only(&window)?;
    if let Some(cancel)=state.cancel.lock().unwrap().take(){let _=cancel.send(());}
    Ok(())
}
#[tauri::command]
pub async fn update_install(window:tauri::Window,app:tauri::AppHandle,state:State<'_,Updates>,engine:State<'_,Arc<Engine>>) -> Result<(),String> {
    main_only(&window)?;let _busy=state.begin()?;
    let session=state.session.lock().unwrap().take().ok_or("请先下载更新")?;
    let result=(||{
        let bytes=session.bytes.as_ref().ok_or("请先下载并校验更新")?;
        let backup=engine.dir.join("backups");std::fs::create_dir_all(&backup).map_err(|_|"无法创建数据备份目录")?;
        engine.db.lock().unwrap().backup(&backup.join(format!("before-update-{}.sqlite3",crate::market::now())))?;
        let setup=installed();
        if !trusted_download(session.update.download_url.as_str(),&session.update.version,setup) {return Err("安装类型已改变，请重新检查".to_string())}
        engine.stop_helper()?;
        if !setup {
            apply_portable(bytes,&session.update.version)?;
            app.exit(0);
            return Ok(())
        }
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
        for (kind,setup) in [("Setup.exe",true),("Portable.zip",false)] {
            let url=format!("{RELEASES}/download/v1.1.0/Aurum-1.1.0-Windows-x64-{kind}");
            assert!(trusted_download(&url,"1.1.0",setup));
            assert!(!trusted_download(&url,"1.1.0",!setup));
            assert!(!trusted_download(&url,"1.1.1",setup));
        }
        for bad in ["http://github.com/woniu101/aurum/releases/download/v1/a.exe","https://evil.example/woniu101/aurum/releases/download/a.exe","https://github.com/other/app/releases/download/a.exe","https://github.com/woniu101/aurum/releases/download/a.exe?token=x"]{assert!(!trusted_download(bad,"1.0.1",true));}
    }
    #[test] fn update_operations_are_serial_and_unlock_after_failure() {
        let state=Updates::default();let guard=state.begin().unwrap();assert!(state.begin().is_err());drop(guard);assert!(state.begin().is_ok());
    }
}
