package io.github.woniu101.aurum

import org.junit.Assert.assertThrows
import org.junit.Test

class UpdateTest {
    private val release = Apk("1.0.2",3,5000000,"a".repeat(64),
        "https://github.com/woniu101/aurum/releases/download/v1.0.2/Aurum-1.0.2-Android.apk","",26)

    @Test fun requiresExpectedRelease() {
        for (url in listOf(release.url.replace("github.com","other.example"),
            release.url.replace("1.0.2","1.0.3"), release.url.replace("Android","Android-Debug"),
            release.url + "?redirect=1",release.url.replace("https","http"))) {
            assertThrows(IllegalArgumentException::class.java) { release.copy(url=url) }
        }
    }
    @Test fun malformedPackageRejected() {
        assertThrows(IllegalArgumentException::class.java) { release.copy(code=0) }
        assertThrows(IllegalArgumentException::class.java) { release.copy(size=0) }
        assertThrows(IllegalArgumentException::class.java) { release.copy(hash="") }
    }
}
