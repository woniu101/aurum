package io.github.woniu101.aurum

import android.app.Activity
import android.app.PendingIntent
import android.app.StatusBarManager
import android.content.ComponentName
import android.content.Intent
import android.graphics.drawable.Icon
import android.os.Build
import android.provider.Settings
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService

class StatusTile : GlanceTile() {
    override val statusTile = true
}

open class GlanceTile : TileService() {
    protected open val statusTile = false
    private val app get() = application as Aurum
    override fun onTileAdded() {
        super.onTileAdded()
        if (!statusTile) app.recordTile(true)
    }
    override fun onTileRemoved() {
        if (!statusTile) app.recordTile(false)
        super.onTileRemoved()
    }
    override fun onStartListening() {
        super.onStartListening()
        if (statusTile) app.updateStatusTile = ::refresh else app.updateTile = ::refresh
        refresh()
    }
    override fun onStopListening() {
        if (statusTile) app.updateStatusTile = null else app.updateTile = null
        super.onStopListening()
    }
    private fun refresh() {
        val tile = qsTile ?: return
        if (statusTile) {
            tile.label = "状态栏金价"
            tile.state = if (app.live.active) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
            if (Build.VERSION.SDK_INT >= 29) tile.subtitle = when {
                isLocked -> "解锁后使用"
                !app.live.active -> "已关闭"
                !app.live.fastUpdates -> "普通通知"
                else -> app.bank.title.take(2) + " · " + sideName(app.sell)
            }
            tile.updateTile()
            return
        }
        tile.label = "金价速览"
        tile.state = if (app.floating) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
        if (Build.VERSION.SDK_INT >= 29) {
            val q = app.quote
            val sell = app.mode != 0 && app.sell
            tile.subtitle = when {
                isLocked -> "解锁后查看"
                app.passActive -> "点按恢复触控"
                q == null -> "悬浮窗"
                !q.fresh(now()) || app.bank in app.failed -> "旧报价"
                else -> app.bank.title.take(2) + (if (sell) "卖 " else "买 ") + money(q.price(sell))
            }
        }
        tile.updateTile()
    }
    // API 26–33 only provide the Intent overload. Never call it on API 34+.
    @android.annotation.SuppressLint("StartActivityAndCollapseDeprecated")
    @Suppress("DEPRECATION")
    private fun collapseLegacy(intent: Intent) = startActivityAndCollapse(intent)

    override fun onClick() {
        super.onClick()
        val toggle = Runnable {
            val intent = Intent(this, ToggleActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            if (statusTile) intent.action = "toggleStatus"
            if (Build.VERSION.SDK_INT >= 34)
                startActivityAndCollapse(PendingIntent.getActivity(this, 0, intent, PendingIntent.FLAG_IMMUTABLE))
            else collapseLegacy(intent)
        }
        if (isLocked) unlockAndRun(toggle) else toggle.run()
    }
}

// Start monitoring from a visible activity even on systems restricting background service starts.
class ToggleActivity : Activity() {
    override fun onResume() {
        super.onResume()
        val app = application as Aurum
        val statusTile = intent.action == "toggleStatus"
        if (statusTile && app.live.active) {
            app.live.end()
            finish()
            return
        }
        if (statusTile) app.live.refresh()
        val ready = if (statusTile) app.live.allowed() else Settings.canDrawOverlays(this)
        val canStart = ready && Notices.enabled(this, Notices.status)
        val started = ((!statusTile && app.floating) || canStart) && runCatching {
            val action = when {
                statusTile -> "live"
                app.passActive -> "touch"
                app.floating -> "hide"
                else -> "overlay"
            }
            startForegroundService(Intent(this, MonitorService::class.java).setAction(action)) != null
        }.getOrDefault(false)
        if (!started) {
            app.banner = if (statusTile) "请检查通知和实时活动权限，或使用胶囊悬浮窗。"
                else "请先在速览页开启悬浮窗并允许通知。"
            startActivity(Intent(this, MainActivity::class.java).setAction("glance")
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP))
        }
        finish()
    }
}

internal fun android.content.Context.tileRequest(app: Aurum, status: Boolean = false) {
    when (this) {
        is Activity -> requestGlanceTile(app, status)
        is android.content.ContextWrapper -> baseContext.tileRequest(app, status)
        else -> app.guide = if (status) Guide.STATUS else Guide.TILE
    }
}

private fun Activity.requestGlanceTile(app: Aurum, status: Boolean) {
    val name = if (status) "状态栏金价" else "金价速览"
    val guide = if (status) Guide.STATUS else Guide.TILE
    if (Build.VERSION.SDK_INT < 33) { app.guide = guide; return }
    app.inform("请在系统面板确认添加「$name」", guide = guide)
    runCatching {
        getSystemService(StatusBarManager::class.java).requestAddTileService(
            ComponentName(this, if (status) StatusTile::class.java else GlanceTile::class.java), name,
            Icon.createWithResource(this, if (status) R.drawable.ic_chip_aurum else R.drawable.ic_chartcandlestick), mainExecutor
        ) { result ->
            if (!status && (result == StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED ||
                    result == StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED)) app.recordTile(true)
            when (result) {
                StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED ->
                    app.inform("已添加「$name」，下拉控制中心即可使用", Tone.SUCCESS, guide)
                StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED ->
                    app.inform("控制中心已有「$name」", Tone.SUCCESS, guide)
                StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_NOT_ADDED ->
                    app.inform("未添加「$name」，也可手动添加", guide = guide)
                else -> app.inform("无法自动添加「$name」", Tone.ERROR, guide)
            }
        }
    }.onFailure { app.guide = guide }
}
