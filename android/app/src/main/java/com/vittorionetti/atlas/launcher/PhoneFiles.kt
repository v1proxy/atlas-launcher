package com.vittorionetti.atlas.launcher

import android.content.Context
import android.os.Environment
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.Locale
import java.util.concurrent.atomic.AtomicBoolean

/**
 * The phone's own files, for the Files box when no Atlas server is set (1.10.0).
 *
 * Android's "All files access" lets the launcher read the phone's shared storage (/storage/emulated/0): DCIM, Download,
 * Documents, Music and the rest. The launcher walks it once in the background, keeps how much each folder holds (size,
 * files, the newest change) and the names of the files for the search, and lists a folder when the page opens it.
 * Android/ (other apps' private data) and hidden folders are left out. Nothing leaves the phone: the walk, the sizes and
 * the names stay in this app's memory, and opening a file hands that one file to the app you open it in, read only.
 */
class PhoneFiles(private val ctx: Context, private val prefs: Prefs, private val onChange: () -> Unit) {
    val root: File = Environment.getExternalStorageDirectory()
    private val rootPath: String by lazy { root.canonicalPath }

    private class Dir(var bytes: Long = 0, var files: Int = 0, var newest: Long = 0)
    private class Hit(val path: String, val lower: String, val size: Long, val mtime: Long)

    @Volatile private var dirs: Map<String, Dir> = emptyMap()
    @Volatile private var index: List<Hit> = emptyList()
    @Volatile private var scannedAt = 0L
    private val scanning = AtomicBoolean(false)

    companion object {
        private const val MAX_INDEX = 300_000
        private const val FRESH_MS = 10 * 60_000L
        fun kind(name: String): String = when (name.substringAfterLast('.', "").lowercase(Locale.ROOT)) {
            "jpg", "jpeg", "png", "gif", "webp", "heic", "heif", "bmp", "dng", "raw", "svg" -> "image"
            "mp4", "mkv", "mov", "webm", "3gp", "avi", "m4v" -> "video"
            "mp3", "m4a", "aac", "flac", "wav", "ogg", "opus", "amr", "mid" -> "audio"
            "pdf" -> "pdf"
            "doc", "docx", "odt", "rtf", "pages" -> "document"
            "xls", "xlsx", "ods", "csv", "numbers" -> "sheet"
            "ppt", "pptx", "odp", "key" -> "slides"
            "txt", "md", "json", "xml", "html", "htm", "log", "kml", "gpx" -> "text"
            "zip", "rar", "7z", "tar", "gz", "tgz" -> "archive"
            "apk", "apks", "xapk" -> "app"
            "stl", "obj", "3mf", "step", "stp", "glb", "gltf", "fbx", "ply" -> "model"
            "dwg", "dxf", "rvt", "skp", "3dm", "ifc" -> "drawing"
            else -> "file"
        }
    }

    fun allowed(): Boolean = Environment.isExternalStorageManager()

    /** A path the page sent, as a file under the phone's storage, or null when it points anywhere else. */
    fun resolve(rel: String): File? {
        val clean = rel.trim('/')
        if (clean.split('/').any { it == ".." }) return null
        val f = (if (clean.isEmpty()) root else File(root, clean)).canonicalFile
        val p = f.path
        if (p != rootPath && !p.startsWith("$rootPath/")) return null
        if (p == "$rootPath/Android" || p.startsWith("$rootPath/Android/")) return null
        return f
    }

    private fun relOf(f: File): String = f.path.removePrefix(rootPath).trimStart('/')

    /** The totals for the Files box; a walk starts when the last one is old (or there is none). */
    fun summary(fresh: Boolean = false): JSONObject {
        val ok = allowed()
        val o = JSONObject().put("allowed", ok)
        if (!ok) return o
        if (fresh || System.currentTimeMillis() - scannedAt > FRESH_MS) scan()
        val top = dirs[""]
        if (top != null) o.put("files", top.files).put("bytes", top.bytes).put("folders", dirs.size - 1).put("at", scannedAt)
        else prefs.string("pfilesTotals").takeIf { it.isNotEmpty() }?.let { runCatching { JSONObject(it) }.getOrNull() }?.let { t ->
            o.put("files", t.optInt("files")).put("bytes", t.optLong("bytes")).put("folders", t.optInt("folders")).put("at", t.optLong("at"))
        }
        return o.put("scanning", scanning.get())
    }

    /** Walks the phone's storage on its own thread and tells the page when it is done. */
    fun scan() {
        if (!allowed() || !scanning.compareAndSet(false, true)) return
        Thread {
            try {
                val found = HashMap<String, Dir>()
                val hits = ArrayList<Hit>(4096)
                walk(root, "", found, hits)
                dirs = found; index = hits; scannedAt = System.currentTimeMillis()
                found[""]?.let { t ->
                    prefs.setString("pfilesTotals", JSONObject().put("files", t.files).put("bytes", t.bytes)
                        .put("folders", found.size - 1).put("at", scannedAt).toString())
                }
            } catch (e: Throwable) { /* the next look tries again */ }
            finally { scanning.set(false); onChange() }
        }.apply { name = "phone-files"; priority = Thread.MIN_PRIORITY; start() }
    }

    /** Depth first, children before parents, so every folder's totals include everything under it. */
    private fun walk(dir: File, rel: String, found: HashMap<String, Dir>, hits: ArrayList<Hit>): Dir {
        val me = Dir()
        val kids = dir.listFiles() ?: emptyArray()
        for (k in kids) {
            val name = k.name
            if (name.startsWith(".")) continue
            if (rel.isEmpty() && name == "Android") continue
            val path = if (rel.isEmpty()) name else "$rel/$name"
            if (k.isDirectory) {
                if (java.nio.file.Files.isSymbolicLink(k.toPath())) continue
                val d = walk(k, path, found, hits)
                me.bytes += d.bytes; me.files += d.files; me.newest = maxOf(me.newest, d.newest)
            } else if (k.isFile) {
                val size = k.length(); val t = k.lastModified()
                me.bytes += size; me.files += 1; me.newest = maxOf(me.newest, t)
                if (hits.size < MAX_INDEX) hits.add(Hit(path, name.lowercase(Locale.ROOT), size, t))
            }
        }
        found[rel] = me
        return me
    }

    /** One folder: its folders with what each holds, and its files. */
    fun list(rel: String): JSONObject {
        if (!allowed()) throw IllegalStateException("not allowed")
        val dir = resolve(rel) ?: throw IllegalArgumentException("not on this phone")
        if (!dir.isDirectory) throw IllegalArgumentException("not a folder")
        val here = relOf(dir)
        val folders = JSONArray(); val files = JSONArray()
        val known = dirs
        for (k in dir.listFiles() ?: emptyArray()) {
            val name = k.name
            if (name.startsWith(".") || (here.isEmpty() && name == "Android")) continue
            val path = if (here.isEmpty()) name else "$here/$name"
            if (k.isDirectory) {
                val d = known[path]
                folders.put(JSONObject().put("name", name).put("path", path).put("dir", true)
                    .put("size", d?.bytes ?: 0L).put("files", d?.files ?: 0).put("mtime", (d?.newest ?: k.lastModified()) / 1000))
            } else if (k.isFile) {
                files.put(JSONObject().put("name", name).put("path", path).put("size", k.length())
                    .put("mtime", k.lastModified() / 1000).put("kind", kind(name)))
            }
        }
        val d = known[here]
        return JSONObject().put("path", here).put("name", if (here.isEmpty()) "" else dir.name)
            .put("size", d?.bytes ?: 0L).put("files", d?.files ?: 0).put("folders", folders).put("list", files)
            .put("scanning", scanning.get())
    }

    /** File names that contain what was typed, the newest first: up to 40. */
    fun search(q: String): JSONArray {
        val out = JSONArray()
        val words = q.lowercase(Locale.ROOT).split(' ').filter { it.isNotBlank() }
        if (words.isEmpty() || !allowed()) return out
        index.asSequence().filter { h -> words.all { h.lower.contains(it) } }
            .sortedByDescending { it.mtime }.take(40)
            .forEach { h ->
                val name = h.path.substringAfterLast('/')
                out.put(JSONObject().put("name", name).put("path", h.path).put("size", h.size).put("mtime", h.mtime / 1000).put("kind", kind(name)))
            }
        return out
    }
}
