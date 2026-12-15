package io.github.woniu101.aurum

import android.app.*
import android.content.BroadcastReceiver
import android.content.Context
import android.content.IntentFilter
import android.content.Intent
import android.os.IBinder
import android.net.ConnectivityManager
import android.net.Network
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.provider.Settings
import androidx.compose.ui.graphics.toArgb

object Notices {
    const val ID = -1
    const val status = "market_monitor"
    private const val alerts = "alerts"
    private const val quietAlerts = "alerts_quiet"
    private fun manager(context: android.content.Context) = context.getSystemService(NotificationManager::class.java)
    fun allowed(context: android.content.Context) = manager(context).areNotificationsEnabled()
    fun setup(app: Aurum) {
        manager(app).createNotificationChannels(listOf(
            NotificationChannel(status, "行情监控", NotificationManager.IMPORTANCE_DEFAULT).apply {
                description = "更新报价和锁屏速览，不播放提示音"
                setShowBadge(false)
                setSound(null, null)
                enableVibration(false)
            },
            NotificationChannel(quietAlerts, "静音到价提醒", NotificationManager.IMPORTANCE_DEFAULT).apply {
                setSound(null, null)
                enableVibration(false)
            },
            NotificationChannel(alerts, "到价提醒", NotificationManager.IMPORTANCE_HIGH)
        ))
    }
    fun clearAlerts(app: Aurum) {
        val m = manager(app)
        m.activeNotifications.filter { it.notification.channelId in listOf(alerts, quietAlerts) }.forEach { m.cancel(it.id) }
    }
    private const val flags = PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
    private fun open(app: Aurum, action: String) = PendingIntent.getActivity(app, 0,
        Intent(app, MainActivity::class.java).setAction(action).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP), flags)

    private fun base(app: Aurum, channel: String): Notification.Builder {
        val label = if (channel == status) "行情监控中" else "到价提醒"
        fun builder() = Notification.Builder(app, channel)
            .setSmallIcon(if (channel == status) R.drawable.ic_chartcandlestick else R.drawable.ic_bell_filled)
            .setColor(0xffb18640.toInt())
            .setContentIntent(open(app, if (channel == status) "chart" else "alerts"))
        val result = builder()
        if (app.lockMode == 2) result.setVisibility(Notification.VISIBILITY_SECRET)
        else if (app.privateLock) result.setVisibility(Notification.VISIBILITY_PRIVATE)
            .setPublicVersion(builder().setVisibility(Notification.VISIBILITY_PUBLIC)
                .setContentTitle("Aurum · $label").setContentText("解锁后查看详情").build())
        else result.setVisibility(Notification.VISIBILITY_PUBLIC)
        return result
    }

    fun enabled(context: Context, channel: String) =
        allowed(context) && manager(context).getNotificationChannel(channel)?.importance != NotificationManager.IMPORTANCE_NONE

    fun dismiss(app: Aurum, id: Int) {
        if (id > 0) manager(app).cancel(id)
    }

    fun alert(app: Aurum, event: Event, id: Int, sound: Boolean = false): Boolean {
        val channel = if (sound) alerts else quietAlerts
        if (!enabled(app, channel)) return false
        val hidden = app.privateLock && app.getSystemService(KeyguardManager::class.java).isKeyguardLocked
        val text = if (hidden) "解锁后在提醒中心查看详情" else event.text
        val notice = base(app, channel).setContentTitle(if (id == -3) "Aurum · 通知测试" else event.bank.title+"已到价")
            .setContentText(text).setStyle(Notification.BigTextStyle().bigText(text)).setAutoCancel(true)
        if (id == -3) notice.setSmallIcon(R.drawable.ic_bell)
        else notice.setContentIntent(PendingIntent.getActivity(app, id,
            Intent(app,MainActivity::class.java).setAction("alerts").putExtra("alertBank",event.bank.name)
                .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP),flags))
        if (app.privateLock && !hidden) notice.setVisibility(Notification.VISIBILITY_SECRET)
        if (id == -3) notice.setTimeoutAfter(8000)
        return runCatching { manager(app).notify(id, notice.build()) }.isSuccess
    }

    fun ongoing(app: Aurum, screenOff: Boolean = false): Notification {
        if (app.privateLock && (screenOff || app.getSystemService(KeyguardManager::class.java).isKeyguardLocked)) {
            app.live.pause()
            return base(app, status).setContentTitle("Aurum · 行情监控中").setContentText("解锁后查看报价")
                .setOngoing(true).setOnlyAlertOnce(true).setShowWhen(false).build()
        }
        val q = app.quote
        val stamp = if (q != null && app.bank in app.failed) "缓存 " + clock(q.stamp, "MM/dd HH:mm") else q?.label(now()) ?: "等待报价"
        val label = app.bank.title + " · 积存金"
        val line = "买入 ${money(q?.buy)}   卖出 ${money(q?.sell)}  元/克"
        val stop = PendingIntent.getService(app, 0, Intent(app, MonitorService::class.java).setAction("stop"), flags)
        val unpin = PendingIntent.getService(app, 0, Intent(app, MonitorService::class.java).setAction("unpin"), flags)
        val changes = "买入 " + percent(q?.change(false)) + "    卖出 " + percent(q?.change(true))
        val count = app.rules.count { it.enabled && it.bank == app.bank }
        val rules = if (count > 0) "  ·  $count 条提醒" else ""
        val nearest = app.rules.nearest(app.bank, app.sell, false, q)
        val goal = if (nearest != null && q != null && q.fresh(now()) && app.bank !in app.failed) {
            val price = q.price(app.sell)
            val statusText = if (nearest.reached(price)) "已满足" else "距目标 " + money(kotlin.math.abs(price - nearest.target))
            "\n${nearest.condition} · $statusText"
        } else ""
        val detail = "$line\n$changes$rules$goal"
        val title = if (q == null || app.bank in app.failed || !q.fresh(now())) label
            else app.bank.title + " · " + sideName(app.sell) + " " + percent(q.change(app.sell))
        val notification = base(app, status).setSubText(stamp).setContentTitle(title).setContentText(line)
        fun actions(builder: Notification.Builder) = builder
            .setOngoing(true).setOnlyAlertOnce(true).setShowWhen(false)
            .addAction(if (app.passActive) Notification.Action.Builder(null, "恢复触控",
                PendingIntent.getService(app, 0, Intent(app, MonitorService::class.java).setAction("touch"), flags)).build()
                else Notification.Action.Builder(null, "打开行情", open(app, "chart")).build())
            .addAction(if (app.live.active) Notification.Action.Builder(null, "关闭胶囊", unpin).build()
                else Notification.Action.Builder(null, "提醒中心", open(app, "alerts")).build())
            .addAction(Notification.Action.Builder(null, "停止监控", stop).build())
        if (app.live.active) {
            val live = base(app, status).setSubText(stamp).setContentTitle(title).setContentText(line)
            app.live.request(actions(live), q, detail)?.let { return it }
        }
        val points = app.intraday
        if (points.isEmpty()) notification.setStyle(Notification.BigTextStyle().bigText(detail))
        else {
            val chart = android.graphics.Bitmap.createBitmap(880, 250, android.graphics.Bitmap.Config.ARGB_8888)
            val canvas = android.graphics.Canvas(chart)
            canvas.drawColor(0xff191e25.toInt())
            canvas.translate(28f, 0f)
            val caption = app.intradayRef?.let { "$it " + sideName(app.sell) + "参考走势" } ?: sideName(app.sell) + "分时"
            val text = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply {
                color = 0xffeceff5.toInt()
                textSize = 30f
            }
            canvas.drawText("$caption$rules", 0f, 40f, text)
            val palette = Palette(true, app.redUp)
            for (sell in listOf(false, true)) {
                val change = q?.change(sell)
                text.color = palette.move(change).toArgb()
                canvas.drawText(sideName(sell) + "  " + percent(change), if (sell) 425f else 0f, 85f, text)
            }
            drawSeries(canvas, points, 824f, 110f, 225f, palette, 2.1f)
            notification.setStyle(Notification.BigPictureStyle().bigPicture(chart)
                .setBigContentTitle(label).setSummaryText(line))
        }
        return actions(notification).build()
    }
}

class MonitorService : Service() {
    private val app get() = application as Aurum
    private var overlay: Overlay? = null
    private fun overlayVisibility(): Int {
        val privateScreen = app.calibrating || off || (app.privateLock && getSystemService(KeyguardManager::class.java).isKeyguardLocked)
        return if (showOverlay(privateScreen, app.visible, app.hideInApp, app.live.promoted, app.hideWithChip))
            android.view.View.VISIBLE else android.view.View.INVISIBLE
    }
    private var lastNotice = 0L
    private var off = false
    private val connectivity by lazy { getSystemService(ConnectivityManager::class.java) }
    private val network = object : ConnectivityManager.NetworkCallback() {
        override fun onAvailable(network: Network) {
            if (app.live.active || app.capsuleActive) app.reschedule(immediate = true)
        }
        override fun onLost(network: Network) {
            if (app.live.active || app.capsuleActive) {
                app.failed = app.failed + app.bank
                app.updateSurfaces?.invoke()
            }
        }
    }
    private fun checkScreen() {
        off = !getSystemService(PowerManager::class.java).isInteractive
        app.screenChanged(off || getSystemService(KeyguardManager::class.java).isKeyguardLocked)
    }
    private val screen = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            checkScreen()
            app.updateTile?.invoke()
            if (app.monitoring) {
                lastNotice = 0
                app.updateSurfaces?.invoke()
            }
        }
    }
    override fun onCreate() {
        super.onCreate()
        checkScreen()
        connectivity.registerDefaultNetworkCallback(network, Handler(Looper.getMainLooper()))
        registerReceiver(screen, IntentFilter().apply {
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_SCREEN_ON)
            addAction(Intent.ACTION_USER_PRESENT)
        })
    }
    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == "stop") {
            stopSelf()
            return START_NOT_STICKY
        }
        if (intent?.action == "touch") {
            if (app.passActive) app.configureCapsule(app.capsule.copy(passthrough = false, statusFit = false))
            if (!app.monitoring) stopSelf()
            return START_NOT_STICKY
        }
        if (intent?.action == "unpin") {
            if (app.live.active) app.live.end() else if (!app.monitoring) stopSelf()
            return START_NOT_STICKY
        }
        if (intent?.action == "live") {
            app.live.start()
            app.reschedule(immediate = true)
        }
        if (intent?.action == "overlay" || intent?.action == "monitor") app.live.keepMonitor()
        try {
            startForeground(Notices.ID, Notices.ongoing(app))
        } catch (_: RuntimeException) {
            app.banner = "系统暂时限制后台监控，请保持前台使用。"
            stopSelf()
            return START_NOT_STICKY
        }
        app.monitoring = true
        app.updateSurfaces = update@{
            // Handler delays pause in deep sleep. Check elapsed time again on wake or refresh.
            if (app.live.active && app.live.remainingMinutes() == 0L) {
                app.live.end()
                return@update
            }
            val key = listOf(app.revision, app.passActive, app.quote, app.screenLocked, app.bank in app.failed, app.live.active, app.live.capabilities, app.live.ringing, app.live.style, app.live.status, app.bank, app.sell, app.lockMode, app.redUp, app.rules.count { it.enabled && it.bank == app.bank }, app.intraday.lastOrNull())
            if (now() - lastNotice > 1500 || key != lastKey) {
                lastKey = key
                lastNotice = now()
                getSystemService(NotificationManager::class.java).notify(Notices.ID, Notices.ongoing(app, off))
            }
            overlay?.visibility = overlayVisibility()
            if (overlay?.visibility == android.view.View.VISIBLE) overlay?.render()
        }
        when (intent?.action) {
            "overlay" -> if (overlay == null && Settings.canDrawOverlays(this)) {
                runCatching {
                    overlay = Overlay(app) { hide() }.also { it.visibility = overlayVisibility(); it.show() }
                    app.floating = true
                    lastNotice = 0
                    app.updateSurfaces?.invoke()
                    app.updateTile?.invoke()
                }.onFailure { app.banner = "悬浮窗无法显示，请检查系统权限。" }
            }
            "hide" -> hide()
        }
        app.lifecycle()
        return START_NOT_STICKY
    }
    private var lastKey: List<Any?> = emptyList()

    private fun hide() {
        overlay?.remove()
        overlay = null
        app.floating = false
        app.capsuleHit = null
        if (app.monitoring && app.updateSurfaces != null) {
            lastNotice = 0
            app.updateSurfaces?.invoke()
        }
        app.updateTile?.invoke()
    }

    override fun onTimeout(startId: Int, fgsType: Int) {
        app.banner = "已达到系统后台运行时限。需要继续查看时，请在速览页重新开启。"
        stopSelf()
    }

    override fun onDestroy() {
        unregisterReceiver(screen)
        connectivity.unregisterNetworkCallback(network)
        app.screenChanged(false)
        app.updateSurfaces = null
        hide()
        app.live.end(serviceStopped = true)
        app.monitoring = false
        app.lifecycle()
        stopForeground(STOP_FOREGROUND_REMOVE)
        super.onDestroy()
    }
}
