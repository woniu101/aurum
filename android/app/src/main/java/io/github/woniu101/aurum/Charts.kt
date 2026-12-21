package io.github.woniu101.aurum

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicText
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

import android.graphics.Canvas as NativeCanvas
import android.graphics.Paint
import android.graphics.Path
import android.graphics.LinearGradient
import android.graphics.Shader
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import java.time.Duration
import java.time.format.DateTimeFormatter
import kotlin.math.roundToInt

@Composable fun Dashboard(app: Aurum, analysis: Boolean, open: (String) -> Unit, go: (Int) -> Unit) {
    val price = app.quote
    val data = app.points
    if (analysis) { Txt("走势分析", 24, bold = true); Gap() }
    Panel(Modifier.fillMaxWidth()) {
        Across {
            Row(Modifier.clickable { open("banks") }.padding(vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
                BankName(app.bank)
                Icon(R.drawable.ic_chevrondown, "切换银行", size = 17)
            }
            Txt(price?.label(app.stamp) ?: "等待报价", 13, if (price?.fresh(app.stamp) == false) c.gold else c.dim)
        }
        if (app.bank in app.failed) Txt(if (price == null) "银行报价暂不可用，稍后重试" else "报价待核验，显示本地缓存", 13, c.gold)
        Gap()
        Row(Modifier.fillMaxWidth()) {
            listOf(false, true).forEach { side ->
                val selected = app.sell == side
                val change = price?.change(side)
                Column(Modifier.weight(1f).clickable { app.select(redemption = side) }
                    .background(if (selected) c.gold.copy(.05f) else Color.Transparent, RoundedCornerShape(9.dp))
                    .padding(horizontal = 9.dp, vertical = 6.dp)) {
                    Txt(sideName(side) + "  元/克", 14, if (selected) c.gold else c.dim)
                    Txt(money(price?.price(side)), 31, if (selected) c.text else c.dim, true)
                    Txt(percent(change), 15, c.move(change), true)
                }
            }
        }
        Gap()
        Options(Period.entries.map { it.label }, app.period.ordinal) { app.select(range = Period.entries[it]) }
        Gap(8)
        val day = app.period == Period.DAY
        app.referenceDay?.let { Txt("暂无当日分时 · $it 参考走势", 13, c.dim) }
        if (!day) Txt("银行参考金价 · 不区分买入与卖出", 13, c.dim)
        if (data.isEmpty()) {
            Box(Modifier.fillMaxWidth().height(174.dp).clickable { app.manual() }, contentAlignment = Alignment.Center) {
                Txt(if (app.chartError) "暂无走势，轻触重试" else "正在读取走势…", 15, c.dim)
            }
        } else {
            if (app.chartError) Txt("刷新失败，保留上次走势", 13, c.gold)
            Chart(data, app.period, analysis)
        }
        Gap(10)
        Line()
        Gap(10)
        Across {
            Column {
                Txt("${sideName(app.sell).take(2)}昨收  ${money(price?.prev(app.sell))}", 14, c.dim)
                Txt("价差  ${money(price?.let { it.buy - it.sell })} 元/克", 13, c.dim)
            }
            Action("＋ 设提醒") { open("rule") }
        }
    }
    Gap(17)
    if (!analysis) {
        Across {
            Txt("银行报价", 19, bold = true)
            Txt(sideName(app.sell) + "  ·  元/克", 14, c.dim)
        }
        Gap(10)
        Bank.entries.chunked(2).forEach { pair ->
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                pair.forEach { b ->
                    val q = app.quotes[b]
                    val change = q?.change(app.sell)
                    Panel(Modifier.weight(1f).clickable { app.select(b) }, b == app.bank) {
                        BankName(b)
                        Gap(5)
                        Txt(money(q?.price(app.sell)), 23, bold = true)
                        Across {
                            Txt(percent(change), 13, c.move(change), true)
                            Txt(when { b in app.failed -> "异常"; q?.fresh(app.stamp) == false -> "旧报价"; else -> "" }, 12, c.dim)
                        }
                    }
                }
            }
            Gap(9)
        }
        Across {
            Txt("京东公开报价 · 北京时间", 13, c.dim)
            Action("走势分析") { go(1) }
        }
    } else if (data.isNotEmpty()) {
        Panel(Modifier.fillMaxWidth()) {
            Txt("区间数据", 18, bold = true)
            Gap()
            Across {
                val hi = data.maxOf { it.high }
                val lo = data.minOf { it.low }
                listOf("最高" to hi, "最低" to lo, "振幅（元）" to hi-lo).forEach { (label,n) ->
                    Column { Txt(label, 14, c.dim); Txt(money(n), 19, bold = true) }
                }
            }
            Gap()
            Txt("${data.first().time.toLocalDate()} 至 ${data.last().time.toLocalDate()} · 北京时间", 13, c.dim)
        }
    }
}

@Composable fun Chart(data: List<Point>, period: Period, large: Boolean) {
    val colors = c
    var cursor by remember(data) { mutableIntStateOf(-1) }
    val selected = data.getOrNull(cursor)
    val intraday = period == Period.DAY || period == Period.FIVE
    val pattern = when (period) { Period.DAY -> "HH:mm"; Period.FIVE -> "MM/dd HH:mm"; else -> "yyyy/MM/dd" }
    Canvas(Modifier.fillMaxWidth().height(if (large) 250.dp else 166.dp).pointerInput(data) {
        awaitEachGesture {
            val down = awaitFirstDown(false)
            fun nearest(x: Float) = ((x / size.width).coerceIn(0f, 1f) * data.lastIndex).roundToInt()
            cursor = nearest(down.position.x)
            do {
                val move = awaitPointerEvent().changes.first()
                if (kotlin.math.abs(move.position.x - down.position.x) > 5) move.consume()
                cursor = nearest(move.position.x)
            } while (move.pressed)
            cursor = -1
        }
    }) {
        val native = drawContext.canvas.nativeCanvas
        val p = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = colors.line.toArgb(); strokeWidth = 1.dp.toPx() }
        val top = 22.dp.toPx()
        val bottom = size.height - top
        for (n in 0..3) {
            val y = top + (bottom-top)*n/3
            native.drawLine(0f, y, size.width, y, p)
        }
        drawSeries(native, data, size.width, top, bottom, colors, density, period == Period.K, intraday, cursor, showExtremes = true)
    }
    Across {
        val format = DateTimeFormatter.ofPattern(if (period == Period.DAY) "HH:mm" else "MM/dd")
        (0..3).map { data.lastIndex * it / 3 }.distinct().forEach { Txt(data[it].time.format(format), 12, c.dim) }
    }
    if (selected != null) {
        Txt(selected.time.format(DateTimeFormatter.ofPattern(pattern)) + "    " + money(selected.price) + " 元/克", 14, c.gold, true)
        if (period == Period.K) Txt("开 ${money(selected.open)}   高 ${money(selected.high)}   低 ${money(selected.low)}", 13, c.dim)
    }
}

fun drawSeries(canvas: NativeCanvas, points: List<Point>, width: Float, top: Float, bottom: Float,
               colors: Palette, scale: Float, candles: Boolean = false, gaps: Boolean = true, cursor: Int = -1,
               showExtremes: Boolean = false) {
    if (points.isEmpty()) return
    val hi = points.maxOf { it.high }
    val lo = points.minOf { it.low }
    val step = width / points.size
    fun x(i: Int) = if (candles) (i+.5f)*step else scale*3 + (width-6*scale)*i/points.lastIndex.coerceAtLeast(1)
    fun y(n: Double) = if (hi == lo) (top+bottom)/2 else bottom - ((n-lo)/(hi-lo)).toFloat()*(bottom-top)
    val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { strokeJoin = Paint.Join.ROUND; strokeCap = Paint.Cap.ROUND }
    val gold = colors.gold.toArgb()
    if (candles) points.forEachIndexed { i, v ->
        paint.color = colors.move(v.price-v.open).toArgb()
        paint.strokeWidth = scale
        canvas.drawLine(x(i), y(v.low), x(i), y(v.high), paint)
        paint.strokeWidth = step*.55f
        canvas.drawLine(x(i), y(v.open), x(i), y(v.price), paint)
    } else {
        val path = Path()
        var first = 0
        fun segment(last: Int) {
            paint.color = gold
            paint.style = Paint.Style.STROKE
            paint.strokeWidth = scale*1.8f
            canvas.drawPath(path, paint)
            paint.style = Paint.Style.FILL
            if (last == first) canvas.drawCircle(x(last), y(points[last].price), 1.5f*scale, paint)
            path.lineTo(x(last), bottom)
            path.lineTo(x(first), bottom)
            path.close()
            paint.shader = LinearGradient(0f, top, 0f, bottom, colors.gold.copy(.23f).toArgb(), colors.gold.copy(.01f).toArgb(), Shader.TileMode.CLAMP)
            canvas.drawPath(path, paint)
            paint.shader = null
            path.reset()
        }
        points.forEachIndexed { i, v ->
            if (i > 0 && gaps && Duration.between(points[i-1].time, v.time).toMinutes() > 5) {
                segment(i-1)
                first = i
            }
            if (i == first) path.moveTo(x(i), y(v.price)) else path.lineTo(x(i), y(v.price))
        }
        segment(points.lastIndex)
    }
    if (showExtremes) {
        paint.textSize = 13*scale
        paint.textAlign = Paint.Align.CENTER
        paint.isFakeBoldText = true
        fun mark(i: Int, value: Double, offset: Int) {
            paint.color = gold
            canvas.drawCircle(x(i), y(value), 3*scale, paint)
            paint.color = colors.text.toArgb()
            val half = (paint.measureText(money(value))/2).coerceAtMost(width/2)
            canvas.drawText(money(value), x(i).coerceIn(half,width-half), y(value)+offset*scale, paint)
        }
        mark(points.indexOfFirst { it.high == hi }, hi, -9)
        if (lo != hi) mark(points.indexOfFirst { it.low == lo }, lo, 18)
    }
    if (cursor in points.indices) {
        paint.color = gold
        paint.strokeWidth = scale
        canvas.drawLine(x(cursor), top, x(cursor), bottom, paint)
        canvas.drawCircle(x(cursor), y(points[cursor].price), 4*scale, paint)
    }
}
