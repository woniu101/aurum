use tauri::{Manager,AppHandle};
use tauri_plugin_notification::NotificationExt;
use crate::alerts::NotificationChannel;
struct Desktop(AppHandle);
impl NotificationChannel for Desktop{
    fn name(&self)->&'static str{"系统通知"}
    fn deliver(&self,title:&str,body:&str)->Result<(),String>{self.0.notification().builder().title(title).body(body).show().map_err(|e|e.to_string())}
}
struct Sound;
impl NotificationChannel for Sound{
    fn name(&self)->&'static str{"提示音"}
    fn deliver(&self,_:&str,_:&str)->Result<(),String>{
        #[cfg(windows)]unsafe{if windows_sys::Win32::System::Diagnostics::Debug::MessageBeep(0x40)==0{return Err("Windows 提示音播放失败".into())}}
        Ok(())
    }
}
pub fn dispatch(app:AppHandle,id:Option<String>,body:String,desktop:bool,sound:bool){
    tauri::async_runtime::spawn_blocking(move||{
        let mut results=vec![];
        let mut channels:Vec<Box<dyn NotificationChannel>>=vec![];
        if desktop{channels.push(Box::new(Desktop(app.clone())))}
        if sound{channels.push(Box::new(Sound))}
        for channel in channels{results.push(match channel.deliver("Aurum 金价提醒",&body){Ok(())=>format!("{}已提交",channel.name()),Err(e)=>format!("{}失败：{e}",channel.name())});}
        if results.is_empty(){results.push("仅记录".into())}
        let result=results.join(" · ");
        if let Some(id)=id{app.state::<std::sync::Arc<crate::engine::Engine>>().delivery_result(&id,result,&app);}
        else{use tauri::Emitter;let _=app.emit("notification-test",result);}
    });
}
