package io.github.woniu101.aurum

import android.content.Intent
import android.content.pm.PackageManager
import android.net.ConnectivityManager
import android.os.Build
import android.provider.Settings
import androidx.core.content.edit
import androidx.core.net.toUri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.clickable
import androidx.compose.ui.Alignment
import androidx.compose.ui.semantics.Role
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.core.content.FileProvider
import kotlinx.coroutines.*
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

private const val releasesUrl = "https://github.com/woniu101/aurum/releases"
private const val channel = "https://woniu101.github.io/aurum/updates/android.json"

data class Apk(val version: String, val code: Int, val size: Long, val hash: String,
               val url: String, val notes: String, val minSdk: Int) {
    init {
        require(version.matches(Regex("""\d+\.\d+\.\d+""")) && code > 0 && size in 1..150_000_000L)
        require(hash.matches(Regex("[0-9a-f]{64}")))
        require(url == "$releasesUrl/download/v$version/Aurum-$version-Android.apk")
    }
}

class AppUpdates(private val app: Aurum, private val scope: CoroutineScope) {
    private val prefs get() = app.prefs
    var auto by mutableStateOf(prefs.getBoolean("updateAuto", !BuildConfig.DEBUG))
    var wifi by mutableStateOf(prefs.getBoolean("wifiOnly", true))
    var checked by mutableLongStateOf(prefs.getLong("updateChecked", 0))
    var show by mutableStateOf(false)
    var message by mutableStateOf("")
    var available by mutableStateOf<Apk?>(null)
    var busy by mutableStateOf(false)
    var progress by mutableIntStateOf(-1)
    var ready by mutableStateOf(false)
    private var job: Job? = null
    private val file get() = File(app.cacheDir, "updates/Aurum.apk")

    fun cancel() { job?.cancel() }
    fun skip() {
        available?.let { prefs.edit { putInt("updateSkip", it.code) } }
        show = false
    }
    fun openDownloads() = open(Intent(Intent.ACTION_VIEW, releasesUrl.toUri()))
    private fun open(intent: Intent) {
        runCatching { app.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
            .onFailure { message = "无法打开系统页面，请从 GitHub 下载正式版" }
    }
    private fun start(error: String, task: suspend () -> Unit) {
        if (busy) return
        busy = true
        job = scope.launch {
            try { task() }
            catch (_: CancellationException) { message = "操作已取消" }
            catch (_: Exception) { message = error }
            finally { busy = false; progress = -1 }
        }
    }
    private fun <T> request(url: String, read: (HttpURLConnection) -> T): T {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.connectTimeout = 12000
        conn.readTimeout = 15000
        conn.useCaches = false
        try { return read(conn) } finally { conn.disconnect() }
    }
    fun check(manual: Boolean) {
        if (busy) return
        if (!manual && (!auto || BuildConfig.DEBUG || ready || show ||
            now() - checked in 0L until 86400000L ||
            now() - prefs.getLong("updateAttempt",0) in 0L until 3600000L)) return
        if (manual) show = true
        prefs.edit { putLong("updateAttempt",now()) }
        message = "正在检查正式版本…"
        available = null
        start("无法取得有效的更新信息，请稍后重试") {
            val apk = withContext(Dispatchers.IO) {
                request(channel) { c ->
                    if (c.responseCode == 404) return@request null
                    require(c.responseCode == 200)
                    val m = JSONObject(c.inputStream.bufferedReader().use { it.readText() })
                    if (!m.optBoolean("published",true)) null else Apk(m.getString("version"),
                        m.getInt("versionCode"), m.getLong("size"), m.getString("sha256"),
                        m.getString("url"), m.optString("notes"), m.getInt("minSdk"))
                }
            }
            checked = now()
            prefs.edit { putLong("updateChecked",checked) }
            available = apk?.takeIf { it.code > BuildConfig.VERSION_CODE && it.minSdk <= Build.VERSION.SDK_INT }
            ready = false
            message = when {
                apk == null -> "暂未发布 Android 正式版"
                apk.code <= BuildConfig.VERSION_CODE -> "当前已是最新版本"
                apk.minSdk > Build.VERSION.SDK_INT -> "新版本需要更高的 Android 系统版本"
                BuildConfig.DEBUG -> "调试版仅查看更新，请单独安装正式版"
                else -> "发现新版本 · 下载后由系统确认安装"
            }
            if (available != null && prefs.getInt("updateSkip",0) != apk?.code) show = true
        }
    }

    @Suppress("DEPRECATION")
    private fun verify(apk: Apk, path: File) {
        require(!BuildConfig.DEBUG && apk.code > BuildConfig.VERSION_CODE && path.length() == apk.size)
        val digest = MessageDigest.getInstance("SHA-256")
        path.inputStream().use { input ->
            val buffer = ByteArray(65536)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                digest.update(buffer,0,n)
            }
        }
        require(digest.digest().joinToString("") { "%02x".format(it) } == apk.hash)
        val pm = app.packageManager
        val flags = if (Build.VERSION.SDK_INT >= 28) PackageManager.GET_SIGNING_CERTIFICATES else PackageManager.GET_SIGNATURES
        val local = pm.getPackageInfo(app.packageName,flags)
        val remote = requireNotNull(pm.getPackageArchiveInfo(path.path,flags))
        require(remote.packageName == app.packageName && remote.versionName == apk.version)
        val code = if (Build.VERSION.SDK_INT >= 28) remote.longVersionCode else remote.versionCode.toLong()
        require(code == apk.code.toLong())
        fun signers(info: android.content.pm.PackageInfo) =
            if (Build.VERSION.SDK_INT >= 28) info.signingInfo?.apkContentsSigners else info.signatures
        val certs = requireNotNull(signers(local))
        require(certs.isNotEmpty() && certs.toSet() == signers(remote)?.toSet())
    }

    fun download() {
        val apk = available ?: return
        if (BuildConfig.DEBUG) return
        start("下载失败或安装包校验不通过，当前版本未更改") {
            ready = false
            message = "正在校验安装包…"
            val complete = withContext(Dispatchers.IO) {
                if (file.isFile && runCatching { verify(apk,file) }.isSuccess) return@withContext true
                if (wifi && app.getSystemService(ConnectivityManager::class.java).isActiveNetworkMetered) {
                    message = "当前为计费网络，可在设置中关闭下载限制"
                    return@withContext false
                }
                file.parentFile?.mkdirs()
                val part = File(file.parentFile, apk.hash + ".part")
                file.parentFile?.listFiles()?.filter {
                    it != part && it.name.matches(Regex("[0-9a-f]{64}[.]part"))
                }?.forEach { it.delete() }
                if (part.length() >= apk.size) part.delete()
                val offset = part.length()
                request(apk.url) { conn ->
                    if (offset > 0) conn.setRequestProperty("Range","bytes=$offset-")
                    val resume = conn.responseCode == 206 && conn.getHeaderField("Content-Range")?.startsWith("bytes $offset-") == true
                    require(conn.responseCode == 200 || resume)
                    var n = if (resume) offset else 0L
                    progress = 0
                    message = "正在下载更新"
                    conn.inputStream.use { input ->
                        java.io.FileOutputStream(part,resume).use { output ->
                            val buffer = ByteArray(65536)
                            while (true) {
                                ensureActive()
                                val len = input.read(buffer)
                                if (len < 0) break
                                n += len
                                require(n <= apk.size)
                                output.write(buffer,0,len)
                                progress = (100*n/apk.size).toInt()
                            }
                        }
                    }
                }
                ensureActive()
                verify(apk,part)
                require(part.renameTo(file))
                true
            }
            if (!complete) return@start
            ready = true
            message = "安装包和签名已验证"
        }
    }

    fun install() {
        val apk = available ?: return
        if (!ready || BuildConfig.DEBUG) return
        if (!app.packageManager.canRequestPackageInstalls()) {
            message = "请允许 Aurum 安装应用，返回后再次点安装"
            open(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, ("package:" + app.packageName).toUri()))
            return
        }
        start("重新校验失败，请重新下载") {
            ready = false
            withContext(Dispatchers.IO) { verify(apk,file) }
            ready = true
            val uri = FileProvider.getUriForFile(app, app.packageName+".updates", file)
            open(Intent(Intent.ACTION_VIEW).setDataAndType(uri,"application/vnd.android.package-archive")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION))
        }
    }
}

@Composable fun UpdateSheet(app: Aurum) {
    val u = app.updates
    LaunchedEffect(Unit) {
        while (true) {
            if (app.visible) u.check(false)
            delay(3600000)
        }
    }
    if (!u.show) return
    Dialog(onDismissRequest = { u.show = false }) {
        Panel {
            Txt("Aurum 更新",20,bold = true)
            Gap()
            val apk = u.available
            Txt("当前 " + BuildConfig.VERSION_NAME + (apk?.let { "   →   " + it.version } ?: ""),16,c.gold,true)
            Gap()
            Txt(u.message + if (u.progress >= 0) " · "+u.progress+"%" else "",14,c.dim)
            if (apk != null) {
                Gap()
                Txt("Android  ·  " + money(apk.size / 1048576.0) + " MB",14,c.gold)
                Gap()
                Column(Modifier.heightIn(max=180.dp).verticalScroll(rememberScrollState())) {
                    Txt(apk.notes,14)
                }
                Gap()
                if (!u.busy) Action("跳过此版本") { u.skip() }
            }
            Gap(16)
            Across {
                Action("稍后") { u.show = false }
                when {
                    u.busy -> Action("取消") { u.cancel() }
                    apk == null -> Action("重新检查", true) { u.check(true) }
                    BuildConfig.DEBUG -> Action("下载页",true) { u.openDownloads() }
                    u.ready -> Action("确认安装",true) { u.install() }
                    else -> Action("下载更新",true) { u.download() }
                }
            }
        }
    }
}

@Composable fun UpdateSettings(app: Aurum) {
    val u = app.updates
    Panel(Modifier.fillMaxWidth()) {
        Across {
            Txt("版本与更新",17,bold=true)
            Action(if (u.available != null || u.busy) "查看更新" else "检查更新") {
                if (u.available != null || u.busy) u.show = true else u.check(true)
            }
        }
        Gap(8)
        Txt("当前版本 " + BuildConfig.VERSION_NAME + if (BuildConfig.DEBUG) " · 调试版" else " · 仅接收正式版", 13, c.dim)
        if (u.checked > 0) {
            Gap(4)
            Txt("上次检查 " + clock(u.checked, "MM-dd HH:mm"), 13, c.dim)
        }
        Gap(14)
        Line()
        if (!BuildConfig.DEBUG) {
            SwitchRow("自动检查更新", "每天一次，安装前由你确认",u.auto) {
                u.auto = it; app.prefs.edit { putBoolean("updateAuto",it) }
            }
            SwitchRow("仅非计费网络下载", "避免使用移动流量下载更新包",u.wifi) {
                u.wifi = it; app.prefs.edit { putBoolean("wifiOnly",it) }
            }
        }
        if (!BuildConfig.DEBUG) Line()
        Across(Modifier.heightIn(min = 48.dp).clickable(role = Role.Button) { u.openDownloads() }
            .padding(vertical = 14.dp)) {
            Txt("GitHub 发布页", 15, c.gold, true)
            Icon(R.drawable.ic_arrowupright, "在浏览器打开", c.gold, 18)
        }
    }
    Gap(12)
    BackupSettings(app)
}

@Composable private fun BackupSettings(app: Aurum) {
    val scope = rememberCoroutineScope()
    var pending by remember { mutableStateOf<JSONObject?>(null) }
    val export = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        if (uri != null) scope.launch {
            val rows = JSONArray(app.rules.map { r ->
                JSONArray(listOf(r.bank.name,r.sell,r.above,r.target,r.repeat,r.enabled,r.immediate,r.notify,r.sound))
            })
            val json = JSONObject().put("format","aurum-android-1").put("rules",rows).put("bank",app.bank.name)
                .put("sell",app.sell).put("dark",app.dark).put("hideInApp",app.hideInApp).put("hideWithChip",app.hideWithChip).put("capsule",app.capsule.json()).put("redUp",app.redUp).put("silent",app.silent)
                .put("alertSound",app.alertSound).put("seconds",app.interval).toString()
            val result = runCatching {
                withContext(Dispatchers.IO) { requireNotNull(app.contentResolver.openOutputStream(uri,"wt")).use { it.write(json.toByteArray()) } }
                "已导出偏好与规则"
            }
            result.onSuccess { app.inform(it, Tone.SUCCESS) }
                .onFailure { app.inform("导出失败，请重新选择位置", Tone.ERROR) }
        }
    }
    fun rules(json: JSONObject): List<Rule> {
        require(json.getString("format") == "aurum-android-1")
        Bank.valueOf(json.getString("bank"))
        listOf("sell","dark","redUp","silent","alertSound").forEach { json.getBoolean(it) }
        require(json.getInt("seconds") in listOf(1,2,5,10,30))
        val arr = json.getJSONArray("rules")
        require(arr.length() <= 200)
        val start = now()
        return List(arr.length()) { i ->
            val row = arr.getJSONArray(i)
            val target = row.getDouble(3)
            require(target in 0.01..100000.0)
            Rule(start+i,Bank.valueOf(row.getString(0)),row.getBoolean(1),row.getBoolean(2),
                target,row.getBoolean(4),row.getBoolean(5),armed=false,immediate=row.getBoolean(6),
                notify=row.getBoolean(7),sound=row.getBoolean(8))
        }
    }
    val load = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) scope.launch {
            runCatching {
                val json = withContext(Dispatchers.IO) {
                    val text = requireNotNull(app.contentResolver.openInputStream(uri)).bufferedReader().use {
                        val buf = CharArray(256000)
                        var n = 0
                        while (n < buf.size) {
                            val read = it.read(buf,n,buf.size-n)
                            if (read < 0) break
                            n += read
                        }
                        require(n < buf.size)
                        String(buf,0,n)
                    }
                    JSONObject(text)
                }
                rules(json)
                pending = json
            }.onFailure { app.inform("备份不完整或格式不支持，未修改数据", Tone.ERROR) }
        }
    }
    Panel(Modifier.fillMaxWidth()) {
        Txt("本机备份",17,bold=true)
        Gap()
        Txt("迁移显示偏好和提醒规则。备份含目标价格，请妥善保管。",14,c.dim)
        Gap()
        Across {
            Action("导出备份") { export.launch("Aurum.json") }
            Action("导入备份") { load.launch(arrayOf("application/json","text/plain")) }
        }
    }
    pending?.let { json ->
        Dialog(onDismissRequest = { pending = null }) {
            Panel {
                Txt("恢复本机备份",18,bold=true)
                Gap()
                Txt("使用备份中的 "+json.getJSONArray("rules").length()+" 条规则替换现有规则及偏好。保留历史记录，先等待价格离开目标区间。",14,c.dim)
                Gap()
                Across {
                    Action("取消") { pending = null }
                    Action("确认恢复",true) {
                        app.rules = rules(json)
                        app.dark = json.getBoolean("dark")
                        app.hideInApp = json.optBoolean("hideInApp", app.hideInApp)
                        app.hideWithChip = json.optBoolean("hideWithChip", app.hideWithChip)
                        app.redUp = json.getBoolean("redUp")
                        json.optJSONObject("capsule")?.let { app.configureCapsule(CapsuleOptions.read(it)) }
                        app.alertSound = json.getBoolean("alertSound")
                        app.silent = json.getBoolean("silent")
                        app.interval = json.getInt("seconds")
                        app.select(Bank.valueOf(json.getString("bank")),json.getBoolean("sell"))
                        app.save()
                        app.saveAlerts()
                        app.reschedule(true)
                        app.inform("已恢复本机备份", Tone.SUCCESS)
                        pending = null
                    }
                }
            }
        }
    }
}
