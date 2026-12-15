package io.github.woniu101.aurum

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties

@Composable internal fun CapsuleSettings(app: Aurum) {
    val opt = app.capsule
    val set = app::configureCapsule
    var demo by remember { mutableStateOf(false) }
    LaunchedEffect(demo) { if (demo) { kotlinx.coroutines.delay(5000); demo = false } }
    Dialog(onDismissRequest = { app.capsuleDialog = false }, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Panel(Modifier.padding(horizontal = 14.dp, vertical = 26.dp).widthIn(max = 440.dp).fillMaxWidth()) {
            Across {
                Txt("胶囊设置", 19, bold = true)
                Action("完成", true) { app.capsuleDialog = false }
            }
            Gap()
            Box(Modifier.fillMaxWidth().height(78.dp).clip(RoundedCornerShape(13.dp))
                .background(c.bg).clickable { demo = !demo }, contentAlignment = Alignment.Center) {
                val quote = app.capsuleQuote()
                val count = app.capsuleCount()
                val visual = capsuleVisual(opt, quote, count, demo)
                val preview = listOf(opt,quote,count,demo,app.redUp,app.dark)
                AndroidView(factory = { Overlay(app, preview = true) {} },
                    modifier = Modifier.size(visual.width.dp, opt.height.dp),
                    update = { it.tag = preview; it.demoHit = demo; it.invalidate() })
            }
            Gap(6)
            Txt(if (demo) "到价样式预览 · 不会发送通知" else "点按预览到价效果 · 修改即时生效", 12, c.dim)
            Gap(12)
            Line()
            Column(Modifier.weight(1f,fill = false).verticalScroll(rememberScrollState())) {
                Gap()
                Txt("外观", 16, c.gold, true)
                CapsuleStyle.entries.chunked(2).forEach { pair ->
                    Gap(8)
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        pair.forEach { style ->
                            val active = opt.style == style
                            Action(style.title, active, Modifier.weight(1f)) { set(opt.copy(style = style)) }
                        }
                    }
                }
                if (opt.style == CapsuleStyle.NUMBER)
                    SwitchRow("数字跟随涨跌颜色", "关闭后使用主题文字颜色", opt.colorDigits) { set(opt.copy(colorDigits = it)) }
                Group("尺寸", listOf("小", "标准", "大"), opt.size) { set(opt.copy(size = it)) }
                Group("配色", listOf("黑金", "浅色", "跟随应用"), opt.tone) { set(opt.copy(tone = it)) }
                Group("背景不透明度", listOf("70%", "85%", "95%", "100%"), listOf(70,85,95,100).indexOf(opt.opacity)) {
                    set(opt.copy(opacity = listOf(70,85,95,100)[it]))
                }
                Gap(16)
                Line()
                Gap()
                Txt("刷新", 16, c.gold, true)
                Group("亮屏刷新间隔", watchIntervals.map { "$it 秒" }, watchIntervals.indexOf(opt.seconds)) {
                    set(opt.copy(seconds = watchIntervals[it]))
                }
                Gap(7)
                Txt("离开应用后按此间隔刷新关注银行。报价长期不变、网络异常或锁屏时自动降频。", 13, c.dim)
                Gap()
                Line()
                Gap()
                Txt("交互与提醒", 16, c.gold, true)
                if (opt.statusFit) {
                    Gap(8)
                    Txt("贴合状态栏时自动穿透，仅显示价格和标记。可在「调整位置」中关闭贴合。", 13, c.dim)
                } else SwitchRow("锁定位置", "锁定后仍可轻触展开", opt.locked) { set(opt.copy(locked = it)) }
                Line()
                SwitchRow("价格动效", "只滚动变化的数字", opt.motion) { set(opt.copy(motion = it)) }
                Line()
                SwitchRow("未读提醒", if (opt.statusFit) "有未读时保留铃铛，关闭后仅短暂提示到价" else "同银行、同方向的未读数。关闭后仍会短暂提示到价", opt.unread) {
                    set(opt.copy(unread = it))
                }
                if (!opt.statusFit) Line()
                if (!opt.statusFit) SwitchRow("触摸穿透", "开启后不可拖动或展开，系统会降低窗口不透明度。在通知栏或控制中心的金价速览开关恢复触控。", opt.passthrough) {
                    set(opt.copy(passthrough = it))
                }
            }
        }
    }
}

@Composable private fun Group(title: String, options: List<String>, choice: Int, select: (Int) -> Unit) {
    Gap(16)
    Txt(title, 15, bold = true)
    Gap(8)
    Options(options, choice, select)
}
