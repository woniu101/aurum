package io.github.woniu101.aurum

import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.Inet4Address
import java.net.InetAddress
import java.net.NetworkInterface
import java.net.SocketTimeoutException
import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

internal data class DeskUnit(val ip: String, val id: String)
internal data class DeskState(val revision: String, val values: List<Int>, val build: String, val slot: String)
// Firmware indices differ from Bank.ordinal. Send only the focus and keep the other five settings.
internal fun DeskState.focus(bank: Bank, sell: Boolean): List<Int>? {
    val index=listOf(Bank.cncb,Bank.icbc,Bank.cgb,Bank.czb,Bank.cib,Bank.cmbc).indexOf(bank)
    if(index<0 || values.size!=7)return null
    return values.toMutableList().also { it[1]=index;it[2]=if(sell)1 else 0 }
}

internal object DeskProtocol {
    private const val PORT = 8072
    private val hex24 = Regex("[a-f0-9]{24}")
    private fun ByteArray.hex() = joinToString("") { "%02x".format(it) }
    internal fun local(ip: String): InetAddress {
        require(ip.matches(Regex("""\d{1,3}(\.\d{1,3}){3}""")))
        val addr = InetAddress.getByName(ip)
        require(addr is Inet4Address && addr.isSiteLocalAddress && !ip.endsWith(".255"))
        return addr
    }
    fun discover(ip: String): List<DeskUnit> {
        val found = linkedMapOf<String,DeskUnit>()
        val destinations = if (ip.isNotBlank()) setOf(local(ip)) else buildSet {
            add(InetAddress.getByName("255.255.255.255"))
            NetworkInterface.getNetworkInterfaces()?.toList()?.filter { it.isUp && !it.isLoopback }?.forEach { nic ->
                nic.interfaceAddresses.filter { it.address.isSiteLocalAddress }.mapNotNullTo(this) { it.broadcast }
            }
        }
        DatagramSocket().use { socket ->
            socket.broadcast = true
            socket.soTimeout = 220
            repeat(3) {
                val sent = destinations.map { target ->
                    runCatching { socket.send(DatagramPacket("A8?".toByteArray(),3,target,PORT)) }.isSuccess
                }
                check(sent.any { it })
                val end = System.nanoTime()+380_000_000L
                while (System.nanoTime()<end && found.size<32) {
                    val reply = DatagramPacket(ByteArray(64),64)
                    try { socket.receive(reply) } catch (_: SocketTimeoutException) { continue }
                    if (reply.port!=PORT || !reply.address.isSiteLocalAddress || reply.address !is Inet4Address ||
                        (ip.isNotEmpty() && reply.address !in destinations)) continue
                    val text=String(reply.data,0,reply.length,Charsets.US_ASCII)
                    if (!text.matches(Regex("A8! [0-9a-f]{12}"))) continue
                    val id=text.drop(4)
                    found[id]=DeskUnit(reply.address.hostAddress ?: continue,id)
                    if (ip.isNotEmpty()) return found.values.toList()
                }
            }
        }
        return found.values.toList()
    }
    internal fun exchange(unit: DeskUnit, code: String, cmd: String): String {
        require(code.matches(hex24) && unit.id.matches(Regex("[a-f0-9]{12}")))
        val mac=Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(code.toByteArray(),"HmacSHA256"))
        val nonce=ByteArray(12).also { SecureRandom().nextBytes(it) }.hex()
        val prefix="A8 "+unit.id+" "+nonce+" "
        val body=prefix+cmd
        val bytes=(body+" "+mac.doFinal(body.toByteArray()).hex()).toByteArray()
        DatagramSocket().use { socket ->
            socket.soTimeout=210
            socket.connect(local(unit.ip),PORT)
            val query=cmd=="GET" || cmd=="INFO"
            repeat(if(query) 4 else 1) {
                socket.send(DatagramPacket(bytes,bytes.size))
                val end=System.nanoTime()+if(cmd=="INFO2") 300_000_000L else if(query) 430_000_000L else 1_900_000_000L
                while(System.nanoTime()<end) {
                    val packet=DatagramPacket(ByteArray(512),512)
                    try { socket.receive(packet) } catch (_:SocketTimeoutException) {continue}
                    val raw=String(packet.data,0,packet.length,Charsets.US_ASCII)
                    val msg=raw.substringBeforeLast(' ')
                    val tag=raw.substringAfterLast(' ')
                    if(msg.startsWith(prefix) && MessageDigest.isEqual(mac.doFinal(msg.toByteArray()).hex().toByteArray(),tag.toByteArray()))
                        return msg.removePrefix(prefix)
                }
            }
        }
        throw SocketTimeoutException()
    }
    fun read(unit: DeskUnit,code: String): DeskState {
        val p=exchange(unit,code,"GET").split(' ')
        require(p.size==11 && p.first()=="STATE" && p[1].matches(hex24) && p[10] in listOf("ota_0","ota_1"))
        return DeskState(p[1],p.subList(2,9).map { it.toInt() },p[9],p[10])
    }
    fun set(unit: DeskUnit,code: String,rev: String,values: List<Int>): String {
        require(rev.matches(hex24) && values.size==7)
        return exchange(unit,code,"SET "+rev+" "+values.joinToString(" "))
    }
}
