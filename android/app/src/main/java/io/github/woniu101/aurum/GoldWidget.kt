package io.github.woniu101.aurum

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.os.Bundle
import android.view.View
import android.widget.RemoteViews
import androidx.compose.ui.graphics.toArgb
import kotlinx.coroutines.*

internal data class WidgetLayout(val width: Int, val height: Int, val narrowSell: Boolean) {
    val wide get() = width >= 245
    val sell get() = !wide && narrowSell
    val showTrend get() = height >= 140 && width >= 110
    fun chartKey(bank: Bank) = if (showTrend) SeriesKey(bank, sell, Period.DAY) else null
}

class GoldWidget : AppWidgetProvider() {
    companion object {
        private const val REFRESH = "io.github.woniu101.aurum.REFRESH"
        private const val SWITCH = "io.github.woniu101.aurum.SWITCH"
        private const val flags = PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        private data class Trend(val bitmap: Bitmap, val date: String, val reference: Boolean)
        private val charts = mutableMapOf<SeriesKey, Trend>()
        private val requestedAt = mutableMapOf<SeriesKey, Long>()
        fun resetCharts() {
            charts.clear()
            requestedAt.clear()
        }
        private fun layout(app: Aurum, manager: AppWidgetManager, id: Int): WidgetLayout {
            val options = manager.getAppWidgetOptions(id)
            val portrait = app.resources.configuration.orientation == android.content.res.Configuration.ORIENTATION_PORTRAIT
            return WidgetLayout(
                options.getInt(if (portrait) AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH else AppWidgetManager.OPTION_APPWIDGET_MAX_WIDTH),
                options.getInt(if (portrait) AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT else AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT),
                app.prefs.getInt("side$id", 0) == 1)
        }

        private suspend fun fetchTrend(key: SeriesKey, endpoint: String): Trend? = withContext(Dispatchers.IO) {
            runCatching {
                val data = Market.chart(key, endpoint)
                if (data.points.size < 2) return@runCatching null
                val bitmap = Bitmap.createBitmap(680, 140, Bitmap.Config.ARGB_8888)
                drawSeries(Canvas(bitmap), data.points, 680f, 8f, 132f, Palette(true, true), 2.5f)
                val day = data.referenceDay ?: data.points.last().time.toLocalDate().toString()
                Trend(bitmap, day.takeLast(5), data.referenceDay != null)
            }.getOrNull()
        }

        private fun requestTrends(app: Aurum, keys: Set<SeriesKey>, force: Boolean): Job? {
            val tick = android.os.SystemClock.elapsedRealtime()
            val due = keys.filter { key ->
                val previous = requestedAt[key]
                previous == null || tick - previous >= when {
                    force -> 1000L
                    key !in charts -> 60_000L
                    else -> 300_000L
                }
            }
            if (due.isEmpty()) return null
            val revision = app.revision
            val endpoint = app.endpoint
            due.forEach { requestedAt[it] = tick }
            return CoroutineScope(Dispatchers.Main.immediate).launch {
                due.map { key ->
                    async { key to fetchTrend(key, endpoint) }
                }.awaitAll().forEach { (key, trend) ->
                    if (revision == app.revision && requestedAt[key] == tick && trend != null) charts[key] = trend
                }
                if (revision == app.revision) drawAll(app, refreshTrends = false)
            }
        }
        private fun provider(app: Aurum) = ComponentName(app, GoldWidget::class.java)
        fun reload(app: Aurum, id: Int) {
            app.sendBroadcast(Intent(app, GoldWidget::class.java).setAction(REFRESH)
                .putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id))
        }
        private const val PINNED = "io.github.woniu101.aurum.PINNED"
        fun pin(app: Aurum) {
            val manager = AppWidgetManager.getInstance(app)
            val before = ids(app).toSet()
            val requested = runCatching {
                // Verify actual host IDs, so no mutable extras are needed from the launcher.
                val callback = PendingIntent.getBroadcast(app, 0,
                    Intent(app, GoldWidget::class.java).setAction(PINNED), flags)
                manager.isRequestPinAppWidgetSupported && manager.requestPinAppWidget(provider(app), null, callback)
            }.getOrDefault(false)
            if (requested) app.watchPin(before)
            else app.guide = Guide.WIDGET
        }
        fun checkPin(app: Aurum) {
            app.widgetIds = ids(app)
            val before = app.pinBefore ?: return
            if (app.widgetIds.any { it !in before }) {
                app.pinBefore = null
                app.pinTimer?.cancel()
                app.inform("桌面已接收小组件，请在各屏查看", Tone.SUCCESS, Guide.WIDGET)
            }
        }
        fun selected(app: Aurum, id: Int): Bank {
            val name = app.prefs.getString("widget$id", null)
            if (name == null) app.prefs.edit().putString("widget$id", app.bank.name).apply()
            return name?.let { Bank.valueOf(it) } ?: app.bank
        }
        fun ids(app: Aurum) = AppWidgetManager.getInstance(app).getAppWidgetIds(provider(app)).toList()
        fun drawAll(app: Aurum, refreshTrends: Boolean = true) {
            val keys = mutableSetOf<SeriesKey>()
            val manager = AppWidgetManager.getInstance(app)
            checkPin(app)
            app.widgetIds.forEach { id ->
                val b = selected(app, id)
                val q = app.quotes[b]
                val layout = layout(app, manager, id)
                val (width, height) = layout
                val config = app.resources.configuration
                val wide = layout.wide
                val tall = height >= 105
                val roomy = height >= 178
                val sell = layout.sell
                val chartKey = layout.chartKey(b)
                if (chartKey != null) keys.add(chartKey)
                val chart = chartKey?.let { charts[it] }
                val dark = when (app.prefs.getInt("theme$id", 0)) {
                    1 -> false
                    2 -> true
                    else -> (config.uiMode and android.content.res.Configuration.UI_MODE_NIGHT_MASK) == android.content.res.Configuration.UI_MODE_NIGHT_YES
                }
                val colors = Palette(dark, app.redUp)
                val v = RemoteViews(app.packageName, R.layout.widget)
                fun px(dp: Int) = (dp * app.resources.displayMetrics.density).toInt()
                val pad = px(if (roomy) 15 else if (tall) 7 else 0)
                val edge = px(if (roomy) 17 else 10)
                v.setViewPadding(R.id.widget_body, edge, pad, edge, pad)
                // Keep price and change grouped while the chart is unavailable.
                val bottom = if (chart == null) (height - if (roomy) 136 else 120).coerceAtLeast(0) / 2 else 0
                v.setViewPadding(R.id.values, 0, 0, 0, px(bottom))
                fun visible(view: Int, show: Boolean) = v.setViewVisibility(view, if (show) View.VISIBLE else View.GONE)
                fun intent(action: String) = PendingIntent.getBroadcast(app, id,
                    Intent(app, GoldWidget::class.java).setAction(action).putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id), flags)
                v.setImageViewResource(R.id.paper, if (dark) R.drawable.widget_bg else R.drawable.widget_light)
                v.setInt(R.id.paper, "setImageAlpha", app.prefs.getInt("opacity$id", 100) * 255 / 100)
                v.setInt(R.id.refresh, "setColorFilter", colors.gold.toArgb())
                v.setOnClickPendingIntent(R.id.refresh, intent(REFRESH))
                v.setOnClickPendingIntent(R.id.bank, intent(SWITCH))
                fun open(side: Boolean) = PendingIntent.getActivity(app, id,
                    Intent(app, MainActivity::class.java).setAction("widget").setData(android.net.Uri.parse("aurum://widget/$id/$side"))
                        .putExtra("bank", b.name).putExtra("sell", side), flags)
                val primary = open(sell)
                val secondary = open(true)
                listOf(R.id.widget, R.id.price, R.id.change, R.id.time).forEach { v.setOnClickPendingIntent(it, primary) }
                listOf(R.id.second, R.id.other, R.id.other_change).forEach { v.setOnClickPendingIntent(it, secondary) }
                v.setOnClickPendingIntent(R.id.spark, primary)
                v.setContentDescription(R.id.spark, if (sell) "卖出分时走势" else "买入分时走势")
                val stale = q != null && (!q.fresh(now()) || b in app.failed)
                val bank = if (wide || (tall && width >= 148)) b.title else b.title.take(2)
                val heading = bank + " · " + (if (wide) "积存金" else sideName(sell))
                v.setTextViewText(R.id.bank, if (stale && !tall) "$heading  旧" else heading)
                v.setTextColor(R.id.bank, colors.gold.toArgb())
                visible(R.id.refresh, wide || width >= 140)
                visible(R.id.second, wide)
                fun price(view: Int, change: Int, side: Boolean) {
                    val delta = q?.change(side)
                    val marker = when {
                        stale || delta == null -> ""
                        delta > 0 -> "↗ "
                        delta < 0 -> "↙ "
                        else -> "– "
                    }
                    val prefix = if (wide) (if (side) "卖 " else "买 ") else ""
                    v.setInt(view, "setGravity", if (tall) android.view.Gravity.BOTTOM else android.view.Gravity.CENTER_VERTICAL)
                    v.setTextViewText(view, prefix + (if (tall) "" else marker) + money(q?.price(side)))
                    v.setTextColor(view, (if (stale) colors.dim else if (!tall) colors.move(delta) else colors.text).toArgb())
                    visible(change, tall)
                    v.setTextViewText(change, percent(delta))
                    v.setTextColor(change, colors.move(delta).toArgb())
                }
                price(R.id.price, R.id.change, sell)
                if (wide) price(R.id.other, R.id.other_change, true)
                val stamp = q?.let { clock(it.stamp, if (!wide && stale && width < 140) "MM/dd" else "MM/dd HH:mm") } ?: "等待报价"
                val time = if (stale) "旧报价  $stamp" else stamp
                val unread = app.events.count { !it.read && it.bank == b }
                val goal = app.rules.nearest(b, sell, wide, q)
                visible(R.id.reminder_icon, wide && (unread > 0 || goal != null))
                v.setImageViewResource(R.id.reminder_icon, if (unread > 0) R.drawable.ic_bell_filled else R.drawable.ic_bell)
                v.setInt(R.id.reminder_icon,"setColorFilter",colors.gold.toArgb())
                visible(R.id.reminders, wide && unread > 0)
                v.setTextColor(R.id.reminders, colors.gold.toArgb())
                v.setTextViewText(R.id.reminders, if (unread > 99) "99+" else unread.toString())
                val openReminders = PendingIntent.getActivity(app, id,
                    Intent(app, MainActivity::class.java).setAction("alerts").putExtra("alertBank", b.name), flags)
                v.setOnClickPendingIntent(R.id.reminders,openReminders)
                v.setOnClickPendingIntent(R.id.reminder_icon,openReminders)
                val goalText = if (roomy && wide && goal != null && q != null && !stale) {
                    val price = q.price(goal.sell)
                    " · " + goal.condition + if (goal.reached(price)) " 已满足" else " 差 " + money(kotlin.math.abs(price - goal.target))
                } else ""
                visible(R.id.time, tall)
                v.setTextColor(R.id.time, colors.dim.toArgb())
                val chartLabel = when {
                    chart == null -> ""
                    chart.reference -> chart.date + " 参考"
                    wide -> chart.date + " 买入分时"
                    else -> "分时"
                }
                val footer = when {
                    chart?.reference == true -> (if (stale) "旧报价" else q?.let { clock(it.stamp, "HH:mm") } ?: "—") + " · " + chartLabel
                    goalText.isNotEmpty() -> clock(q!!.stamp, "HH:mm") + goalText
                    chart == null || (!wide && stale) -> time
                    else -> time + "  ·  " + chartLabel
                }
                v.setTextViewText(R.id.time, footer)
                visible(R.id.spark, chart != null)
                if (chart != null) {
                    v.setImageViewBitmap(R.id.spark, chart.bitmap)
                    v.setInt(R.id.spark, "setColorFilter", colors.gold.toArgb())
                }
                manager.updateAppWidget(id, v)
            }
            if (refreshTrends && (app.visible || app.monitoring)) requestTrends(app, keys, force = false)
        }
    }

    override fun onReceive(context: Context, intent: Intent) {
        val app = context.applicationContext as Aurum
        val manager = AppWidgetManager.getInstance(app)
        if (intent.action == PINNED) {
            checkPin(app)
            return
        }
        if (intent.action == SWITCH || intent.action == REFRESH) {
            val id = intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, -1)
            if (id !in manager.getAppWidgetIds(provider(app))) return
            if (intent.action == SWITCH) {
                val bank = Bank.entries[(selected(app, id).ordinal + 1) % Bank.entries.size]
                app.prefs.edit().putString("widget$id", bank.name).apply()
            }
            onUpdate(context, manager, intArrayOf(id))
        } else super.onReceive(context, intent)
    }

    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) {
        val app = context.applicationContext as Aurum
        drawAll(app, refreshTrends = false)
        val banks = ids.map { selected(app, it) }.toSet()
        val keys = ids.asSequence().mapNotNull { layout(app, manager, it).chartKey(selected(app, it)) }.toSet()
        val pending = goAsync()
        val scope = CoroutineScope(Dispatchers.Main)
        // End the broadcast on time even when an HTTPS read is still unwinding.
        val update = scope.launch {
            val trends = requestTrends(app, keys, force = true)
            app.refresh(true, banks)
            trends?.join()
        }
        scope.launch {
            try {
                withTimeoutOrNull(8000) { update.join() }
            } finally { pending.finish() }
        }
    }

    override fun onAppWidgetOptionsChanged(context: Context, manager: AppWidgetManager, id: Int, options: Bundle) {
        val app = context.applicationContext as Aurum
        val key = layout(app, manager, id).chartKey(selected(app, id))
        if (key != null && key !in charts) onUpdate(context, manager, intArrayOf(id))
        else drawAll(app)
    }
    override fun onDeleted(context: Context, ids: IntArray) {
        val prefs = (context.applicationContext as Aurum).prefs.edit()
        ids.forEach { prefs.remove("widget$it").remove("side$it").remove("theme$it").remove("opacity$it") }
        prefs.apply()
        val app = context.applicationContext as Aurum
        app.widgetIds = app.widgetIds - ids.toSet()
    }
}
