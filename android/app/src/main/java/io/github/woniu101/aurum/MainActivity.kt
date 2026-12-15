package io.github.woniu101.aurum

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

import android.Manifest
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.view.WindowCompat

class MainActivity : ComponentActivity() {
    private val app get() = application as Aurum
    private var page by mutableIntStateOf(0)
    private var pending: String? = null
    private val notifyPermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        if (ok) pending?.let { runAction(it) }
        else app.banner = "通知未授权，可在系统设置中开启。"
        pending = null
    }
    private val overlayPermission = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        if (Settings.canDrawOverlays(this)) runAction("overlay")
        else app.banner = "需要允许 Aurum 显示在其他应用上层。"
    }
    fun runAction(action: String) {
        app.banner = ""
        if (action == "overlay" && !Settings.canDrawOverlays(this)) {
            runCatching {
                overlayPermission.launch(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
            }.onFailure { app.banner = "请在系统设置中允许悬浮窗。" }
            return
        }
        if (action != "stop" && action != "hide" && !Notices.allowed(this)) {
            if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
                pending = action
                notifyPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
            } else app.banner = "请在系统设置中开启 Aurum 的通知。"
            return
        }
        when (action) {
            "test" -> {
                val sent = Notices.alert(app, Event(app.bank, now(), "通知测试 · 仅测试显示，不计入提醒记录"), -3, app.alertSound)
                if (sent) app.inform("已发送测试，请查看通知栏", Tone.SUCCESS)
                else app.inform("请检查系统通知权限和到价提醒渠道", Tone.ERROR)
            }
            "stop" -> stopService(Intent(this, MonitorService::class.java))
            "alerts" -> app.banner = "已允许通知，后台提醒需在「速览」开启监控。"
            else -> {
                if (action != "hide" && !Notices.enabled(this, Notices.status)) {
                    app.banner = "请在通知设置中开启「行情监控」。"
                    return
                }
                runCatching { startForegroundService(Intent(this, MonitorService::class.java).setAction(action)) }
                    .onFailure { app.banner = "系统未允许启动监控，请稍后重试。" }
            }
        }
    }

    private val refreshServices = Runnable {
        if (!isFinishing && !isDestroyed && app.visible) {
            app.live.refresh()
            GoldWidget.checkPin(app)
            app.updates.check(false)
        }
    }
    override fun onResume() {
        super.onResume()
        // Leave the first draw free of notification capability, widget and update checks.
        window.decorView.postOnAnimation { window.decorView.post(refreshServices) }
    }
    override fun onPause() {
        window.decorView.removeCallbacks(refreshServices)
        super.onPause()
    }
    override fun onStart() { super.onStart(); app.visible = true; app.updateSurfaces?.invoke(); app.lifecycle() }
    override fun onStop() { app.visible = false; app.updateSurfaces?.invoke(); app.lifecycle(); super.onStop() }
    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); route(intent) }
    private fun route(intent: Intent) {
        app.positioning = false
        if (intent.action == "alerts") {
            app.alertBank = Bank.entries.find { it.name == intent.getStringExtra("alertBank") }
            page = 3
        }
        if (intent.action == "chart") page = 1
        if (intent.action == "capsule") { page = 2; app.capsuleDialog = true }
        if (intent.action == "glance" || intent.action == android.service.quicksettings.TileService.ACTION_QS_TILE_PREFERENCES) page = 2
        if (intent.action == "widget") {
            page = 0
            Bank.entries.find { it.name == intent.getStringExtra("bank") }?.let { app.select(it, intent.getBooleanExtra("sell", false)) }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        route(intent)
        val reveal = !app.opened && savedInstanceState == null && intent.action == Intent.ACTION_MAIN
        app.opened = true
        val uncovered = mutableStateOf(!reveal || Build.VERSION.SDK_INT < 31)
        if (reveal && Build.VERSION.SDK_INT >= 31) {
            splashScreen.setOnExitAnimationListener { splash ->
                splash.remove()
                uncovered.value = true
            }
        }
        setContent {
            val palette = Palette(app.dark, app.redUp)
            val calibrating = app.positioning && page == 2 && app.mode == CAPSULE
            val darkStatusBar = if (calibrating) app.previewDark else app.dark
            SideEffect {
                WindowCompat.getInsetsController(window, window.decorView).apply {
                    isAppearanceLightStatusBars = !darkStatusBar
                    isAppearanceLightNavigationBars = !app.dark
                }
            }
            CompositionLocalProvider(LocalPalette provides palette) {
                BackHandler(page != 0) { page = 0 }
                Box(Modifier.fillMaxSize()) {
                    var intro by remember { mutableStateOf(reveal && android.animation.ValueAnimator.areAnimatorsEnabled()) }
                    var loadHome by remember { mutableStateOf(!intro) }
                    if (loadHome || !intro || page != 0) Home(app, page, { page = it }, ::runAction)
                    if (calibrating) PositionEditor(app, this@MainActivity)
                    if (intro && page == 0) LaunchReveal(uncovered, { loadHome = true }) { intro = false }
                    else if (intro) SideEffect { intro = false }
                }
            }
        }
    }
}

class Palette(val dark: Boolean, red: Boolean) {
    val bg = Color(if (dark) 0xff101216 else 0xfff3f5f8)
    val panel = Color(if (dark) 0xff191e25 else 0xffffffff)
    val line = Color(if (dark) 0xff2b323d else 0xffdfe5ed)
    val text = Color(if (dark) 0xfff1f3f7 else 0xff1d2738)
    val dim = Color(if (dark) 0xffa2adbe else 0xff5a6a82)
    val gold = Color(if (dark) 0xffdfba77 else 0xff956421)
    val accent = Color(if (dark) 0xffdaba7d else 0xffa1712d)
    val up = Color(if (dark) 0xffff8389 else 0xffc33445)
    val down = Color(if (dark) 0xff5ac8ae else 0xff087960)
    val rise = if (red) up else down
    val fall = if (red) down else up
    fun move(n: Double?) = if (n == null || n == 0.0) dim else if (n > 0) rise else fall
}
val LocalPalette = staticCompositionLocalOf { Palette(true, true) }
val c: Palette @Composable get() = LocalPalette.current
val shape = RoundedCornerShape(17.dp)

@Composable fun Txt(s: String, size: Int = 15, color: Color = c.text, bold: Boolean = false, mod: Modifier = Modifier) {
    BasicText(s, mod, style = TextStyle(color = color, fontSize = size.sp, lineHeight = (size * 1.32).sp,
        fontWeight = if (bold) FontWeight.SemiBold else FontWeight.Normal, fontFeatureSettings = "tnum"))
}
@Composable fun Icon(id: Int, label: String? = null, color: Color = c.dim, size: Int = 20) {
    Image(painterResource(id), label, Modifier.size(size.dp), colorFilter = ColorFilter.tint(color))
}
@Composable fun Line() = Spacer(Modifier.fillMaxWidth().height(1.dp).background(c.line))
@Composable fun Gap(h: Int = 12) = Spacer(Modifier.height(h.dp))
@Composable fun Panel(modifier: Modifier = Modifier, active: Boolean = false, body: @Composable ColumnScope.() -> Unit) {
    Column(modifier.clip(shape).background(c.panel).border(1.dp, if (active) c.gold else c.line, shape).padding(15.dp), content = body)
}
@Composable fun Across(modifier: Modifier = Modifier, body: @Composable RowScope.() -> Unit) =
    Row(modifier.fillMaxWidth(), Arrangement.SpaceBetween, Alignment.CenterVertically, content = body)
@Composable fun Action(text: String, primary: Boolean = false, mod: Modifier = Modifier, onClick: () -> Unit) {
    Box(mod.clip(RoundedCornerShape(11.dp)).background(if (primary) c.accent else c.gold.copy(.11f))
        .clickable(onClick = onClick).padding(horizontal = 13.dp, vertical = 10.dp), contentAlignment = Alignment.Center) {
        Txt(text, 14, if (primary) c.bg else c.gold, true)
    }
}
@Composable fun BankName(bank: Bank) {
    val tone = Color(bank.tint)
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(23.dp).background(tone.copy(.14f), RoundedCornerShape(7.dp)), contentAlignment = Alignment.Center) {
            Txt(if (bank == Bank.cncb) "信" else bank.title.take(1), 13, if (c.dark) tone else Color(tone.red*.65f,tone.green*.65f,tone.blue*.65f), true)
        }
        Spacer(Modifier.width(7.dp))
        Txt(bank.title, 15, bold = true)
    }
}
@Composable fun Options(labels: List<String>, chosen: Int, select: (Int) -> Unit) {
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(11.dp)).background(c.bg).padding(3.dp)) {
        labels.forEachIndexed { i, text ->
            Box(Modifier.weight(1f).clip(RoundedCornerShape(9.dp))
                .background(if (chosen == i) c.gold.copy(.15f) else Color.Transparent)
                .clickable { select(i) }.padding(vertical = 9.dp), contentAlignment = Alignment.Center) {
                Txt(text, 14, if (i == chosen) c.gold else c.dim, i == chosen)
            }
        }
    }
}
@Composable fun Bell(unread: Int) {
    Box(Modifier.size(38.dp), contentAlignment = Alignment.Center) {
        Icon(if (unread > 0) R.drawable.ic_bell_filled else R.drawable.ic_bell, "提醒中心", if (unread > 0) c.gold else c.dim, 22)
        if (unread > 0) Box(Modifier.align(Alignment.TopEnd).background(c.accent, RoundedCornerShape(9.dp))
            .defaultMinSize(17.dp,17.dp).padding(horizontal = 3.dp), contentAlignment = Alignment.Center) {
            Txt(if (unread > 99) "99+" else unread.toString(), 11, c.bg, true)
        }
    }
}

@Composable private fun Home(app: Aurum, page: Int, go: (Int) -> Unit, run: (String) -> Unit) {
    var dialog by remember { mutableStateOf("") }
    val nav = listOf("行情" to R.drawable.ic_layoutgrid, "分析" to R.drawable.ic_chartcandlestick,
        "速览" to R.drawable.ic_panelstopleft, "提醒" to R.drawable.ic_bell, "设置" to R.drawable.ic_settings2)
    Column(Modifier.fillMaxSize().background(c.bg).safeDrawingPadding()) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp).height(54.dp), verticalAlignment = Alignment.CenterVertically) {
            Image(painterResource(R.drawable.logo), null, Modifier.size(32.dp))
            Txt(" A U R U M", 17, bold = true, mod = Modifier.weight(1f))
            Box(Modifier.size(44.dp).clickable { app.manual() }, contentAlignment = Alignment.Center) { Icon(R.drawable.ic_refreshcw, "刷新", size = 18) }
            Box(Modifier.size(44.dp).clickable { app.dark = !app.dark; app.save() }, contentAlignment = Alignment.Center) {
                Icon(if (app.dark) R.drawable.ic_sun else R.drawable.ic_moon, "切换主题")
            }
            Box(Modifier.clickable { go(3) }) { Bell(app.unread) }
        }
        Box(Modifier.weight(1f).fillMaxWidth()) {
            key(page) {
                Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 14.dp),
                    horizontalAlignment = Alignment.CenterHorizontally) {
                    Column(Modifier.widthIn(max = 660.dp).fillMaxWidth()) {
                        Gap(5)
                        when (page) {
                            0, 1 -> Dashboard(app, page == 1, { dialog = it }, go)
                            2, 4 -> SettingsPage(app, page == 2, run, { dialog = it }, go)
                            else -> Alerts(app, go) { dialog = it }
                        }
                        Gap(20)
                    }
                }
            }
            FeedbackBar(app, Modifier.align(Alignment.BottomCenter))
        }
        Line()
        Row(Modifier.fillMaxWidth().background(c.panel).padding(vertical = 5.dp)) {
            nav.forEachIndexed { i, (label, icon) ->
                Column(Modifier.weight(1f).clickable { go(i) }.padding(vertical = 4.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    val color = if (page == i) c.gold else c.dim
                    Box(Modifier.size(48.dp,29.dp).background(if (i == page) color.copy(.14f) else Color.Transparent, shape),
                        contentAlignment = Alignment.Center) { Icon(icon, color = color, size = 21) }
                    Txt(label, 13, color, i == page)
                }
            }
        }
    }
    UpdateSheet(app)
    if (app.offerMonitor && !app.monitoring) MonitorOffer(app, run)
    if (app.capsuleDialog) CapsuleSettings(app)
    app.guide?.let { GuideDialog(it) { app.guide = null } }
    if (dialog.isNotEmpty()) Editor(dialog, app, run) { dialog = "" }
}
