package io.github.woniu101.aurum

import org.junit.Assert.*
import org.junit.Test

class DisplayTest {
    private val stock = LiveCapabilities(36, true, 3, true, true)
    @Test fun apiLevelAloneCannotPromiseAChip() {
        val missing = stock.copy(declared = false, promotion = null)
        assertFalse(missing.standardAvailable)
        assertEquals(LiveRoute.NORMAL, missing.resolve(LiveRoute.AUTO))
        assertEquals(LiveRoute.NORMAL, stock.copy(sdk = 35).resolve(LiveRoute.AUTO))
        assertEquals(LiveRoute.STANDARD, missing.copy(promotion = true).resolve(LiveRoute.AUTO))
        assertEquals(LiveRoute.NORMAL, stock.copy(promotion = null).resolve(LiveRoute.AUTO))
        assertEquals(LiveRoute.NORMAL, stock.copy(promotion = false).resolve(LiveRoute.AUTO))
    }
    @Test fun respectChannelAndExplicitChoices() {
        assertEquals(LiveRoute.NORMAL, stock.copy(channel = 1).resolve(LiveRoute.AUTO))
        assertEquals(LiveRoute.NORMAL, stock.copy(channel = null).resolve(LiveRoute.AUTO))
        assertEquals(LiveRoute.NORMAL, stock.copy(notifications = false).resolve(LiveRoute.AUTO))
        assertEquals(LiveRoute.NORMAL, stock.resolve(LiveRoute.NORMAL))
        assertEquals(LiveRoute.STANDARD, stock.resolve(LiveRoute.AUTO))
    }
    @Test fun overlayFollowsForegroundAndConfirmedPromotion() {
        assertFalse(showOverlay(true, false, false, false, false))
        assertFalse(showOverlay(false, true, true, false, false))
        assertTrue(showOverlay(false, true, false, false, false))
        assertTrue(showOverlay(false, false, true, false, true))
        assertFalse(showOverlay(false, false, true, true, true))
        assertTrue(showOverlay(false, false, true, true, false))
    }
}
