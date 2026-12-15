package io.github.woniu101.aurum

import android.content.Intent
import android.provider.Settings
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog

private enum class Detail { WIDGET, TILE, LIVE }

@Composable internal fun GlancePage(app: Aurum, run: (String) -> Unit, open: (String) -> Unit) {
    var detail by remember { mutableStateOf<Detail?>(null) }
    var diagnostic by remember { mutableStateOf(false) }
    val native = app.live.capabilities.standardAvailable
    Panel(Modifier.fillMaxWidth()) {
        SwitchRow("桌面悬浮窗", "", app.floating) { run(if (it) "overlay" else "hide") }
        Box(Modifier.fillMaxWidth().heightIn(min = 76.dp).clip(RoundedCornerShape(13.dp))
            .background(c.bg).padding(vertical = 10.dp), contentAlignment = Alignment.Center) {
            val previewState = listOf(app.quote, app.bank, app.sell, app.dark, app.redUp, app.rules,
                app.events, app.locked, app.intraday, app.intradayRef, app.stamp, app.failed, app.mode, app.capsule)
            androidx.compose.ui.viewinterop.AndroidView(
                factory = { Overlay(app, preview = true) {} },
                modifier = Modifier.size(app.peekWidth().dp, app.peekHeight().dp),
                update = { it.tag = previewState; it.invalidate() }
            )
        }
        Gap()
        Options(modes, app.mode, app::changeMode)
        if (app.mode == CAPSULE) {
            Gap()
            Across {
                Action("胶囊设置", mod = Modifier.weight(1f)) { app.capsuleDialog = true }
                Spacer(Modifier.width(9.dp))
                Action("调整位置", mod = Modifier.weight(1f)) { app.positionCapsule() }
            }
            Gap(9)
            val opt = app.capsule
            val location = if (opt.statusFit) {
                if (opt.statusRight) "摄像头右侧" else "摄像头左侧"
            } else if (opt.passthrough) "触摸穿透" else "轻触展开走势"
            Txt(opt.style.title + " · " + listOf("黑金", "浅色", "跟随应用")[opt.tone] + " · " + location, 13, c.dim)
            Gap()
            Across {
                Txt("显示报价", 15)
                Box(Modifier.widthIn(max = 170.dp)) {
                    Options(listOf("买入价", "卖出价"), if (app.sell) 1 else 0) {
                        if (app.sell != (it == 1)) app.select(redemption = it == 1)
                    }
                }
            }
        } else {
            Gap(10)
            Txt(when (app.mode) {
                0 -> "仅显示买入价，轻触切换模式。"
                3 -> "长按滑动查价，点右下角查看完整走势。"
                else -> "轻触切换模式，拖动可贴边。"
            }, 13, c.dim)
        }
        Gap()
        Line()
        SwitchRow("应用内隐藏", when {
            app.hideWithChip && app.live.promoted && app.floating -> "当前由系统数字胶囊显示"
            app.hideInApp && app.floating -> "已开启悬浮窗，离开 Aurum 后显示"
            else -> "在桌面和其他应用中查看金价"
        }, app.hideInApp) { app.hideInApp = it; app.save() }
        if (native && app.live.active) {
            Line()
            SwitchRow("系统胶囊生效时隐藏", "避免同时显示两份报价", app.hideWithChip) {
                app.hideWithChip = it
                app.save()
            }
        }
    }
    Gap()
    MonitorPanel(app, run)
    Gap(20)
    Txt("更多显示方式", 17, bold = true)
    Gap(10)
    Panel(Modifier.fillMaxWidth()) {
        fun toggle(item: Detail) { detail = if (detail == item) null else item }
        DetailRow(R.drawable.ic_layoutgrid, "桌面小组件", "放在手机桌面查看金价",
            if (app.widgetIds.isEmpty()) "添加" else "管理 · ${app.widgetIds.size}", detail == Detail.WIDGET) { toggle(Detail.WIDGET) }
        if (detail == Detail.WIDGET) WidgetPanel(app)
        Line()
        DetailRow(R.drawable.ic_chartcandlestick, "控制中心快捷开关", "下拉控制中心，开关悬浮窗", if (app.tileAdded) "已添加" else "添加", detail == Detail.TILE) {
            toggle(Detail.TILE)
        }
        if (detail == Detail.TILE) TilePanel(app)
        Line()
        DetailRow(R.drawable.ic_chip_aurum, "系统数字胶囊", "由系统在状态栏显示报价",
            when { !native -> "暂不支持"; app.live.active -> "已开启"; else -> "设置" }, detail == Detail.LIVE) {
            app.live.refresh()
            if (app.live.capabilities.standardAvailable) toggle(Detail.LIVE) else diagnostic = true
        }
    }
    if (detail == Detail.LIVE && native) {
        Gap()
        LivePanel(app, run, open)
    }
    if (diagnostic) CapabilityDialog(app, useCapsule = {
        diagnostic = false
        if (app.mode != CAPSULE) app.changeMode(CAPSULE)
        if (app.floating) app.positionCapsule() else run("overlay")
    }) { diagnostic = false }
}

@Composable private fun MonitorPanel(app: Aurum, run: (String) -> Unit) {
    val context = LocalContext.current
    var lock by remember { mutableStateOf(false) }
    var rates by remember { mutableStateOf(false) }
    var confirm by remember { mutableStateOf(false) }
    val labels = listOf("隐藏金额", "显示报价", "不显示")
    Panel(Modifier.fillMaxWidth()) {
        SwitchRow("后台监控", if (app.floating) "关闭悬浮窗后仍会继续监控" else "离开应用后继续检查价格提醒", app.monitoring) {
            if (!it && (app.floating || app.live.active)) confirm = true else run(if (it) "monitor" else "stop")
        }
        Line()
        Setting("锁屏通知", labels[app.lockMode]) { lock = !lock }
        if (lock) {
            Options(labels, app.lockMode) {
                app.lockMode = it
                if (app.privateLock) Notices.clearAlerts(app)
                app.save()
            }
            Gap(8)
            Txt("适用于行情和到价提醒，实际显示受系统设置影响。", 13, c.dim)
            Gap()
        }
        Line()
        Setting("刷新策略", "自动调节") { rates = !rates }
        if (rates) {
            Txt("常规监控约每 15 秒刷新。胶囊亮屏时按设置加快刷新，锁屏、旧报价或网络异常时自动降频。", 13, c.dim)
            Gap()
        }
        Line()
        Setting("行情通知", "系统设置") {
            runCatching {
                context.startActivity(Intent(Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS)
                    .putExtra(Settings.EXTRA_APP_PACKAGE, app.packageName)
                    .putExtra(Settings.EXTRA_CHANNEL_ID, Notices.status))
            }.onFailure { app.inform("请在系统设置中查看 Aurum 通知权限", Tone.ERROR) }
        }
    }
    if (confirm) Dialog(onDismissRequest = { confirm = false }) {
        Panel {
            Txt("停止后台监控？", 19, bold = true)
            Gap()
            Txt("悬浮窗和状态栏金价会同时关闭。离开应用后将暂停检查提醒。", 14, c.dim)
            Gap(16)
            Across {
                Action("取消") { confirm = false }
                Action("停止监控", true) { confirm = false; run("stop") }
            }
        }
    }
}

@Composable private fun DetailRow(icon: Int, name: String, hint: String, state: String, expanded: Boolean, toggle: () -> Unit) {
    Across(Modifier.clickable(onClick = toggle).padding(vertical = 14.dp)) {
        Icon(icon, color = c.gold, size = 19)
        Column(Modifier.weight(1f).padding(horizontal = 10.dp)) {
            Txt(name, 15, bold = true)
            Gap(3)
            Txt(hint, 12, c.dim)
        }
        Txt(if (expanded) "收起" else state, 13, c.gold)
        Icon(if (expanded) R.drawable.ic_chevrondown else R.drawable.ic_chevronright, size = 16)
    }
}

@Composable private fun WidgetPanel(app: Aurum) {
    Panel(Modifier.fillMaxWidth()) {
        Across {
            BankName(app.bank)
            Txt("桌面预览", 12, c.dim)
        }
        Gap(12)
        Row {
            listOf(false,true).forEach { sell ->
                Column(Modifier.weight(1f)) {
                    Txt(sideName(sell), 12, c.dim)
                    Txt(money(app.quote?.price(sell)), 22, if (sell) c.dim else c.text, true)
                }
            }
        }
    }
    Gap(8)
    Txt("单价组件增高后显示对应走势。拉宽看双价和买入走势。点银行名切换，点价格打开行情。", 13, c.dim)
    Gap()
    Across {
        Action("添加到桌面", true) { GoldWidget.pin(app) }
        Action("添加教程") { app.guide = Guide.WIDGET }
    }
    app.widgetIds.forEachIndexed { index, id -> key(id) { WidgetOptions(app, id, index+1) } }
    Gap()
}

@Composable private fun TilePanel(app: Aurum) {
    val context = LocalContext.current
    Row(Modifier.fillMaxWidth().background(c.bg, shape).padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
        Icon(R.drawable.ic_chartcandlestick, color = c.gold, size = 24)
        Column(Modifier.weight(1f).padding(start = 12.dp)) {
            Txt("金价速览", 15, bold = true)
            val sell = app.mode != 0 && app.sell
            Txt(if (app.passActive) "点按恢复触控" else app.bank.title.take(2) + " · " + sideName(sell) + " " +
                money(app.quote?.price(sell)), 13, c.dim)
        }
        Txt("开关示意", 12, c.dim)
    }
    Gap(9)
    Txt("在控制中心点按「金价速览」开关悬浮窗，长按回到本页。触摸穿透时首次点按恢复触控。", 13, c.dim)
    Gap()
    Across {
        if (app.tileAdded) Txt("已添加到控制中心", 14, c.down)
        else Action("添加快捷开关", true) { context.tileRequest(app) }
        Action("使用说明") { app.guide = Guide.TILE }
    }
    Gap()
}
