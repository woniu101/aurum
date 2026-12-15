package io.github.woniu101.aurum

import org.junit.Assert.*
import org.junit.Test

class WidgetLayoutTest {
    @Test fun squareWidgetUsesTheSelectedQuoteSide() {
        val bank = Bank.entries.first()
        val square = WidgetLayout(200, 200, false)
        assertFalse(square.wide)
        assertEquals(SeriesKey(bank, false, Period.DAY), square.chartKey(bank))
        assertEquals(SeriesKey(bank, true, Period.DAY), square.copy(narrowSell = true).chartKey(bank))
    }

    @Test fun resizeKeepsShortWidgetsCompactAndWideWidgetsOnBuyTrend() {
        val bank = Bank.entries.first()
        val narrow = WidgetLayout(154, 139, true)
        assertNull(narrow.chartKey(bank))
        assertTrue(narrow.copy(height = 140).chartKey(bank)!!.sell)
        val wide = narrow.copy(width = 280, height = 188)
        assertTrue(wide.wide)
        assertFalse(wide.sell)
        assertFalse(wide.chartKey(bank)!!.sell)
        assertNull(wide.copy(height = 80).chartKey(bank))
    }
}
