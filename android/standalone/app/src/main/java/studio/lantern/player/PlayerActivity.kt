package studio.lantern.player

import android.app.Activity
import android.os.Bundle
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import java.io.ByteArrayInputStream

/** Single bundled story. No project browser, device bridge or remote content. */
class PlayerActivity : Activity() {
    private val entry = "https://lantern.invalid/Story.html"
    private lateinit var player: WebView

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        player = WebView(this)
        player.settings.apply {
            javaScriptEnabled = true
            allowFileAccess = false
            allowContentAccess = false
            blockNetworkLoads = true
        }
        player.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean =
                request.url.toString() != entry

            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse {
                if (request.isForMainFrame && request.method == "GET" && request.url.toString() == entry) {
                    return WebResourceResponse("text/html", "UTF-8", assets.open("Story.html"))
                }
                return WebResourceResponse("text/plain", "UTF-8", 404, "Not found",
                    emptyMap(), ByteArrayInputStream(byteArrayOf()))
            }
        }
        setContentView(player)
        player.loadUrl(entry)
    }

    override fun onPause() {
        player.onPause()
        super.onPause()
    }

    override fun onResume() {
        super.onResume()
        player.onResume()
    }

    override fun onDestroy() {
        player.stopLoading()
        player.destroy()
        super.onDestroy()
    }
}
