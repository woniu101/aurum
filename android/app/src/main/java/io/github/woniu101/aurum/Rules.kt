package io.github.woniu101.aurum

import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.Locale

val china: ZoneOffset = ZoneOffset.ofHours(8)
fun now() = System.currentTimeMillis()
fun money(n: Double?) = n?.let { String.format(Locale.US, "%.2f", it) } ?: "—"
fun sideName(sell: Boolean) = if (sell) "卖出价" else "买入价"
fun clock(time: Long, format: String = "HH:mm:ss") =
    Instant.ofEpochMilli(time).atOffset(china).format(DateTimeFormatter.ofPattern(format))
fun validPrice(value: Double) = value.also { require(it > 0 && it <= 1_000_000) }

data class Quote(val buy: Double, val sell: Double, val previous: Double, val sellPrevious: Double, val stamp: Long) {
    init {
        listOf(buy, sell, previous, sellPrevious).forEach(::validPrice)
        require(stamp >= 1_500_000_000_000)
    }
    fun price(redeem: Boolean) = if (redeem) sell else buy
    fun prev(redeem: Boolean) = if (redeem) sellPrevious else previous
    fun change(redeem: Boolean) = (price(redeem) / prev(redeem) - 1) * 100
    fun fresh(at: Long) = at - stamp in -30_000L..120_000L
    fun label(at: Long) = if (fresh(at)) clock(stamp) else "旧报价 " + clock(stamp, "MM/dd HH:mm")
}
enum class ChipIcon { UP, DOWN, FLAT, BRAND, CHART }
data class ChipContent(val icon: ChipIcon, val text: String)

enum class ChipStyle(val label: String) {
    DIRECTION("涨跌价格"), BRAND("品牌价格"), CHART("行情价格"), PERCENT("涨跌幅");

    // The system supplies the small icon separately. Keep both decimals in the text.
    fun content(quote: Quote?, sell: Boolean, failed: Boolean, at: Long): ChipContent? {
        if (quote == null || failed || !quote.fresh(at)) return null
        val change = quote.change(sell)
        val icon = when {
            this == BRAND -> ChipIcon.BRAND
            this == CHART -> ChipIcon.CHART
            change > 0 -> ChipIcon.UP
            change < 0 -> ChipIcon.DOWN
            else -> ChipIcon.FLAT
        }
        val value = if (this == PERCENT) money(kotlin.math.abs(change)) + "%" else money(quote.price(sell))
        return ChipContent(icon, value)
    }
}

// Zero represents a user-started session without a local countdown.
const val CONTINUOUS = 0
const val MAX_WATCH_MINUTES = 360
val watchIntervals = listOf(1, 2, 5, 10)
fun watchDuration(minutes: Int) = minutes.takeIf { it in CONTINUOUS..MAX_WATCH_MINUTES } ?: CONTINUOUS
fun watchInterval(seconds: Int) = seconds.takeIf { it in watchIntervals } ?: 2
fun watchDeadline(minutes: Int, start: Long): Long? =
    watchDuration(minutes).takeIf { it > 0 }?.let { start + it * 60_000L }

data class PollPlan(
    val visible: Boolean, val foregroundSeconds: Int, val live: Boolean,
    val chipSeconds: Int, val locked: Boolean, val savePower: Boolean
) {
    val saving get() = live && locked && savePower
    fun seconds(focus: Boolean, alert: Boolean): Int = when {
        saving -> if (alert) 15 else 30
        visible && !locked -> if (focus || alert) foregroundSeconds else 10
        live && focus -> chipSeconds
        else -> 15
    }
}

fun percent(value: Double?) = when {
    value == null -> "—"
    value > 0 -> "↗ +${money(value)}%"
    value < 0 -> "↙ ${money(value)}%"
    else -> "0.00%"
}

data class Rule(val id: Long, val bank: Bank, val sell: Boolean, val above: Boolean, val target: Double,
                val repeat: Boolean, val enabled: Boolean = true, val last: Long = 0,
                val armed: Boolean = true, val fired: Long = 0,
                val immediate: Boolean = true, val notify: Boolean = true, val sound: Boolean = true) {
    val condition get() = sideName(sell) + (if (above) " ≥ " else " ≤ ") + money(target)
    fun reached(price: Double): Boolean {
        val current = Math.round(price * 100)
        val limit = Math.round(target * 100)
        return if (above) current >= limit else current <= limit
    }
    fun edited(next: Rule): Rule {
        val same = bank == next.bank && sell == next.sell && above == next.above && target == next.target
        return if (same) copy(repeat = next.repeat, immediate = next.immediate, notify = next.notify, sound = next.sound)
            else next.copy(id = id, enabled = enabled)
    }
    fun state(q: Quote?, at: Long, failed: Boolean) = when {
        !enabled -> if (fired > 0 && !repeat) "已完成" else "已暂停"
        failed || q == null || !q.fresh(at) -> "等待有效行情"
        fired > 0 && at - fired < 60_000 -> "冷却中"
        reached(q.price(sell)) -> "条件已满足"
        else -> "监控中"
    }
    fun evaluate(q: Quote, at: Long): Rule {
        if (!enabled || !q.fresh(at) || q.stamp <= last) return this
        val hit = reached(q.price(sell))
        if (!hit) return copy(last = q.stamp, armed = true)
        if (!armed || (last == 0L && !immediate) || at - fired < 60_000) return copy(last = q.stamp, armed = false)
        return copy(last = q.stamp, armed = false, fired = at, enabled = repeat)
    }
}
fun List<Rule>.nearest(bank: Bank, sell: Boolean, dual: Boolean, quote: Quote?): Rule? =
    filter { it.enabled && it.bank == bank && (dual || it.sell == sell) }
        .minByOrNull { rule -> quote?.let { kotlin.math.abs(it.price(rule.sell) - rule.target) } ?: 0.0 }

data class Event(val bank: Bank, val time: Long, val text: String, val read: Boolean = false,
    val ruleId: Long = 0, val sourceTime: Long = 0, val delivery: String = "历史记录",
    val noticeId: Int = 0, val sell: Boolean = false)
