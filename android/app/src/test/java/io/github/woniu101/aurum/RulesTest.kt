package io.github.woniu101.aurum

import org.junit.Assert.*
import org.junit.Test

class RulesTest {
    private val time = 1_800_000_000_000L
    private val q = Quote(800.0, 797.0, 799.0, 798.0, time)
    private val rule = Rule(42, Bank.cgb, false, true, 800.0, true)

    @Test fun nearestRuleRespectsBankDirectionAndEnabledState() {
        val buy = rule.copy(target = 801.0)
        val sell = rule.copy(id = 43, sell = true, target = 797.2)
        val all = listOf(rule.copy(enabled = false), rule.copy(bank = Bank.entries.last()), buy, sell)
        assertEquals(buy, all.nearest(Bank.cgb, false, false, q))
        assertEquals(sell, all.nearest(Bank.cgb, false, true, q))
        assertNull(listOf(buy).nearest(Bank.cgb, true, false, q))
        assertEquals("卖出价 ≥ 797.20", sell.condition)
    }

    @Test fun chipsUseSelectedSideAndItsOwnPreviousClose() {
        fun chip(style: ChipStyle, sell: Boolean = false, quote: Quote = q) = style.content(quote, sell, false, time)
        assertEquals(ChipContent(ChipIcon.UP, "800.00"), chip(ChipStyle.DIRECTION))
        assertEquals(ChipContent(ChipIcon.DOWN, "797.00"), chip(ChipStyle.DIRECTION, true))
        assertEquals(ChipContent(ChipIcon.FLAT, "799.00"), chip(ChipStyle.DIRECTION, quote = q.copy(buy = 799.0)))
        assertEquals(ChipContent(ChipIcon.BRAND, "1000.01"), chip(ChipStyle.BRAND, quote = q.copy(buy = 1000.01)))
        assertEquals(ChipContent(ChipIcon.CHART, "797.00"), chip(ChipStyle.CHART, true))
        assertEquals(ChipContent(ChipIcon.UP, "0.13%"), chip(ChipStyle.PERCENT))
        assertEquals(ChipContent(ChipIcon.DOWN, "0.13%"), chip(ChipStyle.PERCENT, true))
        assertEquals(ChipContent(ChipIcon.FLAT, "0.00%"), chip(ChipStyle.PERCENT, true, q.copy(sell = 798.0)))
    }

    @Test fun chipsHideUnreliableData() {
        for (style in ChipStyle.entries) {
            assertNull(style.content(q, true, true, time))
            assertNull(style.content(null, false, false, time))
            assertNull(style.content(q, false, false, time + 120_001))
        }
    }

    @Test fun alertCrossingAfterCooldownAndChannelEdit() {
        fun Rule.step(price: Double, seconds: Int): Rule {
            val at = time + seconds * 1000
            return evaluate(q.copy(buy = price, stamp = at), at)
        }
        var r = rule.copy(immediate = false).step(800.0, 0)
        assertEquals(0L, r.fired)
        r = r.step(799.0, 1).step(799.999, 2)
        assertEquals(time + 2000, r.fired)
        r = r.edited(rule.copy(notify = false)).step(799.0, 10).step(801.0, 20).step(802.0, 90)
        assertEquals(time + 2000, r.fired)
        assertFalse(r.notify)
        assertEquals(time + 92000, r.step(799.0, 91).step(801.0, 92).fired)
    }

    @Test fun watchLimits() {
        for (minutes in listOf(1, 5, 15, 17, 30, 60, 120, 360)) {
            assertEquals(minutes, watchDuration(minutes))
            assertEquals(time + minutes * 60_000L, watchDeadline(minutes, time))
        }
        for (minutes in listOf(-1, 0, 361)) assertNull(watchDeadline(minutes, time))
        for (seconds in listOf(1, 2, 5, 10)) assertEquals(seconds, watchInterval(seconds))
        assertEquals(2, watchInterval(0))
    }

    @Test fun chipSpeedOnlyAppliesToChosenBankOutsideApp() {
        val plan = PollPlan(false, 5, true, 2, false, true)
        assertEquals(2, plan.seconds(true, false))
        assertEquals(15, plan.seconds(false, true))
        assertEquals(15, plan.seconds(false, false))
        assertEquals(15, plan.copy(live = false).seconds(true, false))
        assertEquals(5, plan.copy(visible = true).seconds(true, false))
        assertEquals(10, plan.copy(visible = true).seconds(false, false))
    }

    @Test fun lockedScreenPreservesAlertsAndRespectsPowerSetting() {
        val locked = PollPlan(false, 5, true, 2, true, true)
        assertEquals(30, locked.seconds(true, false))
        assertEquals(15, locked.seconds(true, true))
        assertEquals(15, locked.seconds(false, true))
        assertEquals(2, locked.copy(savePower = false).seconds(true, false))
        assertEquals(30, locked.copy(visible = true).seconds(true, false))
    }

    @Test fun flatAndMissingAreNeutral() {
        assertEquals("0.00%", percent(0.0))
        assertEquals("—", percent(null))
    }

    @Test fun directionUsesSeparatePreviousClose() {
        assertTrue(q.change(false) > 0)
        assertTrue(q.change(true) < 0)
        assertTrue(percent(q.change(true)).startsWith("↙"))
        assertTrue(percent(q.change(false)).startsWith("↗"))
    }

    @Test fun staleAndFutureQuotesCannotTrigger() {
        assertEquals(rule, rule.evaluate(q, time + 120_001))
        assertEquals(rule, rule.evaluate(q, time - 30_001))
        assertEquals(time + 120_000, rule.evaluate(q, time + 120_000).fired)
    }

    @Test fun inclusiveAndOneShot() {
        val hit = rule.copy(sell = true, above = false, target = 797.0, repeat = false).evaluate(q, time)
        assertEquals(time, hit.fired)
        assertFalse(hit.enabled)
        assertEquals(hit, hit.evaluate(q.copy(stamp = time + 70_000), time + 70_000))
    }

    @Test fun repeatingRequiresReentryAndCooldown() {
        val hit = rule.evaluate(q, time)
        assertEquals(time, hit.fired)
        assertFalse(hit.armed)
        assertEquals(hit, hit.evaluate(q.copy(buy = 799.0), time + 1))
        assertEquals(time, hit.evaluate(q.copy(stamp = time + 61_000), time + 61_000).fired)
        val outside = hit.evaluate(q.copy(buy = 799.0, stamp = time + 1), time + 1)
        assertTrue(outside.armed)
        val waiting = outside.evaluate(q.copy(stamp = time + 2), time + 2)
        assertEquals(time, waiting.fired)
        assertEquals(time, waiting.evaluate(q.copy(stamp = time + 60_000), time + 60_000).fired)
        val rearmed = waiting.evaluate(q.copy(buy=799.0, stamp=time+59_999), time+59_999)
        assertEquals(time + 60_000, rearmed.evaluate(q.copy(stamp = time + 60_000), time + 60_000).fired)
    }

    @Test fun invalidPricesRejected() {
        for (value in listOf(0.0, -1.0, Double.NaN, Double.POSITIVE_INFINITY, 1_000_001.0))
            assertThrows(IllegalArgumentException::class.java) { q.copy(sell = value) }
    }
}
