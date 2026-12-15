package io.github.woniu101.aurum

import kotlinx.coroutines.flow.first
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp

// Keep the first composition light. Do not spend animation time behind the OS splash.
@Composable internal fun LaunchReveal(uncovered: State<Boolean>, prepareHome: () -> Unit, finish: () -> Unit) {
    val motion = remember { mutableFloatStateOf(0f) }
    val done by rememberUpdatedState(finish)
    val prepare by rememberUpdatedState(prepareHome)
    LaunchedEffect(Unit) {
        withFrameNanos { }
        // Not every launch has an OS splash or delivers an exit callback.
        if (!uncovered.value) kotlinx.coroutines.withTimeoutOrNull(500L) {
            snapshotFlow { uncovered.value }.first { it }
        }
        var previous = withFrameNanos { it }
        var elapsed = 0L
        var loaded = false
        while (elapsed < 1_400_000_000L) {
            val current = withFrameNanos { it }
            // A slow first Home composition must not skip the entire reveal.
            elapsed += (current - previous).coerceIn(0L, 65_000_000L)
            previous = current
            motion.floatValue = (elapsed / 1_000_000f).coerceAtMost(1400f)
            if (!loaded && motion.floatValue >= 380f) { loaded = true; prepare() }
        }
        done()
    }
    val gold = c.gold
    val levels = remember { floatArrayOf(.62f,.59f,.65f,.5f,.56f,.23f,.75f,.45f,.57f,.36f,.4f,.21f,.27f) }
    Box(Modifier.fillMaxSize().graphicsLayer { alpha = ((1400f-motion.floatValue)/200f).coerceIn(0f,1f) }
        .background(c.bg).pointerInput(Unit) { detectTapGestures { done() } }, contentAlignment = Alignment.Center) {
        Image(painterResource(R.drawable.launch_mark), null, Modifier.size(288.dp).graphicsLayer {
            translationY = -54.dp.toPx() * (motion.floatValue / 300f).coerceAtMost(1f)
        })
        Column(Modifier.offset(y = 42.dp).graphicsLayer { alpha = ((motion.floatValue - 150f)/300f).coerceIn(0f,1f) },
            horizontalAlignment = Alignment.CenterHorizontally) {
            Txt("A U R U M", 22, bold = true)
            Gap(7)
            Txt("让金价，留在视线里。", 14, c.dim)
            Gap(17)
            Canvas(Modifier.size(154.dp, 22.dp)) {
                val extent = ((motion.floatValue - 300f)/450f).coerceIn(0f,1f) * levels.lastIndex
                val pulse = kotlin.math.sin(((motion.floatValue - 750f)/450f).coerceIn(0f,1f) * Math.PI).toFloat()
                val dx = size.width / levels.lastIndex
                for (i in 0 until levels.lastIndex) {
                    val f = (extent-i).coerceIn(0f,1f)
                    if (f == 0f) break
                    val last = i == levels.lastIndex - 1
                    val end = Offset((i+f)*dx, (levels[i]+(levels[i+1]-levels[i])*f)*size.height -
                        if (last) pulse * 2.dp.toPx() else 0f)
                    drawLine(gold, Offset(i*dx, levels[i]*size.height), end, 1.5.dp.toPx(), StrokeCap.Round)
                    if (last && f == 1f) {
                        drawCircle(gold.copy(alpha = .17f * pulse), 6.dp.toPx(), end)
                        drawCircle(gold, 2.dp.toPx(), end)
                    }
                }
            }
        }
    }
}
