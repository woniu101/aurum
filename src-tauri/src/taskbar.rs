#![cfg_attr(target_os = "windows", windows_subsystem = "windows")]
mod taskbar_layout;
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
    struct App { path:PathBuf,status:PathBuf,child:HWND,host:HWND,shell:HWND,list:HWND,original:RECT,placed:RECT,value:Value,parent_pid:u32,fresh:bool,light:bool,tooltip:HWND,tip:Vec<u16>,last_layout:i64 }
    impl App {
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
            let alert=self.value["unread"].as_u64().unwrap_or(0)>0||self.value["monitoring"]==true;
            let digits=self.value["quote"][if self.value["side"]=="sell"{"sell"}else{"buy"}].as_f64().map(|p|format!("{p:.2}").len()).unwrap_or(6);
            let logical_width=if compact{crate::taskbar_layout::compact_width(digits,alert)}else{self.value["width"].as_i64().unwrap_or(240).clamp(224,280) as i32};
            let width=(logical_width as f64*scale).round() as i32;
            let height=self.original.bottom-self.original.top;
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
            if !same(&relative(self.child,self.shell),&desired){MoveWindow(self.child,desired.left,desired.top,width,height,1);dirty=true;}
            SetWindowPos(self.child,HWND_TOP,0,0,0,0,SWP_NOMOVE|SWP_NOSIZE|SWP_NOACTIVATE);
            ShowWindow(self.child,SW_SHOWNOACTIVATE);if dirty{InvalidateRect(self.child,null(),0);}
            if dirty{
                let q=&self.value["quote"];let stamp=q["timestamp"].as_i64().and_then(chrono_time).unwrap_or("等待报价".into());
                self.tip=w(&format!("{}  买入 {} / 赎回 {} 元/克\n来源 {} · {}\n未读提醒 {} · 左键看走势，右键更多",self.value["bank"].as_str().unwrap_or("积存金"),q["buy"],q["sell"],stamp,if self.fresh{"报价有效"}else{"行情过期或连接异常"},self.value["unread"].as_u64().unwrap_or(0)));
                let mut info:TTTOOLINFOW=std::mem::zeroed();info.cbSize=std::mem::size_of::<TTTOOLINFOW>() as u32;info.hwnd=self.child;info.uId=self.child as usize;info.lpszText=self.tip.as_mut_ptr();SendMessageW(self.tooltip,TTM_UPDATETIPTEXTW,0,&info as *const _ as LPARAM);
            }
            self.report(true,if self.light{"已嵌入任务栏 · 浅色背景配色 · 逐像素透明"}else{"已嵌入任务栏 · 深色背景配色 · 逐像素透明"});
        }
        unsafe fn paint(&self,hwnd:HWND){
            let mut ps:PAINTSTRUCT=std::mem::zeroed();let target=BeginPaint(hwnd,&mut ps);let mut rect:RECT=std::mem::zeroed();GetClientRect(hwnd,&mut rect);
            if rect.right<=0||rect.bottom<=0{EndPaint(hwnd,&ps);return}
            let dc=CreateCompatibleDC(target);let mut bits=null_mut();let mut info:BITMAPINFO=std::mem::zeroed();
            info.bmiHeader.biSize=std::mem::size_of::<BITMAPINFOHEADER>() as u32;info.bmiHeader.biWidth=rect.right;info.bmiHeader.biHeight=-rect.bottom;info.bmiHeader.biPlanes=1;info.bmiHeader.biBitCount=32;info.bmiHeader.biCompression=BI_RGB;
            let bitmap=CreateDIBSection(target,&info,DIB_RGB_COLORS,&mut bits,null_mut(),0);
            if bitmap.is_null()||bits.is_null(){DeleteDC(dc);EndPaint(hwnd,&ps);return}
            let old_bitmap=SelectObject(dc,bitmap as _);let scale=GetDpiForWindow(hwnd) as f64/96.;let px=|n:f64|(n*scale).round() as i32;
            PatBlt(dc,0,0,rect.right,rect.bottom,BLACKNESS);SetBkMode(dc,TRANSPARENT as i32);
            let q=&self.value["quote"];let sell=self.value["side"]=="sell";
            let bank=self.value["bank"].as_str().unwrap_or("积存金").replace("银行","");let bank=if bank=="工商"{"工行".to_string()}else{bank};
            let context=format!("{} {}",bank,if sell{"赎"}else{"买"});
            let price=q[if sell{"sell"}else{"buy"}].as_f64();let previous=q[if sell{"sellPrevious"}else{"previous"}].as_f64();
            let value=price.map(|p|format!("{p:.2}")).unwrap_or("—".into());
            let change=if !self.fresh{"旧报价".into()}else if let(Some(p),Some(prev))=(price,previous){format!("{} {:+.2}%",if p>prev{"↗"}else if p<prev{"↘"}else{"→"},(p/prev-1.)*100.)}else{"等待".into()};
            let up=price.zip(previous).is_some_and(|(p,prev)|p>=prev);let red_up=self.value["redUp"].as_bool().unwrap_or(true);
            let secondary=if self.light{rgb(57,67,81)}else{rgb(224,231,240)};
            let foreground=if self.light{rgb(20,27,36)}else{rgb(251,252,255)};
            let amber=if self.light{rgb(133,85,15)}else{rgb(247,205,118)};
            let change_color=if !self.fresh{amber}else if up==red_up{if self.light{rgb(174,35,53)}else{rgb(255,157,166)}}else if self.light{rgb(15,111,77)}else{rgb(116,224,180)};
            let unread=self.value["unread"].as_u64().unwrap_or(0)>0;let monitored=self.value["monitoring"]==true;let compact=self.value["layout"]!="standard";
            let alert=unread||monitored;let logical_height=rect.bottom as f64/scale;let split=px(logical_height*0.34);
            if compact{
                // A bank seal identifies the institution; a separate neutral label identifies the quote side.
                let short=if bank.starts_with("工商"){"工行".to_string()}else{bank.chars().take(2).collect::<String>()};
                let seal_height=px(24_f64.min(logical_height-4.));let top=(rect.bottom-seal_height)/2;
                let pen=CreatePen(PS_SOLID,px(1.).max(1),0xffffff);let old_pen=SelectObject(dc,pen as _);let old_brush=SelectObject(dc,GetStockObject(NULL_BRUSH));
                RoundRect(dc,px(2.),top,px(29.),top+seal_height,px(5.),px(5.));SelectObject(dc,old_pen);SelectObject(dc,old_brush);DeleteObject(pen as _);
                text_box(dc,&short,px(5.),px(29.),top,top+seal_height,px(11.),500,0xffffff);
                text_box(dc,if sell{"赎"}else{"买"},px(32.),px(45.),0,rect.bottom,px(12.),500,0xffffff);
                let right=rect.right-px(if alert{19.}else{3.});
                text_box(dc,&change,px(45.),right,0,split+px(1.),px(12_f64.min(logical_height*0.3)),600,0xffffff);
                text_box(dc,&value,px(45.),right,split,rect.bottom,px(22_f64.min(logical_height*0.55)),600,0xffffff);
            }else{
                text(dc,&context,px(2.),px(59.),rect.bottom,px(14.),500,0xffffff);
                text(dc,&value,px(62.),px(145.),rect.bottom,px(20.),600,0xffffff);
                text(dc,&change,px(149.),rect.right-px(if alert{17.}else{2.}),rect.bottom,px(13.),600,0xffffff);
            }
            if alert{bell(dc,rect.right-px(9.),rect.bottom/2,scale*1.35,unread);}GdiFlush();
            let pixels=std::slice::from_raw_parts_mut(bits as *mut u8,(rect.right*rect.bottom*4) as usize);
            for (i,p) in pixels.chunks_exact_mut(4).enumerate(){
                let x=i as i32%rect.right;let y=i as i32/rect.right;let color=if alert&&x>=rect.right-px(17.){if unread{amber}else{secondary}}else if compact{if x<px(30.){amber}else if x<px(44.){secondary}else if y<split{change_color}else if self.fresh{foreground}else{amber}}else if x<px(62.){secondary}else if x<px(149.){if self.fresh{foreground}else{amber}}else{change_color};
                let a=p[0].max(p[1]).max(p[2]) as u32;
                p[0]=(((color>>16)&255)*a/255) as u8;p[1]=(((color>>8)&255)*a/255) as u8;p[2]=((color&255)*a/255) as u8;p[3]=a.max(1) as u8;
            }
            let size=SIZE{cx:rect.right,cy:rect.bottom};let origin=POINT{x:0,y:0};let blend=BLENDFUNCTION{BlendOp:AC_SRC_OVER as u8,BlendFlags:0,SourceConstantAlpha:255,AlphaFormat:AC_SRC_ALPHA as u8};
            UpdateLayeredWindow(hwnd,target,null(),&size,dc,&origin,0,&blend,ULW_ALPHA);
            SelectObject(dc,old_bitmap);DeleteObject(bitmap as _);DeleteDC(dc);EndPaint(hwnd,&ps);
        }
        unsafe fn command(&self,page:&str,panel:Option<&str>){let path=self.path.with_file_name("taskbar-command.json");let _=std::fs::write(path,json!({"page":page,"panel":panel,"time":now()}).to_string());}
    }
    unsafe fn system_light()->bool{let mut value=0u32;let mut size=4u32;RegGetValueW(HKEY_CURRENT_USER,w("Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize").as_ptr(),w("SystemUsesLightTheme").as_ptr(),RRF_RT_REG_DWORD,null_mut(),&mut value as *mut _ as _,&mut size)==0&&value!=0}
    fn chrono_time(time:i64)->Option<String>{chrono::DateTime::from_timestamp_millis(time).map(|t|t.with_timezone(&chrono::FixedOffset::east_opt(28800).unwrap()).format("%m-%d %H:%M:%S").to_string())}
    unsafe fn bell(dc:HDC,cx:i32,cy:i32,scale:f64,unread:bool){
        let px=|n:f64|(n*scale).round() as i32;
        let points=[(-5.,3.),(-4.,1.),(-4.,-2.),(-3.,-5.),(0.,-6.),(3.,-5.),(4.,-2.),(4.,1.),(5.,3.),(-5.,3.)].map(|(x,y)|POINT{x:cx+px(x),y:cy+px(y)});
        let pen=CreatePen(PS_SOLID,px(if unread{1.5}else{1.}).max(1),0xffffff);let old_pen=SelectObject(dc,pen as _);let brush=GetStockObject(NULL_BRUSH);let old_brush=SelectObject(dc,brush);
        Polygon(dc,points.as_ptr(),points.len() as i32);MoveToEx(dc,cx-px(1.),cy+px(6.),null_mut());LineTo(dc,cx+px(2.),cy+px(6.));SelectObject(dc,old_pen);SelectObject(dc,old_brush);DeleteObject(pen as _);
    }
    fn rgb(r:u32,g:u32,b:u32)->u32{r|(g<<8)|(b<<16)}
    unsafe fn text(dc:HDC,value:&str,left:i32,right:i32,height:i32,size:i32,weight:i32,color:u32){text_box(dc,value,left,right,0,height,size,weight,color)}
    unsafe fn text_box(dc:HDC,value:&str,left:i32,right:i32,top:i32,bottom:i32,size:i32,weight:i32,color:u32){
        let font=CreateFontW(-size,0,0,0,weight,0,0,0,DEFAULT_CHARSET as u32,0,0,ANTIALIASED_QUALITY as u32,0,w("Microsoft YaHei UI").as_ptr());let old=SelectObject(dc,font as _);SetTextColor(dc,color);
        let mut r=RECT{left,top,right,bottom};let mut value=w(value);DrawTextW(dc,value.as_mut_ptr(),-1,&mut r,DT_LEFT|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX|DT_END_ELLIPSIS);
        SelectObject(dc,old);DeleteObject(font as _);
    }
    fn same(a:&RECT,b:&RECT)->bool{a.left==b.left&&a.top==b.top&&a.right==b.right&&a.bottom==b.bottom}
    unsafe fn relative(child:HWND,host:HWND)->RECT{let mut r:RECT=std::mem::zeroed();GetWindowRect(child,&mut r);MapWindowPoints(null_mut(),host,&mut r as *mut _ as *mut POINT,2);r}
    unsafe extern "system" fn proc(hwnd:HWND,msg:u32,wp:WPARAM,lp:LPARAM)->LRESULT{
        if msg==WM_NCCREATE {let create=&*(lp as *const CREATESTRUCTW);SetWindowLongPtrW(hwnd,GWLP_USERDATA,create.lpCreateParams as isize);}
        let state=GetWindowLongPtrW(hwnd,GWLP_USERDATA) as *mut App;
        if !state.is_null(){match msg {
            WM_TIMER=>{(*state).tick(hwnd);return 0},
            WM_PAINT if (*state).child==hwnd=>{(*state).paint(hwnd);return 0},
            WM_ERASEBKGND=>return 1,
            WM_LBUTTONUP if (*state).child==hwnd=>{(*state).command("analysis",None);return 0},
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
        let mut state=Box::new(App{path,status,child:null_mut(),host:null_mut(),shell:null_mut(),list:null_mut(),original:std::mem::zeroed(),placed:std::mem::zeroed(),value:json!({}),fresh:false,light:false,tooltip:null_mut(),tip:vec![],last_layout:0,parent_pid:std::env::args().nth(2).and_then(|s|s.parse().ok()).unwrap_or(0)});
        let instance=GetModuleHandleW(null());let name=w("AurumTaskbarQuote");
        let class=WNDCLASSW{lpfnWndProc:Some(proc),hInstance:instance,lpszClassName:name.as_ptr(),hCursor:LoadCursorW(null_mut(),IDC_ARROW),..std::mem::zeroed()};RegisterClassW(&class);
        // A hidden controller survives Explorer recreation; its child is recreated by the timer.
        let controller=CreateWindowExW(WS_EX_TOOLWINDOW,name.as_ptr(),w("Aurum Taskbar Controller").as_ptr(),WS_POPUP,0,0,0,0,null_mut(),null_mut(),instance,&mut *state as *mut _ as _);
        SetTimer(controller,1,200,None);state.tick(controller);
        let mut msg:MSG=std::mem::zeroed();while GetMessageW(&mut msg,null_mut(),0,0)>0 {TranslateMessage(&msg);DispatchMessageW(&msg);}
        state.restore();
    }}
}
#[cfg(windows)] fn main(){native::run()}
#[cfg(not(windows))] fn main(){eprintln!("Aurum taskbar requires Windows");}
