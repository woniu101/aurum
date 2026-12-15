package io.github.woniu101.aurum

import org.json.JSONObject
import kotlin.math.roundToInt

const val CAPSULE = 4
enum class CapsuleStyle(val title: String) {
    DIRECTION("涨跌价格"), NUMBER("纯净数字"), MARKET("行情胶囊"), BRAND("品牌价格")
}

data class CapsuleOptions(
    val style: CapsuleStyle = CapsuleStyle.DIRECTION, val size: Int = 1,
    val tone: Int = 0, val opacity: Int = 95, val colorDigits: Boolean = true,
    val motion: Boolean = true, val unread: Boolean = true, val locked: Boolean = false,
    val passthrough: Boolean = false, val seconds: Int = 2,
    val anchor: Int = 1, val y: Float = 0f,
    val statusFit: Boolean = false, val statusRight: Boolean = false,
    val shiftX: Int = 0, val shiftY: Int = 0
) {
    val pass get() = statusFit || passthrough
    val height get() = if (statusFit) 20 + size * 2 else 28 + size * 4
    val factor get() = height / 32f
    fun dark(appDark: Boolean) = tone == 0 || (tone == 2 && appDark)
    fun snapped(horizontal: Float, vertical: Float, nearTop: Boolean): CapsuleOptions {
        val side = when {
            nearTop && horizontal in .25f.. .75f -> 1
            horizontal < .5f -> 0
            else -> 2
        }
        return copy(anchor = side, y = if (nearTop) 0f else vertical.coerceIn(0f,1f))
    }
    fun json(): JSONObject = JSONObject().put("style", style.name).put("size",size).put("tone",tone)
        .put("opacity",opacity).put("colorDigits",colorDigits).put("motion",motion).put("unread",unread)
        .put("locked",locked).put("passthrough",passthrough).put("seconds",seconds).put("anchor",anchor).put("y",y.toDouble())
        .put("statusFit",statusFit).put("statusRight",statusRight).put("shiftX",shiftX).put("shiftY",shiftY)
    companion object {
        fun read(data: JSONObject) = CapsuleOptions(
            CapsuleStyle.entries.firstOrNull { it.name == data.optString("style") } ?: CapsuleStyle.DIRECTION,
            data.optInt("size",1).coerceIn(0,2), data.optInt("tone",0).coerceIn(0,2),
            data.optInt("opacity",95).coerceIn(60,100), data.optBoolean("colorDigits",true),
            data.optBoolean("motion",true), data.optBoolean("unread",true), data.optBoolean("locked"),
            data.optBoolean("passthrough"), watchInterval(data.optInt("seconds",2)),
            data.optInt("anchor",1).coerceIn(0,2), data.optDouble("y",0.0).toFloat().takeIf { it.isFinite() }?.coerceIn(0f,1f) ?: 0f,
            data.optBoolean("statusFit") && android.os.Build.VERSION.SDK_INT >= 30,
            data.optBoolean("statusRight"), data.optInt("shiftX").coerceIn(-48,48),
            data.optInt("shiftY").coerceIn(-12,12))
    }
}

internal data class CapsuleQuote(val price: String, val change: Double?, val old: Boolean, val missing: Boolean) {
    val rate get() = when {
        old || change == null -> ""
        else -> (if (change > 0) "+" else "") + money(change) + "%"
    }
    companion object {
        fun from(q: Quote?, sell: Boolean, failed: Boolean, at: Long) =
            CapsuleQuote(money(q?.price(sell)), q?.change(sell), q != null && (failed || !q.fresh(at)), q == null)
    }
}

internal fun Aurum.capsuleQuote() = CapsuleQuote.from(quote, sell, bank in failed, now())
internal fun Aurum.capsuleCount() = if (capsule.unread) events.count { !it.read && it.bank == bank && it.sell == sell } else 0
internal fun Event.highlight(at: Long, bank: Bank, sell: Boolean) =
    !read && this.bank == bank && this.sell == sell && at - time in 0L until 5000L
internal fun overlayOpacity(pass: Boolean, platformLimit: Float) =
    if (pass) minOf(.8f, platformLimit) else 1f

internal fun capsulePlan(visible: Boolean, foreground: Int, nativeSeconds: Int?, capsuleSeconds: Int?,
                          locked: Boolean, savePower: Boolean, unchanged: Int): PollPlan {
    val both = capsuleSeconds != null && nativeSeconds != null
    val focus = when {
        capsuleSeconds == null -> nativeSeconds ?: 15
        both -> minOf(capsuleSeconds, nativeSeconds!!)
        unchanged >= 15 -> maxOf(10, capsuleSeconds)
        unchanged >= 6 -> maxOf(5, capsuleSeconds)
        else -> capsuleSeconds
    }
    return PollPlan(visible, foreground, nativeSeconds != null || capsuleSeconds != null, focus, locked, savePower || capsuleSeconds != null)
}

internal data class TopSlot(val x: Int, val y: Int)
// Keep the entire pill on one side of the camera. Reserve space for the clock and connectivity icons.
internal fun slotBounds(width: Int, bar: Int, w: Int, h: Int, gapLeft: Int, gapRight: Int,
                        clockEnd: Int, iconsStart: Int, right: Boolean): SlotBounds? {
    val min = if (right) gapRight else clockEnd
    val max = (if (right) iconsStart else gapLeft) - w
    if (width <= 0 || h <= 0 || h > bar || w <= 0 || min > max || min < 0 || max + w > width) return null
    return SlotBounds(min..max, 0..bar-h)
}

internal data class ShiftLimits(val x: IntRange, val y: IntRange) {
    fun clamp(opt: CapsuleOptions) = opt.copy(shiftX = opt.shiftX.coerceIn(x), shiftY = opt.shiftY.coerceIn(y))
}

// The recommended position allows extra space for notification icons. It is
// the zero offset, not a hard stop for manual adjustments.
internal fun adjustableSlot(width: Int, bar: Int, w: Int, h: Int, left: Int, right: Int,
                            rightSide: Boolean, density: Float): SlotBounds? {
    fun px(dp: Int) = (dp * density).roundToInt()
    fun reserve(clock: Int, icons: Int, gap: Int, pill: Int) =
        slotBounds(width, bar, pill, h, left-px(gap), right+px(gap), px(clock), width-px(icons), rightSide)
    val available = reserve(54, 72, 2, w) ?: return null
    // Anchor the inner edge of the old pill while giving its new compact
    // content the extra space towards the camera.
    val formerWidth = w + (h * 15f / 32f).roundToInt()
    val preferred = reserve(96, 100, 6, formerWidth) ?: reserve(80, 96, 6, formerWidth)
        ?: reserve(54, 72, 6, formerWidth) ?: return available
    val origin = preferred.at(0, 0).x + if (rightSide) formerWidth-w else 0
    return available.copy(cx = origin.coerceIn(available.x))
}

internal data class SlotBounds(val x: IntRange, val y: IntRange, val cx: Int = (x.first + x.last) / 2) {
    private val cy = y.last / 2
    fun at(dx: Int, dy: Int) = TopSlot((cx+dx).coerceIn(x), (cy+dy).coerceIn(y))
    // Use the same pixel rounding as WindowManager, including fractional display densities.
    fun limits(density: Float): ShiftLimits {
        fun range(center: Int, span: IntRange, limit: Int): IntRange {
            val candidates = -limit..limit
            fun fits(n: Int) = center + (n * density).roundToInt() in span
            return candidates.first(::fits)..candidates.last(::fits)
        }
        return ShiftLimits(range(cx,x,48), range(cy,y,12))
    }
}
