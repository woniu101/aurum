package io.github.woniu101.aurum

import java.net.URI
import java.net.URL
import java.time.LocalDate
import java.time.LocalDateTime
import javax.net.ssl.HttpsURLConnection
import org.json.JSONObject

enum class FetchMode(val title: String) { DIRECT("本机直连"), SERVICE("自定义服务"), AUTO("智能切换") }

data class Source(val mode: FetchMode = FetchMode.DIRECT, val url: String = "") {
    fun normalized(): Source {
        if (mode == FetchMode.DIRECT) return Source()
        val uri = runCatching { URI(url.trim()) }.getOrNull()
        require(uri != null && uri.scheme.equals("https", true) && !uri.host.isNullOrEmpty() &&
            uri.userInfo == null && uri.rawPath in listOf("", "/") && uri.fragment == null &&
            uri.query == null && uri.port in -1..65535 && uri.port != 0) {
            "请输入完整的 HTTPS 根地址，不含账号、路径或参数"
        }
        return copy(url = "https://" + uri.rawAuthority)
    }
}

// Only network failures of the followed bank count. API errors, a closed market
// and unchanged prices must never switch the source.
class Routing(val source: Source) {
    var remote = source.mode == FetchMode.SERVICE
        private set
    val endpoint get() = if (remote) source.url else ""
    private var streak = 0
    private var follow: Bank? = null
    private var nextProbe = 0L
    fun probeDue(at: Long) = source.mode == FetchMode.AUTO && remote && at >= nextProbe
    fun observe(bank: Bank, networkFailure: Boolean, at: Long): Boolean {
        if (source.mode != FetchMode.AUTO) return false
        if (follow != bank) { streak = 0; follow = bank }
        if (remote) nextProbe = at + 60_000
        streak = if (networkFailure != remote) streak + 1 else 0
        if (streak < (if (remote) 2 else 3)) return false
        remote = !remote
        nextProbe = at + 60_000
        streak = 0
        return true
    }
}

object ServiceMarket {
    private fun get(url: String): JSONObject {
        val connection = URL(url).openConnection() as HttpsURLConnection
        return try {
            connection.connectTimeout = 6000
            connection.readTimeout = 9000
            connection.instanceFollowRedirects = false
            connection.useCaches = false
            check(connection.responseCode == 200) { "行情服务返回 HTTP " + connection.responseCode }
            val body = connection.inputStream.bufferedReader().use { reader ->
                val result = StringBuilder()
                val buf = CharArray(8192)
                while (true) {
                    val n = reader.read(buf)
                    if (n < 0) break
                    check(result.length + n <= 2_000_000)
                    result.append(buf, 0, n)
                }
                result.toString()
            }
            JSONObject(body)
        } finally { connection.disconnect() }
    }

    fun quotes(base: String): Map<Bank, Quote> {
        val rows = get("$base/api/quotes").getJSONObject("quotes")
        val at = now()
        return Bank.entries.mapNotNull { b ->
            runCatching {
                val row = rows.getJSONObject(b.name)
                require(row.getString("bankId") == b.name)
                val stamp = row.get("timestamp")
                require((stamp is Long || stamp is Int) && row.getLong("timestamp") <= at + 30_000)
                fun price(key: String) = (row.get(key) as Number).toDouble()
                b to Quote(price("buy"), price("sell"), price("previous"), price("sellPrevious"), row.getLong("timestamp"))
            }.getOrNull()
        }.toMap().also { check(it.isNotEmpty()) { "服务未返回有效报价" } }
    }

    fun test(source: Source): String {
        val start = System.nanoTime()
        val label = if (source.mode == FetchMode.DIRECT) {
            Market.quote(Bank.cgb)
            "本机直连可用"
        } else {
            check(get(source.url + "/health").getBoolean("ok")) { "健康检查未通过" }
            "服务可用 · " + quotes(source.url).size + " 家银行"
        }
        return "$label · " + (System.nanoTime()-start)/1_000_000 + " ms"
    }

    fun series(base: String, key: SeriesKey): List<Point> {
        val bank = key.bank.name
        val path = when (key.period) {
            Period.DAY -> "trend?bank=$bank&side=" + if (key.sell) "sell" else "buy"
            Period.FIVE -> "five?bank=$bank"
            else -> "history?bank=$bank"
        }
        val history = path.startsWith("history")
        val rows = get("$base/api/$path").getJSONArray(if (history) "bars" else "points")
        val start = when (key.period) {
            Period.MONTH -> LocalDate.now(china).minusMonths(1)
            Period.YEAR -> LocalDate.now(china).minusYears(1)
            else -> LocalDate.now(china).minusDays(65)
        }
        val points = mutableListOf<Point>()
        for (i in 0 until rows.length()) {
            val row = rows.getJSONObject(i)
            fun price(k: String) = validPrice((row.get(k) as Number).toDouble())
            val p = if (history) {
                val date = LocalDate.parse(row.getString("date"))
                if (date < start) continue
                Point(date.atStartOfDay(),price("close"),price("open"),price("high"),price("low"))
            } else Point(LocalDateTime.parse(row.getString("time").replace(' ', 'T')),price("price"))
            require(p.price in p.low..p.high && p.open in p.low..p.high)
            require(points.isEmpty() || points.last().time < p.time)
            points.add(p)
        }
        require(points.isNotEmpty() || key.period == Period.DAY)
        return points
    }
}
