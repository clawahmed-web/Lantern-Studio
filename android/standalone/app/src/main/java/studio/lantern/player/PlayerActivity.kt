package studio.lantern.player

import android.app.Activity
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.view.View
import android.view.WindowInsets
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.io.ByteArrayInputStream

/** Offline audience player. Native recovery controls remain reachable if the page fails. */
class PlayerActivity : Activity() {
    private val entry = "https://lantern.invalid/Story.html"
    private lateinit var player: WebView
    private lateinit var status: TextView
    private lateinit var restart: Button
    private lateinit var controls: Button
    private var generation = 0
    private var ready = false
    private var destroyed = false

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(18, 16, 28))
        }
        root.setOnApplyWindowInsetsListener { view, insets ->
            if (Build.VERSION.SDK_INT >= 30) {
                val safe = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                view.setPadding(safe.left, safe.top, safe.right, safe.bottom)
            } else {
                @Suppress("DEPRECATION")
                view.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop,
                    insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
            }
            insets
        }
        val toolbar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        restart = Button(this).apply {
            text = "إعادة البداية"
            setOnClickListener { restartStory() }
        }
        controls = Button(this).apply {
            text = "إظهار التحكم"
            isEnabled = false
            setOnClickListener {
                player.evaluateJavascript("if(typeof cleanView==='function'){cleanView(false);window.scrollTo(0,0);}", null)
            }
        }
        toolbar.addView(restart, LinearLayout.LayoutParams(0, -2, 1f))
        toolbar.addView(controls, LinearLayout.LayoutParams(0, -2, 1f))
        root.addView(toolbar)
        status = TextView(this).apply {
            setTextColor(Color.WHITE)
            setPadding(12, 8, 12, 8)
            text = "جارٍ فتح القصة…"
        }
        root.addView(status)
        player = WebView(this)
        player.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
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
            override fun onPageFinished(view: WebView, url: String) {
                if (url == entry && !destroyed) probe(generation, 0)
            }
        }
        root.addView(player, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        root.requestApplyInsets()
        loadStory()
    }

    private fun loadStory() {
        generation++
        ready = false
        controls.isEnabled = false
        status.visibility = View.VISIBLE
        status.text = "جارٍ فتح القصة…"
        if (player.url == entry) player.reload() else player.loadUrl(entry)
        val token = generation
        player.postDelayed({
            if (!destroyed && generation == token && !ready) {
                status.text = "لم تكتمل القصة. حدّث Android System WebView ثم اضغط إعادة البداية."
            }
        }, 20000)
    }

    private fun restartStory() {
        if (destroyed) return
        if (!ready) {
            loadStory()
            return
        }
        val token = generation
        val reset = "(function(){try{if(typeof start!=='function')return false;" +
            "if(typeof stop==='function')stop();" +
            "if(typeof cleanView==='function')cleanView(false);" +
            "document.body.classList.remove('controls');start();window.scrollTo(0,0);" +
            "return typeof idx!=='undefined'&&idx===0;}catch(e){return false;}})()"
        player.evaluateJavascript(reset) { value ->
            if (!destroyed && token == generation && value != "true") loadStory()
        }
    }

    // Back from an ending or another scene returns to the first scene;
    // Back at the beginning leaves the player normally.
    @Suppress("DEPRECATION")
    override fun onBackPressed() {
        if (!ready) {
            finish()
            return
        }
        val token = generation
        player.evaluateJavascript(
            "(function(){try{return idx!==0||document.body.classList.contains('clean');}catch(e){return false;}})()"
        ) { value ->
            if (!destroyed && token == generation) {
                if (value == "true") restartStory() else finish()
            }
        }
    }

    private fun probe(token: Int, attempt: Int) {
        if (destroyed || token != generation || ready) return
        val check = "(function(){try{return typeof playing!=='undefined'&&playing===true&&" +
            "typeof fixed!=='undefined'&&!!fixed&&!document.getElementById('boot')&&" +
            "!!document.querySelector('#actions button:not([hidden])')||" +
            "typeof playing!=='undefined'&&playing===true&&typeof current==='function'&&" +
            "current().choices.length===0&&!document.getElementById('boot');}catch(e){return false;}})()"
        player.evaluateJavascript(check) { value ->
            if (destroyed || token != generation) return@evaluateJavascript
            if (value == "true") {
                ready = true
                controls.isEnabled = true
                status.visibility = View.GONE
            } else if (attempt < 15) {
                player.postDelayed({ probe(token, attempt + 1) }, 1000)
            } else {
                status.text = "لم تظهر أدوات القصة. حدّث Android System WebView واضغط إعادة البداية."
            }
        }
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
        destroyed = true
        generation++
        player.stopLoading()
        player.destroy()
        super.onDestroy()
    }
}
