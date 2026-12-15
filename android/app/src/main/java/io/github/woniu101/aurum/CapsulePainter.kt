package io.github.woniu101.aurum

import androidx.core.graphics.withClip
import androidx.core.graphics.withTranslation
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.os.SystemClock
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import kotlin.math.ceil

internal data class CapsuleVisual(val width: Int, val icon: Boolean, val rate: String,
                                  val hit: Boolean, val count: Int, val price: String)
private val measure = Paint(Paint.ANTI_ALIAS_FLAG).apply {
    isFakeBoldText = true
    fontFeatureSettings = "tnum"
}
internal fun capsuleVisual(opt: CapsuleOptions, q: CapsuleQuote, count: Int, hit: Boolean): CapsuleVisual {
    val icon = opt.style != CapsuleStyle.NUMBER || q.old || hit || (opt.statusFit && count > 0)
    val rate = if (opt.style == CapsuleStyle.MARKET && !hit && !opt.statusFit) q.rate else ""
    measure.textSize = 18f
    val valueWidth = measure.measureText(q.price).coerceAtLeast(51f)
    measure.textSize = 12f
    val spacing = when {
        opt.statusFit -> 0f
        hit -> 45f
        rate.isNotEmpty() -> 7f + measure.measureText(rate)
        else -> 0f
    }
    val width = if (opt.statusFit) 12 + valueWidth + 18
        else 24 + valueWidth + spacing + (if (icon) 21 else 0) + (if (!hit && count > 0) 31 else 0)
    return CapsuleVisual(ceil(width * opt.factor).toInt(),icon,rate,hit,count,q.price)
}

internal class CapsulePainter(private val app: Aurum, private val redraw: () -> Unit) {
    private val ink = Paint(Paint.ANTI_ALIAS_FLAG).apply { fontFeatureSettings = "tnum" }
    private var lastValue = ""
    private var fromValue = ""
    private var source: Pair<Bank, Boolean>? = null
    private var started = 0L
    private val icons = mutableMapOf<Int, android.graphics.drawable.Drawable>()
    private fun icon(canvas: Canvas, id: Int, x: Float, y: Float, size: Int, tint: Color) {
        val d = icons.getOrPut(id) { requireNotNull(app.getDrawable(id)).mutate() }
        d.setTint(tint.toArgb())
        d.setBounds(0,0,size,size)
        canvas.withTranslation(x,y) { d.draw(canvas) }
    }
    private fun label(canvas: Canvas, value: String, x: Float, center: Float, size: Float, color: Color) {
        ink.isFakeBoldText = true
        ink.textSize = size
        ink.style = Paint.Style.FILL
        ink.color = color.toArgb()
        canvas.drawText(value,x,center - (ink.ascent()+ink.descent())/2,ink)
    }

    fun reset() { lastValue = ""; fromValue = "" }

    fun draw(canvas: Canvas, v: CapsuleVisual, q: CapsuleQuote, width: Float, height: Float, preview: Boolean, background: Boolean = true, opt: CapsuleOptions = app.capsule) {
        val palette = Palette(opt.dark(app.dark), app.redUp)
        val bg = if (palette.dark) Color(0xff101216) else palette.panel
        val gold = palette.gold
        canvas.save()
        if (background) {
            val rect = RectF(.5f, .5f, width-.5f, height-.5f)
            val r = height / 2
            ink.style = Paint.Style.FILL
            ink.color = bg.copy(alpha = opt.opacity / 100f).toArgb()
            canvas.drawRoundRect(rect,r,r,ink)
            ink.style = Paint.Style.STROKE
            ink.strokeWidth = if (v.hit) 1.2f else .75f
            ink.color = gold.copy(alpha = if (v.hit) .96f else .53f).toArgb()
            canvas.drawRoundRect(rect,r,r,ink)
        }
        val w = v.width/opt.factor
        val factor = minOf(opt.factor, width/w)
        canvas.translate((width - w*factor)/2, (height - 32f*factor)/2)
        canvas.scale(factor,factor)
        val direction = palette.move(q.change)
        var x = if (!opt.statusFit) 12f else if (v.icon) 6f else 15f
        if (v.icon) {
            when {
                v.hit || (opt.statusFit && v.count > 0) -> icon(canvas,R.drawable.ic_bell_filled,x,8f,16,gold)
                q.old -> icon(canvas,R.drawable.ic_clock3,x,8f,16,gold)
                opt.style == CapsuleStyle.BRAND -> icon(canvas,R.drawable.ic_chip_aurum,x,8f,16,gold)
                q.change == null || q.change == 0.0 -> label(canvas,"–",x+3,16f,16f,palette.dim)
                else -> icon(canvas, if (q.change > 0) R.drawable.ic_arrowupright else R.drawable.ic_arrowdownleft,
                    x-1,7f,18,direction)
            }
            x += if (opt.statusFit) 18f else 21f
        }
        val base = when {
            q.old || q.missing -> palette.dim
            opt.style == CapsuleStyle.NUMBER && opt.colorDigits && q.change != 0.0 -> direction
            else -> palette.text
        }
        val key = app.bank to app.sell
        if (q.old || q.missing || !opt.motion || key != source || preview) reset()
        source = key
        val time = SystemClock.uptimeMillis()
        if (v.price != lastValue) {
            fromValue = lastValue
            started = time
            lastValue = if (q.old || q.missing) "" else v.price
        }
        ink.textSize = 18f
        ink.isFakeBoldText = true
        val priceWidth = ink.measureText(v.price)
        val pad = (51f-priceWidth).coerceAtLeast(0f)/2
        x += pad
        val t = ((time-started)/150f).coerceIn(0f,1f)
        if (t < 1f && fromValue.isNotEmpty() && android.animation.ValueAnimator.areAnimatorsEnabled()) {
            val rise = lastValue.toDouble() > fromValue.toDouble()
            val shift = if (rise) -1f else 1f
            val accent = if (rise) palette.rise else palette.fall
            canvas.withClip(0f,4f,w,28f) {
                var left = x
                lastValue.forEachIndexed { i, digit ->
                    val prev = fromValue.getOrNull(i + fromValue.length - lastValue.length)
                    if (digit == prev) label(canvas,digit.toString(),left,16f,18f,base)
                    else {
                        if (prev != null) label(canvas,prev.toString(),left,16f + 15f*t*shift,18f,base.copy(alpha = 1f-t))
                        label(canvas,digit.toString(),left,16f - 12f*(1f-t)*shift,18f,
                            androidx.compose.ui.graphics.lerp(accent,base,t).copy(alpha = t))
                    }
                    left += ink.measureText(digit.toString())
                }
            }
            redraw()
        } else label(canvas,v.price,x,16f,18f,base)
        x += priceWidth + pad
        if (opt.statusFit) { canvas.restore(); return }
        if (v.hit) label(canvas,"已到价",x+7f,16f,12f,gold)
        else {
            if (v.rate.isNotEmpty()) {
                label(canvas,v.rate,x+7f,16f,12f,direction)
                x += 7f+ink.measureText(v.rate)
            }
            if (v.count > 0) {
                icon(canvas,R.drawable.ic_bell_filled,x+6f,10f,15,gold)
                ink.color = gold.toArgb()
                ink.style = Paint.Style.FILL
                canvas.drawCircle(x+24f,10f,6.5f,ink)
                label(canvas,if(v.count>9) "9+" else v.count.toString(),
                    x+(if(v.count>9) 19f else 21.5f),10f,8f,bg)
            }
        }
        canvas.restore()
    }
}
