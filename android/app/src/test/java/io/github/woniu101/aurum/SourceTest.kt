package io.github.woniu101.aurum

import org.junit.Assert.*
import org.junit.Test

class SourceTest {
    @Test fun serviceRequiresHttpsOrigin() {
        for (url in listOf("", "http://example.com", "https://a@host", "https://host/api","https://host#x","https://host?q")) {
            assertTrue(runCatching { Source(FetchMode.AUTO,url).normalized() }.isFailure)
        }
        assertEquals("https://host", Source(FetchMode.AUTO," https://host/ ").normalized().url)
        assertEquals("", Source(FetchMode.DIRECT,"https://host").normalized().url)
    }
    @Test fun manualModesNeverSwitch() {
        for (mode in listOf(FetchMode.DIRECT, FetchMode.SERVICE)) {
            val route = Routing(Source(mode,"https://host"))
            repeat(10) { assertFalse(route.observe(Bank.cgb,true,0)) }
            assertFalse(route.probeDue(1000000))
            assertEquals(mode == FetchMode.SERVICE,route.remote)
        }
    }
    @Test fun switchAndRecover() {
        val route = Routing(Source(FetchMode.AUTO,"https://host"))
        for (down in listOf(true,true,false,true,true)) assertFalse(route.observe(Bank.cgb,down,0))
        assertTrue(route.observe(Bank.cgb,true,0))
        assertTrue(route.remote)
        assertFalse(route.probeDue(59999))
        assertTrue(route.probeDue(60000))
        assertFalse(route.observe(Bank.cgb,false,60000))
        assertFalse(route.observe(Bank.cgb,true,120000))
        assertFalse(route.observe(Bank.cgb,false,180000))
        assertTrue(route.observe(Bank.cgb,false,240000))
        assertFalse(route.remote)
    }
}
