use serde::{Deserialize,Serialize};
use std::sync::{Arc,Mutex};
use tauri::{Emitter,Manager};
use crate::engine::Engine;
#[derive(Clone,Serialize,Deserialize)]
#[serde(rename_all="camelCase")]
pub struct Notice{id:String,event_id:Option<String>,title:String,message:String,bank:String,side:String,price:f64,target:f64,direction:String,test:bool}
#[derive(Default)]pub struct Center{notices:Mutex<Vec<Notice>>,rendered:Mutex<Vec<String>>,creation:Mutex<()>}
fn allowed(window:&tauri::Window)->Result<(),String>{if window.label()=="notification"{Ok(())}else{Err("请从桌面提醒窗口操作".into())}}
fn payload(app:&tauri::AppHandle)->serde_json::Value{
    let data=app.state::<Arc<Engine>>().snapshot();serde_json::json!({"notices":app.state::<Center>().notices.lock().unwrap().clone(),"theme":data.settings.get("theme").and_then(|v|v.as_str()).unwrap_or("dark")})
}
pub fn show(app:&tauri::AppHandle,title:&str,message:&str,event_id:Option<&str>)->Result<(),String>{
    let center=app.state::<Center>();let _creation=center.creation.lock().unwrap();
    let data=app.state::<Arc<Engine>>().snapshot();let event=event_id.and_then(|id|data.events.iter().find(|e|e["id"].as_str()==Some(id)));
    if event_id.is_some()&&event.is_none(){return Err("未找到该价格事件，请在提醒中心查看；不会使用演示数据替代真实提醒".into())}
    let bank=event.and_then(|e|e["bankId"].as_str()).and_then(|id|crate::market::BANKS.iter().find(|b|b.0==id)).map(|b|b.1).unwrap_or("广发银行");
    let notice=Notice{id:format!("notice:{}:{}",crate::market::now(),event_id.unwrap_or("test")),event_id:event_id.map(str::to_owned),title:title.into(),message:message.into(),bank:bank.into(),side:event.and_then(|e|e["side"].as_str()).unwrap_or("buy").into(),price:event.and_then(|e|e["price"].as_f64()).unwrap_or(781.19),target:event.and_then(|e|e["target"].as_f64()).unwrap_or(781.),direction:if event.is_some_and(|e|e["message"].as_str().is_some_and(|m|m.contains("低于"))){"below"}else{"above"}.into(),test:event.is_none()};
    let capacity=app.primary_monitor().ok().flatten().map(|m|((m.work_area().size.height as f64/m.scale_factor()-24.)/280.).floor()as usize).unwrap_or(3).clamp(1,3);
    let notice_id=notice.id.clone();
    {let mut notices=center.notices.lock().unwrap();notices.push(notice);while notices.len()>capacity{notices.remove(0);}}
    if app.get_webview_window("notification").is_none(){
        tauri::WebviewWindowBuilder::new(app,"notification",tauri::WebviewUrl::App("index.html?window=notification".into())).title("Aurum 桌面提醒").inner_size(392.,240.).decorations(false).transparent(true).shadow(false).always_on_top(true).skip_taskbar(true).resizable(false).visible(false).focused(false).build().map_err(|e|e.to_string())?;
    }
    app.emit_to("notification","desktop-notices",payload(app)).map_err(|e|e.to_string())?;
    for _ in 0..200{let rendered=center.rendered.lock().unwrap().contains(&notice_id);if rendered&&app.get_webview_window("notification").is_some_and(|w|w.is_visible().unwrap_or(false)){return Ok(())}std::thread::sleep(std::time::Duration::from_millis(25));}
    // Failed tests/deliveries must not leave an invisible input surface behind.
    center.notices.lock().unwrap().retain(|n|n.id!=notice_id);
    center.rendered.lock().unwrap().retain(|id|id!=&notice_id);
    if current_ids(app).is_empty(){if let Some(w)=app.get_webview_window("notification"){let _=hide_notice_window(&w.as_ref().window());}}
    let _=app.emit_to("notification","desktop-notices",payload(app));
    Err("桌面提醒窗口尚未就绪，请重试通知测试".into())
}
#[tauri::command]pub fn notice_snapshot(window:tauri::Window,app:tauri::AppHandle)->Result<serde_json::Value,String>{allowed(&window)?;Ok(payload(&app))}
fn layout_is_current(current:&[String],requested:&[String])->bool{!current.is_empty()&&current==requested}
fn current_ids(app:&tauri::AppHandle)->Vec<String>{app.state::<Center>().notices.lock().unwrap().iter().map(|n|n.id.clone()).collect()}
fn hide_notice_window(window:&tauri::Window)->Result<(),String>{
    // A transparent WebView must stop hit testing as soon as its last card is gone.
    let ignored=window.set_ignore_cursor_events(true).map_err(|e|e.to_string());
    #[cfg(windows)]{
        let target=window.clone();let _=window.run_on_main_thread(move||unsafe{
            use windows_sys::Win32::UI::{Input::KeyboardAndMouse::{GetCapture,ReleaseCapture},WindowsAndMessaging::IsChild};
            if let Ok(handle)=target.hwnd(){let owner=handle.0 as _;let captured=GetCapture();
                if !captured.is_null()&&(captured==owner||IsChild(owner,captured)!=0){ReleaseCapture();}
            }
        });
    }
    let hidden=window.hide().map_err(|e|e.to_string());ignored.and(hidden)
}
#[tauri::command]pub fn notice_rendered(window:tauri::Window,app:tauri::AppHandle,ids:Vec<String>)->Result<(),String>{allowed(&window)?;if ids.len()>3{return Err("提醒数量无效".into())}if layout_is_current(&current_ids(&app),&ids){*app.state::<Center>().rendered.lock().unwrap()=ids;}Ok(())}
pub fn theme_changed(app:&tauri::AppHandle){if app.get_webview_window("notification").is_some(){let _=app.emit_to("notification","desktop-notices",payload(app));}}
pub fn clear(app:&tauri::AppHandle){if let Some(w)=app.get_webview_window("notification"){let _=hide_notice_window(&w.as_ref().window());}app.state::<Center>().notices.lock().unwrap().clear();app.state::<Center>().rendered.lock().unwrap().clear();let _=app.emit_to("notification","desktop-notices",payload(app));}
#[tauri::command]pub fn notice_fit(window:tauri::Window,app:tauri::AppHandle,height:f64,ids:Vec<String>)->Result<bool,String>{
    allowed(&window)?;
    let current=current_ids(&app);
    if !layout_is_current(&current,&ids){if current.is_empty(){hide_notice_window(&window)?;}return Ok(false)}
    if !height.is_finite()||!(80.0..=1100.).contains(&height){return Err("提醒尺寸无效".into())}
    if let Some(w)=app.get_webview_window("notification"){
        {let monitor=w.primary_monitor().map_err(|e|e.to_string())?.ok_or("未找到可用的显示器工作区")?;
            let area=monitor.work_area();let scale=monitor.scale_factor();let width=392f64.min(area.size.width as f64/scale-24.);let height=height.min(area.size.height as f64/scale-24.);
            w.set_size(tauri::LogicalSize::new(width,height)).map_err(|e|e.to_string())?;
            w.set_position(tauri::PhysicalPosition::new(area.position.x+area.size.width as i32-(width*scale).round()as i32-12,area.position.y+area.size.height as i32-(height*scale).round()as i32-12)).map_err(|e|e.to_string())?;
        }
        if !layout_is_current(&current_ids(&app),&ids){return Ok(false)}
        w.set_ignore_cursor_events(false).map_err(|e|e.to_string())?;
        #[cfg(windows)]unsafe{use windows_sys::Win32::UI::WindowsAndMessaging::{ShowWindow,SW_SHOWNOACTIVATE};if let Ok(handle)=w.hwnd(){ShowWindow(handle.0 as _,SW_SHOWNOACTIVATE);}}
        #[cfg(not(windows))]w.show().map_err(|e|e.to_string())?;
        return Ok(true)
    }Ok(false)
}
#[tauri::command]pub fn notice_dismiss(window:tauri::Window,app:tauri::AppHandle,id:String)->Result<(),String>{
    allowed(&window)?;app.state::<Center>().notices.lock().unwrap().retain(|n|n.id!=id);let remaining=payload(&app);
    app.state::<Center>().rendered.lock().unwrap().retain(|rendered|rendered!=&id);
    if remaining["notices"].as_array().is_some_and(|a|a.is_empty()){hide_notice_window(&window)?;}
    app.emit_to("notification","desktop-notices",&remaining).map_err(|e|e.to_string())?;Ok(())
}
#[tauri::command]pub fn notice_open(window:tauri::Window,app:tauri::AppHandle,id:String)->Result<(),String>{
    allowed(&window)?;let event_id=app.state::<Center>().notices.lock().unwrap().iter().find(|n|n.id==id).and_then(|n|n.event_id.clone());
    if let Some(id)=event_id{app.state::<Arc<Engine>>().acknowledge(Some(id),&app)?;}
    crate::show_main(app.clone(),Some("alerts".into()),None);notice_dismiss(window,app,id)
}

#[cfg(test)]mod tests{
    use super::layout_is_current;
    #[test]fn dismissed_layout_cannot_reshow_an_empty_window(){assert!(!layout_is_current(&[],&["old".into()]));assert!(!layout_is_current(&[],&[]));}
    #[test]fn layout_receipt_must_match_current_cards(){let ids=vec!["new".into()];assert!(!layout_is_current(&ids,&["old".into()]));assert!(layout_is_current(&ids,&ids));assert!(!layout_is_current(&["first".into(),"second".into()],&["second".into(),"first".into()]));}
}
