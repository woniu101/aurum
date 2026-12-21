package io.github.woniu101.aurum

import androidx.core.content.edit
import android.app.Application
import android.content.SharedPreferences
import androidx.compose.runtime.*
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import org.json.JSONArray
import org.json.JSONObject

class Aurum : Application() {
    lateinit var prefs: SharedPreferences
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val loadLock = Mutex()
    private var polling: Job? = null
    private val changes = Channel<Unit>(Channel.CONFLATED)
    private val fetched = mutableMapOf<Bank, Long>()
    var screenLocked = false
        private set
    var updateStatusTile: (() -> Unit)? = null
    private var chartJob: Job? = null
    private val nextFetch = mutableMapOf<Bank, Long>()
    private val failures = mutableMapOf<Bank, Int>()
    val live by lazy { LiveWatch(this) }
    private var routing = Routing(Source())
    var source by mutableStateOf(Source())
        private set
    var endpoint by mutableStateOf("")
        private set
    var revision = 0L
        private set

    fun applySource(next: Source) {
        val config = next.normalized()
        if (config == source) return
        prefs.edit().putString("fetchMode", config.mode.name).putString("fetchUrl", config.url).apply()
        source = config
        routing = Routing(config)
        routeChanged()
        scope.launch { refresh(true) }
    }

    private fun routeChanged() {
        revision++
        endpoint = routing.endpoint
        nextFetch.clear()
        fetched.clear()
        failures.clear()
        failed = Bank.entries.toSet()
        intraday = emptyList()
        intradayRef = null
        GoldWidget.resetCharts()
        loadChart(clear = true)
        updateSurfaces?.invoke()
        GoldWidget.drawAll(this)
    }

    var visible by mutableStateOf(false)
    internal var positioning by mutableStateOf(false)
    internal var previewDark by mutableStateOf(false)
    internal var calibrating = false
    internal fun positionCapsule() {
        previewDark = dark
        positioning = true
    }
    var opened = false
    var hideInApp by mutableStateOf(true)
    var hideWithChip by mutableStateOf(false)
    var monitoring by mutableStateOf(false)
    var floating by mutableStateOf(false)
    var locked by mutableStateOf(false)
    var mode by mutableIntStateOf(1)
    var capsule by mutableStateOf(CapsuleOptions())
        private set
    var capsuleDialog by mutableStateOf(false)
    var capsuleHit: Event? = null
    private var unchanged = 0
    val capsuleActive get() = mode == CAPSULE && floating
    val passActive get() = capsuleActive && capsule.pass
    fun configureCapsule(value: CapsuleOptions) {
        if (value.seconds != capsule.seconds) { unchanged = 0; reschedule() }
        capsule = value
        prefs.edit { putString("capsule",value.json().toString()) }
        updateSurfaces?.invoke()
        updateTile?.invoke()
    }
    fun changeMode(value: Int) {
        mode = value
        capsuleHit = null
        unchanged = 0
        save()
        reschedule()
    }
    var dark by mutableStateOf(true)
    var lockMode by mutableIntStateOf(0)
    val privateLock get() = lockMode != 1
    var updateTile: (() -> Unit)? = null
    var tileAdded by mutableStateOf(false)
        private set
    fun recordTile(added: Boolean) {
        tileAdded = added
        prefs.edit { putBoolean("tileAdded", added) }
    }
    var widgetIds by mutableStateOf(emptyList<Int>())
    var redUp by mutableStateOf(true)
    var interval by mutableIntStateOf(2)
    var bank by mutableStateOf(Bank.cgb)
    var sell by mutableStateOf(false)
    var period by mutableStateOf(Period.DAY)
    var quotes by mutableStateOf<Map<Bank, Quote>>(emptyMap())
    var failed by mutableStateOf<Set<Bank>>(emptySet())
    var stamp by mutableLongStateOf(now())
    var points by mutableStateOf<List<Point>>(emptyList())
    var intraday by mutableStateOf<List<Point>>(emptyList())
    var referenceDay by mutableStateOf<String?>(null)
    var intradayRef by mutableStateOf<String?>(null)
    var chartError by mutableStateOf(false)
    val updates by lazy { AppUpdates(this,scope) }
    var alertBank by mutableStateOf<Bank?>(null)
    var rules by mutableStateOf<List<Rule>>(emptyList())
    var events by mutableStateOf<List<Event>>(emptyList())
    val unread get() = events.count { !it.read }
    val quote get() = quotes[bank]
    var silent by mutableStateOf(false)
    var alertSound by mutableStateOf(false)
    var chipBell by mutableStateOf(true)
    var offerMonitor by mutableStateOf(false)
    var quietStart by mutableIntStateOf(-1)
    var quietEnd by mutableIntStateOf(8)
    fun muted(): Boolean {
        val hour = java.time.LocalTime.now().hour
        return silent || (quietStart >= 0 && if (quietStart < quietEnd) hour in quietStart until quietEnd
            else hour >= quietStart || hour < quietEnd)
    }
    internal var feedback by mutableStateOf<Feedback?>(null)
    internal fun inform(text: String, tone: Tone = Tone.INFO, guide: Guide? = null) {
        feedback = if (text.isEmpty()) null else Feedback(text, tone, guide)
    }
    var banner: String
        get() = feedback?.text.orEmpty()
        set(value) { inform(value) }
    internal var guide by mutableStateOf<Guide?>(null)
    internal var pinBefore: Set<Int>? = null
    internal var pinTimer: Job? = null
    internal fun watchPin(ids: Set<Int>) {
        pinBefore = ids
        pinTimer?.cancel()
        inform("请在桌面确认添加小组件")
        pinTimer = scope.launch {
            delay(4500)
            GoldWidget.checkPin(this@Aurum)
            if (pinBefore != null) inform("尚未确认添加，可手动添加", guide = Guide.WIDGET)
            delay(55000)
            pinBefore = null
        }
    }
    var updateSurfaces: (() -> Unit)? = null
    private var lastWidget = 0L

    override fun onCreate() {
        super.onCreate()
        prefs = getSharedPreferences("aurum", MODE_PRIVATE)
        source = Source(FetchMode.valueOf(prefs.getString("fetchMode","DIRECT")!!),
            prefs.getString("fetchUrl","")!!).normalized()
        routing = Routing(source)
        endpoint = routing.endpoint
        tileAdded = prefs.getBoolean("tileAdded", false)
        silent = prefs.getBoolean("silent", false)
        alertSound = prefs.getBoolean("alertSound", false)
        chipBell = prefs.getBoolean("chipBell", true)
        quietStart = prefs.getInt("quietStart", -1)
        quietEnd = prefs.getInt("quietEnd", 8)
        dark = prefs.getBoolean("dark", (resources.configuration.uiMode and android.content.res.Configuration.UI_MODE_NIGHT_MASK) ==
            android.content.res.Configuration.UI_MODE_NIGHT_YES)
        hideInApp = prefs.getBoolean("hideInApp", true)
        hideWithChip = prefs.getBoolean("hideWithChip", false)
        syncLaunchTheme()
        redUp = prefs.getBoolean("redUp", true)
        lockMode = prefs.getInt("lockMode", if (prefs.getBoolean("private", true)) 0 else 1)
        mode = prefs.getInt("mode", 1).takeIf { it in 0..CAPSULE } ?: 1
        capsule = runCatching { CapsuleOptions.read(org.json.JSONObject(prefs.getString("capsule","{}")!!)) }
            .getOrDefault(CapsuleOptions())
        locked = prefs.getBoolean("locked", false)
        interval = prefs.getInt("seconds", 2)
        bank = Bank.valueOf(prefs.getString("bank", "cgb")!!)
        sell = prefs.getBoolean("sell", false)
        rules = restore("rules") { a ->
            Rule(a.getLong(0), Bank.valueOf(a.getString(1)), a.getBoolean(2), a.getBoolean(3),
                a.getDouble(4), a.getBoolean(5), a.getBoolean(6), a.getLong(7), a.getBoolean(8), a.getLong(9), a.optBoolean(10, true), a.optBoolean(11, true), a.optBoolean(12, true))
        }
        events = restore("events") { a ->
            Event(Bank.valueOf(a.getString(0)), a.getLong(1), a.getString(2).replace("赎回", "卖出"), a.getBoolean(3),
                a.optLong(4, 0L), a.optLong(5, 0L), a.optString(6, "历史记录"), a.optInt(7, 0), a.optBoolean(8, false))
        }
        quotes = restore("quotes") { a ->
            Bank.valueOf(a.getString(0)) to Quote(a.getDouble(1), a.getDouble(2), a.getDouble(3), a.getDouble(4), a.getLong(5))
        }.toMap()
        failed = quotes.keys
        Notices.setup(this)
    }

    private fun <T> restore(name: String, parse: (JSONArray) -> T): List<T> = runCatching {
        val items = JSONArray(prefs.getString(name, "[]")!!)
        List(items.length()) { parse(items.getJSONArray(it)) }
    }.getOrDefault(emptyList())

    // Android 12+ uses the persisted application night mode before this process starts.
    private fun syncLaunchTheme() {
        if (android.os.Build.VERSION.SDK_INT < 31 || (prefs.contains("launchDark") && prefs.getBoolean("launchDark", true) == dark)) return
        runCatching {
            getSystemService(android.app.UiModeManager::class.java).setApplicationNightMode(
                if (dark) android.app.UiModeManager.MODE_NIGHT_YES else android.app.UiModeManager.MODE_NIGHT_NO)
            prefs.edit().putBoolean("launchDark", dark).apply()
        }
    }

    fun save() {
        syncLaunchTheme()
        prefs.edit().putBoolean("silent", silent).putBoolean("alertSound", alertSound).putBoolean("chipBell", chipBell)
            .putInt("quietStart", quietStart).putInt("quietEnd", quietEnd).putBoolean("dark", dark).putBoolean("redUp", redUp).putInt("lockMode", lockMode)
            .putBoolean("hideInApp", hideInApp).putBoolean("hideWithChip", hideWithChip)
            .putInt("mode", mode).putInt("seconds", interval).putBoolean("locked", locked)
            .putString("bank", bank.name).putBoolean("sell", sell).apply()
        updateSurfaces?.invoke()
        updateTile?.invoke()
        updateStatusTile?.invoke()
        GoldWidget.drawAll(this)
    }

    fun saveAlerts() {
        reschedule()
        prefs.edit().putString("rules", JSONArray(rules.map {
            listOf(it.id, it.bank.name, it.sell, it.above, it.target, it.repeat, it.enabled, it.last, it.armed, it.fired, it.immediate, it.notify, it.sound)
        }).toString()).putString("events", JSONArray(events.map {
            listOf(it.bank.name, it.time, it.text, it.read, it.ruleId, it.sourceTime, it.delivery, it.noticeId, it.sell)
        }).toString()).apply()
        updateSurfaces?.invoke()
        GoldWidget.drawAll(this)
    }

    fun markEvents(targets: List<Event>, delete: Boolean = false) {
        targets.forEach { Notices.dismiss(this, it.noticeId) }
        events = if (delete) events - targets.toSet() else events.map { if (it in targets) it.copy(read = true) else it }
        saveAlerts()
    }

    fun select(b: Bank = bank, redemption: Boolean = sell, range: Period = period) {
        if (bank != b || redemption != sell) {
            unchanged = 0
            capsuleHit = null
            intraday = emptyList()
            intradayRef = null
        }
        val changedBank = bank != b
        bank = b
        sell = redemption
        if (changedBank) reschedule(immediate = true)
        period = range
        save()
        loadChart(clear = true)
    }

    fun screenChanged(locked: Boolean) {
        if (screenLocked == locked) return
        screenLocked = locked
        if (!locked) unchanged = 0
        if (locked) capsuleHit = null
        if (live.active || capsuleActive) reschedule(immediate = !locked)
    }

    fun reschedule(immediate: Boolean = false) {
        if (immediate) {
            nextFetch.remove(bank)
            fetched.remove(bank)
        }
        changes.trySend(Unit)
    }

    private fun plan() = capsulePlan(visible, interval, live.seconds.takeIf { live.fastUpdates },
        capsule.seconds.takeIf { capsuleActive }, screenLocked, live.savePower, unchanged)
    private fun nextDue(b: Bank, plan: PollPlan): Long {
        val last = fetched[b] ?: return 0
        val interval = plan.seconds(b == bank, rules.any { it.enabled && it.bank == b })
        return maxOf(nextFetch[b] ?: 0, last + interval * 1000L)
    }

    fun lifecycle() {
        if (!visible && !monitoring) {
            polling?.cancel()
            polling = null
            chartJob?.cancel()
            return
        }
        if (polling?.isActive != true) {
            polling = scope.launch {
                while (isActive) {
                    refresh(scheduled = true)
                    val plan = plan()
                    val wait = Bank.entries.minOf { nextDue(it, plan) } - android.os.SystemClock.elapsedRealtime()
                    withTimeoutOrNull(wait.coerceIn(100L, 30_000L)) { changes.receive() }
                }
            }
        } else reschedule()
        loadChart()
    }

    fun manual() {
        if (!loadLock.isLocked) scope.launch { refresh(true) }
        loadChart()
    }

    // A single writer on the main thread merges results and evaluates each new quote once.
    suspend fun refresh(force: Boolean = false, only: Set<Bank>? = null, scheduled: Boolean = false) = loadLock.withLock {
        val policy = routing
        val focused = bank
        val plan = plan()
        val elapsed = android.os.SystemClock.elapsedRealtime()
        val due = Bank.entries.filter {
            (only == null || it in only) && (force || !scheduled || elapsed >= nextDue(it, plan))
        }
        if (due.isEmpty()) {
            if (live.active) updateSurfaces?.invoke()
            return@withLock
        }
        if (due.isNotEmpty() && policy.probeDue(android.os.SystemClock.elapsedRealtime())) {
            val ok = withContext(Dispatchers.IO) { runCatching { Market.quote(focused) }.isSuccess }
            if (routing !== policy) return@withLock
            if (policy.observe(focused, !ok, android.os.SystemClock.elapsedRealtime())) routeChanged()
        }
        val direct = if (policy.remote) emptyMap() else coroutineScope {
            due.map { b -> async(Dispatchers.IO) { b to runCatching { Market.quote(b) } } }.awaitAll().toMap()
        }
        if (routing !== policy) return@withLock
        if (focused in direct && focused == bank) {
            val error = direct[focused]?.exceptionOrNull()
            val network = error is java.net.SocketTimeoutException || error is java.net.UnknownHostException ||
                error is java.net.SocketException || error is java.net.NoRouteToHostException
            if (policy.observe(focused, network, android.os.SystemClock.elapsedRealtime())) routeChanged()
        }
        val values = if (policy.remote && due.isNotEmpty()) withContext(Dispatchers.IO) {
            runCatching { ServiceMarket.quotes(policy.endpoint) }.getOrDefault(emptyMap())
        } else direct.mapNotNull { (b, result) -> result.getOrNull()?.let { b to it } }.toMap()
        if (routing !== policy) return@withLock
        val fresh = values.filter { (b,q) -> quotes[b]?.let { q.stamp > it.stamp || q == it } ?: true }
        stamp = now()
        failed = (failed - fresh.keys) + (due - fresh.keys)
        val completed = android.os.SystemClock.elapsedRealtime()
        due.forEach { b ->
            fetched[b] = completed
            val count = if (b in fresh) 0 else (failures.getOrDefault(b, 0) + 1).coerceAtMost(5)
            failures[b] = count
            val seconds = when {
                count > 0 -> 2 shl count
                fresh[b]?.fresh(stamp) != true -> 30
                else -> 0
            }
            nextFetch[b] = completed + seconds * 1000L
        }
        if (fresh.isNotEmpty()) {
            if (bank in fresh) unchanged = if (capsuleActive && !visible && !screenLocked &&
                fresh[bank]?.price(sell) == quote?.price(sell)) (unchanged + 1).coerceAtMost(15) else 0
            quotes = quotes + fresh
            prefs.edit().putString("quotes", JSONArray(quotes.map { (b, q) ->
                listOf(b.name, q.buy, q.sell, q.previous, q.sellPrevious, q.stamp)
            }).toString()).apply()
            if (visible || monitoring) checkAlerts(fresh)
        }
        if (due.isNotEmpty() || live.active) { updateSurfaces?.invoke(); updateTile?.invoke() }
        if (stamp - lastWidget >= 30_000 || force) {
            lastWidget = stamp
            GoldWidget.drawAll(this)
        }
    }

    private fun checkAlerts(new: Map<Bank, Quote>) {
        val updated = rules.map { old ->
            val q = new[old.bank] ?: return@map old
            val next = old.evaluate(q, stamp)
            if (next.fired != old.fired) {
                val noticeId = prefs.getInt("noticeSeq", 1000).let { if (it >= Int.MAX_VALUE) 1001 else it + 1 }
                prefs.edit().putInt("noticeSeq",noticeId).apply()
                val event = Event(old.bank, stamp, "${old.condition} · 当前 ${money(q.price(old.sell))} 元/克",
                    ruleId = old.id, sourceTime = q.stamp, noticeId = noticeId, sell = old.sell)
                val delivery = when {
                    muted() -> "静默 · 仅记录"
                    !old.notify -> "仅记录"
                    Notices.alert(this, event, noticeId, alertSound && old.sound) -> "通知已提交"
                    else -> "通知未送达 · 请检查系统权限"
                }
                events = (listOf(event.copy(delivery = delivery)) + events).take(200)
                if (old.notify && !muted() && old.bank == bank && old.sell == sell) {
                    if (chipBell) live.signal(old)
                    if (capsuleActive && !screenLocked && !(visible && hideInApp)) capsuleHit = event
                }
            }
            next
        }
        if (rules != updated) {
            rules = updated
            saveAlerts()
        }
    }

    private fun loadChart(clear: Boolean = false) {
        chartJob?.cancel()
        chartError = false
        if (clear) {
            points = emptyList()
            referenceDay = null
        }
        chartJob = scope.launch {
            val base = endpoint
            val key = SeriesKey(bank, sell, period)
            while (isActive && (visible || monitoring)) {
                val daily = key.copy(period = Period.DAY)
                if (visible) {
                    val result = withContext(Dispatchers.IO) { runCatching { Market.chart(key, base) }.getOrNull() }
                    chartError = result == null
                    if (result != null) {
                        points = result.points
                        referenceDay = result.referenceDay
                        if (key == daily) {
                            intraday = result.points
                            intradayRef = result.referenceDay
                        }
                    }
                }
                if (monitoring && !plan().saving && (key != daily || !visible)) {
                    val result = withContext(Dispatchers.IO) { runCatching { Market.chart(daily, base) }.getOrNull() }
                    if (result != null) {
                        intraday = result.points
                        intradayRef = result.referenceDay
                    }
                }
                updateSurfaces?.invoke()
                delay(if (key == daily || monitoring) 30_000L else 300_000L)
            }
        }
    }
}
