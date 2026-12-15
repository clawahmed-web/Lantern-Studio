package studio.lantern.reader

import java.net.Socket
import javax.net.ssl.SSLException

// Test harness. A random loopback listener presents the identity in the test invitation.
fun main(args: Array<String>) {
    val port = args.single().toInt()
    while (true) {
        val line = readLine() ?: break
        val (ip, pin, request) = line.split(' ', limit = 3)
        try {
            println(Socket("127.0.0.1", port).use { PairWire.send(it, ip, pin, request) })
        } catch (_: SSLException) {
            println("""{"error":"identity"}""")
        } catch (_: Exception) {
            println("""{"error":"network"}""")
        }
    }
}
