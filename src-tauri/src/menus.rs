use tauri::{Manager,Emitter,State};
use serde_json::{Value,json};
use std::sync::{Arc,Mutex};
use crate::engine::Engine;
#[derive(Default)]pub struct MenuState(pub Mutex<String>);
pub fn context(app:&tauri::AppHandle)->Value{
    let engine=app.state::<Arc<Engine>>();let data=engine.data.lock().unwrap();
    json!({"source":*app.state::<MenuState>().inner().0.lock().unwrap(),"theme":data.settings.get("theme").and_then(Value::as_str).unwrap_or("dark"),"mode":data.settings.get("floatMode").and_then(Value::as_str).unwrap_or("chart"),"locked":data.settings.get("floatLocked").and_then(Value::as_bool).unwrap_or(false),"floating":data.settings.get("floating").and_then(Value::as_bool).unwrap_or(false),"taskbar":data.settings.get("taskbar").and_then(Value::as_bool).unwrap_or(false)})
}
pub fn show(app:&tauri::AppHandle,source:&str,point:Option<tauri::PhysicalPosition<i32>>)->Result<(),String>{
    if !["floating","taskbar","tray"].contains(&source){return Err("菜单来源无效".into())}
    *app.state::<MenuState>().inner().0.lock().unwrap()=source.into();
    let height=if source=="floating"{524.}else{290.};
    let window=if let Some(window)=app.get_webview_window("context-menu"){window}else{
        tauri::WebviewWindowBuilder::new(app,"context-menu",tauri::WebviewUrl::App("index.html?window=menu".into())).title("Aurum 菜单")
            .inner_size(252.,height).decorations(false).transparent(true).shadow(false).always_on_top(true).skip_taskbar(true).resizable(false).visible(false).build().map_err(|e|e.to_string())?
    };
    window.set_size(tauri::LogicalSize::new(252.,height)).map_err(|e|e.to_string())?;
    let mut at=point.unwrap_or_else(||{
        #[cfg(windows)]unsafe{let mut p=windows_sys::Win32::Foundation::POINT{x:0,y:0};windows_sys::Win32::UI::WindowsAndMessaging::GetCursorPos(&mut p);tauri::PhysicalPosition::new(p.x,p.y)}
        #[cfg(not(windows))]{tauri::PhysicalPosition::new(80,80)}
    });
    window.set_position(at).map_err(|e|e.to_string())?;
    if let Ok(Some(monitor))=window.current_monitor(){
        let area=monitor.work_area();let scale=monitor.scale_factor();
        let width=252f64.min(area.size.width as f64/scale);
        let height=height.min(area.size.height as f64/scale);
        window.set_size(tauri::LogicalSize::new(width,height)).map_err(|e|e.to_string())?;
        at.x=at.x.clamp(area.position.x,area.position.x+(area.size.width.saturating_sub((width*scale).ceil() as u32)) as i32);
        at.y=at.y.clamp(area.position.y,area.position.y+(area.size.height.saturating_sub((height*scale).ceil() as u32)) as i32);
        window.set_position(at).map_err(|e|e.to_string())?;
    }
    app.emit_to("context-menu","menu-context",context(app)).map_err(|e|e.to_string())?;
    window.show().map_err(|e|e.to_string())?;window.set_focus().map_err(|e|e.to_string())?;Ok(())
}
#[tauri::command]pub async fn open_menu(app:tauri::AppHandle,source:String)->Result<(),String>{show(&app,&source,None)}
#[tauri::command]pub fn menu_context(app:tauri::AppHandle)->Value{context(&app)}
#[tauri::command]pub async fn menu_action(app:tauri::AppHandle,engine:State<'_,Arc<Engine>>,action:String)->Result<(),String>{
    let source=app.state::<MenuState>().inner().0.lock().unwrap().clone();
    let result=match action.as_str(){
        "micro"|"price"|"dual"|"chart"|"capsule"=>engine.settings("floatMode".into(),action.into(),&app),
        "lock"=>{let value=!engine.snapshot().settings.get("floatLocked").and_then(Value::as_bool).unwrap_or(false);engine.settings("floatLocked".into(),value.into(),&app)},
        "floating"|"taskbar"=>{let value=!engine.snapshot().settings.get(&action).and_then(Value::as_bool).unwrap_or(false);engine.settings(action,value.into(),&app)},
        "close-floating"=>engine.settings("floating".into(),false.into(),&app),
        "settings"=>{crate::show_main(app.clone(),Some("settings".into()),Some(if source=="taskbar"{"taskbar"}else{"floating"}.into()));Ok(())},
        "analysis"|"alerts"|"overview"=>{crate::show_main(app.clone(),Some(action),None);Ok(())},
        "dismiss"=>Ok(()),"quit"=>{app.exit(0);Ok(())},_=>Err("未知菜单操作".into())
    };
    if result.is_ok(){if let Some(window)=app.get_webview_window("context-menu"){let _=window.hide();}}result
}
