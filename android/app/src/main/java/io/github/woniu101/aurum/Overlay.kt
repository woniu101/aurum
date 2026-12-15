package io.github.woniu101.aurum

import android.content.Intent
import android.content.res.Configuration
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.RectF
import android.provider.Settings
import android.view.*
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import kotlin.math.roundToInt

fun Aurum.nearestRule(): Rule? = rules.nearest(bank, sell, mode == 2, quote)
private val pricePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 24f; isFakeBoldText = true }
fun Aurum.peekWidth() = when (mode) {
    0 -> 43 + kotlin.math.ceil(pricePaint.measureText(money(quote?.buy))).toInt()
    1 -> 240
    2 -> 266
    CAPSULE -> capsuleVisual(capsule, capsuleQuote(), capsuleCount(), false).width
    else -> 282
}
fun Aurum.peekHeight() = if (mode == CAPSULE) capsule.height else listOf(49, 99, 157, 190)[mode] +
    if (mode >= 2 && nearestRule() != null) 25 else 0

class Overlay(private val app: Aurum, private val preview: Boolean = false, private val close: () -> Unit) : View(app) {
    private val wm = app.getSystemService(WindowManager::class.java)
    private val metrics get() = resources.displayMetrics
    private val scale get() = metrics.density
    private fun px(n: Int) = (n * scale).roundToInt()
    private val params = WindowManager.LayoutParams(
        0, 0, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
        WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
        PixelFormat.TRANSLUCENT
    ).apply { gravity = Gravity.TOP or Gravity.LEFT }
    private val maxY get() = (metrics.heightPixels - params.height - px(76)).coerceAtLeast(0)
    private val maxX get() = (metrics.widthPixels - params.width).coerceAtLeast(0)
    private val bounds = RectF()
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val positionKey get() = if (app.mode == 0) "microPosition" else "position"
    private val rightKey get() = if (app.mode == 0) "microRight" else "right"
    private var lastMode = -1
    private val isPill get() = app.mode == CAPSULE
    internal var placement: CapsuleOptions? = null
    private val options get() = placement ?: app.capsule
    private val pinned get() = if (isPill) app.capsule.locked else app.locked
    private val painter = CapsulePainter(app) { postInvalidateOnAnimation() }
    var demoHit = false
    private var expanded = false
    private var progress = 0f
    private var compactWidth = 0
    private var targetWidth = 0
    private var widthAnimation: android.animation.ValueAnimator? = null
    private val detailHeight get() = 190 + if (app.nearestRule() != null) 25 else 0
    private fun syncWidth() {
        val target = visual(app.capsuleQuote()).width
        if (target == targetWidth) return
        targetWidth = target
        widthAnimation?.cancel()
        if (compactWidth == 0 || expanded || progress > 0f || !options.motion || placement != null || !isShown) {
            compactWidth = target
            return
        }
        widthAnimation = android.animation.ValueAnimator.ofInt(compactWidth, target).apply {
            duration = 180
            addUpdateListener {
                compactWidth = it.animatedValue as Int
                layoutWindow()
                invalidate()
            }
            start()
        }
    }
    private var animation: android.animation.ValueAnimator? = null
    private var longPressed = false
    private var pressing = false
    private val detail get() = !isPill || expanded
    private val autoFold = Runnable { if (!pressing && expanded) expand(false) }
    private val clearHit = Runnable { if (isAttachedToWindow && !preview) render() }
    private val quickSettings = Runnable {
        if (isPill && pressing && !dragging) {
            longPressed = true
            performHapticFeedback(HapticFeedbackConstants.LONG_PRESS)
            open("capsule")
        }
    }
    private fun activeHit(): Boolean {
        if (preview) return demoHit
        val hit = app.capsuleHit ?: return false
        return !app.muted() && !app.screenLocked && hit.highlight(now(), app.bank, app.sell) &&
            app.events.any { it.noticeId == hit.noticeId && !it.read }
    }
    private fun visual(q: CapsuleQuote) = capsuleVisual(options,q,app.capsuleCount(),activeHit() && (preview || (!q.old && !q.missing)))
    private val alphaLimit by lazy {
        if (android.os.Build.VERSION.SDK_INT >= 31)
            app.getSystemService(android.hardware.input.InputManager::class.java).maximumObscuringOpacityForTouch
        else 1f
    }
    private fun scheduleFold() {
        removeCallbacks(autoFold)
        if (expanded && !pressing) postDelayed(autoFold, 5000)
    }
    private fun expand(value: Boolean) {
        animation?.cancel()
        expanded = value
        scheduleFold()
        val target = if (value) 1f else 0f
        animation = android.animation.ValueAnimator.ofFloat(progress, target).apply {
            duration = 220
            addUpdateListener {
                progress = it.animatedValue as Float
                layoutWindow()
                invalidate()
            }
            start()
        }
    }
    private fun resetCapsule() {
        animation?.cancel()
        animation = null
        widthAnimation?.cancel()
        widthAnimation = null
        compactWidth = 0
        targetWidth = 0
        expanded = false
        progress = 0f
        pressing = false
        dragging = false
        probe = null
        removeCallbacks(inspect)
        removeCallbacks(autoFold)
        removeCallbacks(clearHit)
        removeCallbacks(quickSettings)
        painter.reset()
    }
    override fun onVisibilityChanged(changedView: View, visibility: Int) {
        super.onVisibilityChanged(changedView,visibility)
        if (visibility != VISIBLE && isAttachedToWindow && isPill) resetCapsule()
    }
    private var dragging = false
    private var x0 = 0f
    private var y0 = 0f
    private var left = 0
    private var top = 0
    private var probe: Float? = null
    private val inspect = Runnable {
        if (!dragging && (app.mode == 3 || expanded) && app.intraday.isNotEmpty()) {
            probe = x0 - left
            performHapticFeedback(HapticFeedbackConstants.LONG_PRESS)
            invalidate()
        }
    }

    private var inStatusBar = false
    @android.annotation.TargetApi(30)
    private fun slotBounds(w: Int, h: Int, rightSide: Boolean): SlotBounds? {
        val info = wm.currentWindowMetrics
        val screen = info.bounds
        if (screen.width() >= screen.height()) return null
        val bar = info.windowInsets.getInsetsIgnoringVisibility(WindowInsets.Type.statusBars()).top
        val camera = info.windowInsets.displayCutout?.boundingRects?.filter { it.top < bar && it.bottom > 0 }
            .orEmpty()
        val left = camera.minOfOrNull { it.left } ?: screen.width()/2
        val right = camera.maxOfOrNull { it.right } ?: screen.width()/2
        return adjustableSlot(screen.width(), bar, w, h, left, right, rightSide, scale)
    }
    internal fun limits(opt: CapsuleOptions): ShiftLimits? {
        if (!opt.statusFit || android.os.Build.VERSION.SDK_INT < 30) return null
        val width = capsuleVisual(opt, app.capsuleQuote(), app.capsuleCount(), false).width
        return slotBounds(px(width), px(opt.height), opt.statusRight)?.limits(scale)
    }
    internal fun placementRestricted(): Boolean {
        if (!isAttachedToWindow || !inStatusBar) return false
        val location = IntArray(2)
        getLocationOnScreen(location)
        return kotlin.math.abs(location[1] - params.y) > 1 || kotlin.math.abs(location[0] - params.x) > 1
    }
    private fun resize() {
        lastMode = app.mode
        val pass = isPill && options.pass
        val noTouch = WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
        params.flags = if (pass) params.flags or noTouch else params.flags and noTouch.inv()
        params.alpha = if (pass) overlayOpacity(true, alphaLimit) else 1f
        inStatusBar = false
        if (isPill) {
            val opt = options
            val compact = compactWidth.takeIf { it > 0 } ?: visual(app.capsuleQuote()).width
            val fullHeight = detailHeight
            params.width = px((compact + (282-compact)*progress).roundToInt()).coerceAtMost(metrics.widthPixels)
            params.height = px((opt.height + (fullHeight-opt.height)*progress).roundToInt())
            params.x = when (opt.anchor) {
                0 -> minOf(px(4), maxX)
                2 -> (maxX - px(4)).coerceAtLeast(0)
                else -> maxX / 2
            }
            val compactRange = (metrics.heightPixels - px(opt.height + 76)).coerceAtLeast(0)
            params.y = (compactRange * opt.y).roundToInt().coerceIn(0, maxY)
            if (opt.statusFit && android.os.Build.VERSION.SDK_INT >= 30) {
                params.y = 0
                slotBounds(params.width, params.height, opt.statusRight)?.at(px(opt.shiftX), px(opt.shiftY))?.let {
                    inStatusBar = true
                    params.x = it.x
                    params.y = it.y
                }
            }
        } else {
            params.width = px(app.peekWidth()).coerceAtMost(metrics.widthPixels)
            params.height = px(app.peekHeight())
            params.x = if (app.prefs.getBoolean(rightKey, true)) maxX else 0
            params.y = (maxY * app.prefs.getFloat(positionKey, if (app.mode == 0) 0f else .28f)).roundToInt()
        }
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            params.layoutInDisplayCutoutMode = if (inStatusBar) WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
                else WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_DEFAULT
            params.fitInsetsTypes = if (inStatusBar) WindowInsets.Type.navigationBars() else WindowInsets.Type.systemBars()
        }
    }
    private fun layoutWindow() {
        if (preview || !isAttachedToWindow || dragging) return
        val x = params.x; val y = params.y; val w = params.width; val h = params.height
        val flags = params.flags; val alpha = params.alpha; val status = inStatusBar
        resize()
        if (x != params.x || y != params.y || w != params.width || h != params.height ||
            flags != params.flags || alpha != params.alpha || status != inStatusBar) wm.updateViewLayout(this, params)
    }
    fun show() {
        if (isPill) syncWidth()
        resize()
        contentDescription = "Aurum 金价速览"
        wm.addView(this, params)
    }
    fun remove() {
        resetCapsule()
        if (isAttachedToWindow) wm.removeViewImmediate(this)
    }
    fun render() {
        if (!Settings.canDrawOverlays(app)) { close(); return }
        if (lastMode != app.mode || (isPill && app.capsule.pass && expanded)) resetCapsule()
        if (isPill) {
            syncWidth()
            removeCallbacks(clearHit)
            val hit = app.capsuleHit
            if (hit != null && activeHit()) postDelayed(clearHit,(hit.time+5001-now()).coerceIn(1L,5001L))
        }
        layoutWindow()
        invalidate()
    }
    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        lastMode = -1
        if (!preview) render()
    }
    override fun performClick(): Boolean {
        super.performClick()
        if (isPill) expand(!expanded) else app.changeMode((app.mode+1)%4)
        return true
    }
    private fun open(action: String) {
        val intent = Intent(app, MainActivity::class.java).setAction(action)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
        if (action == "alerts") intent.putExtra("alertBank",app.bank.name)
        app.startActivity(intent)
    }
    private fun unread() = if (isPill) app.capsuleCount() else app.events.count { !it.read && it.bank == app.bank }
    private fun showBell() = isPill || unread() > 0 || app.rules.any { it.bank == app.bank && it.enabled }
    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (preview) return false
        if (placement != null) return true
        val dx = event.rawX - x0
        val dy = event.rawY - y0
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                if (isPill && animation?.isRunning == true) return true
                pressing = true
                longPressed = false
                removeCallbacks(autoFold)
                x0 = event.rawX; y0 = event.rawY
                left = params.x; top = params.y; dragging = false
                if ((app.mode == 3 || expanded) && event.y.toInt() in px(70)..px(155))
                    postDelayed(inspect, ViewConfiguration.getLongPressTimeout().toLong())
                else if (isPill) postDelayed(quickSettings, ViewConfiguration.getLongPressTimeout().toLong())
            }
            MotionEvent.ACTION_MOVE -> {
                if (!pressing || longPressed) return true
                if (probe != null) { probe = event.x; invalidate(); return true }
                if (kotlin.math.hypot(dx, dy) > ViewConfiguration.get(app).scaledTouchSlop) {
                    dragging = true
                    removeCallbacks(inspect)
                    removeCallbacks(quickSettings)
                }
                if (dragging && !pinned) {
                    params.x = (left + dx.toInt()).coerceIn(0, maxX)
                    params.y = (top + dy.toInt()).coerceIn(0, maxY)
                    wm.updateViewLayout(this, params)
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                if (!pressing) return true
                pressing = false
                removeCallbacks(inspect)
                removeCallbacks(quickSettings)
                scheduleFold()
                if (probe != null) { probe = null; invalidate(); return true }
                val moved = dragging
                dragging = false
                if (longPressed || event.actionMasked == MotionEvent.ACTION_CANCEL) { layoutWindow(); return true }
                if (moved && !pinned) {
                    val fraction = if (app.mode == 0 && params.y < px(36)) 0f else params.y.toFloat()/maxY.coerceAtLeast(1)
                    if (isPill) {
                        val x = params.x.toFloat() / maxX.coerceAtLeast(1)
                        app.configureCapsule(app.capsule.snapped(x, fraction, params.y < px(42)))
                    } else app.prefs.edit().putBoolean(rightKey, params.x > maxX/2).putFloat(positionKey, fraction).apply()
                    layoutWindow()
                } else if (!moved) {
                    val fromEnd = (width - event.x)/scale
                    when {
                        isPill && !expanded && (activeHit() || (app.capsuleCount() > 0 && fromEnd < 38)) -> open("alerts")
                        app.mode == 0 || !detail -> performClick()
                        event.y < px(36) && fromEnd < 34 -> close()
                        event.y < px(36) && fromEnd < 68 -> {
                            if (isPill) app.configureCapsule(app.capsule.copy(locked = !pinned))
                            else { app.locked = !app.locked; app.save() }
                        }
                        event.y > height-px(34) && fromEnd < 36 -> open("chart")
                        event.y > height-px(34) && fromEnd < 80 && showBell() -> open("alerts")
                        app.mode >= 2 && app.nearestRule() != null && event.y > height-px(59) -> open("alerts")
                        else -> performClick()
                    }
                }
            }
        }
        return true
    }

    override fun onDraw(canvas: Canvas) {
        val p = Palette(if (isPill) options.dark(app.dark) else app.dark, app.redUp)
        val frameW = width/scale
        val frameH = height/scale
        val changing = isPill && progress > 0f && progress < 1f
        val w = if (changing) 282f else frameW
        val h = if (changing) detailHeight.toFloat() else frameH
        val q = app.quote
        val mode = if (isPill) 3 else app.mode
        val sell = mode != 0 && app.sell
        val old = q != null && (!q.fresh(now()) || app.bank in app.failed)
        canvas.scale(scale, scale)
        if (isPill && progress == 0f) {
            val quote = app.capsuleQuote()
            painter.draw(canvas,visual(quote),quote,w,h,preview, opt = options)
            return
        }
        fun text(s: String, x: Float, y: Float, size: Float, color: Color, bold: Boolean = false, end: Boolean = false, limit: Float = w-26) {
            paint.color = color.toArgb()
            paint.isFakeBoldText = bold
            paint.style = Paint.Style.FILL
            paint.textSize = size
            paint.textAlign = if (end) Paint.Align.RIGHT else Paint.Align.LEFT
            paint.textSize = size * (limit / paint.measureText(s)).coerceAtMost(1f)
            canvas.drawText(s, x, y, paint)
        }
        fun icon(id: Int, x: Float, y: Float, color: Color, size: Int = 16) {
            app.getDrawable(id)?.mutate()?.apply {
                setTint(color.toArgb())
                setBounds(x.toInt(),y.toInt(),x.toInt()+size,y.toInt()+size)
                draw(canvas)
            }
        }
        val inset = if (changing) .5f + 1.5f * progress else 2f
        bounds.set(inset,inset,frameW-inset,frameH-inset)
        val radius = if (isPill) 14f + 8f*(1f-progress) else 14f
        paint.color = p.panel.copy(if (isPill) app.capsule.opacity/100f else .97f).toArgb()
        paint.style = Paint.Style.FILL
        canvas.drawRoundRect(bounds,radius,radius,paint)
        paint.color = p.gold.copy(.65f).toArgb()
        paint.style = Paint.Style.STROKE
        paint.strokeWidth = .8f
        canvas.drawRoundRect(bounds,radius,radius,paint)
        if (changing) {
            val fade = ((progress-.45f)/.55f).coerceIn(0f,1f)
            if (fade < 1f) {
                val quote = app.capsuleQuote()
                canvas.saveLayerAlpha(0f,0f,frameW,frameH,((1f-fade)*255).roundToInt())
                painter.draw(canvas,visual(quote),quote,frameW,frameH,preview, background = false)
                canvas.restore()
            }
            if (fade <= 0f) return
            canvas.saveLayerAlpha(0f,0f,frameW,frameH,(fade*255).roundToInt())
            canvas.scale(frameW/w,frameH/h)
        }
        val change = q?.change(sell)
        if (mode == 0) {
            if (old) icon(R.drawable.ic_clock3,11f,15f,p.gold,19)
            else if (change == null || change == 0.0) text("–",13f,31f,21f,p.dim)
            else icon(if (change > 0) R.drawable.ic_arrowupright else R.drawable.ic_arrowdownleft,8f,14f,p.move(change),21)
            text(money(q?.buy), 32f, 33f, 24f, if (old) p.dim else p.text, true, limit=w-42)
            return
        }
        text(app.bank.title, 14f,25f,14f,p.text,true)
        text(if (mode == 2) "积存金" else sideName(sell),79f,25f,13f,p.dim)
        icon(if (pinned) R.drawable.ic_lock else R.drawable.ic_lockopen, w-58,12f,p.dim)
        icon(R.drawable.ic_x,w-26,12f,p.dim)
        if (mode == 2) {
            paint.color = p.line.toArgb()
            canvas.drawLine(w/2,40f,w/2,101f,paint)
            text("价差 " + money(q?.let { it.buy - it.sell }) + " 元/克",14f,121f,12f,p.dim)
            for (i in 0..1) {
                val x = if (i == 0) 14f else w/2+12
                val delta = q?.change(i == 1)
                text(sideName(i == 1),x,51f,13f,p.dim)
                text(money(q?.price(i == 1)),x,79f,25f,p.text,true,limit=w/2-26)
                text(percent(delta),x,100f,14f,p.move(delta),true)
            }
        } else {
            text(money(q?.price(sell)),14f,62f,29f,p.text,true,limit=w-118)
            text(percent(change),w-14,59f,14f,p.move(change),true,true,88f)
            if (mode == 3) {
                val points = app.intraday
                canvas.save()
                canvas.translate(13f, 0f)
                if (points.isEmpty()) text("暂无分时",0f,113f,13f,p.dim)
                else {
                    val index = probe?.let { (((it/scale-16)/(w-32)).coerceIn(0f,1f)*points.lastIndex).roundToInt() } ?: -1
                    val date = app.intradayRef
                    if (date != null) text(date.takeLast(5) + " 参考走势",0f,81f,11f,p.dim)
                    drawSeries(canvas, points, w-26, if (date == null) 76f else 89f, 132f, p, 1f, cursor=index)
                    val point = points.getOrNull(index)
                    if (point != null) {
                        text(point.time.toLocalTime().toString().take(5) + "    " + money(point.price) + " 元/克",0f,151f,13f,p.gold,true)
                    } else {
                        text("低 " + money(points.minOf { it.price }),0f,151f,12f,p.dim)
                        text("高 " + money(points.maxOf { it.price }),w-26,151f,12f,p.dim,end=true)
                    }
                }
                canvas.restore()
            }
        }
        if (mode >= 2) app.nearestRule()?.let { rule ->
            val gap = when {
                old || q == null -> "等待有效报价"
                rule.reached(q.price(rule.sell)) -> "当前已满足目标条件"
                else -> "距目标 " + money(kotlin.math.abs(rule.target-q.price(rule.sell))) + " 元/克"
            }
            text(rule.condition + "  ·  " + gap,14f,h-43,12f,p.gold)
        }
        val stamp = when {
            q == null -> "等待报价"
            app.bank in app.failed -> "缓存 " + clock(q.stamp,"MM/dd HH:mm")
            else -> q.label(now())
        }
        text(stamp,14f,h-14,12f,if (old) p.gold else p.dim,limit=w-96)
        if (showBell()) {
            val n = unread()
            icon(if (n > 0) R.drawable.ic_bell_filled else R.drawable.ic_bell,w-68,h-28,p.gold)
            if (n > 0) {
                paint.color = p.gold.toArgb()
                canvas.drawCircle(w-50,h-27,7f,paint)
                text(if (n>9) "9+" else n.toString(),w-50-(if(n>9) 5f else 3f),h-24,9f,p.panel,true)
            }
        }
        icon(R.drawable.ic_arrowupright,w-29,h-29,p.dim,18)
        if (changing) canvas.restore()
    }
}
