package studio.lantern.reader

import android.app.Activity
import android.os.Bundle
import android.view.View
import android.webkit.*
import android.widget.FrameLayout
import java.io.ByteArrayInputStream

private const val HOME = "https://lantern.invalid/"
private val assetsByName = mapOf(
    "index.html" to "text/html", "Story.html" to "text/html",
    "reader.css" to "text/css", "reader.js" to "application/javascript"
)

class MainActivity : Activity() {
    private lateinit var reader: WebView

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        val root = FrameLayout(this)
        root.layoutDirection = View.LAYOUT_DIRECTION_RTL
        root.setOnApplyWindowInsetsListener { view, insets ->
            view.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop,
                insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
            insets
        }
        reader = WebView(this)
        reader.setBackgroundColor(0xff0b1524.toInt())
        with(reader.settings) {
            allowFileAccess = false
            allowContentAccess = false
            javaScriptEnabled = true
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            setSupportMultipleWindows(false)
        }
        reader.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest) = true

            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse {
                val url = request.url.toString()
                val path = url.removePrefix(HOME)
                val mime = assetsByName[path]
                if (url.startsWith(HOME) && request.method == "GET" && mime != null) {
                    return WebResourceResponse(mime, "utf-8", assets.open(path))
                }
                return WebResourceResponse("text/plain", "utf-8", 403, "Blocked", emptyMap(),
                    ByteArrayInputStream(byteArrayOf()))
            }
        }
        root.addView(reader)
        setContentView(root)
        reader.loadUrl(HOME + "index.html")
    }

    override fun onDestroy() {
        (reader.parent as? FrameLayout)?.removeView(reader)
        reader.destroy()
        super.onDestroy()
    }
}
