package io.github.woniu101.aurum

import androidx.compose.foundation.*
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.ui.semantics.Role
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

import kotlinx.coroutines.*
import android.content.Intent
import android.provider.Settings
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.window.Dialog

val modes = listOf("极简", "简洁", "双价", "走势", "胶囊")

@Composable fun SettingsPage(app: Aurum, glance: Boolean, run: (String) -> Unit, open: (String) -> Unit, go: (Int) -> Unit) {
    val context = LocalContext.current
    Txt(if (glance) "金价速览" else "偏好设置", 24, bold = true)
    Gap(16)
    if (glance) {
        GlancePage(app, run, open)
    } else {
        DeskControl(app)
        Gap()
        Panel(Modifier.fillMaxWidth()) {
            SectionTitle("外观与显示", R.drawable.ic_settings2)
            Across {
                Txt("显示主题", 16)
                Box(Modifier.width(163.dp)) {
                    Options(listOf("浅色", "深色"), if (app.dark) 1 else 0) { app.dark = it == 1; app.save() }
                }
            }
            Gap()
            Line()
            SwitchRow("红涨绿跌", "关闭后使用绿涨红跌", app.redUp) { app.redUp = it; app.save() }
            Line()
            Setting("默认关注银行", app.bank.title) { open("banks") }
            Line()
            Gap(13)
            Across {
                Txt("报价方向", 16)
                Box(Modifier.width(163.dp)) {
                    Options(listOf("买入价", "卖出价"), if (app.sell) 1 else 0) { app.select(redemption = it == 1) }
                }
            }
        }
        Gap()
        Panel(Modifier.fillMaxWidth()) {
            SectionTitle("采集与提醒", R.drawable.ic_bell)
            SourceControls(app)
            Gap()
            Line()
            Gap()
            Txt("行情采集间隔", 16)
            Gap(10)
            val seconds = listOf(1, 2, 5, 10, 30)
            Options(seconds.map { "$it 秒" }, seconds.indexOf(app.interval)) { app.interval = seconds[it]; app.save(); app.reschedule() }
            Gap(9)
            Txt("前台按此间隔刷新关注和提醒银行。其他银行至少间隔 10 秒，行情过旧或连接失败时自动降频。", 13, c.dim)
            Gap()
            Line()
            SwitchRow("静默模式", "仅保留触发记录，不发送通知或切换胶囊图标", app.silent) { app.silent = it; app.save() }
            Line()
            SwitchRow("到价提示音", "同时受每条规则和系统通知渠道控制", app.alertSound) { app.alertSound = it; app.save() }
            Line()
            SwitchRow("夜间免打扰", "每天 22:00 至次日 08:00 仅记录", app.quietStart >= 0) {
                app.quietStart = if (it) 22 else -1
                app.save()
            }
            Line()
            Setting("通知权限", "系统设置") {
                context.startActivity(Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, app.packageName))
            }
            Line()
            Gap()
            Across {
                Column(Modifier.weight(1f)) {
                    Txt("通知测试", 16)
                    Gap(4)
                    Txt("仅测试显示，不计入提醒记录", 13, c.dim)
                }
                Action("发送测试") { run("test") }
            }
        }
        Gap()
        Panel(Modifier.fillMaxWidth()) {
            SectionTitle("桌面显示", R.drawable.ic_panelstopleft)
            Across {
                Txt("金价速览", 16)
                Action("速览设置") { go(2) }
            }
            Gap(7)
            Txt("悬浮窗、小组件、快捷设置与锁屏通知", 13, c.dim)
        }
        Gap()
        Panel(Modifier.fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Image(painterResource(R.drawable.logo), null, Modifier.size(38.dp))
                Spacer(Modifier.width(10.dp))
                Column {
                    Txt("Aurum", 21, bold = true)
                    Txt("积存金工作台 · Android " + BuildConfig.VERSION_NAME, 13, c.dim)
                }
            }
            Gap()
            Txt("京东公开报价，仅供参考。偏好与提醒记录保存在本机，无需登录银行账户。", 14, c.dim)
        }
        Gap(14)
        UpdateSettings(app)
    }
}

@Composable private fun SectionTitle(label: String, icon: Int) {
    Across {
        Txt(label, 18, bold = true)
        Icon(icon, size = 18)
    }
    Gap(16)
}

@Composable internal fun SwitchRow(label: String, hint: String, checked: Boolean, toggle: (Boolean) -> Unit) {
    Across(Modifier.toggleable(checked, role = androidx.compose.ui.semantics.Role.Switch, onValueChange = toggle).padding(vertical = 14.dp)) {
        Column(Modifier.weight(1f).padding(end = 12.dp)) {
            Txt(label, 16, bold = hint.isEmpty())
            if (hint.isNotEmpty()) {
                Gap(4)
                Txt(hint, 13, c.dim)
            }
        }
        Box(Modifier.size(42.dp,24.dp).background(if (checked) c.accent else c.line, RoundedCornerShape(12.dp)).padding(3.dp),
            contentAlignment = if (checked) Alignment.CenterEnd else Alignment.CenterStart) {
            Box(Modifier.size(18.dp).background(if (checked) c.bg else c.dim, RoundedCornerShape(9.dp)))
        }
    }
}

@Composable private fun ChipPreview(content: ChipContent) {
    Row(Modifier.background(c.text, RoundedCornerShape(50)).padding(horizontal = 10.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically) {
        val direction = when (content.icon) {
            ChipIcon.UP -> "上涨"
            ChipIcon.DOWN -> "下跌"
            ChipIcon.FLAT -> "持平"
            else -> null
        }
        Icon(content.icon.drawable, direction, c.panel, 16)
        Spacer(Modifier.width(4.dp))
        Txt(content.text, 15, c.panel, true)
    }
}

@Composable private fun ChipStyles(app: Aurum) {
    val watch = app.live
    val q = app.quote
    val failed = app.bank in app.failed
    val at = app.stamp
    val sell = app.sell
    val waiting = watch.style.content(q, sell, failed, at) == null
    Across {
        Txt("胶囊样式", 16, bold = true)
        Txt(if (waiting) "示例数据" else "相对昨收", 13, c.dim)
    }
    Column(Modifier.selectableGroup()) {
        ChipStyle.entries.chunked(2).forEach { pair ->
            Gap(9)
            Row(Modifier.fillMaxWidth().height(IntrinsicSize.Min), horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                pair.forEach { style ->
                    val selected = style == watch.style
                    val tile = RoundedCornerShape(12.dp)
                    val preview = style.content(q, sell, failed, at) ?: ChipContent(when (style) {
                        ChipStyle.BRAND -> ChipIcon.BRAND
                        ChipStyle.CHART -> ChipIcon.CHART
                        else -> ChipIcon.UP
                    }, if (style == ChipStyle.PERCENT) "0.73%" else "785.20")
                    Column(Modifier.weight(1f).fillMaxHeight().clip(tile)
                        .background(if (selected) c.gold.copy(.09f) else c.bg)
                        .border(1.dp, if (selected) c.gold else c.line, tile)
                        .selectable(selected, role = Role.RadioButton) { watch.chooseStyle(style) }
                        .padding(vertical = 11.dp), horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.Center) {
                        ChipPreview(preview)
                        Gap(6)
                        Txt(style.label, 14, if (selected) c.gold else c.dim, selected)
                    }
                }
            }
        }
    }
    Gap(9)
    Txt(if (waiting) "正在等待有效报价。示例仅供预览，状态栏暂不显示数值。"
        else "箭头表示相对昨收的涨跌，胶囊配色和显示空间由系统决定。", 13, c.dim)
}

@Composable private fun WatchDuration(watch: LiveWatch) {
    var editing by remember { mutableStateOf(false) }
    var input by remember { mutableStateOf("") }
    val presets = listOf(CONTINUOUS, 30, 60)
    val custom = watch.minutes !in presets
    Across {
        Txt("显示时长", 16, bold = true)
        if (watch.active) {
            val remaining by produceState(watch.remainingMinutes(), watch.minutes) {
                while (watch.minutes > 0) {
                    value = watch.remainingMinutes()
                    delay(1000)
                }
                value = null
            }
            Txt(remaining?.let { "剩余约 $it 分钟" } ?: "显示中", 13, c.gold)
        }
    }
    Gap(9)
    Options(listOf("持续显示", "30 分钟", "1 小时", if (custom) "${watch.minutes} 分钟" else "自定义"),
        if (custom) 3 else presets.indexOf(watch.minutes)) {
        if (it == 3) {
            input = if (custom) watch.minutes.toString() else ""
            editing = true
        } else watch.chooseMinutes(presets[it])
    }
    Gap(8)
    Txt(if (watch.minutes == CONTINUOUS) "直到手动关闭或系统停止监控。应用退出后不会自动开启。"
        else "修改时长后重新计时。到时关闭胶囊，保留原先开启的监控。", 13, c.dim)
    if (editing) Dialog(onDismissRequest = { editing = false }) {
        Panel(Modifier.fillMaxWidth()) {
            Txt("自定义显示时长", 18, bold = true)
            Gap(8)
            Txt("输入 1 至 $MAX_WATCH_MINUTES 分钟", 14, c.dim)
            Gap()
            BasicTextField(input, { text -> if (text.length <= 3 && text.all { it in '0'..'9' }) input = text },
                Modifier.fillMaxWidth().background(c.bg, RoundedCornerShape(10.dp)).padding(13.dp),
                singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                textStyle = TextStyle(color = c.text, fontSize = 19.sp), cursorBrush = SolidColor(c.gold))
            Gap()
            Across {
                Action("取消") { editing = false }
                val minutes = input.toIntOrNull() ?: 0
                if (minutes in 1..MAX_WATCH_MINUTES) Action("确定", true) {
                    watch.chooseMinutes(minutes)
                    editing = false
                } else Txt("请输入有效时长", 14, c.dim)
            }
        }
    }
}

@Composable internal fun LivePanel(app: Aurum, run: (String) -> Unit, open: (String) -> Unit) {
    val context = LocalContext.current
    val watch = app.live
    val cap = watch.capabilities
    val active = watch.active
    var diagnostic by remember { mutableStateOf(false) }
    if (diagnostic) CapabilityDialog(app) { diagnostic = false }
    Panel(Modifier.fillMaxWidth()) {
        Across {
            Txt("系统数字胶囊", 17, bold = true)
            Action("兼容性检测") { watch.refresh(); diagnostic = true }
        }
        Gap()
        if (cap.standardAvailable) {
            val choices = cap.options
            Options(choices.map { it.label }, choices.indexOf(watch.preference)) {
                watch.chooseRoute(choices[it])
            }
            Gap(6)
        }
        val hint = cap.reason(watch.preference)
        if (active || watch.allowed()) {
            SwitchRow("系统数字胶囊",
                if (active) watch.status.ifEmpty { "正在连接行情" } else hint, active) {
                if (it) run("live") else watch.end()
            }
            Line()
        } else {
            Gap(4)
            Txt(hint, 14, c.dim)
        }
        if (!watch.allowed() || watch.denied) {
            if (!cap.canNotify || (cap.standardAvailable && watch.preference != LiveRoute.NORMAL && !cap.standardReady)) {
                val needsPromotion = cap.canNotify && cap.promotion != true && cap.standardAvailable
                Setting(if (needsPromotion) "实时活动权限" else "行情通知", "系统设置") {
                    val fallback = Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, app.packageName)
                    val target = when {
                        needsPromotion && android.os.Build.VERSION.SDK_INT >= 36 ->
                            Intent(Settings.ACTION_APP_NOTIFICATION_PROMOTION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, app.packageName)
                        cap.notifications -> Intent(Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS)
                            .putExtra(Settings.EXTRA_APP_PACKAGE, app.packageName).putExtra(Settings.EXTRA_CHANNEL_ID, Notices.status)
                        else -> fallback
                    }
                    runCatching { context.startActivity(target) }.recoverCatching { context.startActivity(fallback) }
                        .onFailure { app.banner = "请在系统设置中查看 Aurum 的通知权限" }
                }
            }
            Gap(12)
            if (app.capsuleActive) {
                Txt(if (app.hideInApp) "胶囊悬浮窗已开启，离开应用后显示" else "胶囊悬浮窗已开启", 14, c.gold)
            } else {
                Action("使用胶囊悬浮窗") {
                    app.changeMode(CAPSULE)
                    if (!app.floating) run("overlay")
                }
            }
            if (!watch.allowed()) return@Panel
        }
        Setting("关注银行", app.bank.title) { open("banks") }
        Options(listOf("买入价", "卖出价"), if (app.sell) 1 else 0) {
            if (app.sell != (it == 1)) app.select(redemption = it == 1)
        }
        Gap(16)
        ChipStyles(app)
        Gap(16)
        Line()
        Gap(14)
        WatchDuration(watch)
        Gap(16)
        Txt("亮屏刷新间隔", 16, bold = true)
        Gap(9)
        Options(watchIntervals.map { "$it 秒" }, watchIntervals.indexOf(watch.seconds)) {
            watch.chooseSeconds(watchIntervals[it])
        }
        Gap(8)
        Txt("切到其他应用后，仅关注银行按此间隔查询。实际更新时间以来源为准。", 13, c.dim)
        SwitchRow("到价时显示铃铛", "价格模式下，同银行同方向到价时显示 10 秒。涨跌幅模式保留方向", app.chipBell) { app.chipBell = it; app.save() }
        Line()
        SwitchRow("锁屏自动节能", "锁屏后约每 30 秒查询，提醒银行约 15 秒。解锁立即刷新。", watch.savePower, watch::setSaving)
        Line()
        Gap()
        Across {
            Txt("下拉快捷开关", 15)
            Action("添加快捷开关") { context.tileRequest(app, true) }
        }
    }
}

@Composable internal fun Setting(title: String, value: String, onClick: () -> Unit) {
    Across(Modifier.clickable(onClick = onClick).padding(vertical = 16.dp)) {
        Txt(title, 16)
        Row(verticalAlignment = Alignment.CenterVertically) {
            Txt(value, 15, c.gold)
            Icon(R.drawable.ic_chevronright, size = 16)
        }
    }
}

@Composable fun MonitorOffer(app: Aurum, run: (String) -> Unit) {
    Dialog(onDismissRequest = { app.offerMonitor = false }) {
        Panel {
            SectionTitle("价格提醒已保存", R.drawable.ic_bell)
            Txt("离开应用后继续检查价格，需要开启后台监控。运行期间会显示行情通知。", 15, c.dim)
            Gap(16)
            Across {
                Action("仅应用内") { app.offerMonitor = false }
                Action("开启后台监控", true) { app.offerMonitor = false; run("monitor") }
            }
        }
    }
}

@Composable fun Alerts(app: Aurum, go: (Int) -> Unit, edit: (String) -> Unit) {
    var unreadOnly by remember { mutableStateOf(false) }
    var clearing by remember { mutableStateOf(false) }
    val filter = app.alertBank
    val records = app.events.filter { filter == null || it.bank == filter }
    val unread = records.count { !it.read }
    val subject = filter?.title ?: "全部"
    if (clearing) Dialog(onDismissRequest = { clearing = false }) {
        Panel {
            Txt("清空${subject}提醒记录？", 18, bold = true)
            Gap()
            Txt("保留规则和当前监控状态。记录删除后无法恢复。", 14, c.dim)
            Gap()
            Across {
                Action("取消") { clearing = false }
                Action("清空记录", true) { app.markEvents(records, true); clearing = false }
            }
        }
    }
    Across {
        Txt("提醒中心", 24, bold = true)
        Action("＋ 添加提醒", true) { edit("rule") }
    }
    Gap()
    val scope = if (app.monitoring) "后台监控中" else "仅应用内监控"
    Txt(scope + when {
        app.muted() -> " · 静默，仅记录"
        !Notices.allowed(app) -> " · 未授权通知，仅记录"
        else -> " · 仅有效报价参与判断"
    }, 14, c.dim)
    if (!app.monitoring) Setting("后台监控", "前往速览") { go(2) }
    Gap()
    if (filter != null) Setting(filter.title,"查看全部") { app.alertBank = null }
    val selectedRules = app.rules.filter { filter == null || it.bank == filter }
    if (selectedRules.isEmpty()) Panel(Modifier.fillMaxWidth()) {
        Txt("还没有价格提醒", 17, bold = true)
        Gap()
        Txt("选择银行、买入或卖出方向，再设定目标价格。", 14, c.dim)
    }
    selectedRules.forEach { r ->
        Panel(Modifier.fillMaxWidth()) {
            Across {
                BankName(r.bank)
                Txt(r.state(app.quotes[r.bank], app.stamp, r.bank in app.failed), 14, c.gold)
            }
            Gap()
            Txt(r.condition, 23, c.gold, true)
            val q = app.quotes[r.bank]
            Txt("${if (q?.fresh(app.stamp) == true && r.bank !in app.failed) "当前" else "最近报价"}  ${money(q?.price(r.sell))} 元/克  ·  ${if (r.repeat) "重复提醒" else "仅一次"}", 14, c.dim)
            Gap(6)
            val price = q?.price(r.sell)
            val distance = if (price == null || !q.fresh(app.stamp) || r.bank in app.failed) "等待报价"
                else if (r.reached(price)) "已满足目标" else "距目标 ${money(kotlin.math.abs(price - r.target))} 元/克"
            Txt(distance + if (r.notify) "  ·  通知" else "  ·  仅记录", 14, c.dim)
            Gap()
            Across {
                Action("编辑") { edit("rule:${r.id}") }
                Action("删除") { app.rules = app.rules - r; app.saveAlerts() }
                Action(if (r.enabled) "暂停" else "启用") {
                    app.rules = app.rules.map { if (it.id == r.id) it.copy(enabled = !it.enabled, armed = true, last = 0, fired = 0) else it }
                    app.saveAlerts()
                    app.manual()
                }
            }
        }
        Gap()
    }
    Gap()
    Across {
        Txt("最近提醒", 19, bold = true)
        if (unread > 0) Action(if (filter == null) "全部已读" else "该行已读") { app.markEvents(records) }
    }
    Gap()
    Options(listOf("全部 ${records.size}", "未读 $unread"), if (unreadOnly) 1 else 0) { unreadOnly = it == 1 }
    Gap()
    val visible = records.filter { !unreadOnly || !it.read }
    if (visible.isEmpty()) Txt(if (unreadOnly) "没有未读提醒" else "暂无触发记录", 15, c.dim)
    visible.forEach { event ->
        Panel(Modifier.fillMaxWidth().clickable {
            app.markEvents(listOf(event))
            app.select(event.bank, event.sell)
            go(0)
        }) {
            Across {
                Icon(if (event.read) R.drawable.ic_bell else R.drawable.ic_bell_filled, color = c.gold)
                Txt(event.bank.title + "已到价", 16, bold = true)
                Txt(clock(event.time,"MM/dd HH:mm"), 13, c.dim)
            }
            Gap(6)
            Txt(event.text, 14, c.dim)
            Gap(6)
            Txt(event.delivery + if (event.sourceTime > 0) " · 报价 ${clock(event.sourceTime)}" else "", 13, c.dim)
            Gap()
            Across {
                Action("删除") { app.markEvents(listOf(event), true) }
                if (!event.read) Action("标为已读") { app.markEvents(listOf(event)) }
            }
        }
        Gap()
    }
    if (records.isNotEmpty()) Action(if (filter == null) "清空记录" else "清空该行记录") { clearing = true }
}

@Composable fun Editor(type: String, app: Aurum, run: (String) -> Unit, close: () -> Unit) {
    val old = app.rules.find { type == "rule:${it.id}" }
    var bank by remember { mutableStateOf(old?.bank ?: (if (type == "rule") app.alertBank else null) ?: app.bank) }
    var sell by remember { mutableStateOf(old?.sell ?: app.sell) }
    var above by remember { mutableStateOf(old?.above ?: false) }
    var repeat by remember { mutableStateOf(old?.repeat ?: false) }
    var immediate by remember { mutableStateOf(old?.immediate ?: true) }
    var notify by remember { mutableStateOf(old?.notify ?: true) }
    var sound by remember { mutableStateOf(old?.sound ?: true) }
    var value by remember { mutableStateOf(old?.let { money(it.target) } ?: "") }
    Dialog(onDismissRequest = close) {
        Column(Modifier.clip(shape).background(c.panel).verticalScroll(rememberScrollState()).padding(17.dp)) {
            Across {
                Txt(if (type == "banks") "关注银行" else if (old != null) "编辑价格提醒" else "添加价格提醒", 20, bold = true)
                Box(Modifier.size(36.dp).clickable { close() }, contentAlignment = Alignment.Center) { Icon(R.drawable.ic_x, "关闭") }
            }
            Gap()
            Bank.entries.chunked(2).forEach { pair ->
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    pair.forEach { b ->
                        Box(Modifier.weight(1f).background(if (bank == b) c.gold.copy(.16f) else c.bg, RoundedCornerShape(10.dp))
                            .clickable { bank = b; value = ""; if (type == "banks") { app.select(b); close() } }
                            .padding(vertical = 12.dp), contentAlignment = Alignment.Center) { BankName(b) }
                    }
                }
                Gap(8)
            }
            if (type == "rule" || old != null) {
                Options(listOf("买入价", "卖出价"), if (sell) 1 else 0) { sell = it == 1; value = "" }
                Gap()
                Options(listOf("低于或等于", "高于或等于"), if (above) 1 else 0) { above = it == 1 }
                Gap()
                Txt("目标价（元/克） · 最近 ${money(app.quotes[bank]?.price(sell))}", 14, c.dim)
                Gap(7)
                BasicTextField(value, { if (it.matches(Regex("[0-9]{0,7}([.][0-9]{0,2})?"))) value = it },
                    Modifier.fillMaxWidth().background(c.bg, shape).padding(14.dp),
                    singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    textStyle = TextStyle(color = c.text, fontSize = 25.sp), cursorBrush = SolidColor(c.gold),
                    decorationBox = { body -> if (value.isEmpty()) Txt("输入目标价", 17, c.dim); body() })
                Gap()
                Options(listOf("仅一次", "重复提醒"), if (repeat) 1 else 0) { repeat = it == 1 }
                Gap()
                SwitchRow("已满足时立即提醒", "关闭后需先离开目标区间再进入", immediate) { immediate = it }
                SwitchRow("到价通知", "关闭后仅保留记录", notify) { notify = it }
                if (notify) SwitchRow("提示音", "受全局提示音和静默设置控制", sound) { sound = it }
                if (repeat) Txt("离开区间后再次到价触发，60 秒内不重复通知。", 13, c.dim)
                Gap()
                val target = value.toDoubleOrNull()
                if (target != null && target > 0 && target <= 100_000) {
                    Action("保存提醒", true, Modifier.fillMaxWidth()) {
                        if (old == null && app.rules.size >= 200) {
                            app.banner = "最多支持 200 条提醒"
                            close()
                            return@Action
                        }
                        val first = app.rules.none { it.enabled }
                        val next = Rule(now(), bank, sell, above, target, repeat, immediate = immediate, notify = notify, sound = sound)
                        app.alertBank = null
                        app.rules = if (old == null) app.rules + next else app.rules.map { if (it.id == old.id) it.edited(next) else it }
                        app.saveAlerts()
                        close()
                        app.inform("已保存 · ${bank.title} ${next.condition}", Tone.SUCCESS)
                        if (first && !app.monitoring && old == null) app.offerMonitor = true
                        else if (notify && !Notices.allowed(app)) run("alerts")
                        app.manual()
                    }
                } else Txt("请输入 0.01 至 100000 元", 14, c.gold)
            }
        }
    }
}

@Composable internal fun WidgetOptions(app: Aurum, id: Int, number: Int) {
    var bank by remember { mutableStateOf(GoldWidget.selected(app, id)) }
    DisposableEffect(app, id) {
        val listener = android.content.SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
            if (key == "widget$id") bank = GoldWidget.selected(app, id)
        }
        app.prefs.registerOnSharedPreferenceChangeListener(listener)
        onDispose { app.prefs.unregisterOnSharedPreferenceChangeListener(listener) }
    }
    Gap()
    Line()
    Setting("组件 $number · 银行", bank.title) {
        bank = Bank.entries[(bank.ordinal + 1) % Bank.entries.size]
        app.prefs.edit().putString("widget$id", bank.name).apply()
        GoldWidget.drawAll(app)
        GoldWidget.reload(app, id)
    }
    @Composable fun choice(label: String, key: String, labels: List<String>, values: List<Int> = labels.indices.toList()) {
        var value by remember { mutableIntStateOf(app.prefs.getInt(key, values.first())) }
        Txt(label, 14, c.dim)
        Gap(6)
        Options(labels, values.indexOf(value)) {
            value = values[it]
            app.prefs.edit().putInt(key, value).apply()
            GoldWidget.drawAll(app)
            if (key == "side$id") GoldWidget.reload(app, id)
        }
        Gap(9)
    }
    choice("窄版报价", "side$id", listOf("买入价", "卖出价"))
    choice("背景主题", "theme$id", listOf("跟随系统", "浅色", "深色"))
    choice("背景不透明度", "opacity$id", listOf("100%", "85%", "70%"), listOf(100, 85, 70))
}

@Composable private fun SourceControls(app: Aurum) {
    val scope = rememberCoroutineScope()
    var mode by remember(app.source) { mutableStateOf(app.source.mode) }
    var url by remember(app.source) { mutableStateOf(app.source.url) }
    var report by remember { mutableStateOf("") }
    var testing by remember { mutableStateOf(false) }
    val route = if (app.endpoint.isEmpty()) "本机直连" else if (app.source.mode == FetchMode.AUTO) "备用服务" else "自定义服务"
    val status = when {
        app.bank in app.failed -> "暂不可用"
        app.quote == null -> "连接中"
        !app.quote!!.fresh(app.stamp) -> "旧报价"
        else -> "已连接"
    }
    Txt("数据获取方式", 16)
    Gap(10)
    Options(FetchMode.entries.map { it.title }, mode.ordinal) {
        if (!testing) { mode = FetchMode.entries[it]; report = "" }
    }
    Gap(8)
    Txt(when(mode) {
        FetchMode.DIRECT -> "使用本机网络获取京东公开行情。"
        FetchMode.SERVICE -> "报价、分时与历史行情都由指定服务提供。"
        FetchMode.AUTO -> "关注银行连续 3 次网络故障后启用备用服务，直连稳定后自动恢复。"
    }, 13, c.dim)
    if (mode != FetchMode.DIRECT) {
        Gap()
        Txt(if (mode == FetchMode.AUTO) "备用服务根地址" else "行情服务根地址", 14)
        Gap(6)
        BasicTextField(url, { url = it; report = "" },
            Modifier.fillMaxWidth().background(c.bg, RoundedCornerShape(9.dp)).padding(12.dp),
            enabled = !testing, singleLine = true, textStyle = TextStyle(color=c.text, fontSize=15.sp),
            keyboardOptions = KeyboardOptions(keyboardType=KeyboardType.Uri), cursorBrush=SolidColor(c.gold),
            decorationBox = { inner -> if (url.isEmpty()) Txt("https://api.example.com", 14, c.dim); inner() })
    }
    Gap()
    val draft = Source(mode, url)
    val parsed = runCatching { draft.normalized() }
    Across {
        Txt("$route · $status", 13, c.dim, mod=Modifier.weight(1f))
        Action(if (testing) "检测中" else if (mode == FetchMode.AUTO) "测试备用" else "测试连接") {
            if (!testing) scope.launch {
                testing = true
                report = ""
                try {
                    val config = parsed.getOrThrow()
                    report = withContext(Dispatchers.IO) { ServiceMarket.test(config) }
                } catch (e: CancellationException) { throw e }
                catch (e: Exception) { report = parsed.exceptionOrNull()?.message ?: "连接失败，请检查网络、地址与服务响应" }
                finally { testing = false }
            }
        }
        if (parsed.getOrNull() != app.source) {
            Spacer(Modifier.width(7.dp))
            Action("保存", true) {
                if (!testing) parsed.onSuccess { app.applySource(it); report = "设置已保存" }
                    .onFailure { report = it.message ?: "地址无效" }
            }
        }
    }
    if (report.isNotEmpty()) { Gap(7); Txt(report, 14, c.gold) }
}
