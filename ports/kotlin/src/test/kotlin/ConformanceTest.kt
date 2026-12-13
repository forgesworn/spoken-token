import dev.forgesworn.spoken.*
import java.io.File
import java.security.MessageDigest
import kotlin.test.*
import org.json.JSONObject

class ConformanceTest {
    @Test fun vectors() {
        for (filename in listOf("vectors.json", "signet-invite.json", "signet-channel.json")) {
            checkSuite(JSONObject(File("../../conformance", filename).readText()))
        }
    }

    private fun checkSuite(suite: JSONObject) {
        val list = javaClass.getResourceAsStream("/dev/forgesworn/spoken/en-v1.txt")!!.use { it.readBytes() }
        assertEquals(suite.getString("sha256"), MessageDigest.getInstance("SHA-256").digest(list).toHexString())
        val key = suite.getString("secret").hexToByteArray()
        for (raw in suite.getJSONArray("cases")) {
            val v = raw as JSONObject
            val enc = v.getJSONObject("encoding")
            val encoding = when (enc.getString("format")) {
                "words" -> Encoding.Words(enc.getInt("count"))
                "pin" -> Encoding.Pin(enc.getInt("digits"))
                "hex" -> Encoding.Hex(enc.getInt("length"))
                else -> error("unknown format")
            }
            val context = v.getString("context")
            val count = v.getLong("counter")
            val profile = if (v.has("roles")) {
                val roles = v.getJSONArray("roles")
                val a = roles.getString(0)
                val b = roles.getString(1)
                val pair = v.getJSONObject("expected")
                assertEquals(a,v.getString("speaker"))
                assertEquals(pair.getString(b), Profile.directional(context,b,a,encoding).derive(key,count))
                Profile.directional(context,a,b,encoding).also {
                    assertEquals(pair.getString(a),it.derive(key,count))
                }
            } else {
                Profile.token(context,v.optString("identity").ifEmpty { null },encoding).also {
                    assertEquals(v.getString("expected"),it.derive(key,count))
                }
            }
            for (check in v.getJSONArray("checks")) {
                val c = check as JSONObject
                assertEquals(c.getString("status") == "valid",
                    profile.verify(key,c.getLong("counter"),c.getString("input"),c.getInt("tolerance")),v.getString("id"))
            }
        }
    }

    @Test fun invalid() {
        assertFailsWith<IllegalArgumentException> { Profile.token(" ",null) }
        assertFailsWith<IllegalArgumentException> { Profile.token("x","a\u0000b") }
        assertFailsWith<IllegalArgumentException> { Profile.directional("x","a","a") }
        assertFailsWith<IllegalArgumentException> { Encoding.Words(17) }
        assertFailsWith<IllegalArgumentException> { Encoding.Pin(0) }
        assertFailsWith<IllegalArgumentException> { Encoding.Hex(65) }
        val profile = Profile.token("test")
        assertFailsWith<IllegalArgumentException> { profile.derive(ByteArray(15),0) }
        assertFailsWith<IllegalArgumentException> { profile.derive(ByteArray(16),-1) }
        assertFailsWith<IllegalArgumentException> { profile.verify(ByteArray(16),0,"x",11) }
    }
}
