package studio.lantern.reader

import android.app.Activity
import org.json.JSONObject
import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.content.Intent
import android.content.ActivityNotFoundException
import android.net.Uri
import android.view.View
import android.webkit.*
import android.widget.FrameLayout
import java.io.ByteArrayInputStream

private const val HOME = "https://lantern.invalid/"
private val assetsByName = mapOf(
    "LastChime.lantern" to "application/json",
    "index.html" to "text/html", "Story.html" to "text/html",
    "jsQR.js" to "application/javascript",
    "link.js" to "application/javascript",
    "pair.js" to "application/javascript",
    "audience.css" to "text/css",
    "reader.css" to "text/css", "reader.js" to "application/javascript"
)

class MainActivity : Activity() {
    private lateinit var reader: WebView
    // The port is sent only to the local top-level page, never to the story frame.
    private var channel: WebMessagePort? = null
    private val io = java.util.concurrent.Executors.newSingleThreadExecutor()

    private fun attachPort(view: WebView) {
        channel?.close()
        val ports = view.createWebMessageChannel()
        val local = ports[0]
        channel = local
        local.setWebMessageCallback(object : WebMessagePort.WebMessageCallback() {
            override fun onMessage(port: WebMessagePort, message: WebMessage) {
                val raw = message.data ?: return
                if (raw.length > 10000 || channel !== local || view.url != HOME + "index.html") return
                val packet = try { JSONObject(raw) } catch (_: Exception) { return }
                val id = packet.optInt("id", -1)
                if (id < 0) return
                io.execute {
                    val result = try {
                        JSONObject(PairWire.exchange(packet.getString("ip"), packet.getString("pin"),
                            packet.getJSONObject("request").toString()))
                    } catch (_: javax.net.ssl.SSLException) {
                        JSONObject().put("error", "identity")
                    } catch (_: java.io.IOException) {
                        JSONObject().put("error", "network")
                    } catch (_: Exception) {
                        JSONObject().put("error", "refused")
                    }
                    runOnUiThread {
                        if (channel === local && !isDestroyed) {
                            val reply = JSONObject().put("id", id).put("result", result)
                            local.postMessage(WebMessage(reply.toString()))
                        }
                    }
                }
            }
        })
        view.postWebMessage(WebMessage("lantern-link", arrayOf(ports[1])), Uri.parse(HOME))
    }

    private val speech by lazy { DeviceSpeech(this) }
    private var cameraRequest: PermissionRequest? = null
    private var waitingForCamera = false

    private fun answerCamera(request: PermissionRequest) {
        if (!isFinishing && !isDestroyed && reader.url == HOME + "index.html" &&
            checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
            request.grant(arrayOf(PermissionRequest.RESOURCE_VIDEO_CAPTURE))
        } else {
            request.deny()
        }
    }

    override fun onRequestPermissionsResult(code: Int, permissions: Array<out String>, result: IntArray) {
        super.onRequestPermissionsResult(code, permissions, result)
        if (code != 159) return
        waitingForCamera = false
        val request = cameraRequest ?: return
        cameraRequest = null
        if (result.firstOrNull() == PackageManager.PERMISSION_GRANTED) answerCamera(request)
        else request.deny()
    }


    private var selection: ValueCallback<Array<Uri>>? = null

    private fun finishChoice(result: Array<Uri>?) {
        val callback = selection
        selection = null
        callback?.onReceiveValue(result)
    }

    override fun onActivityResult(request: Int, result: Int, data: Intent?) {
        super.onActivityResult(request, result, data)
        if (request != 146) return
        val uri = data?.data
        finishChoice(if (result == RESULT_OK && uri != null && uri.scheme == "content")
            arrayOf(uri) else null)
    }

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
            blockNetworkLoads = true
            javaScriptEnabled = true
            domStorageEnabled = true
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            setSupportMultipleWindows(false)
        }
        reader.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView, url: String) {
                if (url != HOME + "index.html" || view.url != url) return
                attachPort(view)
                val voices = view.createWebMessageChannel()
                speech.attach(voices[0])
                view.postWebMessage(WebMessage("lantern-speech", arrayOf(voices[1])), Uri.parse(HOME))
            }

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
        reader.webChromeClient = object : WebChromeClient() {
            override fun onPermissionRequest(request: PermissionRequest) {
                val origin = request.origin
                if (origin.scheme != "https" || origin.host != "lantern.invalid" || origin.port !in listOf(-1,443) ||
                    reader.url != HOME + "index.html" || waitingForCamera ||
                    request.resources.singleOrNull() != PermissionRequest.RESOURCE_VIDEO_CAPTURE) {
                    request.deny()
                    return
                }
                if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
                    answerCamera(request)
                } else {
                    waitingForCamera = true
                    cameraRequest = request
                    requestPermissions(arrayOf(Manifest.permission.CAMERA), 159)
                }
            }

            override fun onPermissionRequestCanceled(request: PermissionRequest) {
                if (cameraRequest === request) cameraRequest = null
            }

            override fun onShowFileChooser(view: WebView, callback: ValueCallback<Array<Uri>>,
                                           params: FileChooserParams): Boolean {
                finishChoice(null)
                selection = callback
                val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("*/*").addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                try {
                    startActivityForResult(intent, 146)
                } catch (_: ActivityNotFoundException) {
                    finishChoice(null)
                }
                return true
            }
        }
        root.addView(reader)
        setContentView(root)
        if (android.os.Build.VERSION.SDK_INT >= 33) {
            onBackInvokedDispatcher.registerOnBackInvokedCallback(
                android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT
            ) { leaveReader() }
        }
        reader.loadUrl(HOME + "index.html")
    }

    override fun onPause() {
        reader.evaluateJavascript("window.holdReading?.()", null)
        speech.stop()
        reader.onPause()
        super.onPause()
    }

    override fun onResume() {
        super.onResume()
        reader.onResume()
    }

    private fun leaveReader() {
        reader.evaluateJavascript("typeof leaveStage==='function' && leaveStage()") {
            if (it != "true" && !isFinishing) finish()
        }
    }

    @Deprecated("Back before Android 13")
    override fun onBackPressed() = leaveReader()

    override fun onDestroy() {
        channel?.close()
        channel = null
        io.shutdownNow()
        cameraRequest?.deny()
        cameraRequest = null
        finishChoice(null)
        (reader.parent as? FrameLayout)?.removeView(reader)
        speech.destroy()
        reader.destroy()
        super.onDestroy()
    }
}
