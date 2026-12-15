package io.github.woniu101.aurum

import android.content.Intent
import androidx.core.net.toUri
import android.os.Build
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.*
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.semantics.*
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.coroutineScope

// A temporary real window, independent of monitoring and of persisted preferences.
// Removing it on pause also covers the app switcher, permission screen and lock screen.
@Composable internal fun PositionEditor(app: Aurum, activity: ComponentActivity) {
    val configuration = LocalConfiguration.current
    var draft by remember { mutableStateOf(app.capsule) }
    var problem by remember { mutableStateOf("") }
    var restricted by remember { mutableStateOf(false) }
    var showing by remember { mutableStateOf(false) }
    val window = remember { Overlay(app) { problem = "请允许 Aurum 显示在其他应用上层" } }
    val limits = window.limits(draft)
    val opt = limits?.clamp(draft) ?: draft
    val current by rememberUpdatedState(opt)
    DisposableEffect(Unit) { onDispose { app.positioning = false } }
    BackHandler { app.positioning = false }
    DisposableEffect(activity, configuration) {
        fun remove() {
            if (showing) window.remove()
            showing = false
            app.calibrating = false
            app.updateSurfaces?.invoke()
        }
        val observer = LifecycleEventObserver { _, event ->
            when (event) {
                Lifecycle.Event.ON_RESUME -> {
                    problem = ""
                    if (!Settings.canDrawOverlays(app)) problem = "允许悬浮窗权限后即可实时预览"
                    else {
                        app.calibrating = true
                        app.updateSurfaces?.invoke()
                        window.placement = current
                        runCatching { window.show() }.onSuccess { showing = true }.onFailure {
                            remove()
                            problem = "系统未能显示预览，请检查悬浮窗权限"
                        }
                    }
                }
                Lifecycle.Event.ON_PAUSE -> remove()
                else -> Unit
            }
        }
        activity.lifecycle.addObserver(observer)
        onDispose {
            activity.lifecycle.removeObserver(observer)
            remove()
        }
    }
    LaunchedEffect(opt, showing, app.quote, app.failed, app.events, configuration) {
        if (!showing) return@LaunchedEffect
        window.placement = opt
        window.render()
        withFrameNanos { }
        withFrameNanos { }
        restricted = showing && window.placementRestricted()
    }
    val info = when {
        problem.isNotEmpty() -> problem
        opt.statusFit && limits == null -> "横屏或空间不足，已回到状态栏下方"
        opt.statusFit && restricted -> "系统限制了窗口位置，请以屏幕实际显示为准"
        opt.statusFit && limits != null -> "水平 ${limits.x.first} 至 +${limits.x.last} dp · 每次 1 dp，长按加速。请避开通知图标。"
        else -> "选择顶部位置。关闭贴合后可在日常使用时拖动。"
    }
    Box(Modifier.fillMaxSize().background(Palette(app.previewDark, app.redUp).bg)
        .pointerInput(Unit) { detectTapGestures {} }.safeDrawingPadding(),
        contentAlignment = Alignment.BottomCenter) {
        Panel(Modifier.padding(12.dp).widthIn(max = 460.dp).fillMaxWidth()) {
            Across {
                Action("取消") { app.positioning = false }
                Txt("调整位置", 18, bold = true)
                Action("完成", true) {
                    app.configureCapsule(opt)
                    app.positioning = false
                    app.inform(if (app.floating) "已保存胶囊位置" else "位置已保存，开启悬浮窗后生效", Tone.SUCCESS)
                }
            }
            Gap()
            Line()
            Column(Modifier.weight(1f, false).verticalScroll(rememberScrollState())) {
                if (Build.VERSION.SDK_INT >= 30) SwitchRow("状态栏贴合 · 实验",
                    "尝试与时间对齐，空间不足时移至栏下", opt.statusFit) {
                    draft = opt.copy(statusFit = it)
                }
                if (opt.statusFit) {
                    Options(listOf("摄像头左侧", "摄像头右侧"), if (opt.statusRight) 1 else 0) {
                        draft = opt.copy(statusRight = it == 1)
                    }
                    if (limits != null) {
                        Gap(6)
                        Axis("水平", opt.shiftX, limits.x) { draft = opt.copy(shiftX = it) }
                        Axis("垂直", opt.shiftY, limits.y) { draft = opt.copy(shiftY = it) }
                    }
                } else {
                    Gap(8)
                    Options(listOf("靠左", "居中", "靠右"), if (opt.y == 0f) opt.anchor else -1) {
                        draft = opt.copy(anchor = it, y = 0f)
                    }
                }
                Gap(10)
                Txt(info, 13, if (problem.isNotEmpty() || restricted || (opt.statusFit && limits == null)) c.gold else c.dim)
                if (problem.isNotEmpty()) {
                    Gap(8)
                    Action("去设置") {
                        runCatching { activity.startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                            ("package:" + app.packageName).toUri())) }.onFailure { problem = "请在系统应用设置中允许悬浮窗" }
                    }
                }
                Gap()
                Across {
                    Action("恢复默认位置") {
                        draft = if (opt.statusFit) opt.copy(shiftX = 0, shiftY = 0) else opt.copy(anchor = 1, y = 0f)
                    }
                    Action(if (app.previewDark) "浅色背景" else "深色背景") { app.previewDark = !app.previewDark }
                }
            }
        }
    }
}

@Composable private fun Axis(label: String, value: Int, range: IntRange, change: (Int) -> Unit) {
    Across(Modifier.padding(top = 8.dp)) {
        Txt("$label  $value dp", 14, mod = Modifier.weight(1f))
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
            StepButton("−", "$label 减少 1 dp", value > range.first) { change(value - 1) }
            Action("归零") { change(0) }
            StepButton("＋", "$label 增加 1 dp", value < range.last) { change(value + 1) }
        }
    }
}

@Composable private fun StepButton(symbol: String, label: String, enabled: Boolean, step: () -> Unit) {
    val latest by rememberUpdatedState(step)
    Box(Modifier.size(46.dp).clip(RoundedCornerShape(11.dp)).background(if (enabled) c.gold.copy(.11f) else c.bg)
        .semantics {
            role = Role.Button
            contentDescription = label
            if (enabled) onClick { latest(); true } else disabled()
        }
        .pointerInput(enabled) {
            if (enabled) detectTapGestures(onPress = {
                coroutineScope {
                    var repeated = false
                    val repeat = launch {
                        delay(380)
                        var count = 0
                        while (true) {
                            repeated = true
                            latest()
                            delay(if (++count < 7) 105L else 55L)
                        }
                    }
                    val tapped = tryAwaitRelease()
                    repeat.cancel()
                    if (tapped && !repeated) latest()
                }
            })
        }, contentAlignment = Alignment.Center) {
        Txt(symbol, 20, if (enabled) c.gold else c.dim.copy(.45f), true)
    }
}
