package io.github.woniu101.aurum

import java.net.URL
import java.net.URLEncoder
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import javax.net.ssl.HttpsURLConnection
import org.json.JSONArray
import org.json.JSONObject

// Identifiers match src-tauri/src/market.rs and service/worker.ts.
enum class Bank(val title: String, val sku: String, val code: String, val tint: Long) {
    cgb("广发银行", "2024345112", "CGB-JCJ0", 0xffec8279),
    czb("浙商银行", "1961543816", "CZB-JCJ", 0xffeb927a),
    cib("兴业银行", "2039007297", "CIB-JCJ0", 0xff78acf4),
    cmbc("民生银行", "21001001000001", "CMBC-JCJ", 0xff52c5be),
    cncb("中信银行", "2045976593", "CNCB-JCJ", 0xffcf94bc),
    icbc("工商银行", "2005453243", "ICBC-JCJ", 0xffe4a677)
}

enum class Period(val label: String) { DAY("分时"), FIVE("五日"), MONTH("近一月"), YEAR("近一年"), K("日 K") }
data class Point(val time: LocalDateTime, val price: Double, val open: Double = price,
                 val high: Double = price, val low: Double = price)
data class SeriesKey(val bank: Bank, val sell: Boolean, val period: Period)

object Market {
    private fun post(method: String, body: JSONObject, five: Boolean = false): JSONObject {
        val path = if (five) "quotegate/h5/m/getTimeSharingInfo5Day" else "hj/h5/m/$method"
        val connection = URL("https://api.jdjygold.com/gw2/generic/$path?_=${now()}").openConnection() as HttpsURLConnection
        return try {
            connection.apply {
                connectTimeout = 6000
                readTimeout = 9000
                requestMethod = "POST"
                doOutput = true
                instanceFollowRedirects = false
                setRequestProperty("Referer", "https://m.jdjygold.com/")
                setRequestProperty("User-Agent", "Mozilla/5.0 Aurum/1.0 Android")
                setRequestProperty("Content-Type", "application/x-www-form-urlencoded")
                setRequestProperty("Cache-Control", "no-cache")
            }
            connection.outputStream.bufferedWriter().use {
                it.write("reqData=" + URLEncoder.encode(body.toString(), "UTF-8"))
            }
            check(connection.responseCode == 200)
            val json = JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
            val result = json.getJSONObject("resultData")
            if (five) check(result.getInt("code") == 1)
            else check(json.getInt("resultCode") == 0 && json.getBoolean("success") && result.getString("code") == "00000000")
            result.getJSONObject("data")
        } finally { connection.disconnect() }
    }

    fun quote(bank: Bank): Quote {
        val data = post("cfGetLatestPriceInfo", JSONObject().put("productSku", bank.sku))
        require(data.opt("productSku") == bank.sku) { "报价商品编号不匹配" }
        return Quote(data.getDouble("buyPrice"), data.getDouble("sellPrice"),
            data.getDouble("yesterdayPrice"), data.getDouble("sellYesterdayPrice"), data.getLong("time"))
            .also { require(it.stamp <= now() + 30_000) }
    }

    fun series(key: SeriesKey): List<Point> {
        val data = sortedMapOf<LocalDateTime, Point>()
        val body = JSONObject().put("productSku", key.bank.sku)
        when (key.period) {
            Period.DAY -> {
                body.put("appChannel", "11").put("beginTime", "").put("priceType", if (key.sell) "sell" else "buy")
                val rows = post("cfGetPriceTrendChart", body).getJSONArray("dataList")
                for (i in 0 until rows.length()) {
                    val row = rows.getJSONObject(i)
                    val t = LocalDateTime.parse(row.getString("goldPriceTime").replace(' ', 'T'))
                    data[t] = Point(t, validPrice(row.getDouble("goldPrice")))
                }
            }
            Period.FIVE -> {
                val days = post("", JSONObject().put("appChannel", "1").put("uCode", key.bank.code), true).getJSONArray("data")
                for (i in 0 until days.length()) {
                    val day = days.getJSONObject(i)
                    val date = LocalDate.parse(day.getString("date"), DateTimeFormatter.BASIC_ISO_DATE)
                    val rows = day.getJSONArray("data")
                    for (j in 0 until rows.length()) {
                        val row = rows.getJSONArray(j)
                        val hm = row.getString(0)
                        val t = date.atTime(hm.take(2).toInt(), hm.takeLast(2).toInt())
                        data[t] = Point(t, validPrice(row.getDouble(1)))
                    }
                }
            }
            else -> {
                var from = LocalDateTime.now(china).withNano(0)
                val start = when (key.period) {
                    Period.MONTH -> from.minusMonths(1)
                    Period.YEAR -> from.minusYears(1)
                    else -> from.minusDays(65)
                }.toLocalDate().atStartOfDay()
                body.put("barCount", 260).put("kType", "day").put("indicators", JSONArray())
                    .put("withHistory", true).put("source", "gold-chart")
                for (page in 1..4) {
                    body.put("from", from.format(DateTimeFormatter.ISO_LOCAL_DATE_TIME))
                    val rows = post("getKlineAndIndicators", body).getJSONArray("dots")
                    val before = data.size
                    for (i in 0 until rows.length()) {
                        val row = rows.getJSONObject(i)
                        val t = LocalDateTime.parse(row.getString("tradeDateTime"))
                        fun value(field: String) = validPrice(row.getDouble(field + "Price"))
                        val bar = Point(t, value("close"), value("open"), value("high"), value("low"))
                        require(bar.price in bar.low..bar.high && bar.open in bar.low..bar.high)
                        data[t] = bar
                    }
                    if (data.size == before || data.firstKey() <= start) break
                    from = data.firstKey()
                }
                return data.values.filter { it.time >= start }.also { check(it.isNotEmpty()) }
            }
        }
        return data.values.toList().also { if (key.period != Period.DAY) check(it.isNotEmpty()) }
    }

    // No intraday quotes outside some trading sessions. Never synthesize buy/sell
    // prices from the reference series, and never use it for evaluating rules.
    fun chart(key: SeriesKey, endpoint: String): ChartData {
        fun fetch(k: SeriesKey) = if (endpoint.isEmpty()) series(k) else ServiceMarket.series(endpoint, k)
        val points = fetch(key)
        if (points.isNotEmpty()) return ChartData(points)
        val five = fetch(key.copy(period = Period.FIVE))
        val lastDay = five.last().time.toLocalDate()
        return ChartData(five.takeLastWhile { it.time.toLocalDate() == lastDay }, lastDay.toString())
    }
}

data class ChartData(val points: List<Point>, val referenceDay: String? = null)
