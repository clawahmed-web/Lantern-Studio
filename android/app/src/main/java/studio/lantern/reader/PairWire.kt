package studio.lantern.reader

import java.io.DataInputStream
import java.io.DataOutputStream
import java.net.InetSocketAddress
import java.net.Socket
import java.security.MessageDigest
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import javax.net.ssl.*

/** One request to the exact IPv4 address and ephemeral certificate in an F2 invitation. */
object PairWire {
    private const val PORT = 3216

    fun validate(ip: String, pin: String) {
        val octets = ip.split('.').map {
            require(it.matches(Regex("0|[1-9][0-9]{0,2}")) && it.toInt() <= 255)
            it.toInt()
        }
        require(octets.size == 4 && (octets[0] == 10 ||
            (octets[0] == 172 && octets[1] in 16..31) ||
            (octets[0] == 192 && octets[1] == 168)))
        require(pin.matches(Regex("[a-f0-9]{64}")))
    }

    fun exchange(ip: String, pin: String, body: String): String {
        validate(ip, pin)
        return Socket().use {
            it.connect(InetSocketAddress(ip, PORT), 3000)
            send(it, ip, pin, body)
        }
    }

    internal fun send(socket: Socket, ip: String, pin: String, body: String): String {
        validate(ip, pin)
        val data = body.toByteArray(Charsets.UTF_8)
        require(data.size in 1..8192)
        val expected = pin.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
        val verifier = object : X509TrustManager {
            override fun getAcceptedIssuers() = emptyArray<X509Certificate>()
            override fun checkClientTrusted(chain: Array<X509Certificate>, auth: String) {
                throw CertificateException("Client certificate not supported")
            }
            override fun checkServerTrusted(chain: Array<X509Certificate>, auth: String) {
                val cert = chain.firstOrNull() ?: throw CertificateException("Missing certificate")
                cert.checkValidity()
                val actual = MessageDigest.getInstance("SHA-256").digest(cert.encoded)
                val match = cert.subjectAlternativeNames?.any { it[0] == 7 && it[1] == ip } == true
                if (!match || !MessageDigest.isEqual(expected, actual)) {
                    throw CertificateException("Unrecognized host")
                }
            }
        }
        val context = SSLContext.getInstance("TLS")
        context.init(null, arrayOf(verifier), null)
        val tls = context.socketFactory.createSocket(socket, ip, PORT, true) as SSLSocket
        return tls.use {
            it.soTimeout = 4000
            it.enabledProtocols = it.supportedProtocols.filter { p -> p=="TLSv1.2" || p=="TLSv1.3" }.toTypedArray()
            it.startHandshake()
            val out = DataOutputStream(it.outputStream)
            out.writeInt(data.size)
            out.write(data)
            out.flush()
            val input = DataInputStream(it.inputStream)
            val size = input.readInt()
            require(size in 1..8192)
            val buffer = ByteArray(size)
            input.readFully(buffer)
            String(buffer, Charsets.UTF_8)
        }
    }
}
