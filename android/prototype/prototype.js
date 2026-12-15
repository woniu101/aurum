// Aurum Android concept. Offline fixtures only, never contacts a bank or a notification service.
const $ = s => document.querySelector(s)
const query = new URLSearchParams(location.search)
const labels = ['行情首页','悬浮窗','桌面组件','通知栏','锁屏','提醒中心']
const sceneIcons = ['LayoutGrid','AppWindow','PanelsTopLeft','Bell','LockKeyhole','BellRing']
const caption = ['双价同屏，轻触曲线查看报价','在其他应用上方看金价，拖动即可贴边','小、中、大三种尺寸，可分别关注不同银行','展开查看双价和走势，快捷管理提醒','抬手看报价，到价消息单独显示','区分正在监控和已经触发的提醒']
const guide = ['点击银行切换关注对象，点买入价或卖出价切换曲线。底部导航可体验分析、速览、提醒和设置。','拖动卡片后松手，自动吸附到最近一侧。点锁头固定位置，点省略号切换模式。','点击组件可进入对应银行行情。点刷新图标可模拟更新报价时间。','点右上角箭头折叠行情。提醒和行情分开展示，点消息可查看详情。','可选择显示完整报价或隐藏金额。锁屏仅演示信息层级，实际外观随系统变化。','点击添加提醒可体验设置阈值。所有编辑仅用于预览，刷新后会重置。']
const modes=['极简','简洁','双价','走势']
const banks=[['广发','广',806.40,802.90,3.20,'#f67e76'],['浙商','浙',806.28,802.78,3.12,'#eb927a'],['兴业','兴',805.94,802.44,3.08,'#78acf4'],['民生','民',806.07,802.57,3.15,'#52c5be'],['中信','信',806.81,803.31,3.26,'#cf94bc'],['工商','工',806.35,802.85,2.96,'#e4a677']]
const state={scene:0,page:0,bank:0,side:0,period:0,mode:3,locked:false,dark:query.get('theme')!=='light',expanded:true,private:false,widget:0,unread:true,monitoring:true,target:800,ruleBank:0,ruleSide:0,refresh:false,position:null,compact:false}
const money=n=>n.toFixed(2)
const icon=(name,size=20,fill=false)=>icons[name].replace('width="20"','width="'+size+'"').replace('height="20"','height="'+size+'"').replace('fill="none"',fill?'fill="currentColor"':'fill="none"')
const logo='<span class="logo">'+icons.logo+'</span>'
const btn=(act,content,cls='',title='')=>'<button data-act="'+act+'" class="'+cls+'" '+(title?'aria-label="'+title+'" title="'+title+'"':'')+'>'+content+'</button>'
const bell=(unread=state.unread)=>'<span class="bell">'+icon('Bell',21,unread)+(unread?'<em>1</em>':'')+'</span>'
const change=(n,sz=15)=>'<span class="change '+(n<0?'down':'up')+'">'+icon(n<0?'ArrowDownLeft':'ArrowUpRight',sz)+(n>0?'+':'')+money(n)+'%</span>'
const bankName=(i,full=true)=>'<span class="bank"><span class="bankmark" style="--bc:'+banks[i][5]+'">'+banks[i][1]+'</span>'+banks[i][0]+(full?'银行':'')+'</span>'
const time=()=>state.refresh?'14:29':'14:28'
function status(system=false){return '<div class="status"><span>14:28</span><div class="inline">'+icon('Wifi',17)+icon('Signal',17)+'<span class="battery"><b>86</b></span></div></div>'}
let seed=928
function rand(){seed=(seed*16807)%2147483647;return seed/2147483647}
function series(period=0){
 seed=3421+period*12
 const refs=[[9,12,10,15,13,15,8,7,1,4,3,6,9,8,14,15,13,17,18,14,16,15,18,20,19,24,23,26,25,29,27,26,24,25,23,26.4],[7,11,14,13,16,9,3,5,12,13,16,11,8,12,9,14,18,22,17,21,27,23,25,24,29,26.4],[14,18,9,6,13,17,14,15,7,2,9,15,8,17,14,22,18,20,17,22,27,23,26.4],[2,5,11,9,12,8,10,11,14,13,17,21,17,18,21,17,16,24,25,24,29,26.4]][period%4]
 const vals=[]
 for(let n=0;n<refs.length-1;n++)for(let j=0;j<6;j++)vals.push(refs[n]+(refs[n+1]-refs[n])*j/6+(j?rand()*2.2-1.1:0))
 return [...vals,26.4]
}
let gid=0
function chart(w,h,full=false,p=0){
 const data=series(p),id='grad'+(++gid),x=i=>3+(w-6)*i/(data.length-1),y=v=>(full?30:3)+(30-v)/30*(h-(full?75:6))
 let d=data.map((v,i)=>(i?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1)).join(' ')
 let axes='',markers=''
 const base=banks[state.bank][2+state.side]-26.4
 if(full){
  const dates=[['09:00','10:30','12:00','14:28'],['周一','周二','周三','周四'],['11/10','11/20','11/30','12/10'],['1月','4月','8月','12月'],['11/10','11/20','11/30','12/10']][p]
  axes=dates.map((t,i)=>'<text x="'+(i*w/3)+'" y="'+(h-3)+'" fill="var(--muted)" text-anchor="'+(i===0?'start':i===3?'end':'middle')+'">'+t+'</text>').join('')
  for(let n=0;n<4;n++)axes+='<path d="M0 '+y(n*10)+'H'+w+'" stroke="var(--line)" stroke-dasharray="3 4"/>'
  for(const high of [true,false]){
   const v=high?Math.max(...data):Math.min(...data),px=x(data.indexOf(v)),py=y(v),tx=Math.max(29,Math.min(w-29,px)),ty=py+(high?-12:21)
   markers+='<circle cx="'+px+'" cy="'+py+'" r="3" fill="var(--gold)"/><text x="'+tx+'" y="'+ty+'" text-anchor="middle" style="font-weight:600;font-size:13px" fill="var(--text)">'+money(base+v)+'</text>'
  }
 }
 const curve=p===4?data.filter((v,i)=>i%6===0).map((v,i,a)=>{let u=a[i-1]??v,c=v>=u?'var(--up)':'var(--down)',px=x(i*6);return '<path stroke="'+c+'" d="M'+px+' '+(Math.min(y(u),y(v))-6)+'V'+(Math.max(y(u),y(v))+6)+'"/><rect fill="'+c+'" x="'+(px-3.1)+'" y="'+Math.min(y(u),y(v))+'" width="6.2" height="'+Math.max(1,Math.abs(y(u)-y(v)))+'"/>'}).join(''):'<path d="'+d+' V'+(h-(full?26:0))+' H3Z" fill="url(#'+id+')"/><path d="'+d+'" stroke="var(--gold)" stroke-width="'+(full?2:1.7)+'" fill="none" stroke-linecap="round" stroke-linejoin="round"/><circle cx="'+(w-3)+'" cy="'+y(26.4)+'" r="3" fill="var(--gold)"/>'
 return '<div class="'+(full?'graph':'spark')+'"><svg viewBox="0 0 '+w+' '+h+'" width="100%"><defs><linearGradient id="'+id+'" x2="0" y2="1"><stop stop-color="var(--gold)" stop-opacity=".22"/><stop offset="1" stop-color="var(--gold)" stop-opacity=".005"/></linearGradient></defs>'+axes+curve+markers+'</svg></div>'
}
function wallpaper(){
 seed=1313
 let paths=''
 const layers=['#b38f76','#92766a','#75686a','#535464','#394657','#233549','#17273a','#101d2d','#0a1725']
 layers.forEach((c,i)=>{
  let a=rand()*7,d='M-5 850',offset=270+i*52
  for(let x=-5;x<=398;x+=1){
   const v=offset+Math.sin(x/77+a)*38+Math.sin(x/33+3*a)*15+Math.sin(x/14+a)*5+Math.cos(x/4+a)*1.3+rand()*(2+i/2)-(i===2?Math.abs(x-190)*.4:0)
   d+='L'+x+' '+v.toFixed(1)
   if(i>=5&&rand()>.45){const h=rand()*(i-4)*7+4;d+='l-2 0 1 -3 -1 0 2 -3 0 -'+h.toFixed(0)+' 1 '+h.toFixed(0)+' 2 6'}
  }
  paths+='<path d="'+d+' L398 850Z" fill="'+c+'"/>'
 })
 return '<div class="wall"><svg viewBox="0 0 390 844"><defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#344a68"/><stop offset=".19" stop-color="#8b929c"/><stop offset=".35" stop-color="#efb887"/><stop offset=".57" stop-color="#f2c395"/></linearGradient><radialGradient id="sun"><stop stop-color="#ffda9a" stop-opacity=".85"/><stop offset="1" stop-color="#ffcc85" stop-opacity="0"/></radialGradient><filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".64" numOctaves="3" stitchTiles="stitch"/></filter></defs><rect width="390" height="844" fill="url(#sky)"/><circle cx="323" cy="217" r="156" fill="url(#sun)"/><circle cx="323" cy="217" r="20" fill="#ffebbc"/>'+paths+'<rect width="390" height="844" filter="url(#grain)" opacity=".065"/></svg></div>'
}
function mainApp(page){
 const b=banks[state.bank],side=state.side
 let body=''
 if(page<2){
  body=(page?'<h2 class="pagehead">走势分析</h2>':'')+'<section class="panel"><div class="between">'+btn('banks',bankName(state.bank)+icon('ChevronDown',16),'inline')+'<span class="inline muted">'+icon('Clock3',14)+time()+':36</span></div><div class="sides">'+[0,1].map(i=>btn('side'+i,'<div class="sideLabel">'+(i?'卖出价':'买入价')+' <small>元/克</small></div><div class="value">'+money(b[2+i])+'</div>'+change(b[4]+i*.01),i===side?'selected':'')).join('')+'</div><div class="periods">'+['分时','五日','近一月','近一年','日 K'].map((n,i)=>btn('period'+i,n,state.period===i?'chosen':'')).join('')+'</div>'+chart(324,page?250:184,true,state.period)+'<div class="between glance"><span>昨收 <b>'+money(b[side+2]/(1+(b[4]+side*.01)/100))+'</b></span><span>价差 <b>3.50</b> 元/克</span>'+btn('new',icon('Bell',15)+'设提醒','inline gold')+'</div></section>'
  if(!page)body+='<div class="between header2">银行报价'+btn('compare','全部对比'+icon('ChevronRight',16),'link')+'</div><div class="bankgrid">'+banks.map((a,i)=>btn('bank'+i,bankName(i)+'<div class="between"><strong>'+money(a[2+side])+'</strong>'+change(a[4]+side*.01,13)+'</div>','banktile '+(i===state.bank?'active':''))).join('')+'</div>'
  else body+='<div class="header2">行情数据</div><div class="panel between">'+['最高','最低','价差'].map((s,i)=>'<div><small>'+s+'</small><h3>'+money([Math.max(...series(state.period))+b[2+side]-26.4,Math.min(...series(state.period))+b[2+side]-26.4,3.50][i])+'</h3></div>').join('')+'</div>'
 }else if(page===3){
  const rulePrice=banks[state.ruleBank][2+state.ruleSide]
  body='<div class="between"><h2 class="pagehead">提醒中心</h2>'+btn('new',icon('Plus',16)+'添加提醒','pill')+'</div><div class="panel group"><div class="between">'+bankName(state.ruleBank)+btn('monitor',state.monitoring?'监控中':'已暂停','pill')+'</div><div class="between" style="margin:19px 0"><span class="muted">'+(state.ruleSide?'卖出价':'买入价')+'低于或等于</span><b class="gold" style="font-size:29px">'+money(state.target)+'</b></div><div class="between foot muted" style="border-top:1px solid var(--line);padding-top:14px"><span>当前 '+money(rulePrice)+'</span><span>'+(state.target>=rulePrice?'已达到目标':'距目标 '+money(rulePrice-state.target)+' 元/克')+'</span></div></div><div class="between header2">最近提醒'+btn('read',state.unread?'全部已读':'已读','link')+'</div><div class="panel">'+alertToast()+'</div>'
 }else{
  const list=page===2?[['AppWindow','悬浮窗','极简、简洁、双价、走势','scene1'],['PanelsTopLeft','桌面小组件','小、中、大三种尺寸','scene2'],['Bell','通知栏行情','双价、走势和快捷操作','scene3'],['LockKeyhole','锁屏显示','支持隐藏金额','scene4']]:[['Sun','显示主题',state.dark?'深色':'浅色','theme'],['LayoutGrid','关注银行',b[0]+'银行','banks'],['Bell','到价提醒',state.monitoring?'监控中':'已暂停','page3'],['Lock','锁屏金额',state.private?'已隐藏':'显示金额','privacy']]
  body='<h2 class="pagehead">'+(page===2?'金价速览':'偏好设置')+'</h2><div class="panel">'+list.map(a=>btn(a[3],icon(a[0],22)+'<span>'+a[1]+'<small>'+a[2]+'</small></span>'+icon('ChevronRight',17),'setting')).join('')+'</div>'
 }
 return '<div class="appbar"><div class="brand">'+logo+'AURUM <span class="demo">演示数据</span></div><div class="tools">'+btn('theme',icon(state.dark?'Sun':'Moon',21),'iconbtn','切换主题')+btn('page3',bell(),'iconbtn','提醒中心')+'</div></div><div class="viewport">'+body+'</div><div class="bottom">'+['行情','分析','速览','提醒','设置'].map((n,i)=>btn('page'+i,'<span>'+icon(['LayoutGrid','ChartCandlestick','PanelsTopLeft','Bell','Settings2'][i],22)+'</span>'+n,page===i?'chosen':'')).join('')+'</div>'
}
function agenda(mode){
 const b=banks[state.bank],pos=state.position||[390-[128,220,260,262][mode]-12,mode===3?331:367]
 const head='<div class="between"><div class="bank">'+b[0]+'银行 <small>'+(mode===2?'积存金':'买入价')+'</small></div><div class="tools">'+btn('lock',icon(state.locked?'Lock':'LockOpen',15),'','锁定或解锁')+btn('next',icon('MoreHorizontal',18),'','切换模式')+'</div></div>'
 const price='<div class="between"><strong>'+money(b[2])+'</strong>'+change(b[4])+'</div>'
 const dual='<div class="sides"><div><small>买入价</small><strong>'+money(b[2])+'</strong></div><div><small>卖出价</small><strong>'+money(b[3])+'</strong></div></div><div class="between foot">价差 3.50 元/克'+change(b[4])+'</div>'
 const foot='<div class="between foot"><span class="inline">'+icon('Clock3',13)+time()+':36</span>'+btn('page3',icon('Bell',15,state.unread)+' '+(state.unread?'1 条未读':'提醒中心'),'inline gold')+'</div>'
 return '<div class="agendaBody"><div class="between"><h2>12 月'+icon('ChevronDown',22)+'</h2><div class="tools">'+icon('Search',21)+'&nbsp; '+icon('CalendarDays',22)+'</div></div><div class="week">'+[...('一二三四五六日')].map((s,i)=>'<div class="'+(i===3?'today':'')+'">'+s+'<strong>'+(7+i)+'</strong></div>').join('')+'</div><div class="between" style="margin-bottom:20px"><b style="font-size:19px">今日日程</b><span style="color:#788699">12 月 10 日 · 周四</span></div>'+[['09:30','项目例会','会议室 A · 30 分钟'],['11:00','整理设计稿','设计评审前准备'],['14:30','产品评审','会议室 B · 1 小时'],['16:00','周报整理','整理本周进展'],['18:30','慢跑','公园 · 30 分钟']].map((a,i)=>'<div class="event"><time>'+a[0]+'</time><article style="background:'+['#e8edf9','#ece9f6','#e0eee8','#f5ebdc','#e4ecf9'][i]+';color:'+['#4c6391','#736399','#356c5b','#92693d','#4c6391'][i]+'"><b>'+a[1]+'</b><span>'+a[2]+'</span></article></div>').join('')+'<div class="agendaFoot">'+icon('CalendarDays',23)+'今天　　日程　　月视图<b>'+icon('Plus',27)+'</b></div></div><div class="peek m'+mode+(state.locked?' locked':'')+'" style="left:'+pos[0]+'px;top:'+pos[1]+'px">'+(mode===0?'<div class="inline">'+icon('ArrowUpRight',22).replace('currentColor','var(--up)')+'<strong>'+money(b[2])+'</strong></div>':head+(mode===2?dual:price+(mode===3?chart(231,65):'')+foot))+'</div>'
}

function widget(size,i){
 const b=banks[i]
 return '<div class="widget '+['wMini','wSquare','wWide'][size]+'"><div class="between">'+btn('open'+i,bankName(i,size!==0))+btn('refresh',size===2?time()+' '+icon('RefreshCw',14):icon('RefreshCw',14),'inline muted','模拟刷新')+'</div>'+btn('open'+i,'<div class="wPriceRow"><b class="wPrice">'+money(b[2])+'</b>'+(size===2?change(b[4]):'')+'</div>'+(size!==2?'<div class="between">'+change(b[4])+'<small class="muted">'+time()+'</small></div>':'')+(size?chart(size===2?312:136,size===2?49:46,false,i):'')+(size?'<div class="between muted"><span>卖出 '+money(b[3])+'</span>'+(size===2?'<span>价差 3.50 元/克</span>':'')+'</div>':''),'widgetTap')+'</div>'
}
function shortcut(i,t=''){return '<div class="shortcut"><span class="appicon" style="background:'+['#3c9b73','#4c79c6','#f1f0ec','#47556a','#b96d66','#688bbf','#d29a4f','#576781'][i]+';color:'+(i===2?'#293040':'#fff')+'">'+icon(['Phone','MessageCircle','Camera','Globe','Music2','Images','Files','Settings'][i],26)+'</span>'+(t?'<span>'+t+'</span>':'')+'</div>'}
function home(){
 return '<div class="homeScreen"><div class="homeHeader"><div class="between"><div class="homeTime">14:28</div><div class="weather">'+icon('CloudSun',28)+' 18°</div></div><div class="between">12 月 10 日 周四<span>多云</span></div></div>'+widget(2,state.bank)+'<div class="homeGrid">'+widget(1,(state.bank+2)%6)+'<div><div style="margin-bottom:15px">'+widget(0,(state.bank+1)%6)+'</div><div class="shortcuts">'+shortcut(4,'音乐')+shortcut(5,'相册')+'</div></div></div><div class="homeDots"><i></i><i></i><i></i></div><div class="dock">'+[0,1,3,2].map(i=>shortcut(i)).join('')+'</div></div>'
}
function alertToast(privacy=false){
 return btn('read','<span class="gold">'+icon('Bell',23,state.unread)+'</span><div><b>广发银行买入价已达目标</b><p>'+(privacy?'解锁后查看提醒详情':'触发价 806.12 · 目标 ≥ 806.00')+'</p></div>','alertToast')
}
function notehead(text,action='',ic='ChevronDown'){
 return '<div class="notehead"><div class="inline">'+logo+'<b>Aurum</b><span>·</span>'+text+'</div>'+(action?btn(action,icon(ic,16),'round','展开或收起'):'')+'</div>'
}
function notification(){
 const b=banks[state.bank]
 return '<div class="shade"></div><div class="drawer"><div class="between"><h2>14:28</h2><div class="inline">12 月 10 日 周四　'+icon('Settings',20)+'</div></div><div class="quick">'+[['Wifi','互联网'],['Bluetooth','蓝牙'],['Flashlight','手电筒'],['Plane','飞行模式']].map((a,i)=>btn('quick',icon(a[0],22)+a[1],i<2?'on':'')).join('')+'</div><div class="slider"><div>'+icon('Sun',20)+'</div></div><div class="between" style="margin:24px 5px 12px"><b>通知</b><span style="font-size:14px">管理</span></div><div class="notif">'+notehead(state.monitoring?'持续关注中':'已暂停','expand',state.expanded?'ChevronUp':'ChevronDown')+'<div class="between"><b>'+b[0]+'银行 · 买入价</b><span class="muted">'+time()+' 更新</span></div><div class="quote"><b>'+money(b[2])+'</b>'+change(b[4])+'<small>元/克</small></div>'+(state.expanded?chart(322,51)+'<div class="between muted" style="margin-top:5px"><span>卖出价 '+money(b[3])+'</span><span>价差 3.50 元/克</span></div><div class="noteactions">'+btn('refresh','刷新')+btn('new','设提醒')+btn('monitor',state.monitoring?'暂停关注':'继续关注')+'</div>':'')+'</div><div class="notif" style="margin-top:12px">'+notehead('到价提醒 · 3 分钟前')+alertToast()+'</div></div>'
}
function lockscreen(){
 const b=banks[state.bank]
 return '<div class="lock"><div style="padding-top:34px">'+btn('privacy',icon(state.private?'Lock':'LockOpen',22),'','切换锁屏隐私')+'</div><div class="hour">14:28</div><div class="center lockinfo">12 月 10 日 周四　'+icon('CloudSun',20)+' 18°</div><div style="height:118px"></div><div class="notif">'+notehead('金价速览 · 刚刚','privacy',state.private?'EyeOff':'Eye')+'<div class="between"><b>'+b[0]+'银行 · 买入价</b>'+(state.private?'<small>已隐藏金额</small>':change(b[4]))+'</div><div class="between" style="margin-top:6px"><strong style="font-size:31px">'+(state.private?'•••.••':money(b[2]))+'</strong>'+(state.private?'<small>解锁后查看</small>':'<div style="width:115px">'+chart(115,34)+'</div>')+'</div></div><div class="notif">'+alertToast(state.private)+'</div><div class="between locks"><button>'+icon('Flashlight',22)+'</button>'+btn('page0','轻触解锁')+'<button>'+icon('Camera',23)+'</button></div></div>'
}
function screen(i){
 const system=i>=2&&i<=4
 return '<div class="bezel"><div class="phone '+(state.dark?'':'light ')+(system?'system ':'')+(i===1?'agenda':'')+'">'+(system?wallpaper():'')+status()+(i===0?mainApp(state.page):i===1?agenda(state.mode):i===2?home():i===3?notification():i===4?lockscreen():mainApp(3))+'<div class="gesture"></div></div></div>'
}
const board=Number(query.get('board'))
function showBoard(){
 document.body.classList.add('board')
 const ids=board===1?[0,1,2]:board===2?[3,4,5]:[1,1,1]
 $('#board').innerHTML='<div class="boardTop"><div class="identity">'+logo+'AURUM <span style="font-weight:400;color:#b4becb;margin-left:10px;font-size:16px;letter-spacing:1px">/　Android</span></div><div class="kicker">设计预览　 ·　 演示数据　 /　 0'+board+'</div></div><div class="gallery">'+ids.map((id,n)=>{if(board===3)state.mode=n;return '<div class="frame">'+screen(id)+'</div>'}).join('')+'</div><div class="captions">'+ids.map((id,n)=>'<div><h2><b>0'+(board===3?n+1:id+1)+'</b>'+(board===3?modes[n]+'模式':labels[id])+'</h2><p>'+(board===3?['只显示方向与买入价','银行、价格和未读提醒','同时查看买入价、卖出价和价差'][n]:caption[id])+'</p></div>').join('')+'</div>'
}
function resize(){
 if(board)return
 const small=innerWidth<=920
 const scale=Math.min(1,(document.documentElement.clientWidth-16)/408,small?1:Math.max(.57,(innerHeight-54)/862))
 Object.assign($('.stage').style,{width:408*scale+'px',height:862*scale+'px'})
 $('.frame').style.transform='scale('+scale+')'
}
function draw(){
 const i=state.scene
 $('#scenes').innerHTML=labels.slice(0,5).map((n,j)=>btn('scene'+j,icon(sceneIcons[j],20)+(j===0?'主界面':j===2?'小组件':n),i===j?'chosen':'')).join('')
 $('#theme').innerHTML=icon(state.dark?'Sun':'Moon')+(state.dark?'切换浅色':'切换深色')
 $('#theme').dataset.act='theme'
 $('.frame').innerHTML=screen(i)
 document.querySelector('aside .logo').innerHTML=icons.logo
 const opts=i===1?modes.map((n,j)=>btn('mode'+j,n,state.mode===j?'chosen':'')).join(''):i===3?btn('expand',state.expanded?'折叠行情':'展开行情'):i===4?btn('privacy',state.private?'显示金额':'隐藏金额'):i===0?btn('page0','行情首页')+btn('page3','提醒中心'):btn('refresh','模拟刷新')
 $('#guide').innerHTML='<div class="step">0'+(i+1)+' / 05</div><h2>'+labels[i]+'</h2><p>'+caption[i]+'</p><div class="options">'+opts+'</div><div class="hint">'+guide[i]+'</div>'
 resize()
}
function snack(msg){$('.snack')?.remove();const el=document.createElement('div');el.className='snack';el.textContent=msg;$('.phone').append(el);setTimeout(()=>el.remove(),1900)}
function sheet(kind){
 const overlay=document.createElement('div');overlay.className='sheetmask'
 const title=kind==='new'?'添加提醒':kind==='compare'?'六家银行买入价对比':'选择关注银行'
 overlay.innerHTML='<div class="sheet"><div class="between" style="margin-bottom:12px"><h3 style="font-size:21px">'+title+'</h3>'+btn('close',icon('X'),'iconbtn','关闭')+'</div>'+(kind==='new'?'<p style="margin:12px 0 20px">'+banks[state.bank][0]+'银行　'+(state.side?'卖出价':'买入价')+' ≤ 目标价</p><label>目标价（元/克）<input type="number" min="0.01" step="0.01" value="'+money(state.target)+'"></label>'+btn('save','保存演示提醒','cta'):banks.map((b,i)=>btn('bank'+i,bankName(i)+'<b>'+money(b[2])+'</b>'+(state.bank===i?icon('Check',18):change(b[4])),'setting')).join(''))+'</div>'
 $('.phone').append(overlay)
}
function act(a,button){
 const n=Number(a.at(-1))
 if(a==='banks'||a==='compare'||a==='new'){sheet(a);return}
 if(a==='close'){$('.sheetmask')?.remove();return}
 if(a==='quick'){button.classList.toggle('on');return}
 if(a==='save'){
  const v=Number($('.sheet input').value)
  if(!Number.isFinite(v)||v<=0){snack('请填写有效目标价');return}
  state.ruleBank=state.bank;state.ruleSide=state.side;state.target=Math.round(v*100)/100;state.monitoring=true;state.page=3;state.scene=0
 }else if(a.startsWith('scene')){state.scene=n;state.page=0}
 else if(a.startsWith('page')){state.scene=0;state.page=n}
 else if(a.startsWith('mode')){state.mode=n;state.position=null}
 else if(a.startsWith('side'))state.side=n
 else if(a.startsWith('bank'))state.bank=n
 else if(a.startsWith('open')){state.scene=0;state.bank=n;state.page=0;state.side=0}
 else if(a.startsWith('period'))state.period=n
 else if(a==='theme')state.dark=!state.dark
 else if(a==='expand')state.expanded=!state.expanded
 else if(a==='privacy')state.private=!state.private
 else if(a==='lock')state.locked=!state.locked
 else if(a==='next'){state.mode=(state.mode+1)%4;state.position=null}
 else if(a==='refresh')state.refresh=true
 else if(a==='monitor')state.monitoring=!state.monitoring
 else if(a==='read'){state.unread=false;state.scene=0;state.page=3}
 draw()
 if(a==='refresh')snack('模拟报价已刷新')
 if(a==='save')snack('演示提醒已保存')
}
let drag=null
if(board)showBoard()
else{
 draw()
 addEventListener('resize',resize)
 document.addEventListener('click',e=>{
  const trigger=e.target.closest('[data-act]')
  if(trigger)act(trigger.dataset.act,trigger)
  else if(e.target.classList.contains('sheetmask'))e.target.remove()
 })
 document.addEventListener('keydown',e=>{
  if(e.key==='Escape')$('.sheetmask')?.remove()
  if(e.target.tagName!=='INPUT'&&['ArrowRight','ArrowLeft'].includes(e.key))act('scene'+((state.scene+(e.key==='ArrowRight'?1:4))%5))
 })
 document.addEventListener('pointerdown',e=>{
  const el=e.target.closest('.peek')
  if(!el||state.locked||e.target.closest('button'))return
  el.setPointerCapture(e.pointerId)
  drag={el,x:e.clientX,y:e.clientY,l:el.offsetLeft,t:el.offsetTop,scale:el.getBoundingClientRect().width/el.offsetWidth}
 })
 document.addEventListener('pointermove',e=>{
  if(drag){
   const {el,x,y,l,t,scale}=drag
   el.style.left=Math.max(6,Math.min(384-el.offsetWidth,l+(e.clientX-x)/scale))+'px'
   el.style.top=Math.max(40,Math.min(820-el.offsetHeight,t+(e.clientY-y)/scale))+'px'
  }
  const graph=e.target.closest('.graph')
  if(!graph){$('.tip')?.remove();return}
  const rect=graph.getBoundingClientRect(),f=Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width)),values=series(state.period)
  const v=values[Math.round(f*(values.length-1))]+banks[state.bank][2+state.side]-26.4
  const tip=graph.querySelector('.tip')||document.createElement('div')
  const m=540+Math.round(328*f)
  tip.className='tip';tip.style.left=Math.min(209,Math.max(0,f*324-48))+'px'
  tip.textContent=(state.period===0?String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0')+'　':'')+money(v)
  graph.append(tip)
 })
 const end=()=>{if(!drag)return;const el=drag.el,left=el.offsetLeft+el.offsetWidth/2<195?10:380-el.offsetWidth;state.position=[left,el.offsetTop];el.style.left=left+'px';drag=null}
 document.addEventListener('pointerup',end);document.addEventListener('pointercancel',end)
}
