package io.github.woniu101.aurum

import android.app.NotificationManager
import android.os.Build

internal fun showOverlay(privateScreen: Boolean, inside: Boolean, hideInside: Boolean,
                         promoted: Boolean, hidePromoted: Boolean) =
    !privateScreen && !(inside && hideInside) && !(promoted && hidePromoted)

internal enum class LiveRoute(val label: String) {
    AUTO("自动选择"), STANDARD("Android"), NORMAL("普通通知")
}

internal data class LiveCapabilities(
    val sdk: Int, val notifications: Boolean, val channel: Int?,
    val declared: Boolean, val promotion: Boolean?
) {
    // Some API 36 builds omit the permission or the framework API. Probe independently.
    val standardAvailable get() = sdk >= 36 && (promotion == true || (declared && promotion != null))
    val standardReady get() = standardAvailable && promotion == true && (channel ?: 0) > NotificationManager.IMPORTANCE_MIN
    val canNotify get() = notifications && channel != null && channel > NotificationManager.IMPORTANCE_NONE
    val options get() = buildList {
        add(LiveRoute.AUTO)
        add(LiveRoute.NORMAL)
    }
    fun resolve(preference: LiveRoute): LiveRoute = when {
        !canNotify || preference == LiveRoute.NORMAL -> LiveRoute.NORMAL
        standardReady -> LiveRoute.STANDARD
        else -> LiveRoute.NORMAL
    }
    fun reason(preference: LiveRoute): String = when {
        !notifications -> "请先允许 Aurum 发送通知"
        !canNotify -> "请开启「行情监控」通知渠道"
        preference == LiveRoute.NORMAL -> "已选择普通通知，可在下方开启监控"
        resolve(preference) == LiveRoute.STANDARD -> "使用其他应用时，在时钟旁查看报价"
        standardAvailable && !standardReady && promotion == true -> "行情通知重要性过低，请在系统设置中调整"
        standardAvailable -> "系统尚未允许 Aurum 使用实时活动"
        sdk < 36 -> "Android 标准实时活动需要 Android 16 或更高版本"
        !declared -> "此系统版本未提供标准实时活动权限"
        else -> "无法读取系统实时活动能力，可重新检测"
    }
}

// Only the name of the permission is used to query its presence on each ROM.
@Suppress("InlinedApi")
internal fun probeLive(app: Aurum): LiveCapabilities {
    val pm = app.packageManager
    val manager = app.getSystemService(NotificationManager::class.java)
    fun permission(name: String) = runCatching { pm.getPermissionInfo(name, 0) }.isSuccess
    val sdk = Build.VERSION.SDK_INT
    return LiveCapabilities(sdk, Notices.allowed(app), manager.getNotificationChannel(Notices.status)?.importance,
        sdk >= 36 && permission(android.Manifest.permission.POST_PROMOTED_NOTIFICATIONS),
        if (Build.VERSION.SDK_INT >= 36) runCatching { manager.canPostPromotedNotifications() }.getOrNull() else null)
}
