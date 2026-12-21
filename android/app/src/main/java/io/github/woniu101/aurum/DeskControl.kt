package io.github.woniu101.aurum

import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import kotlinx.coroutines.*
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

private const val ACCESS = "android.permission.ACCESS_LOCAL_NETWORK"
private const val ALIAS = "aurum.desk.v1"
private class DeskKeys(ctx: Context) {
    private val prefs=ctx.getSharedPreferences(ALIAS,Context.MODE_PRIVATE)
    private fun key(): SecretKey {
        val store=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        return store.getKey(ALIAS,null) as? SecretKey ?: KeyGenerator.getInstance("AES","AndroidKeyStore").run {
            init(KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
            generateKey()
        }
    }
    fun save(id: String,code: String) {
        val aes=Cipher.getInstance("AES/GCM/NoPadding")
        aes.init(Cipher.ENCRYPT_MODE,key())
        aes.updateAAD(id.toByteArray())
        val data=aes.iv+aes.doFinal(code.toByteArray())
        prefs.edit().putString(id,Base64.encodeToString(data,Base64.NO_WRAP)).apply()
    }
    fun get(id: String): String {
        val raw=prefs.getString(id,null) ?: return ""
        val data=Base64.decode(raw,Base64.NO_WRAP)
        val aes=Cipher.getInstance("AES/GCM/NoPadding")
        aes.init(Cipher.DECRYPT_MODE,key(),GCMParameterSpec(128,data,0,12))
        aes.updateAAD(id.toByteArray())
        return String(aes.doFinal(data,12,data.size-12))
    }
    fun forget(id: String)=prefs.edit().remove(id).apply()
}

private val titles=listOf("显示模式","报价银行","主价格","取价间隔","自动轮换","供电策略","每次休眠")
private val choices=listOf(
    listOf("总览","大字","双价","走势"),
    listOf("中信银行","工商银行","广发银行","浙商银行","兴业银行","民生银行"),
    listOf("买入价","卖出价"),listOf("2 秒","5 秒","10 秒","30 秒","1 分钟","5 分钟"),
    listOf("关闭","3 分钟","5 分钟","10 分钟"),
    listOf("USB 常在线","电池节能","C1 自动切换"),listOf("1 分钟","5 分钟","15 分钟","30 分钟")
)
private val numbers=listOf(listOf(0,1,2,3),listOf(0,1,2,3,4,5),listOf(0,1),listOf(2,5,10,30,60,300),
    listOf(0,180,300,600),listOf(0,1,2),listOf(60,300,900,1800))

@Composable private fun DeskInput(value: String,placeholder: String,secret: Boolean=false,change:(String)->Unit) {
    BasicTextField(value,change,Modifier.fillMaxWidth().background(c.bg,shape).padding(13.dp),
        singleLine=true, textStyle=TextStyle(color=c.text,fontSize=15.sp),cursorBrush=SolidColor(c.gold),
        visualTransformation=if(secret) PasswordVisualTransformation() else VisualTransformation.None,
        keyboardOptions=KeyboardOptions(keyboardType=if(secret) KeyboardType.Password else KeyboardType.Decimal),
        decorationBox={ field -> Box { if(value.isEmpty()) Txt(placeholder,14,c.dim);field() } })
}

@Composable internal fun DeskControl(app:Aurum) {
    var open by remember { mutableStateOf(false) }
    var locked by remember { mutableStateOf(false) }
    Panel(Modifier.fillMaxWidth()) {
        Setting("Aurum Desk",if(locked) "操作中" else if(open) "收起" else "管理桌摆") { if(!locked)open=!open }
        if(open) DeskEditor(app) { locked=it }
    }
}

@Composable private fun DeskEditor(app:Aurum,lock:(Boolean)->Unit) {
    val context=LocalContext.current
    val keys=remember { DeskKeys(context.applicationContext) }
    val scope=rememberCoroutineScope()
    var ip by remember { mutableStateOf("") }
    var code by remember { mutableStateOf("") }
    var devices by remember { mutableStateOf(listOf<DeskUnit>()) }
    var device by remember { mutableStateOf<DeskUnit?>(null) }
    var state by remember { mutableStateOf<DeskState?>(null) }
    var draft by remember { mutableStateOf(listOf<Int>()) }
    var option by remember { mutableIntStateOf(-1) }
    var busy by remember { mutableStateOf(false) }
    var note by remember { mutableStateOf("请连接同一路由器。留空自动搜索，未发现时可输入桌摆 IP。") }
    fun task(message: String,block: suspend () -> Unit) {
        if(busy)return
        busy=true;note=message;lock(true)
        scope.launch {
            try { block() }
            catch(e: CancellationException){throw e}
            catch(e: DeskUpdateError){note=e.message?:"升级未确认。"}
            catch(_: SecurityException){note="请在系统设置允许 Aurum 访问本地网络。"}
            catch(_: Exception){note="未确认结果，请检查网络、供电、管理码和 IP 后重新读取。"}
            finally { busy=false;lock(false) }
        }
    }
    fun load(d:DeskUnit,s:DeskState) {
        device=d;state=s;draft=s.values;code=""
        note="已读取桌摆参数，修改后可保存。"
    }
    fun search()=task("正在搜索局域网…"){
        device=null;devices=emptyList();state=null;code=""
        val addr=ip.trim()
        devices=withContext(Dispatchers.IO){DeskProtocol.discover(addr)}
        note=if(devices.isEmpty()) "未发现桌摆。请确认设备已联网并退出热点，或手动输入 IP。" else "选择需要管理的桌摆。"
    }
    val request=rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()){
        if(it)search() else note="未授权，无法搜索桌摆。可在系统设置中允许本地网络访问。"
    }
    fun read(d:DeskUnit)=task("正在读取桌摆…"){
        val supplied=code.filterNot(Char::isWhitespace).lowercase()
        val key=if(supplied.isEmpty()) withContext(Dispatchers.IO){keys.get(d.id)} else supplied
        if(key.length!=24){note="双键长按 4 秒，扫码进入「无线网络」查看管理码。退出热点并回到原网络后输入。";return@task}
        val result=withContext(Dispatchers.IO){
            val s=DeskProtocol.read(d,key)
            if(supplied.isNotEmpty()) keys.save(d.id,key)
            s
        }
        load(d,result)
    }
    var info by remember(device) { mutableStateOf<DeskInfo?>(null) }
    var misses by remember(device) { mutableIntStateOf(0) }
    var last by remember(device) { mutableStateOf("") }
    var legacy by remember(device) { mutableStateOf(false) }
    var packageBytes by remember(device) { mutableStateOf<ByteArray?>(null) }
    var candidate by remember(device) { mutableStateOf("") }
    var uploading by remember { mutableStateOf(false) }
    val view=androidx.compose.ui.platform.LocalView.current
    LaunchedEffect(device,state,busy){
        val unit=device?:return@LaunchedEffect
        if(state==null || busy)return@LaunchedEffect
        while(isActive){
            if(view.hasWindowFocus()){
                try {
                    val data=withContext(Dispatchers.IO){DeskFirmware.info(unit,keys.get(unit.id))}
                    info=data;misses=0;legacy=false
                    last=java.time.LocalTime.now().format(java.time.format.DateTimeFormatter.ofPattern("HH:mm:ss"))
                }catch(e:CancellationException){throw e}
                catch(_:Exception){
                    misses++
                    if(info==null && misses==1){
                        legacy=withContext(Dispatchers.IO){runCatching { DeskProtocol.read(unit,keys.get(unit.id)) }.isSuccess}
                    }
                }
            }
            delay(if(legacy) 30000L else 6000L)
        }
    }
    val picker=rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()){uri->
        val current=info
        if(uri!=null && current!=null)task("正在核对应用镜像…"){
            val (bytes,desc)=withContext(Dispatchers.IO){
                val bin=context.contentResolver.openInputStream(uri)?.use(DeskFirmware::load)
                    ?:throw DeskUpdateError("无法读取该文件。")
                bin to DeskFirmware.inspect(bin,current.version)
            }
            candidate=desc.first+" · "+desc.second+" · "+bytes.size/1024+" KiB"
            packageBytes=bytes
            note="文件格式已核对，签名将在桌摆上验证。"
        }
    }
    val pkg=packageBytes
    if(pkg!=null && !busy){
        Dialog(onDismissRequest={packageBytes=null}){
            Panel(Modifier.fillMaxWidth()){
                Txt("安装签名固件",18,bold=true);Gap()
                Txt(candidate,15,c.gold);Gap()
                Txt("请确认已连接 USB。写入备用分区后会自动重启，请保持前台，不要断电。",14,c.dim)
                Gap()
                Across{
                    Action("取消"){packageBytes=null}
                    Action("确认安装",true){
                        val unit=device?:return@Action
                        packageBytes=null
                        task("正在申请升级授权…"){
                            uploading=true
                            try {
                                val updated=withContext(Dispatchers.IO){
                                    DeskFirmware.install(unit,keys.get(unit.id),pkg){n->
                                        scope.launch {
                                            if(uploading) note=when(n){
                                                101->"签名通过，等待重启自检…"
                                                100->"正在验证固件，请勿断电…"
                                                else->"正在上传固件 · "+n+"%"
                                            }
                                        }
                                    }
                                }
                                info=updated;misses=0
                                val actual=withContext(Dispatchers.IO){DeskProtocol.read(unit,keys.get(unit.id))}
                                load(unit,actual)
                                note="已核对新分区和构建号 · "+updated.version+" · "+updated.build
                            }finally{uploading=false}
                        }
                    }
                }
            }
        }
    }
    DisposableEffect(uploading){
        val previous=view.keepScreenOn
        if(uploading)view.keepScreenOn=true
        onDispose{if(uploading||!previous)view.keepScreenOn=previous}
    }
    Gap()
    Txt(note,13,c.gold)
    Gap()
    if(busy)return
    val d=device
    val s=state
    if(d==null){
        DeskInput(ip,"可选 · 局域网 IPv4 地址"){ip=it.take(15)}
        Gap()
        Action("搜索桌摆",true,Modifier.fillMaxWidth()){
            if(Build.VERSION.SDK_INT>=37 && context.checkSelfPermission(ACCESS)!=PackageManager.PERMISSION_GRANTED) request.launch(ACCESS)
            else search()
        }
        devices.forEach { unit ->
            Setting("Desk · "+unit.id.takeLast(6).uppercase(),unit.ip){device=unit;read(unit)}
        }
        return
    }
    Across {
        Txt("Desk · "+d.id.takeLast(6).uppercase(),15,bold=true)
        Action("切换设备"){device=null;state=null;code="";note="请选择其他设备或重新搜索。"}
    }
    Gap()
    if(s==null) {
        DeskInput(code,"24 位管理码",true){code=it.take(32)}
        Gap()
        Action("配对并读取",true,Modifier.fillMaxWidth()){read(d)}
        return
    }
    val live=info
    val online=live!=null && misses==0
    val changed=online && live?.revision!=s.revision
    val dirty=draft!=s.values
    val connection=when{
        misses>=2 -> "暂时离线 · 可能休眠或断网"
        legacy -> "固件需先通过热点升级至 P9"
        misses==1 -> "正在重连"
        live==null -> "正在读取状态…"
        else -> "在线 · "+live.version+" · "+(if(live.slot=="ota_0")"A" else "B")+" 分区 · "+live.build
    }
    Column(Modifier.fillMaxWidth().background(c.bg,shape).padding(13.dp)){
        Txt(connection,14,if(online)c.gold else c.dim,true)
        if(live!=null){
            Gap(5)
            if(!online)Txt("最后响应 "+last+"，以下为上次读数",12,c.dim)
            val power=listOf("USB 模式","节能模式","外电供电","电池供电").getOrNull(live.power)?:"未知"
            val battery=when{
                live.power<2->"未接采样"
                live.mv<0->"无有效读数"
                else->(if(live.percent>=0)"约 "+live.percent+"% · " else "")+live.mv+" mV"
            }
            Txt(power+" · 电量 "+battery,13)
            Txt("Wi-Fi "+(if(live.rssi<0)live.rssi.toString()+" dBm" else "未知")+" · 运行 "+live.uptime/3600+" 小时 "+live.uptime%3600/60+" 分",13,c.dim)
            val quote=listOf("等待联网","校时中","获取失败","离线旧报价","报价过期","已获取报价").getOrNull(live.quote)?:"未知"
            val time=if(live.source>0)java.time.Instant.ofEpochMilli(live.source).atZone(java.time.ZoneId.of("Asia/Shanghai"))
                .format(java.time.format.DateTimeFormatter.ofPattern("MM/dd HH:mm:ss")) else ""
            Txt(quote+" "+time+" · "+(choices[0].getOrNull(live.mode)?:""),13,c.dim)
            live.panel?.let { p ->
                fun price(n:Long)=if(n>0)"¥"+money(n/100.0) else "—"
                val bank=choices[1][p[0].toInt()]
                val shown=choices[1][p[3].toInt()]
                val dual=p[5]==2L
                val value=if(dual)price(p[6])+" / "+price(p[7]) else sideName(p[4]==1L)+" "+price(p[6+p[4].toInt()])
                val stamp=if(p[8]>0)clock(p[8],"MM/dd HH:mm:ss") else "—"
                val phase=listOf("等待首帧","保持显示","正在刷新","保护休息","屏幕异常")[p[10].toInt()]
                val kind=listOf("暂无刷新","全刷","局刷","快刷")[p[13].toInt()]
                Gap(5)
                Txt((if(live.quote==5)"最近获取 · " else "非实时 · ")+bank+" "+sideName(p[1]==1L)+" "+price(p[2]),13)
                if(p[13]>0){
                    Txt("屏显 · "+shown+" "+choices[0][p[5].toInt()]+" "+value,13)
                    Txt((if(p[15]==5L)"屏显来源时间 " else "屏显非实时报价 ")+stamp,13,c.dim)
                }
                Txt(phase+(if(p[11]>0)" · 剩余约 "+p[11]+" 秒" else ""),13,c.gold)
                Txt((if(p[9]==1L)"实时" else "日常或节能")+" · 取价设置 "+p[16]+" 秒 · 连续局刷 "+p[12]+" 次",13,c.dim)
                if(p[13]>0)Txt(kind+" "+p[14]+" ms",13,c.dim)
            }
        }
        if(changed)Txt("桌摆参数已变化，请重新读取。",13,c.gold)
    }
    Gap()
    if(online && live!=null && live.ready && !changed && !dirty){
        Action("选择签名固件",false,Modifier.fillMaxWidth()){picker.launch(arrayOf("*/*"))}
    }else if(online)Txt(if(dirty||changed)"升级前请先保存或重新读取。" else "升级需要接入 USB 并确认供电模式。",13,c.dim)
    Gap()
    for(i in titles.indices){
        if(i==6 && draft[5]==0)continue
        Line()
        Setting(titles[i],choices[i].getOrNull(numbers[i].indexOf(draft[i]))?:"未知"){option=i}
    }
    if(option>=0){
        val i=option
        Dialog(onDismissRequest={option=-1}){
            Panel(Modifier.fillMaxWidth().verticalScroll(rememberScrollState())){
                Txt(titles[i],18,bold=true);Gap()
                choices[i].forEachIndexed { index,label ->
                    if(i==5 && index==2 && live!=null && !live.version.endsWith("-C1"))return@forEachIndexed
                    val title=if(i==3 && live?.panel!=null)(if(index==0)"实时 · " else "日常 · ")+label else label
                    Setting(title,if(draft[i]==numbers[i][index]) "已选" else ""){
                        draft=draft.toMutableList().also { it[i]=numbers[i][index] };option=-1
                    }
                }
            }
        }
    }
    val instant=live?.panel!=null
    fun submit(updated:List<Int>){
        task("正在写入桌摆…"){
            val key=withContext(Dispatchers.IO){keys.get(d.id)}
            when(withContext(Dispatchers.IO){DeskProtocol.set(d,key,s.revision,updated)}){
                "SAME" -> note="设置未变化。"
                "CONFLICT" -> note="其他端已修改，请重新读取后编辑。"
                "SAVED" -> {
                    note=if(instant)"已写入，正在核对参数…" else "已写入，等待重启后核对…"
                    if(!instant)delay(8500)
                    val result=withContext(Dispatchers.IO){DeskProtocol.read(d,key)}
                    load(d,result)
                    info=null
                    note=if(result.values==updated)"已核对全部参数，屏幕会在刷新完成后更新。" else "桌摆参数已变化，请重新核对。"
                }
                else -> note="写入失败，请重新读取。"
            }
        }
    }
    if(instant && online){
        val target=s.focus(app.bank,app.sell)
        if(target!=null){
            val same=s.values==target
            Txt("当前关注 · "+app.bank.title+" "+sideName(app.sell),14,c.gold)
            if(same)Txt("与桌摆一致",13,c.dim)
            else if(dirty||changed)Txt("投送前请先保存或重新读取。",13,c.dim)
            else Action("投送到桌摆",true,Modifier.fillMaxWidth()){
                submit(target)
            }
            Gap()
        }
    }
    Txt(if(instant)"投送只同步银行和买卖方向。实时模式适合短时插电观察，日常模式保留 180 秒保护。深睡期间无法连接。"
        else "旧固件保存时会重启，深睡期间无法连接。",13,c.dim)
    Gap()
    Across {
        Action("重新读取"){read(d)}
        if(dirty && !changed && (online || legacy)) Action(if(instant)"保存设置" else "保存并重启",true){submit(draft)}
    }
    Setting("忘记此设备","仅本机"){keys.forget(d.id);state=null;device=null;note="已移除本机授权。"}
}
