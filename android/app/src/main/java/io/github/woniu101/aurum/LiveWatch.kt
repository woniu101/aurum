package io.github.woniu101.aurum

import android.app.Notification
import android.app.NotificationManager
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import androidx.compose.runtime.*
import androidx.core.content.edit

val ChipIcon.drawable get() = when (this) {
    ChipIcon.UP -> R.drawable.ic_chip_up
    ChipIcon.DOWN -> R.drawable.ic_chip_down
    ChipIcon.FLAT -> R.drawable.ic_chip_flat
    ChipIcon.BRAND -> R.drawable.ic_chip_aurum
    ChipIcon.CHART -> R.drawable.ic_chartcandlestick
}

/** Only an explicit user session may promote the existing monitor notification. */
class LiveWatch(private val app: Aurum) {
    private val manager get() = app.getSystemService(NotificationManager::class.java)
    private val handler = Handler(Looper.getMainLooper())
    private var deadline: Long? = null
    var denied by mutableStateOf(false)
        private set
    var promoted by mutableStateOf(false)
        private set
    internal var capabilities by mutableStateOf(probeLive(app))
        private set
    internal var preference by mutableStateOf(LiveRoute.entries.firstOrNull {
        it.name == app.prefs.getString("liveRoute", null) && it in capabilities.options
    } ?: LiveRoute.AUTO)
        private set
    internal val route get() = capabilities.resolve(preference)
    internal fun chooseRoute(value: LiveRoute) {
        if (value !in capabilities.options || preference == value) return
        if (active) {
            if (value == LiveRoute.NORMAL) keepMonitor()
            end()
        }
        preference = value
        app.prefs.edit { putString("liveRoute", value.name) }
    }

    fun refresh(retry: Boolean = false) {
        val current = probeLive(app)
        if (!retry && capabilities == current) return
        capabilities = current
        if (active) {
            cancelCheck()
            denied = false
            status = if (allowed()) "正在重新检测" else current.reason(preference)
            app.reschedule()
            app.updateSurfaces?.invoke()
        }
    }
    private var probing = false
    private var ownsMonitor = false
    var style by mutableStateOf(ChipStyle.entries.firstOrNull {
        it.name == app.prefs.getString("liveChipStyle", null)
    } ?: ChipStyle.DIRECTION)
        private set
    var minutes by mutableIntStateOf(watchDuration(app.prefs.getInt("liveMinutes", CONTINUOUS)))
        private set
    var seconds by mutableIntStateOf(watchInterval(app.prefs.getInt("liveSeconds", 2)))
        private set
    var savePower by mutableStateOf(app.prefs.getBoolean("liveSavePower", true))
        private set
    val fastUpdates get() = active && !denied && allowed()

    fun chooseSeconds(value: Int) {
        seconds = watchInterval(value)
        app.prefs.edit { putInt("liveSeconds", seconds) }
        if (active) app.reschedule()
    }

    fun setSaving(value: Boolean) {
        savePower = value
        app.prefs.edit { putBoolean("liveSavePower", value) }
        if (active) app.reschedule()
    }

    fun chooseStyle(value: ChipStyle) {
        if (style == value) return
        style = value
        app.prefs.edit { putString("liveChipStyle", value.name) }
        if (active) app.updateSurfaces?.invoke()
    }

    fun chooseMinutes(value: Int) {
        if (value == minutes || value !in CONTINUOUS..MAX_WATCH_MINUTES) return
        minutes = value
        app.prefs.edit { putInt("liveMinutes", minutes) }
        if (active) scheduleEnd()
    }

    var active by mutableStateOf(false)
        private set
    var status by mutableStateOf("")
        private set
    private var signalRule: Rule? = null
    val ringing get() = active && !app.screenLocked && style != ChipStyle.PERCENT && app.chipBell && !app.muted() && signalRule?.let { rule ->
        rule.bank == app.bank && rule.sell == app.sell && app.events.any { it.ruleId == rule.id && !it.read }
    } == true
    private val clearSignal = Runnable { signalRule = null; app.updateSurfaces?.invoke() }
    fun signal(rule: Rule) {
        if (!active || app.screenLocked) return
        signalRule = rule
        handler.removeCallbacks(clearSignal)
        handler.postDelayed(clearSignal, 10_000)
    }
    private val finish = Runnable { end() }
    private val check = Runnable {
        probing = false
        if (!active || Build.VERSION.SDK_INT < 36 || route != LiveRoute.STANDARD) return@Runnable
        val posted = runCatching { manager.activeNotifications.firstOrNull { it.id == Notices.ID }?.notification }.getOrNull()
        val confirmed = posted != null && (posted.flags and Notification.FLAG_PROMOTED_ONGOING) != 0
        val changed = promoted != confirmed
        promoted = confirmed
        denied = !confirmed
        status = when {
            confirmed -> "系统已提升通知，胶囊显示以状态栏为准"
            posted == null -> "未检测到监控通知，请检查系统设置"
            else -> "系统保留普通通知，可重新检测"
        }
        if (changed || denied) {
            app.reschedule()
            app.updateSurfaces?.invoke()
            app.updateStatusTile?.invoke()
        }
    }

    fun allowed() = route != LiveRoute.NORMAL

    fun start() {
        refresh()
        if (active || !allowed()) return
        ownsMonitor = !app.monitoring
        active = true
        denied = false
        scheduleEnd()
        app.updateStatusTile?.invoke()
    }
    private fun scheduleEnd() {
        handler.removeCallbacks(finish)
        val start = SystemClock.elapsedRealtime()
        deadline = watchDeadline(minutes, start)
        deadline?.let { handler.postDelayed(finish, it - start) }
    }
    fun keepMonitor() { ownsMonitor = false }
    fun end(serviceStopped: Boolean = false) {
        val stop = ownsMonitor && !app.floating && !serviceStopped
        active = false
        ownsMonitor = false
        status = ""
        cancelCheck()
        handler.removeCallbacks(finish)
        signalRule = null
        handler.removeCallbacks(clearSignal)
        deadline = null
        app.updateStatusTile?.invoke()
        if (stop) app.stopService(android.content.Intent(app, MonitorService::class.java))
        else if (!serviceStopped) {
            app.reschedule()
            app.updateSurfaces?.invoke()
        }
    }
    private fun cancelCheck() {
        promoted = false
        handler.removeCallbacks(check)
        probing = false
    }
    fun pause() {
        cancelCheck()
        if (active && !denied) status = "锁屏隐藏报价"
    }
    fun remainingMinutes() = deadline?.let {
        ((it - SystemClock.elapsedRealtime() + 59_999L) / 60_000L).coerceAtLeast(0)
    }
    // The inlined extras key is only sent after the framework has confirmed promotion support.
    @Suppress("InlinedApi")
    fun request(builder: Notification.Builder, q: Quote?, detail: String): Notification? {
        if (!active || denied) return null
        val chip = style.content(q, app.sell, app.bank in app.failed, now())
        if (chip == null || !allowed() || remainingMinutes() == 0L) {
            cancelCheck()
            status = if (!allowed()) capabilities.reason(preference) else "等待有效报价，暂用普通通知"
            return null
        }
        if (Build.VERSION.SDK_INT < 36) return null
        val notification = runCatching {
            builder.setStyle(Notification.BigTextStyle().bigText(detail))
                .addExtras(android.os.Bundle().apply { putBoolean(Notification.EXTRA_REQUEST_PROMOTED_ONGOING, true) })
                .setSmallIcon(if (ringing) R.drawable.ic_bell_filled else chip.icon.drawable)
                .setShortCriticalText(chip.text).build().takeIf { it.hasPromotableCharacteristics() }
        }.getOrNull()
        if (notification == null) {
            cancelCheck()
            status = "系统未接受此通知样式，已保留普通通知"
            denied = true
            return null
        }
        if (!probing) {
            if (!promoted) status = "正在检查状态栏显示能力"
            probing = true
            handler.postDelayed(check, 1800)
        }
        return notification
    }
}
