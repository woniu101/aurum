use std::{collections::HashMap,path::PathBuf,sync::{Arc,Mutex}};
use serde::{Serialize,Deserialize};
use serde_json::{Value,json};
use tauri::{Emitter,Manager};
use crate::{market::{self,Quote,Point,Bar,Client},store::Store,alerts::{Rule,Tracker}};

#[derive(Clone,Default,Serialize,Deserialize)]
#[serde(rename_all="camelCase")]
pub struct Snapshot {
    pub quotes:HashMap<String,Quote>, pub trends:HashMap<String,Arc<Vec<Point>>>,pub bars:HashMap<String,Arc<Vec<Bar>>>,
    pub errors:HashMap<String,String>,pub rules:Vec<Rule>, pub settings:HashMap<String,Value>,
    #[serde(default)] pub events:Vec<Value>, pub updated_at:i64,
}
fn delta(data:&Snapshot, previous:Option<&Snapshot>)->Value {
    let mut patch=serde_json::Map::new();
    macro_rules! changed {($field:ident,$key:literal)=>{if previous.is_none_or(|p|p.$field!=data.$field){patch.insert($key.into(),json!(data.$field));}};}
    changed!(quotes,"quotes");changed!(trends,"trends");changed!(bars,"bars");changed!(errors,"errors");
    changed!(rules,"rules");changed!(settings,"settings");changed!(events,"events");
    patch.insert("updatedAt".into(),json!(data.updated_at));Value::Object(patch)
}
pub struct Engine {
    pub updating: std::sync::atomic::AtomicBool,
    pub data:Mutex<Snapshot>,pub db:Mutex<Store>,pub tracker:Mutex<Tracker>,pub wake:tokio::sync::Notify,
    pub client:Client,pub dir:PathBuf,pub helper:Mutex<Option<std::process::Child>>,
    controls:Mutex<()>, publishing:Mutex<()>,
    last_sent:Mutex<Option<Snapshot>>,
}
impl Engine {
    pub fn stop_helper(&self)->Result<(),String>{
        self.updating.store(true,std::sync::atomic::Ordering::SeqCst);
        std::fs::write(self.dir.join("taskbar.json"),r#"{"enabled":false}"#).map_err(|_|"无法停止任务栏程序")?;
        let mut helper=self.helper.lock().unwrap();
        if let Some(child)=helper.as_mut(){for _ in 0..30{if child.try_wait().map_err(|_|"无法检查任务栏程序")?.is_some(){*helper=None;return Ok(())}std::thread::sleep(std::time::Duration::from_millis(100));}return Err("任务栏程序尚未退出，请稍后重试更新".into())}
        Ok(())
    }
    pub fn open(dir:PathBuf)->Result<Arc<Self>,String> {
        std::fs::create_dir_all(&dir).map_err(|e|e.to_string())?;
        let db=Store::open(&dir.join("aurum.sqlite3"))?;
        let mut data:Snapshot=db.get("snapshot").unwrap_or_default();
        if let Some(quotes)=db.get("quotes"){data.quotes=quotes;}
        data.events=db.get("alert_events").unwrap_or(data.events);
        let tracker=db.get("alert_tracker").unwrap_or_default();
        data.settings=db.get("settings").unwrap_or_default();data.rules=db.get("rules").unwrap_or_default();
        for(id,_,_) in market::BANKS {let rows=db.load_bars(id)?;if !rows.is_empty(){data.bars.insert(id.into(),Arc::new(rows));}}
        Ok(Arc::new(Self {updating:std::sync::atomic::AtomicBool::new(false),data:Mutex::new(data),db:Mutex::new(db),tracker:Mutex::new(tracker),wake:tokio::sync::Notify::new(),client:Client::new()?,dir,helper:Mutex::new(None),controls:Mutex::new(()),publishing:Mutex::new(()),last_sent:Mutex::new(None)}))
    }
    pub fn snapshot(&self)->Snapshot { self.data.lock().unwrap().clone() }
    pub fn publish(&self,app:&tauri::AppHandle) {
        let _guard=self.publishing.lock().unwrap();
        let data=self.snapshot();
        let mut previous=self.last_sent.lock().unwrap();
        let patch=delta(&data,previous.as_ref());
        // Quote ticks already have their own table. Checkpoint large chart arrays only when they change.
        let db_result=(||{let db=self.db.lock().unwrap();
            if patch.get("quotes").is_some(){db.set("quotes",&data.quotes)?;}
            if patch.get("events").is_some(){db.set("alert_events",&data.events)?;}
            if previous.is_none() || patch.get("trends").is_some() || patch.get("bars").is_some(){db.set("snapshot",&data)?;}
            Ok::<(),String>(())
        })();
        if let Err(e)=db_result { self.data.lock().unwrap().errors.insert("storage".into(),e); }
        let _=app.emit("market",&patch);
        let bank=data.settings.get("bank").and_then(Value::as_str).unwrap_or("cgb");
        let side=data.settings.get("side").and_then(Value::as_str).unwrap_or("buy");
        let q=data.quotes.get(bank);
        let payload=json!({"bank":market::BANKS.iter().find(|b|b.0==bank).map(|b|b.1).unwrap_or("广发银行"),"side":side,"quote":q,"enabled":!self.updating.load(std::sync::atomic::Ordering::SeqCst)&&data.settings.get("taskbar").and_then(Value::as_bool).unwrap_or(false),"redUp":data.settings.get("redUp").and_then(Value::as_bool).unwrap_or(true),"theme":data.settings.get("taskbarTheme").and_then(Value::as_str).unwrap_or("auto"),"unread":data.events.iter().filter(|e|(e["bankId"].is_null()||e["bankId"]==bank)&&e["read"]!=true).count(),"monitoring":data.rules.iter().any(|r|r.enabled&&r.bank_id==bank),"error":data.errors.get(bank),"commandFile":self.dir.join("taskbar-command.json").to_string_lossy(),"align":data.settings.get("taskbarAlign").and_then(Value::as_str).unwrap_or("right"),"inset":data.settings.get("taskbarInset").and_then(Value::as_i64).unwrap_or(0),"layout":data.settings.get("taskbarLayout").and_then(Value::as_str).unwrap_or("compact"),"width":if data.settings.get("taskbarLayout").and_then(Value::as_str)==Some("standard"){data.settings.get("taskbarWidth").and_then(Value::as_i64).unwrap_or(240)}else{data.settings.get("taskbarCompactWidth").and_then(Value::as_i64).unwrap_or(176)}});
        // Replace a closed temp file so the helper never observes a partially written document.
        let tmp=self.dir.join("taskbar.tmp");let dest=self.dir.join("taskbar.json");
        if std::fs::write(&tmp,payload.to_string()).is_ok() {let _=std::fs::rename(tmp,dest);}
        *previous=Some(data);
    }
    pub fn settings(&self,key:String,value:Value,app:&tauri::AppHandle)->Result<(),String> {
        let _guard=self.controls.lock().unwrap();
        if !["bank","side","theme","compact","redUp","floating","taskbar","floatMode","floatLocked","opacity","silent","interval","taskbarAlign","taskbarInset","taskbarWidth","taskbarTheme","notifyDesktop","notifySound","taskbarLayout","taskbarCompactWidth","chartInteraction","updateAutoCheck","updateLastCheck","updateSkipVersion","closeBehavior"].contains(&key.as_str()) {return Err("未知设置".into())}
        match key.as_str() {
            "closeBehavior" if ![Some("ask"),Some("tray"),Some("quit")].contains(&value.as_str())=>return Err("关闭方式无效".into()),
            "bank" if !market::BANKS.iter().any(|b|Some(b.0)==value.as_str())=>return Err("银行无效".into()),
            "side" if ![Some("buy"),Some("sell")].contains(&value.as_str())=>return Err("报价方向无效".into()),
            "interval" if ![Some("1"),Some("2"),Some("5"),Some("10"),Some("30")].contains(&value.as_str())=>return Err("刷新间隔无效".into()),
            "opacity" if !value.as_f64().is_some_and(|v|(70.0..=100.0).contains(&v))=>return Err("透明度无效".into()),
            "updateLastCheck" if !value.as_i64().is_some_and(|v|v>=0)=>return Err("更新检查时间无效".into()),
            "updateSkipVersion" if !value.as_str().is_some_and(|v|v.len()<=40&&v.chars().all(|c|c.is_ascii_alphanumeric()||c=='.'||c=='-'))=>return Err("跳过版本无效".into()),
            "chartInteraction" if ![Some("standard"),Some("mouse")].contains(&value.as_str())=>return Err("图表操作配置无效".into()),
            "taskbarLayout" if ![Some("compact"),Some("standard")].contains(&value.as_str())=>return Err("任务栏布局无效".into()),
            "taskbarCompactWidth" if !value.as_i64().is_some_and(|v|(152..=224).contains(&v))=>return Err("任务栏紧凑宽度无效".into()),
            "taskbarTheme" if ![Some("auto"),Some("light"),Some("dark")].contains(&value.as_str())=>return Err("任务栏配色无效".into()),
            "theme" if ![Some("light"),Some("dark")].contains(&value.as_str())=>return Err("主题无效".into()),
            "floatMode" if ![Some("micro"),Some("price"),Some("dual"),Some("chart")].contains(&value.as_str())=>return Err("悬浮窗样式无效".into()),
            "taskbarAlign" if ![Some("left"),Some("right")].contains(&value.as_str())=>return Err("任务栏位置无效".into()),
            "taskbarInset" if !value.as_i64().is_some_and(|v|(0..=120).contains(&v))=>return Err("任务栏边距无效".into()),
            "taskbarWidth" if !value.as_i64().is_some_and(|v|(224..=280).contains(&v))=>return Err("任务栏宽度无效".into()),
            "compact"|"redUp"|"floating"|"taskbar"|"silent"|"floatLocked"|"notifyDesktop"|"notifySound"|"updateAutoCheck" if !value.is_boolean()=>return Err("开关设置无效".into()),
            _=>{}
        }
        let mut settings=self.data.lock().unwrap().settings.clone();settings.insert(key.clone(),value.clone());
        self.db.lock().unwrap().set("settings",&settings)?;
        self.data.lock().unwrap().settings=settings;
        self.publish(app);
        let effect=if key=="floating" {self.floating(app,value.as_bool().unwrap_or(false))}else if key=="taskbar"{self.taskbar(app,value.as_bool().unwrap_or(false))}else{Ok(())};
        if let Err(error)=effect {
            self.data.lock().unwrap().settings.insert(key.clone(),false.into());
            self.db.lock().unwrap().set("settings",&self.data.lock().unwrap().settings)?;
            self.publish(app);return Err(error);
        }
        if key=="theme"{crate::desktop_notices::theme_changed(app);}
        if key=="floatMode" {if let Some(w)=app.get_webview_window("floating"){let (width,height)=floating_size(value.as_str().unwrap_or("chart"));w.set_size(tauri::LogicalSize::new(width+4.,height+4.)).map_err(|e|e.to_string())?;}}
        if key=="interval"||key=="bank"{self.wake.notify_waiters();}
        Ok(())
    }
    pub fn rules(&self,rules:Vec<Rule>,app:&tauri::AppHandle)->Result<(),String> {
        let _guard=self.controls.lock().unwrap();
        crate::alerts::validate(&rules)?;
        self.db.lock().unwrap().set("rules",&rules)?;
        let old=self.data.lock().unwrap().rules.clone();
        self.tracker.lock().unwrap().reconcile(&old,&rules);
        self.data.lock().unwrap().rules=rules;
        self.db.lock().unwrap().set("alert_tracker",&*self.tracker.lock().unwrap())?;
        let quotes:Vec<_>=self.data.lock().unwrap().quotes.values().cloned().collect();
        for q in quotes {self.accept_quote_locked(q,app);}
        self.publish(app);self.wake.notify_waiters();Ok(())
    }
    pub fn floating(&self,app:&tauri::AppHandle,show:bool)->Result<(),String> {
        if let Some(w)=app.get_webview_window("floating") {if show {w.show()}else{w.hide()}.map_err(|e|e.to_string())?;return Ok(())}
        if show {
            let settings=self.data.lock().unwrap().settings.clone();
            let (width,height)=floating_size(settings.get("floatMode").and_then(Value::as_str).unwrap_or("chart"));
            let mut builder=tauri::WebviewWindowBuilder::new(app,"floating",tauri::WebviewUrl::App("index.html?window=floating".into()))
                .title("金价速览").inner_size(width+4.,height+4.).min_inner_size(112.,40.).decorations(false).transparent(true).shadow(false).always_on_top(true).skip_taskbar(true).resizable(false).visible(false);
            if let Some(monitor)=app.get_webview_window("main").and_then(|w|w.current_monitor().ok().flatten()){
                let area=monitor.work_area();let scale=monitor.scale_factor();
                builder=builder.position((area.position.x as f64+area.size.width as f64)/scale-width-20.,(area.position.y as f64+area.size.height as f64)/scale-height-20.);
            }
            let window=builder.build().map_err(|e|e.to_string())?;crate::window_memory::restore(app,&window,false)?;let webview:&tauri::Webview=window.as_ref();crate::round_floating(&webview.window());
        } Ok(())
    }
    pub fn taskbar(&self,app:&tauri::AppHandle,show:bool)->Result<(),String> {
        let mut guard=self.helper.lock().unwrap();
        if let Some(child)=guard.as_mut() {if child.try_wait().map_err(|e|e.to_string())?.is_none() {return Ok(())} *guard=None;}
        if !show {return Ok(())}
        let mut candidates=vec![std::env::current_exe().map_err(|e|e.to_string())?.with_file_name("AurumTaskbar.exe")];
        if let Ok(r)=app.path().resource_dir() { candidates.push(r.join("binaries/AurumTaskbar.exe")); }
        let path=candidates.into_iter().find(|p|p.exists()).ok_or("任务栏程序缺失，请先运行 npm run desktop:build-helper")?;
        let mut cmd=std::process::Command::new(path);cmd.arg(self.dir.join("taskbar.json"));
        #[cfg(windows)] {use std::os::windows::process::CommandExt;cmd.creation_flags(0x08000000);}
        cmd.arg(std::process::id().to_string());
        *guard=Some(cmd.spawn().map_err(|e|e.to_string())?);Ok(())
    }
    pub fn acknowledge(&self,id:Option<String>,app:&tauri::AppHandle)->Result<(),String>{
        let _guard=self.controls.lock().unwrap();
        {let mut d=self.data.lock().unwrap();for e in &mut d.events{if id.as_ref().is_none_or(|id|e["id"].as_str()==Some(id)){e["read"]=true.into();}}}
        self.db.lock().unwrap().set("alert_events",&self.data.lock().unwrap().events)?;
        self.publish(app);Ok(())
    }
    fn accept_quote(&self,q:Quote,app:&tauri::AppHandle){let _guard=self.controls.lock().unwrap();self.accept_quote_locked(q,app);}
    fn accept_quote_locked(&self,q:Quote,app:&tauri::AppHandle){
        let previous=self.data.lock().unwrap().quotes.get(&q.bank_id).map(|q|q.timestamp);
        if previous.is_some_and(|t|t>q.timestamp){return}
        let rules=self.data.lock().unwrap().rules.clone();let mut messages=vec![];let mut deliveries=vec![];let mut completed=vec![];
        for rule in &rules {
            if self.tracker.lock().unwrap().check(rule,&q,market::now()){
                let name=market::BANKS.iter().find(|b|b.0==q.bank_id).unwrap().1;
                let price=if rule.side=="sell"{q.sell}else{q.buy};
                let message=format!("{name}{} ¥{price:.2}，{} ¥{:.2}",if rule.side=="sell"{"赎回价"}else{"买入价"},if rule.direction=="below"{"已低于或等于"}else{"已高于或等于"},rule.value);
                let time=market::now();let id=format!("{}:{}:{}",rule.id,q.timestamp,time);
                let settings=self.data.lock().unwrap().settings.clone();
                let silent=settings.get("silent").and_then(Value::as_bool).unwrap_or(false);
                let desktop=rule.desktop&&!silent&&settings.get("notifyDesktop").and_then(Value::as_bool).unwrap_or(true);
                let sound=rule.sound&&!silent&&settings.get("notifySound").and_then(Value::as_bool).unwrap_or(false);
                messages.push(json!({"id":id,"time":time,"sourceTime":q.timestamp,"ruleId":rule.id,"bankId":q.bank_id,"side":rule.side,"price":price,"target":rule.value,"message":message,"read":false,"delivery":if desktop||sound{"发送中"}else{"仅记录"}}));
                let _=self.db.lock().unwrap().event(&rule.id,&message);
                deliveries.push((id,message,desktop,sound));if rule.one_shot{completed.push(rule.id.clone());}
            }
        }
        {let mut db=self.db.lock().unwrap();
            if let Err(e)=db.quote(&q){self.data.lock().unwrap().errors.insert("storage".into(),e);}
            if rules.iter().any(|r|r.enabled&&r.bank_id==q.bank_id){let _=db.set("alert_tracker",&*self.tracker.lock().unwrap());}
        }
        {let mut d=self.data.lock().unwrap();d.errors.remove(&q.bank_id);d.quotes.insert(q.bank_id.clone(),q);d.events.extend(messages);
            if d.events.len()>200{let excess=d.events.len()-200;d.events.drain(..excess);}
            for r in &mut d.rules{if completed.contains(&r.id){r.triggered=true;r.enabled=false;}}
            d.updated_at=market::now();
        }
        if !completed.is_empty(){let _=self.db.lock().unwrap().set("rules",&self.data.lock().unwrap().rules);}
        if !deliveries.is_empty(){let _=self.db.lock().unwrap().set("alert_events",&self.data.lock().unwrap().events);}
        for (id,message,desktop,sound) in deliveries{crate::notifications::dispatch(app.clone(),Some(id),message,desktop,sound);}
    }
    pub fn delivery_result(&self,id:&str,result:String,app:&tauri::AppHandle){
        {let mut d=self.data.lock().unwrap();if let Some(e)=d.events.iter_mut().find(|e|e["id"]==id){e["delivery"]=result.into();}}
        self.publish(app);
    }
    pub fn start(self:&Arc<Self>,app:tauri::AppHandle) {
        // Independent workers publish as each bank completes. A slow bank cannot delay another.
        for (id,_,sku) in market::BANKS {
            let e=self.clone();let handle=app.clone();
            tauri::async_runtime::spawn(async move{
                let mut failures=0u32;
                loop {
                    let begun=tokio::time::Instant::now();
                    match e.client.quote(id,sku).await {
                        Ok(q)=>{failures=0;e.accept_quote(q,&handle);},
                        Err(err)=>{failures=(failures+1).min(6);e.data.lock().unwrap().errors.insert(id.into(),err);}
                    }
                    e.publish(&handle);
                    let secs={let d=e.data.lock().unwrap();
                        let requested=d.settings.get("interval").and_then(Value::as_str).and_then(|s|s.parse::<u64>().ok()).unwrap_or(2).clamp(1,30);
                        if d.settings.get("bank").and_then(Value::as_str).unwrap_or("cgb")==id||d.rules.iter().any(|r|r.enabled&&r.bank_id==id){requested}else{requested.max(5)}
                    };
                    let secs=secs.max(if failures==0{0}else{(2u64.pow(failures)).min(60)});
                    // Skip missed deadlines instead of accumulating or catching up requests.
                    let deadline=if failures==0{begun}else{tokio::time::Instant::now()}+std::time::Duration::from_secs(secs);
                    if deadline>tokio::time::Instant::now(){tokio::select!{_=tokio::time::sleep_until(deadline)=>{},_=e.wake.notified()=>{}}}
                    else{tokio::time::sleep(std::time::Duration::from_millis(100)).await;}
                }
            });
        }
        let e=self.clone();let handle=app.clone();
        tauri::async_runtime::spawn(async move{
            loop{
                if let Ok(s)=std::fs::read(e.dir.join("taskbar-command.json")){
                    let _=std::fs::remove_file(e.dir.join("taskbar-command.json"));
                    if let Ok(v)=serde_json::from_slice::<Value>(&s){
                        if v["time"].as_i64().is_some_and(|t|(0..5000).contains(&(market::now()-t))){
                            if v["menu"]==true{let point=v["x"].as_i64().zip(v["y"].as_i64()).map(|(x,y)|tauri::PhysicalPosition::new(x as i32,y as i32));let _=crate::menus::show(&handle,"taskbar",point);}
                            else{crate::show_main(handle.clone(),Some(v["page"].as_str().unwrap_or("analysis").into()),v["panel"].as_str().map(String::from));}
                        }
                    }
                }
                tokio::time::sleep(std::time::Duration::from_millis(250)).await;
            }
        });
        for (id,_,sku) in market::BANKS {
            let e=self.clone();let app=app.clone();
            tauri::async_runtime::spawn(async move{
                let mut last_history=None;let mut last_five=None;
                loop{
                    let (buy,sell)=tokio::join!(e.client.intraday(sku,"buy"),e.client.intraday(sku,"sell"));
                    for (side,result) in [("buy",buy),("sell",sell)]{
                        let key=format!("{id}:{side}");let mut d=e.data.lock().unwrap();match result{Ok(points)=>{d.trends.insert(key.clone(),Arc::new(points));d.errors.remove(&key);},Err(err)=>{d.errors.insert(key,err);}}
                    }
                    e.publish(&app);
                    if last_history.is_none_or(|time:tokio::time::Instant|time.elapsed().as_secs()>=900){
                        last_history=Some(tokio::time::Instant::now());let key=format!("{id}:history");
                        match e.client.bars(sku).await{
                            Ok(rows)=>{let stored={let mut db=e.db.lock().unwrap();db.bars(id,&rows).and_then(|_|db.load_bars(id))};match stored{Ok(rows)=>{let mut d=e.data.lock().unwrap();d.bars.insert(id.into(),Arc::new(rows));d.errors.remove(&key);},Err(err)=>{e.data.lock().unwrap().errors.insert("storage".into(),err);}}},
                            Err(err)=>{e.data.lock().unwrap().errors.insert(key,err);}
                        }
                    }
                    if last_five.is_none_or(|time:tokio::time::Instant|time.elapsed().as_secs()>=60){
                        last_five=Some(tokio::time::Instant::now());let key=format!("{id}:five");
                        match e.client.five_day(id).await{Ok(points)=>{let mut d=e.data.lock().unwrap();d.trends.insert(key.clone(),Arc::new(points));d.errors.remove(&key);},Err(err)=>{e.data.lock().unwrap().errors.insert(key,err);}}
                    }
                    e.publish(&app);
                    let active=e.data.lock().unwrap().settings.get("bank").and_then(Value::as_str).unwrap_or("cgb")==id;
                    tokio::time::sleep(std::time::Duration::from_secs(if active{10}else{30})).await;
                }
            });
        }
    }
}
fn floating_size(mode:&str)->(f64,f64){match mode {"micro"=>(136.,46.),"price"=>(240.,88.),"dual"=>(290.,150.),_=>(340.,242.)}}

#[cfg(test)] mod tests {
    use super::*;
    #[test] fn quote_delta_does_not_retransmit_charts_or_preferences(){
        let mut first=Snapshot::default();first.bars.insert("cgb".into(),Arc::new(vec![]));
        let mut next=first.clone();next.quotes.insert("cgb".into(),Quote{bank_id:"cgb".into(),buy:779.,sell:775.,previous:780.,sell_previous:776.,timestamp:1,received_at:1});
        let patch=delta(&next,Some(&first));assert!(patch.get("quotes").is_some());
        for field in ["bars","trends","rules","settings","events"]{assert!(patch.get(field).is_none(),"{field}");}
    }
}
