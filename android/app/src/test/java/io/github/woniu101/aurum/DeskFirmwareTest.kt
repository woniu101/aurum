package io.github.woniu101.aurum

import org.junit.Assert.*
import org.junit.Test

class DeskFirmwareTest {
    @Test fun focusPreservesOtherSettings(){
        val original=listOf(3,2,0,30,180,1,900)
        val state=DeskState("",original,"","")
        assertEquals(listOf(3,1,1,30,180,1,900),state.focus(Bank.icbc,true))
        assertEquals(listOf(3,0,0,30,180,1,900),state.focus(Bank.cncb,false))
        assertEquals(2,state.values[1])
    }
    @Test fun panelCompatibility() {
        val base="INFO P9 b16095f9 ota_1 0123456789abcdef01234567 -55 60 -1 -1 0 5 1797860000000 0 1 0123456789abcdef01234567"
        assertNull(DeskFirmware.parseInfo(base).panel)
        val ext=base+" 0 0 78369 0 0 0 78420 78099 1797859999999 0 3 120 0 1 2500 5 5"
        val p=requireNotNull(DeskFirmware.parseInfo(ext).panel)
        assertEquals(listOf(78369L,78420L,120L),listOf(p[2],p[6],p[11]))
        assertThrows(IllegalArgumentException::class.java){DeskFirmware.parseInfo(ext.replace(" 120 "," 181 "))}
        assertThrows(IllegalArgumentException::class.java){DeskFirmware.parseInfo(base+" 0")}
    }
    @Test fun checkTarget() {
        val b=ByteArray(8192)
        b[0]=0xe9.toByte()
        b[12]=5
        byteArrayOf(0x32,0x54,0xcd.toByte(),0xab.toByte()).copyInto(b,32)
        "P9".toByteArray().copyInto(b,48)
        "aurum_desk_c1".toByteArray().copyInto(b,80)
        b[4096]=0xe7.toByte()
        assertEquals("P9" to "00000000",DeskFirmware.inspect(b,"P9"))
        assertThrows(DeskUpdateError::class.java){DeskFirmware.inspect(b,"P9-C1")}
        b[12]=9
        assertThrows(DeskUpdateError::class.java){DeskFirmware.inspect(b,"P9")}
    }
    @Test fun rejectShortAndOversized() {
        assertThrows(DeskUpdateError::class.java){DeskFirmware.inspect(byteArrayOf(),"P9")}
        assertThrows(DeskUpdateError::class.java){DeskFirmware.load(ByteArray(0x1d0001).inputStream())}
    }
}
