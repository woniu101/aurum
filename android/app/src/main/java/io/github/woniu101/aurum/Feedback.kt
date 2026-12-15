package io.github.woniu101.aurum

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.*
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import kotlinx.coroutines.delay

internal enum class Guide(val title: String) { WIDGET("桌面小组件"), TILE("金价速览"), STATUS("状态栏金价") }
internal enum class Tone { SUCCESS, INFO, ERROR }
internal class Feedback(val text: String, val tone: Tone, val guide: Guide?)

@Composable internal fun FeedbackBar(app: Aurum, modifier: Modifier) {
    val notice = app.feedback ?: return
    if (!app.visible) return
    LaunchedEffect(notice) {
        delay(if (notice.guide != null || notice.tone == Tone.ERROR) 7000L else if (notice.tone == Tone.SUCCESS) 2500L else 4200L)
        if (app.feedback === notice) app.feedback = null
    }
    val tint = when (notice.tone) {
        Tone.SUCCESS -> c.down
        Tone.ERROR -> c.up
        Tone.INFO -> c.gold
    }
    Row(modifier.padding(12.dp).widthIn(max = 540.dp).fillMaxWidth()
        .semantics { liveRegion = LiveRegionMode.Polite }
        .background(c.panel, shape).border(1.dp, tint.copy(.52f), shape)
        .padding(start = 14.dp, end = 4.dp, top = 5.dp, bottom = 5.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Txt(when (notice.tone) { Tone.SUCCESS -> "✓"; Tone.ERROR -> "!"; Tone.INFO -> "i" }, 16, tint, true)
        Txt(notice.text, 14, mod = Modifier.weight(1f).padding(horizontal = 10.dp))
        notice.guide?.let {
            Action(if (notice.guide == Guide.WIDGET) "添加教程" else if (notice.tone == Tone.SUCCESS) "用法" else "教程") {
                app.feedback = null
                app.guide = it
            }
        }
        Box(Modifier.size(42.dp).clickable { app.feedback = null }, contentAlignment = Alignment.Center) {
            Icon(R.drawable.ic_x, "关闭提示", size = 16)
        }
    }
}

@Composable internal fun GuideDialog(guide: Guide, close: () -> Unit) {
    val steps = when (guide) {
        Guide.WIDGET -> listOf("先左右滑动检查其他桌面页。若没有显示，长按桌面空白处，打开「组件」或「原子组件」。",
            "在 Android 小组件列表中找到 Aurum，长按并拖到桌面空白处。", "长按调整大小。点银行名切换银行，点价格打开对应行情。")
        else -> listOf("下拉展开控制中心，查看各页是否已有「${guide.title}」。",
            "如未找到，点击编辑，把「${guide.title}」拖到常用开关并保存。",
            if (guide == Guide.STATUS) "点按开关状态栏金价，长按进入速览设置。"
            else "点按开关悬浮窗。触摸穿透时首次点按恢复触控，长按打开速览设置。")
    }
    Dialog(onDismissRequest = close) {
        Panel {
            Txt(guide.title, 19, bold = true)
            Gap()
            Column(Modifier.weight(1f, false).verticalScroll(rememberScrollState())) {
                steps.forEachIndexed { index, step ->
                    Row(Modifier.padding(vertical = 8.dp)) {
                        Txt("0${index+1}", 14, c.gold, true)
                        Txt(step, 15, mod = Modifier.padding(start = 12.dp))
                    }
                }
            }
            Gap()
            Action("知道了", true, Modifier.fillMaxWidth(), close)
        }
    }
}
