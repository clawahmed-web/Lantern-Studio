package studio.lantern.reader

import android.content.Context
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.webkit.WebMessage
import android.webkit.WebMessagePort
import org.json.JSONArray
import org.json.JSONObject

/** Only the trusted top-level reader holds this port. Android TTS stays local. */
class DeviceSpeech(private val context: Context) {
    private val main = Handler(Looper.getMainLooper())
    private var channel: WebMessagePort? = null
    private var engine: TextToSpeech? = null
    private var initialized = false
    private var active: String? = null

    fun attach(port: WebMessagePort) {
        stop()
        channel?.close()
        channel = port
        port.setWebMessageCallback(object : WebMessagePort.WebMessageCallback() {
            override fun onMessage(source: WebMessagePort, message: WebMessage) {
                if (channel !== source) return
                val raw = message.data ?: return
                if (raw.length > 32000) return
                val request = try { JSONObject(raw) } catch (_: Exception) { return }
                when (request.optString("op")) {
                    "voices" -> initialize()
                    "stop" -> stop()
                    "speak" -> read(request)
                }
            }
        })
    }

    private fun send(data: JSONObject) {
        channel?.postMessage(WebMessage(data.toString()))
    }

    private fun initialize() {
        if (engine != null) {
            if (initialized) voices()
            return
        }
        engine = TextToSpeech(context.applicationContext) { status ->
            main.post {
                val service = engine ?: return@post
                initialized = true
                if (status != TextToSpeech.SUCCESS) {
                    send(JSONObject().put("voices", JSONArray()))
                    return@post
                }
                service.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                    override fun onStart(id: String) = event(id, "start")
                    override fun onDone(id: String) = event(id, "end")
                    @Deprecated("TTS error callback")
                    override fun onError(id: String) = event(id, "error")
                })
                voices()
            }
        }
    }

    private fun event(id: String, type: String) {
        main.post {
            if (active == id) {
                if (type != "start") active = null
                send(JSONObject().put("id",id).put("event",type))
            }
        }
    }

    private fun available() = engine?.voices.orEmpty().filter {
        !it.isNetworkConnectionRequired && !it.features.orEmpty().contains("notInstalled")
    }

    private fun voices() {
        val items = JSONArray()
        for (v in available().sortedByDescending { it.quality }) {
            items.put(JSONObject().put("voiceURI", v.name).put("name",v.name)
                .put("lang",v.locale.toLanguageTag()).put("localService",true))
        }
        send(JSONObject().put("voices",items))
    }

    private fun read(request: JSONObject) {
        val id = request.optString("id")
        if (id.isEmpty() || id.length > 80) return
        stop()
        active = id
        val tts = engine
        val text = request.optString("text")
        val voice = available().find { it.name == request.optString("voice") }
        if (tts == null || voice == null || text.length !in 1..TextToSpeech.getMaxSpeechInputLength()) {
            event(id,"error")
            return
        }
        val params = Bundle()
        params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME,request.optDouble("volume",1.0).coerceIn(0.0,1.0).toFloat())
        if (tts.setVoice(voice) == TextToSpeech.ERROR ||
            tts.setPitch(request.optDouble("pitch",1.0).coerceIn(0.5,2.0).toFloat()) == TextToSpeech.ERROR ||
            tts.setSpeechRate(request.optDouble("rate",1.0).coerceIn(0.5,2.0).toFloat()) == TextToSpeech.ERROR ||
            tts.speak(text, TextToSpeech.QUEUE_FLUSH, params, id) == TextToSpeech.ERROR) {
            event(id,"error")
        }
    }

    fun stop() {
        active = null
        engine?.stop()
    }

    fun destroy() {
        stop()
        engine?.shutdown()
        engine = null
        channel?.close()
        channel = null
    }
}
