use serde::{Deserialize, Serialize};
use std::{collections::HashMap, sync::{Arc, Mutex, atomic::{AtomicBool, AtomicU64, Ordering}}};
use tauri::{Emitter, Manager};
use crate::engine::Engine;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Placement {
    x:i32,y:i32,width:f64,height:f64,scale:f64,monitor:Option<String>,origin:(i32,i32),maximized:bool,
}
#[derive(Default)]pub struct Memory{saved:Mutex<HashMap<String,Placement>>,revision:AtomicU64,pending:AtomicBool}
pub fn initialize(app:&tauri::AppHandle){
    let saved=app.state::<Arc<Engine>>().db.lock().unwrap().get("window_placements").unwrap_or_default();
    app.manage(Memory{saved:Mutex::new(saved),revision:AtomicU64::new(0),pending:AtomicBool::new(false)});
}
pub fn flush(app:&tauri::AppHandle){
    if let Some(memory)=app.try_state::<Memory>(){
        let saved=memory.saved.lock().unwrap().clone();
        if let Some(engine)=app.try_state::<Arc<Engine>>(){if let Err(e)=engine.db.lock().unwrap().set("window_placements",&saved){eprintln!("Window memory: {e}");}}
    }
}
pub fn capture(window:&tauri::Window){
    if !["main","floating"].contains(&window.label())||window.is_minimized().unwrap_or(true)||!window.is_visible().unwrap_or(false){return}
    let app=window.app_handle();let Some(memory)=app.try_state::<Memory>()else{return};
    let(Ok(position),Ok(size),Ok(scale),Ok(Some(monitor)))=(window.outer_position(),window.inner_size(),window.scale_factor(),window.current_monitor())else{return};
    if size.width==0||size.height==0{return}
    let maximized=window.is_maximized().unwrap_or(false);let mut saved=memory.saved.lock().unwrap();
    if maximized{if let Some(previous)=saved.get_mut(window.label()){
        let origin=(monitor.work_area().position.x,monitor.work_area().position.y);
        let(x,y)=translated(previous.x,previous.y,previous.origin,origin,previous.scale,scale);
        previous.x=x;previous.y=y;previous.origin=origin;previous.scale=scale;previous.monitor=monitor.name().cloned();previous.maximized=true;
    }else{return}}
    else{saved.insert(window.label().into(),Placement{x:position.x,y:position.y,width:size.width as f64/scale,height:size.height as f64/scale,scale,monitor:monitor.name().cloned(),origin:(monitor.work_area().position.x,monitor.work_area().position.y),maximized});}
    drop(saved);let revision=memory.revision.fetch_add(1,Ordering::SeqCst)+1;let app=app.clone();
    tauri::async_runtime::spawn(async move{tokio::time::sleep(std::time::Duration::from_millis(400)).await;if app.state::<Memory>().revision.load(Ordering::SeqCst)==revision{flush(&app);}});
}
pub fn clamp_position(x:i32,y:i32,width:u32,height:u32,area:&tauri::PhysicalRect<i32,u32>)->(i32,i32){
    (x.clamp(area.position.x,area.position.x+area.size.width.saturating_sub(width)as i32),y.clamp(area.position.y,area.position.y+area.size.height.saturating_sub(height)as i32))
}
fn translated(x:i32,y:i32,old:(i32,i32),new:(i32,i32),old_scale:f64,new_scale:f64)->(i32,i32){
    let ratio=new_scale/old_scale.max(0.5);(new.0+((x-old.0)as f64*ratio).round()as i32,new.1+((y-old.1)as f64*ratio).round()as i32)
}
pub fn restore(app:&tauri::AppHandle,window:&tauri::WebviewWindow,main:bool)->Result<(),String>{
    let saved=app.state::<Memory>().saved.lock().unwrap().get(window.label()).cloned();
    let monitors=window.available_monitors().map_err(|e|e.to_string())?;
    let monitor=saved.as_ref().and_then(|s|monitors.iter().find(|m|m.name()==s.monitor.as_ref()).cloned()).or_else(||if !main{window.current_monitor().ok().flatten()}else{None}).or_else(||window.primary_monitor().ok().flatten()).or_else(||monitors.first().cloned());
    if let Some(monitor)=monitor{
        let area=monitor.work_area();let scale=monitor.scale_factor();
        if main{
            let available=(area.size.width as f64/scale,area.size.height as f64/scale);
            window.set_min_size(Some(tauri::LogicalSize::new(900f64.min(available.0-16.),650f64.min(available.1-40.)))).map_err(|e|e.to_string())?;
            let width=saved.as_ref().map(|s|s.width).unwrap_or(1360.).clamp(400f64.min(available.0-16.),available.0-16.);
            let height=saved.as_ref().map(|s|s.height).unwrap_or(940.).clamp(300f64.min(available.1-40.),available.1-40.);
            window.set_size(tauri::LogicalSize::new(width,height)).map_err(|e|e.to_string())?;
        }
        let size=window.outer_size().map_err(|e|e.to_string())?;
        let(x,y)=if let Some(saved)=&saved{translated(saved.x,saved.y,saved.origin,(area.position.x,area.position.y),saved.scale,scale)}else if main{(area.position.x+area.size.width.saturating_sub(size.width)as i32/2,area.position.y+area.size.height.saturating_sub(size.height)as i32/2)}else{let p=window.outer_position().map_err(|e|e.to_string())?;(p.x,p.y)};
        let(x,y)=clamp_position(x,y,size.width,size.height,&area);window.set_position(tauri::PhysicalPosition::new(x,y)).map_err(|e|e.to_string())?;
        if main&&saved.is_none(){let inner=window.inner_size().map_err(|e|e.to_string())?;app.state::<Memory>().saved.lock().unwrap().insert("main".into(),Placement{x,y,width:inner.width as f64/scale,height:inner.height as f64/scale,scale,monitor:monitor.name().cloned(),origin:(area.position.x,area.position.y),maximized:false});}
        if main&&saved.as_ref().is_some_and(|s|s.maximized){window.maximize().map_err(|e|e.to_string())?;}
    }
    window.show().map_err(|e|e.to_string())
}
pub fn request_close(window:&tauri::Window){
    capture(window);flush(window.app_handle());let app=window.app_handle();let engine=app.state::<Arc<Engine>>();
    match engine.snapshot().settings.get("closeBehavior").and_then(|v|v.as_str()).unwrap_or("ask"){
        "tray"=>{let _=window.hide();},"quit"=>app.exit(0),_=>{app.state::<Memory>().pending.store(true,Ordering::SeqCst);let _=app.emit_to("main","close-requested",());}
    }
}
#[tauri::command]pub async fn resolve_close(window:tauri::Window,app:tauri::AppHandle,action:String,remember:bool)->Result<(),String>{
    if window.label()!="main"||!["tray","quit","cancel"].contains(&action.as_str()){return Err("关闭操作无效".into())}
    app.state::<Memory>().pending.store(false,Ordering::SeqCst);if action=="cancel"{return Ok(())}
    if remember{app.state::<Arc<Engine>>().settings("closeBehavior".into(),action.clone().into(),&app)?;}
    capture(&window);flush(&app);if action=="quit"{app.exit(0)}else{window.hide().map_err(|e|e.to_string())?}Ok(())
}
#[tauri::command]pub fn close_pending(window:tauri::Window,app:tauri::AppHandle)->Result<bool,String>{if window.label()!="main"{return Err("窗口无效".into())}Ok(app.state::<Memory>().pending.load(Ordering::SeqCst))}
#[cfg(test)]mod tests{
    use super::*;
    #[test]fn removed_monitor_and_negative_coordinates_are_clamped(){let area=tauri::PhysicalRect{position:tauri::PhysicalPosition::new(-1920,0),size:tauri::PhysicalSize::new(1920,1040)};assert_eq!(clamp_position(4000,2000,340,240,&area),(-340,800));assert_eq!(clamp_position(-3000,-100,340,240,&area),(-1920,0));assert_eq!(clamp_position(0,0,3000,2000,&area),(-1920,0));}
    #[test]fn monitor_moves_preserve_logical_offset_across_dpi(){assert_eq!(translated(100,200,(0,0),(-1920,0),1.,1.5),(-1770,300));assert_eq!(translated(-1770,300,(-1920,0),(0,0),1.5,1.),(100,200));}
}

// Maintain proximity to a docked edge; otherwise preserve relative position in available space.
pub fn resize_axis(pos:i32, origin:i32, extent:u32, before:u32, after:u32, margin:i32, proportional:bool) -> i32 {
    let old = extent.saturating_sub(before) as i32;
    let new = extent.saturating_sub(after) as i32;
    let start = (pos-origin).clamp(0,old);
    let end = old-start;
    let offset = if end <= margin && end < start { new-end }
        else if proportional && start > margin && old > 0 {
            (start as f64 * new as f64 / old as f64).round() as i32
        } else { start };
    origin + offset.clamp(0,new)
}

#[test]
fn capsule_expands_inside_monitor_and_returns_to_anchor() {
    for x in [-1916,-1274,-152] {
        let expanded = resize_axis(x,-1920,1920,132,420,30,true);
        assert!(expanded >= -1920 && expanded+420 <= 0);
        assert!(expanded <= x && expanded+420 >= x+132);
        assert!((resize_axis(expanded,-1920,1920,420,132,30,true)-x).abs() <= 1);
    }
    assert_eq!(resize_axis(1040,0,1080,40,260,24,true),820);
    assert_eq!(resize_axis(0,0,240,40,260,24,true),0);
}
