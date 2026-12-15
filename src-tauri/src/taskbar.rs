#![cfg_attr(target_os = "windows", windows_subsystem = "windows")]
mod taskbar_layout;
#[cfg(windows)] mod taskbar_render;
#[cfg(windows)]
mod native {
    use std::{path::PathBuf,ptr::{null,null_mut}};
    use windows_sys::Win32::{Foundation::*,Graphics::Gdi::*,System::{LibraryLoader::GetModuleHandleW,Threading::*,Registry::*},UI::{WindowsAndMessaging::*,HiDpi::*,Controls::*}};
    use serde_json::{Value,json};
    fn w(s:&str)->Vec<u16>{s.encode_utf16().chain(Some(0)).collect()}
    fn now()->i64{std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_millis() as i64}
    unsafe extern "system" fn inspect_child(hwnd:HWND,param:LPARAM)->BOOL{
        let result=&mut *(param as *mut Vec<Value>);let mut class=[0u16;256];let n=GetClassNameW(hwnd,class.as_mut_ptr(),256);let mut rect:RECT=std::mem::zeroed();GetWindowRect(hwnd,&mut rect);
        result.push(json!({"class":String::from_utf16_lossy(&class[..n as usize]),"handle":hwnd as usize,"parent":GetParent(hwnd) as usize,"visible":IsWindowVisible(hwnd)!=0,"rect":[rect.left,rect.top,rect.right,rect.bottom]}));1
    }
    struct QuoteText {bank:String,value:String,change:String,direction:Option<i32>}
    struct App { renderer:crate::taskbar_render::Renderer,render_error:Option<String>,path:PathBuf,status:PathBuf,child:HWND,host:HWND,shell:HWND,list:HWND,original:RECT,placed:RECT,value:Value,parent_pid:u32,fresh:bool,light:bool,tooltip:HWND,tip:Vec<u16>,last_layout:i64 }
    impl App {
        fn quote_text(&self)->QuoteText {
            let q=&self.value["quote"];let sell=self.value["side"]=="sell";
            let bank=self.value["bank"].as_str().unwrap_or("积存金").replace("银行","");let bank=if bank=="工商"{"工行".to_string()}else{bank};
            let price=q[if sell{"sell"}else{"buy"}].as_f64();let previous=q[if sell{"sellPrevious"}else{"previous"}].as_f64().filter(|p|*p>0.);
            let value=price.map(|p|format!("{p:.2}")).unwrap_or("—".into());
            let direction=if self.fresh{price.zip(previous).map(|(p,prev)|if p>prev{1}else if p<prev{-1}else{0})}else{None};
            let change=if !self.fresh{"旧报价".into()}else if let(Some(p),Some(prev))=(price,previous){if p==prev{"0.00%".into()}else{format!("{:+.2}%",(p/prev-1.)*100.)}}else{"等待".into()};
            QuoteText{bank,value,change,direction}
        }
        fn frame<'a>(&self,text:&'a QuoteText)->crate::taskbar_render::Frame<'a>{
            crate::taskbar_render::Frame{bank:&text.bank,sell:self.value["side"]=="sell",price:&text.value,change:&text.change,direction:text.direction,compact:self.value["layout"]!="standard",light:self.light,fresh:self.fresh,red_up:self.value["redUp"].as_bool().unwrap_or(true),monitoring:self.value["monitoring"]==true,unread:self.value["unread"].as_u64().unwrap_or(0)}
        }

        unsafe fn report(&self,embedded:bool,message:&str){let _=std::fs::write(&self.status,json!({"embedded":embedded,"message":message,"updatedAt":now(),"window":self.child as usize,"parent":self.shell as usize,"actualParent":if self.child.is_null(){0}else{GetParent(self.child) as usize},"originalWidth":self.original.right-self.original.left,"reservedWidth":self.original.right-self.original.left-(self.placed.right-self.placed.left),"listWidth":self.placed.right-self.placed.left,"layout":self.value["layout"],"quoteRect":if self.child.is_null(){vec![]}else{let r=relative(self.child,self.shell);vec![r.left,r.top,r.right,r.bottom]}}).to_string());}
        unsafe fn restore(&mut self){
            if !self.list.is_null() && IsWindow(self.list)!=0 {
                let current=relative(self.list,self.host);
                if same(&current,&self.placed){MoveWindow(self.list,self.original.left,self.original.top,self.original.right-self.original.left,self.original.bottom-self.original.top,1);}
            }
            if !self.tooltip.is_null(){DestroyWindow(self.tooltip);self.tooltip=null_mut();}
            if !self.child.is_null() && IsWindow(self.child)!=0 {DestroyWindow(self.child);}
            self.child=null_mut();self.report(false,"任务栏显示已关闭，已恢复原布局");
        }
        unsafe fn tick(&mut self,controller:HWND){
            let mut dirty=false;
            if let Ok(bytes)=std::fs::read(&self.path){if let Ok(value)=serde_json::from_slice::<Value>(&bytes){if self.value!=value{self.value=value;dirty=true;}}}
            let light=match self.value["theme"].as_str().unwrap_or("auto"){"light"=>true,"dark"=>false,_=>system_light()};
            if light!=self.light{self.light=light;dirty=true;}
            let fresh=self.value["error"].is_null()&&self.value["quote"]["timestamp"].as_i64().is_some_and(|t|(-30000..=120000).contains(&(now()-t)));
            if fresh!=self.fresh {self.fresh=fresh;dirty=true;}
            if !dirty && now()-self.last_layout<1000 && !self.child.is_null() && IsWindow(self.child)!=0{return}
            self.last_layout=now();
            if self.value["enabled"]==false {self.restore();DestroyWindow(controller);return;}
            if self.parent_pid>0 {
                let process=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,0,self.parent_pid);
                if process.is_null(){self.restore();DestroyWindow(controller);return;}
                let mut exit=0;GetExitCodeProcess(process,&mut exit);CloseHandle(process);
                if exit!=259 {self.restore();DestroyWindow(controller);return;}
            }
            if self.child.is_null() || IsWindow(self.child)==0 {
                self.child=null_mut();dirty=true;
                let shell=FindWindowW(w("Shell_TrayWnd").as_ptr(),null());
                if shell.is_null(){self.report(false,"等待 Windows 任务栏就绪");return;}
                self.shell=shell;
                self.host=FindWindowExW(shell,null_mut(),w("ReBarWindow32").as_ptr(),null());
                if self.host.is_null(){self.report(false,"当前任务栏结构暂不支持嵌入（首版支持 Windows 10 标准任务栏）");return;}
                self.list=FindWindowExW(self.host,null_mut(),w("MSTaskSwWClass").as_ptr(),null());
                if self.list.is_null(){self.report(false,"未找到标准任务栏按钮区域，未改动原布局");return;}
                self.original=relative(self.list,self.host);
                SetThreadDpiAwarenessContext(GetWindowDpiAwarenessContext(self.host));
                self.child=CreateWindowExW(WS_EX_TOOLWINDOW|WS_EX_NOACTIVATE|WS_EX_LAYERED,w("AurumTaskbarQuote").as_ptr(),w("Aurum 实时金价").as_ptr(),WS_CHILD|WS_VISIBLE,0,0,0,0,self.shell,null_mut(),GetModuleHandleW(null()),self as *mut _ as _);
                if self.child.is_null() || GetParent(self.child)!=self.shell {let error=GetLastError();self.report(false,&format!("原生子窗口创建失败（Windows {error}）"));return;}
                self.tooltip=CreateWindowExW(WS_EX_TOPMOST,TOOLTIPS_CLASSW,null(),WS_POPUP|TTS_ALWAYSTIP|TTS_NOPREFIX,0,0,0,0,self.child,null_mut(),GetModuleHandleW(null()),null());
                let mut info:TTTOOLINFOW=std::mem::zeroed();info.cbSize=std::mem::size_of::<TTTOOLINFOW>() as u32;info.uFlags=TTF_IDISHWND|TTF_SUBCLASS;info.hwnd=self.child;info.uId=self.child as usize;
                self.tip=w("Aurum 金价");info.lpszText=self.tip.as_mut_ptr();SendMessageW(self.tooltip,TTM_ADDTOOLW,0,&info as *const _ as LPARAM);SendMessageW(self.tooltip,TTM_SETMAXTIPWIDTH,0,420);

            }
            let rect=relative(self.list,self.host);
            if !same(&rect,&self.placed) {self.original=rect;}
            let scale=GetDpiForWindow(self.host) as f64/96.;
            let compact=self.value["layout"]!="standard";
            let unread=self.value["unread"].as_u64().unwrap_or(0);
            let digits=self.value["quote"][if self.value["side"]=="sell"{"sell"}else{"buy"}].as_f64().map(|p|format!("{p:.2}").len()).unwrap_or(6);
            let height=self.original.bottom-self.original.top;
            let text=self.quote_text();let frame=self.frame(&text);
            let logical_width=if compact{match self.renderer.compact_width(&frame,height as f32/scale as f32){Ok(width)=>width,Err(error)=>{self.report(false,&format!("无法测量任务栏文字：{error}"));return;}}}else{crate::taskbar_layout::standard_width(self.value["width"].as_i64().unwrap_or(240),digits,unread)};
            let width=(logical_width as f64*scale).ceil() as i32;
            if self.original.right-self.original.left < width+150 || height<25 || height>150 {
                self.report(false,"当前任务栏空间或方向不支持显示");ShowWindow(self.child,SW_HIDE);return;
            }
            let host_rect=relative(self.host,self.shell);
            let mut boundary=host_rect.right;
            let mut neighbors:Vec<Value>=vec![];EnumChildWindows(self.shell,Some(inspect_child),&mut neighbors as *mut _ as LPARAM);
            let mut shell_rect:RECT=std::mem::zeroed();GetWindowRect(self.shell,&mut shell_rect);
            if let Some(left)=neighbors.iter().filter(|r|r["parent"].as_u64()==Some(self.shell as u64) && r["visible"]==true && r["handle"].as_u64()!=Some(self.child as u64) && r["handle"].as_u64()!=Some(self.host as u64))
                .filter_map(|r|{let x=r["rect"][0].as_i64()? as i32-shell_rect.left;let right=r["rect"][2].as_i64()? as i32-shell_rect.left;if x>=host_rect.right && right>x{Some(x)}else{None}}).min(){boundary=left;}
            let inset=(self.value["inset"].as_i64().unwrap_or(0).clamp(0,120) as f64*scale).round() as i32;
            let left=self.value["align"]=="left";
            let Some(layout)=crate::taskbar_layout::layout(self.original.left+host_rect.left,self.original.right+host_rect.left,boundary,width,inset,left)else{self.report(false,"任务栏空间不足");return;};
            self.placed=RECT{left:layout.list_left-host_rect.left,right:layout.list_right-host_rect.left,..self.original};
            if !same(&rect,&self.placed){MoveWindow(self.list,self.placed.left,self.placed.top,self.placed.right-self.placed.left,height,1);dirty=true;}
            let desired=RECT{left:layout.quote_left,top:host_rect.top+self.original.top,right:layout.quote_right,bottom:host_rect.top+self.original.bottom};
            if !same(&relative(self.child,self.shell),&desired){MoveWindow(self.child,desired.left,desired.top,width,height,0);dirty=true; /* redraw is queued after layout measurement */}
            SetWindowPos(self.child,HWND_TOP,0,0,0,0,SWP_NOMOVE|SWP_NOSIZE|SWP_NOACTIVATE);
            ShowWindow(self.child,SW_SHOWNOACTIVATE);if dirty{InvalidateRect(self.child,null(),0);}
            if dirty{
                let q=&self.value["quote"];let stamp=q["timestamp"].as_i64().and_then(chrono_time).unwrap_or("等待报价".into());
                self.tip=w(&format!("{}  买入 {} / 卖出 {} 元/克\n来源 {} · {}\n未读提醒 {} · 左键看走势，右键更多",self.value["bank"].as_str().unwrap_or("积存金"),q["buy"],q["sell"],stamp,if self.fresh{"报价有效"}else{"行情过期或连接异常"},self.value["unread"].as_u64().unwrap_or(0)));
                let mut info:TTTOOLINFOW=std::mem::zeroed();info.cbSize=std::mem::size_of::<TTTOOLINFOW>() as u32;info.hwnd=self.child;info.uId=self.child as usize;info.lpszText=self.tip.as_mut_ptr();SendMessageW(self.tooltip,TTM_UPDATETIPTEXTW,0,&info as *const _ as LPARAM);
            }
            if let Some(error)=&self.render_error {self.report(false,error);return;}
            self.report(true,if self.light{"已嵌入任务栏 · 浅色背景配色 · 逐像素透明"}else{"已嵌入任务栏 · 深色背景配色 · 逐像素透明"});
        }
        unsafe fn paint(&mut self,hwnd:HWND){
            let mut ps:PAINTSTRUCT=std::mem::zeroed();let target=BeginPaint(hwnd,&mut ps);let mut rect:RECT=std::mem::zeroed();GetClientRect(hwnd,&mut rect);
            if rect.right<=0||rect.bottom<=0{EndPaint(hwnd,&ps);return}
            let result=(||->Result<(),String>{
                let text=self.quote_text();let frame=self.frame(&text);
                let pixels=self.renderer.render(&frame,rect.right as u32,rect.bottom as u32,GetDpiForWindow(hwnd)).map_err(|e|format!("任务栏绘制失败：{e}"))?;
                let dc=CreateCompatibleDC(target);if dc.is_null(){return Err("无法创建任务栏合成画布".into())}
                let mut bits=null_mut();let mut info:BITMAPINFO=std::mem::zeroed();
                info.bmiHeader.biSize=std::mem::size_of::<BITMAPINFOHEADER>() as u32;info.bmiHeader.biWidth=pixels.width as i32;info.bmiHeader.biHeight=-(pixels.height as i32);info.bmiHeader.biPlanes=1;info.bmiHeader.biBitCount=32;info.bmiHeader.biCompression=BI_RGB;
                let bitmap=CreateDIBSection(target,&info,DIB_RGB_COLORS,&mut bits,null_mut(),0);
                if bitmap.is_null()||bits.is_null(){DeleteDC(dc);return Err("无法创建任务栏透明位图".into())}
                let old=SelectObject(dc,bitmap as _);std::ptr::copy_nonoverlapping(pixels.pixels.as_ptr(),bits as *mut u8,pixels.pixels.len());
                let size=SIZE{cx:rect.right,cy:rect.bottom};let origin=POINT{x:0,y:0};let blend=BLENDFUNCTION{BlendOp:AC_SRC_OVER as u8,BlendFlags:0,SourceConstantAlpha:255,AlphaFormat:AC_SRC_ALPHA as u8};
                let ok=UpdateLayeredWindow(hwnd,target,null(),&size,dc,&origin,0,&blend,ULW_ALPHA);
                SelectObject(dc,old);DeleteObject(bitmap as _);DeleteDC(dc);
                if ok==0{return Err("无法合成任务栏透明图层".into())}Ok(())
            })();
            self.render_error=result.err();if let Some(error)=&self.render_error{self.report(false,error)}EndPaint(hwnd,&ps);
        }
        unsafe fn command(&self,page:&str,panel:Option<&str>){let path=self.path.with_file_name("taskbar-command.json");let _=std::fs::write(path,json!({"page":page,"panel":panel,"time":now()}).to_string());}
    }
    unsafe fn system_light()->bool{let mut value=0u32;let mut size=4u32;RegGetValueW(HKEY_CURRENT_USER,w("Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize").as_ptr(),w("SystemUsesLightTheme").as_ptr(),RRF_RT_REG_DWORD,null_mut(),&mut value as *mut _ as _,&mut size)==0&&value!=0}
    fn chrono_time(time:i64)->Option<String>{chrono::DateTime::from_timestamp_millis(time).map(|t|t.with_timezone(&chrono::FixedOffset::east_opt(28800).unwrap()).format("%m-%d %H:%M:%S").to_string())}
    fn same(a:&RECT,b:&RECT)->bool{a.left==b.left&&a.top==b.top&&a.right==b.right&&a.bottom==b.bottom}
    unsafe fn relative(child:HWND,host:HWND)->RECT{let mut r:RECT=std::mem::zeroed();GetWindowRect(child,&mut r);MapWindowPoints(null_mut(),host,&mut r as *mut _ as *mut POINT,2);r}
    unsafe extern "system" fn proc(hwnd:HWND,msg:u32,wp:WPARAM,lp:LPARAM)->LRESULT{
        if msg==WM_NCCREATE {let create=&*(lp as *const CREATESTRUCTW);SetWindowLongPtrW(hwnd,GWLP_USERDATA,create.lpCreateParams as isize);}
        let state=GetWindowLongPtrW(hwnd,GWLP_USERDATA) as *mut App;
        if !state.is_null(){match msg {
            WM_TIMER=>{(*state).tick(hwnd);return 0},
            WM_PAINT if (*state).child==hwnd=>{(*state).paint(hwnd);return 0},
            WM_ERASEBKGND=>return 1,
            WM_LBUTTONUP if (*state).child==hwnd=>{
                let mut r:RECT=std::mem::zeroed();GetClientRect(hwnd,&mut r);let x=(lp as u32&0xffff) as i16 as i32;
                let app=&*state;let count=app.value["unread"].as_u64().unwrap_or(0);let alarm=app.value["monitoring"]==true||count>0;
                let slot=((crate::taskbar_layout::alarm_width(count)+4) as f64*GetDpiForWindow(hwnd) as f64/96.).round() as i32;
                (*state).command(if alarm&&x>=r.right-slot{"alerts"}else{"analysis"},None);return 0},
            WM_CONTEXTMENU if (*state).child==hwnd=>{let mut point:POINT=std::mem::zeroed();GetCursorPos(&mut point);let _=std::fs::write((*state).path.with_file_name("taskbar-command.json"),json!({"menu":true,"x":point.x,"y":point.y,"time":now()}).to_string());return 0},
            WM_MOUSEACTIVATE=>return MA_NOACTIVATE as isize,
            WM_DESTROY if (*state).child!=hwnd=>{PostQuitMessage(0);return 0},_=>{}
        }}
        DefWindowProcW(hwnd,msg,wp,lp)
    }
    pub fn run(){unsafe {
        if std::env::args().nth(1).as_deref()==Some("--inspect") {
            if let Some(path)=std::env::args_os().nth(2){let shell=FindWindowW(w("Shell_TrayWnd").as_ptr(),null());let mut rows:Vec<Value>=vec![];if !shell.is_null(){inspect_child(shell,&mut rows as *mut _ as LPARAM);EnumChildWindows(shell,Some(inspect_child),&mut rows as *mut _ as LPARAM);}let _=std::fs::write(path,serde_json::to_vec_pretty(&rows).unwrap());}return;
        }
        let Some(path)=std::env::args_os().nth(1).map(PathBuf::from)else{return};
        let status=path.with_file_name("taskbar-status.json");
        let com=windows::Win32::System::Com::CoInitializeEx(None,windows::Win32::System::Com::COINIT_APARTMENTTHREADED);
        let renderer=match crate::taskbar_render::Renderer::new(){Ok(r)=>r,Err(e)=>{let _=std::fs::write(&status,json!({"embedded":false,"message":format!("无法初始化任务栏矢量绘制：{e}"),"updatedAt":now()}).to_string());return;}};
        let mut state=Box::new(App{renderer,render_error:None,path,status,child:null_mut(),host:null_mut(),shell:null_mut(),list:null_mut(),original:std::mem::zeroed(),placed:std::mem::zeroed(),value:json!({}),fresh:false,light:false,tooltip:null_mut(),tip:vec![],last_layout:0,parent_pid:std::env::args().nth(2).and_then(|s|s.parse().ok()).unwrap_or(0)});
        let instance=GetModuleHandleW(null());let name=w("AurumTaskbarQuote");
        let class=WNDCLASSW{lpfnWndProc:Some(proc),hInstance:instance,lpszClassName:name.as_ptr(),hCursor:LoadCursorW(null_mut(),IDC_ARROW),..std::mem::zeroed()};RegisterClassW(&class);
        // A hidden controller survives Explorer recreation; its child is recreated by the timer.
        let controller=CreateWindowExW(WS_EX_TOOLWINDOW,name.as_ptr(),w("Aurum Taskbar Controller").as_ptr(),WS_POPUP,0,0,0,0,null_mut(),null_mut(),instance,&mut *state as *mut _ as _);
        SetTimer(controller,1,200,None);state.tick(controller);
        let mut msg:MSG=std::mem::zeroed();while GetMessageW(&mut msg,null_mut(),0,0)>0 {TranslateMessage(&msg);DispatchMessageW(&msg);}
        state.restore();drop(state);if com.is_ok(){windows::Win32::System::Com::CoUninitialize();}
    }}
}
#[cfg(windows)] fn main(){native::run()}
#[cfg(not(windows))] fn main(){eprintln!("Aurum taskbar requires Windows");}
