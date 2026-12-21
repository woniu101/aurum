package io.github.woniu101.aurum

import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.io.IOException
import java.net.InetSocketAddress
import java.net.Socket
import java.security.MessageDigest
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

internal data class DeskInfo(
    val version:String,val build:String,val slot:String,val revision:String,
    val rssi:Int,val uptime:Long,val mv:Int,val percent:Int,val power:Int,val quote:Int,
    val source:Long,val mode:Int,val ready:Boolean,val challenge:String,val panel:List<Long>?=null
)
internal class DeskUpdateError(message:String):IOException(message)
internal object DeskFirmware {
    private const val MAX=0x1d0000
    private fun ByteArray.hex()=joinToString("") { "%02x".format(it) }
    fun info(unit:DeskUnit,code:String):DeskInfo {
        val data=try { DeskProtocol.exchange(unit,code,"INFO2") }
                 catch(_:java.net.SocketTimeoutException){ DeskProtocol.exchange(unit,code,"INFO") }
        return parseInfo(data)
    }
    internal fun parseInfo(data:String):DeskInfo {
        val p=data.split(' ')
        require(p.size in listOf(15,32) && p[0]=="INFO" && p[3] in listOf("ota_0","ota_1") &&
            p[2].matches(Regex("[0-9a-f]{8}")) && p[4].matches(Regex("[0-9a-f]{24}")) &&
            p[14].matches(Regex("[0-9a-f]{24}")))
        val panel=if(p.size==32)p.drop(15).map(String::toLong).also { v ->
            require(v.all{it>=0} && v[0]<6 && v[1]<=1 && v[3]<6 && v[4]<=1 && v[5]<4 &&
                v[9]<=1 && v[10]<=4 && v[11]<=180 && v[12]<=5 && v[13]<=3 && v[15]<=5)
        } else null
        return DeskInfo(p[1],p[2],p[3],p[4],p[5].toInt(),p[6].toLong(),p[7].toInt(),p[8].toInt(),p[9].toInt(),
            p[10].toInt(),p[11].toLong(),p[12].toInt(),p[13]=="1",p[14],panel)
    }
    fun load(input:InputStream):ByteArray {
        val data=ByteArrayOutputStream()
        val chunk=ByteArray(16384)
        while(true) {
            val n=input.read(chunk)
            if(n<0)break
            if(n==0 || data.size()+n>MAX)throw DeskUpdateError("文件过大或无法读取。")
            data.write(chunk,0,n)
        }
        return data.toByteArray()
    }
    fun inspect(bin:ByteArray,board:String):Pair<String,String> {
        fun field(offset:Int)=String(bin,offset,32,Charsets.US_ASCII).substringBefore('\u0000')
        val bad="请选择与桌摆匹配的签名应用 .bin 文件。"
        if(bin.size !in 8192..MAX || bin.size%4096!=0 || bin[0]!=0xe9.toByte() || bin[12].toInt()!=5 ||
            bin[13].toInt()!=0 || bin.copyOfRange(32,36).hex()!="3254cdab" || bin[bin.size-4096]!=0xe7.toByte()
            || field(80)!="aurum_desk_c1")throw DeskUpdateError(bad)
        val version=field(48)
        if(!version.matches(Regex("P[0-9]+(-C1)?")) || board.endsWith("-C1")!=version.endsWith("-C1") ||
            (version.substringBefore('-').drop(1).toIntOrNull()?:0)<9)throw DeskUpdateError(bad)
        return version to bin.copyOfRange(176,180).hex()
    }
    private fun connect(ip:String):Socket {
        val addr=InetSocketAddress(DeskProtocol.local(ip),8071)
        val deadline=System.nanoTime()+20_000_000_000L
        while(System.nanoTime()<deadline) {
            val s=Socket()
            try { s.connect(addr,900);s.soTimeout=40000;return s }
            catch(_:IOException){s.close();Thread.sleep(350)}
        }
        throw DeskUpdateError("未连接到升级端口，请在一分钟后重试。")
    }
    fun install(unit:DeskUnit,code:String,bin:ByteArray,progress:(Int)->Unit):DeskInfo {
        val old=info(unit,code)
        if(!old.ready)throw DeskUpdateError("请检查 USB 供电与运行方式。")
        val expected=inspect(bin,old.version)
        val cmd="FW "+old.challenge+" "+MessageDigest.getInstance("SHA-256").digest(bin).hex()
        val mac=Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(code.toByteArray(),"HmacSHA256"))
        val ticket=mac.doFinal(("A9 "+cmd).toByteArray()).hex().take(32)
        if(DeskProtocol.exchange(unit,code,cmd)!="ARMED")throw DeskUpdateError("授权过期或设备忙，请稍后重试。")
        connect(unit.ip).use { conn ->
            val out=conn.getOutputStream()
            val headers="POST /firmware HTTP/1.1\r\nHost: "+unit.ip+":8071\r\nContent-Type: application/octet-stream\r\n"+
                "X-Aurum-Ticket: "+ticket+"\r\nContent-Length: "+bin.size+"\r\nConnection: close\r\n\r\n"
            out.write(headers.toByteArray(Charsets.US_ASCII))
            var sent=0
            while(sent<bin.size) {
                val n=minOf(bin.size-sent,32768)
                out.write(bin,sent,n);sent+=n;progress(sent*100/bin.size)
            }
            out.flush()
            val input=conn.getInputStream().buffered()
            val reply=StringBuilder()
            while(reply.length<4096) {
                val b=input.read()
                if(b<0)break
                reply.append(b.toChar())
                if(reply.endsWith("{\"accepted\":true}"))break
            }
            if(!reply.startsWith("HTTP/1.1 200 ") || !reply.endsWith("{\"accepted\":true}"))
                throw DeskUpdateError(if("signature" in reply) "签名无效，保留原固件。" else "安装未确认，请检查文件、供电和设备状态。")
        }
        progress(101)
        Thread.sleep(10000)
        val deadline=System.nanoTime()+55_000_000_000L
        while(System.nanoTime()<deadline){
            val now=runCatching { info(unit,code) }.getOrNull()
            if(now!=null){
                if(now.slot==old.slot)throw DeskUpdateError("仍在原分区，升级未生效或已回滚。")
                if((now.version to now.build)!=expected)throw DeskUpdateError("重启后固件信息不符，请重新读取。")
                return now
            }
            Thread.sleep(1000)
        }
        throw DeskUpdateError("自检结果未确认，请在桌摆重新上线后查看版本。")
    }
}
