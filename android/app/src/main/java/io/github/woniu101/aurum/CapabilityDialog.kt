package io.github.woniu101.aurum

import android.content.ClipData
import android.content.ClipboardManager
import android.os.Build
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.clickable
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog

@Composable internal fun CapabilityDialog(app: Aurum, useCapsule: (() -> Unit)? = null, close: () -> Unit) {
    val watch = app.live
    val cap = watch.capabilities
    var expanded by remember { mutableStateOf(cap.standardAvailable) }
    var feedback by remember { mutableStateOf("") }
    val api = if (Build.VERSION.SDK_INT >= 36) runCatching {
        cap.sdk.toString() + "." + Build.getMinorSdkVersion(Build.VERSION.SDK_INT_FULL)
    }.getOrDefault(cap.sdk.toString()) else cap.sdk.toString()
    val rows = buildList {
        add("设备" to (Build.BRAND + " " + Build.MODEL))
        add("系统" to ("Android " + Build.VERSION.RELEASE + " · API " + api))
        add("通知权限" to if (cap.notifications) "已允许" else "未允许")
        add("行情监控渠道" to when (cap.channel) {
            null -> "未创建"
            0 -> "已关闭"
            1 -> "优先级过低"
            else -> "已开启"
        })
        add("实时活动接口" to when {
            cap.sdk < 36 -> "需要 Android 16"
            cap.declared -> "系统已提供"
            else -> "未检测到"
        })
        add("实时活动权限" to when (cap.promotion) {
            true -> "允许"
            false -> if (cap.declared) "未允许" else "不可用"
            null -> "接口不可用"
        })
        add("悬浮窗权限" to if (android.provider.Settings.canDrawOverlays(app)) "已允许" else "未允许")
        add("胶囊悬浮窗" to if (app.capsuleActive) "已开启" else "未开启")
        add("状态栏贴合" to if (app.capsule.statusFit) "已选择" else "未选择")
        add("实际通知状态" to when {
            !watch.active -> "未开启"
            watch.promoted -> "实时活动"
            watch.denied || !watch.allowed() -> "普通通知"
            else -> "未确认"
        })
    }
    Dialog(onDismissRequest = close) {
        Panel(Modifier.fillMaxWidth().padding(vertical = 18.dp)) {
            Across {
                Txt(if (cap.standardAvailable) "兼容性检测" else "系统数字胶囊", 18, bold = true)
                Action("完成", onClick = close)
            }
            Gap()
            Column(Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState())) {
                Txt(if (cap.standardAvailable) cap.reason(watch.preference)
                    else "当前系统未检测到标准实时活动接口，可使用 Aurum 胶囊悬浮窗查看金价。", 14, c.dim)
                Gap(14)
                if (!cap.standardAvailable && useCapsule != null) {
                    Action(if (app.capsuleActive) "调整胶囊位置" else "使用胶囊悬浮窗", true, Modifier.fillMaxWidth(), useCapsule)
                    Gap()
                }
                Line()
                Across(Modifier.clickable { expanded = !expanded }.padding(vertical = 12.dp)) {
                    Txt("设备与权限详情", 15, bold = true)
                    Icon(if (expanded) R.drawable.ic_chevrondown else R.drawable.ic_chevronright)
                }
                if (expanded) rows.forEach { (name, value) ->
                    Across(Modifier.padding(vertical = 7.dp)) {
                        Txt(name, 13, c.dim, mod = Modifier.weight(1f))
                        Box(Modifier.widthIn(max = 148.dp), contentAlignment = androidx.compose.ui.Alignment.CenterEnd) {
                            androidx.compose.foundation.text.BasicText(value, style = androidx.compose.ui.text.TextStyle(
                                color = c.text, fontSize = 13.sp, lineHeight = 18.sp,
                                textAlign = androidx.compose.ui.text.style.TextAlign.End))
                        }
                    }
                }
                if (cap.standardAvailable) Txt("是否显示数字胶囊由系统决定。", 13, c.dim)
            }
            Gap(14)
            Across {
                Action("重新检测") {
                    expanded = true
                    watch.refresh(retry = true)
                    feedback = "已刷新检测结果"
                }
                Action("复制诊断") {
                    val text = "Aurum " + BuildConfig.VERSION_NAME + " · " + app.packageName + "\n" +
                        rows.joinToString("\n") { it.first + " · " + it.second }
                    feedback = if (runCatching {
                        app.getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("Aurum", text))
                    }.isSuccess) "已复制，不含行情或账户信息" else "无法复制，请稍后重试"
                }
            }
            if (feedback.isNotEmpty()) { Gap(8); Txt(feedback, 13, c.gold) }
        }
    }
}
