package io.github.woniu101.aurum

import org.junit.Assert.*
import org.junit.Test

class CapsuleTest {
    @Test fun notificationPaddingDoesNotTrapManualPosition() {
        // 360 dp display, centered camera, 22 dp capsule.
        val density = 3.5f
        val left = adjustableSlot(1260, 168, 217, 77, 585, 675, false, density)!!
        val right = adjustableSlot(1260, 168, 217, 77, 585, 675, true, density)!!
        assertTrue(left.limits(density).x.last >= 14)
        assertTrue(right.limits(density).x.first <= -14)
        assertTrue(left.at(999,0).x + 217 <= 585 - 7)
        assertTrue(right.at(-999,0).x >= 675 + 7)
        assertTrue(left.at(-999,0).x >= 189)
        assertTrue(right.at(999,0).x + 217 <= 1260 - 252)
        assertNull(adjustableSlot(1260,168,400,77,585,675,false,density))
    }
    @Test fun cameraAndSystemIconsAreReserved() {
        fun slot(w: Int, right: Boolean, shift: Int) = slotBounds(400,36,w,22,178,222,54,328,right)?.at(shift,shift)
        check(slot(80,false,0) == TopSlot(76,7))
        check(slot(80,true,0) == TopSlot(235,7))
        check(slot(80,true,48) == TopSlot(248,14))
        check(slot(80,false,-48) == TopSlot(54,0))
        check(slot(110,true,0) == null)
        check(CapsuleOptions(statusFit = true).pass)
        check(CapsuleOptions(statusFit = true).height == 22)
    }

    @Test fun positionLimitsFollowPhysicalBounds() {
        val bounds = slotBounds(400,36,80,22,178,222,54,328,false)!!
        val limits = bounds.limits(2.625f)
        assertEquals(-8..8,limits.x)
        assertEquals(-2..2,limits.y)
        val original = CapsuleOptions(statusFit = true, shiftX = -48, shiftY = 12)
        assertEquals(original.copy(shiftX = -8, shiftY = 2), limits.clamp(original))
        assertEquals(ShiftLimits(0..0,0..0), slotBounds(400,22,124,22,178,222,54,328,false)!!.limits(3f))
        assertNull(slotBounds(400,20,80,22,178,222,54,328,false))
    }

    private val at = 1_800_000_000_000L
    private val q = Quote(1000.01, 996.51, 998.0, 997.0, at)
    @Test fun directionTracksSelectedSideAndYesterday() {
        val buy = CapsuleQuote.from(q,false,false,at)
        val sell = CapsuleQuote.from(q,true,false,at)
        assertEquals("1000.01", buy.price)
        assertEquals("+0.20%", buy.rate)
        assertEquals("996.51",sell.price)
        assertEquals("-0.05%",sell.rate)
        assertTrue(CapsuleQuote.from(q,true,true,at).old)
        assertEquals("",CapsuleQuote.from(q,true,false,at+121000).rate)
        assertTrue(CapsuleQuote.from(null,false,false,at).missing)
    }
    @Test fun snapTopOrEitherSide() {
        val opts = CapsuleOptions()
        assertEquals(32, opts.height)
        assertEquals(opts, opts.snapped(.55f,.08f,true))
        assertEquals(0, opts.snapped(.05f,.08f,true).anchor)
        assertEquals(2, opts.snapped(.85f,.08f,true).anchor)
        assertEquals(0, opts.snapped(.45f,.65f,false).anchor)
        assertEquals(.65f, opts.snapped(.55f,.65f,false).y)
        assertEquals(1f, opts.snapped(.75f,2f,false).y)
    }
    @Test fun passThroughRespectsAndroidLimit() {
        assertEquals(.8f,overlayOpacity(true,1f))
        assertEquals(.65f,overlayOpacity(true,.65f))
        assertEquals(1f,overlayOpacity(false,.65f))
    }
    @Test fun fiveSecondAlertMatchesBankAndSide() {
        val b = Bank.entries.first()
        val e = Event(b,at,"",sell = true)
        assertTrue(e.highlight(at+4999,b,true))
        assertFalse(e.highlight(at+5000,b,true))
        assertFalse(e.highlight(at,b,false))
        assertFalse(e.highlight(at,Bank.entries.last(),true))
        assertFalse(e.copy(read=true).highlight(at,b,true))
    }
    @Test fun oneSchedulerForBothDisplays() {
        fun plan(native: Int? = null, pill: Int? = 2, idle: Int = 0, locked: Boolean = false, visible: Boolean = false) =
            capsulePlan(visible, 5, native, pill, locked, false, idle)
        assertEquals(2,plan().seconds(true,false))
        assertEquals(1,plan(1).seconds(true,false))
        assertEquals(1,plan(2,1).seconds(true,false))
        assertEquals(5,plan(idle=6).seconds(true,false))
        assertEquals(10,plan(idle=15).seconds(true,false))
        assertEquals(30,plan(locked=true).seconds(true,false))
        assertEquals(15,plan(locked=true).seconds(true,true))
        assertEquals(15,plan(pill=null).seconds(true,false))
        assertEquals(5,plan(visible=true).seconds(true,false))
    }
}
