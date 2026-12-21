#![cfg_attr(target_os = "windows", windows_subsystem = "windows")]
mod desk;
mod source;mod updates;mod market;mod store;mod alerts;mod engine;mod notifications;mod menus;
mod window_memory;mod desktop_notices;
use std::sync::Arc;
use tauri::{Emitter,Manager,State};
use engine::{Engine,Snapshot};

#[tauri::command] async fn snapshot(engine:State<'_,Arc<Engine>>)->Result<Snapshot,String> {Ok(engine.snapshot())}
#[tauri::command] async fn set_setting(key:String,value:serde_json::Value,engine:State<'_,Arc<Engine>>,app:tauri::AppHandle)->Result<(),String>{engine.settings(key,value,&app)}
#[tauri::command] async fn set_rules(rules:Vec<alerts::Rule>,engine:State<'_,Arc<Engine>>,app:tauri::AppHandle)->Result<(),String>{engine.rules(rules,&app)}
#[tauri::command] fn refresh(engine:State<Arc<Engine>>){engine.wake.notify_waiters();}
#[tauri::command] async fn remove_events(id:Option<String>,engine:State<'_,Arc<Engine>>,app:tauri::AppHandle)->Result<(),String>{engine.remove_events(id,&app)}
#[tauri::command] async fn acknowledge_alert(id:Option<String>,engine:State<'_,Arc<Engine>>,app:tauri::AppHandle)->Result<(),String>{engine.acknowledge(id,&app)}
#[tauri::command] async fn test_notification(app:tauri::AppHandle,sound:bool)->Result<String,String>{notifications::test(app,sound).await}
#[tauri::command] fn show_main(app:tauri::AppHandle,page:Option<String>,panel:Option<String>){if let Some(w)=app.get_webview_window("main"){let _=app.emit_to("main","navigate",serde_json::json!({"page":page.unwrap_or("overview".into()),"panel":panel}));let _=w.unminimize();let _=w.show();let _=w.set_focus();}}
#[tauri::command]
async fn fit_floating(window: tauri::Window, app: tauri::AppHandle, width: f64, height: f64,
                      measure_only: Option<bool>) -> Result<(f64, f64), String> {
    if window.label() != "floating" || !(56.0..=380.0).contains(&width) || !(28.0..=460.0).contains(&height) {
        return Err("悬浮窗尺寸无效".into());
    }
    let w = app.get_webview_window("floating").ok_or("悬浮窗不存在")?;
    let capsule = app.state::<Arc<Engine>>().data.lock().unwrap().settings
        .get("floatMode").and_then(serde_json::Value::as_str) == Some("capsule");
    let preview = measure_only.unwrap_or(false);
    let mut offset = (0., 0.);
    if let Some(monitor) = w.current_monitor().map_err(|e| e.to_string())? {
        let area = monitor.work_area();
        let pos = w.outer_position().map_err(|e| e.to_string())?;
        let size = w.outer_size().map_err(|e| e.to_string())?;
        let scale = monitor.scale_factor();
        let (cw, ch) = ((width * scale).round() as u32, (height * scale).round() as u32);
        let margin = (24. * scale).round() as i32;
        let x = window_memory::resize_axis(pos.x,area.position.x,area.size.width,size.width,cw,margin,capsule);
        let y = window_memory::resize_axis(pos.y,area.position.y,area.size.height,size.height,ch,margin,capsule);
        // The webview paints the small pill at the same screen coordinates inside the enlarged window.
        offset = ((pos.x-x) as f64 / scale, (pos.y-y) as f64 / scale);
        if preview || (size.width == cw && size.height == ch && pos.x == x && pos.y == y) {
            return Ok(offset);
        }
        #[cfg(windows)]
        if capsule {
            use windows_sys::Win32::UI::WindowsAndMessaging::{SetWindowPos, SWP_NOACTIVATE, SWP_NOZORDER};
            let handle = w.hwnd().map_err(|e| e.to_string())?;
            // The undecorated floating HWND has no non-client border. Move and resize in one operation.
            let ok = unsafe { SetWindowPos(handle.0 as _, std::ptr::null_mut(), x, y,
                cw as i32, ch as i32, SWP_NOACTIVATE | SWP_NOZORDER) };
            if ok != 0 { return Ok(offset); }
        }
        w.set_size(tauri::PhysicalSize::new(cw,ch)).map_err(|e|e.to_string())?;
        if pos.x != x || pos.y != y {
            w.set_position(tauri::PhysicalPosition::new(x,y)).map_err(|e|e.to_string())?;
        }
    } else if !preview {
        w.set_size(tauri::LogicalSize::new(width,height)).map_err(|e|e.to_string())?;
    }
    Ok(offset)
}
#[tauri::command] async fn begin_floating_drag(window:tauri::Window,engine:State<'_,Arc<Engine>>)->Result<(),String>{
    if window.label()!="floating"{return Err("仅金价速览可调用拖动".into())}
    if engine.snapshot().settings.get("floatLocked").and_then(serde_json::Value::as_bool).unwrap_or(false){return Err("位置已锁定，请先解锁".into())}
    window.start_dragging().map_err(|e|e.to_string())
}
#[tauri::command] fn taskbar_status(engine:State<Arc<Engine>>)->serde_json::Value {
    std::fs::read(engine.dir.join("taskbar-status.json")).ok().and_then(|s|serde_json::from_slice::<serde_json::Value>(&s).ok())
        .filter(|s|s["updatedAt"].as_i64().is_some_and(|time|market::now()-time<5000))
        .unwrap_or(serde_json::json!({"embedded":false,"message":"任务栏程序未运行"}))
}
fn main(){
    tauri::Builder::default().plugin(tauri_plugin_updater::Builder::new().build()).manage(updates::Updates::default())
        .invoke_handler(tauri::generate_handler![desk::firmware::desk_info,desk::firmware::desk_upgrade,desk::desk_discover,desk::desk_read,desk::desk_write,desk::desk_forget,updates::update_check,updates::update_download,updates::update_cancel,updates::update_install,updates::update_open_download,snapshot,source::test_source,set_setting,set_rules,refresh,show_main,taskbar_status,fit_floating,begin_floating_drag,acknowledge_alert,remove_events,test_notification,window_memory::resolve_close,window_memory::close_pending,desktop_notices::notice_snapshot,desktop_notices::notice_rendered,desktop_notices::notice_fit,desktop_notices::notice_dismiss,desktop_notices::notice_open,menus::open_menu,menus::menu_context,menus::menu_action])
        .setup(|app|{
            let dir=std::env::var_os("AURUM_DATA_DIR").map(std::path::PathBuf::from).unwrap_or(app.path().app_data_dir()?);
            let engine=Engine::open(dir).map_err(std::io::Error::other)?;
            app.manage(engine.clone());app.manage(menus::MenuState::default());app.manage(desktop_notices::Center::default());window_memory::initialize(app.handle());
            if let Some(window)=app.get_webview_window("main"){window_memory::restore(app.handle(),&window,true).map_err(std::io::Error::other)?;}
            use tauri::{menu::{Menu,MenuItem},tray::TrayIconBuilder};
            let open=MenuItem::with_id(app,"open","打开 Aurum",true,None::<&str>)?;
            let float=MenuItem::with_id(app,"float","切换悬浮窗",true,None::<&str>)?;
            let quit=MenuItem::with_id(app,"quit","退出 Aurum",true,None::<&str>)?;
            let menu=Menu::with_items(app,&[&open,&float,&quit])?;
            let mut tray=TrayIconBuilder::new().tooltip("Aurum · 积存金工作台").on_menu_event(|app,event|{
                match event.id.as_ref(){
                    "open"=>show_main(app.clone(),None,None),
                    "float"=>{let e=app.state::<Arc<Engine>>();let value=!e.snapshot().settings.get("floating").and_then(|v|v.as_bool()).unwrap_or(false);let _=e.settings("floating".into(),value.into(),app);},
                    "quit"=>app.exit(0),_=>{}
                }
            }).on_tray_icon_event(move |tray,event|{
                use tauri::tray::{TrayIconEvent,MouseButton,MouseButtonState};
                if matches!(event,TrayIconEvent::DoubleClick{button:MouseButton::Left,..}){show_main(tray.app_handle().clone(),None,None);}
                if matches!(event,TrayIconEvent::Click{button:MouseButton::Right,button_state:MouseButtonState::Up,..}){
                    let app=tray.app_handle().clone();let tray=tray.clone();let fallback=menu.clone();
                    tauri::async_runtime::spawn(async move{if menus::show(&app,"tray",None).is_err(){let _=tray.set_menu(Some(fallback));}});
                }
            });
            if let Some(icon)=app.default_window_icon(){tray=tray.icon(icon.clone());}tray.build(app)?;
            let saved=engine.snapshot();
            engine.publish(app.handle());
            if saved.settings.get("floating").and_then(|v|v.as_bool())==Some(true){let _=engine.floating(app.handle(),true);}
            if saved.settings.get("taskbar").and_then(|v|v.as_bool())==Some(true){let _=engine.taskbar(app.handle(),true);}
            engine.start(app.handle().clone());Ok(())
        })
        .on_window_event(|window,event|{
            if window.label()=="context-menu" && matches!(event,tauri::WindowEvent::Focused(false)){let _=window.hide();}
            if ["floating","notification"].contains(&window.label()) && matches!(event,tauri::WindowEvent::ScaleFactorChanged{..}){round_floating(window);}
            if let tauri::WindowEvent::Resized(size)=event {
                if ["floating","notification"].contains(&window.label()){round_floating(window);}
                if size.width>0 && size.height>0 {if let Some(view)=window.app_handle().get_webview_window(window.label()){let webview:&tauri::Webview=view.as_ref();let _=webview.set_size(*size);}}
            }
            if matches!(event,tauri::WindowEvent::Moved(_)|tauri::WindowEvent::Resized(_)|tauri::WindowEvent::Focused(false)){window_memory::capture(window);}
            if let tauri::WindowEvent::CloseRequested{api,..}=event {api.prevent_close();if window.label()=="main"{window_memory::request_close(window);return}if window.label()=="notification"{desktop_notices::clear(window.app_handle());}let _=window.hide();if window.label()=="floating" {let app=window.app_handle();let e=app.state::<Arc<Engine>>();let _=e.settings("floating".into(),false.into(),app);}}
        })
        .build(tauri::generate_context!()).expect("无法启动 Aurum")
        .run(|app,event|{if matches!(event,tauri::RunEvent::Exit){window_memory::flush(app);if let Some(e)=app.try_state::<Arc<Engine>>(){let _=std::fs::write(e.dir.join("taskbar.json"),r#"{"enabled":false}"#); // preserve preference, restore Explorer before exiting
            if let Some(mut child)=e.helper.lock().unwrap().take(){for _ in 0..20{if child.try_wait().ok().flatten().is_some(){break}std::thread::sleep(std::time::Duration::from_millis(100));}}
        }}});
}

// CSS content is inset 2 logical pixels. The larger native guard stays outside its
// antialiased edge, while still removing WebView/frame corner remnants on Windows 10.
fn round_floating(window:&tauri::Window){
    if let (Ok(Some(monitor)),Ok(position),Ok(size))=(window.current_monitor(),window.outer_position(),window.outer_size()){
        let area=monitor.work_area();let x=position.x.clamp(area.position.x,area.position.x+(area.size.width.saturating_sub(size.width)) as i32);let y=position.y.clamp(area.position.y,area.position.y+(area.size.height.saturating_sub(size.height)) as i32);
        if x!=position.x||y!=position.y{let _=window.set_position(tauri::PhysicalPosition::new(x,y));}
    }
    #[cfg(windows)]unsafe{
        use windows_sys::Win32::{Foundation::RECT,Graphics::Gdi::{CreateRoundRectRgn,DeleteObject,SetWindowRgn},UI::{WindowsAndMessaging::GetClientRect,HiDpi::GetDpiForWindow}};
        if let Ok(handle)=window.hwnd(){let hwnd=handle.0 as _;let mut r:RECT=std::mem::zeroed();GetClientRect(hwnd,&mut r);let radius=(16.*GetDpiForWindow(hwnd) as f64/96.).round() as i32;
            let region=CreateRoundRectRgn(0,0,r.right+1,r.bottom+1,radius,radius);if SetWindowRgn(hwnd,region,1)==0{DeleteObject(region);}
        }
    }
}
