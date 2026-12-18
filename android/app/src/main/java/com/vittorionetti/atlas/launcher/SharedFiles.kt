package com.vittorionetti.atlas.launcher

import android.content.ContentProvider
import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.database.MatrixCursor
import android.net.Uri
import android.os.Environment
import android.os.ParcelFileDescriptor
import android.provider.OpenableColumns
import android.webkit.MimeTypeMap
import java.io.File
import java.io.FileNotFoundException

/**
 * Files fetched from Atlas for another app: holding a file (open it in its app) and Share. Each one waits in this app's
 * cache, cache/open/<key>/<name>, and is handed over as content://com.vittorionetti.atlas.launcher.files/<key>/<name>:
 * only the app it was given to can read it, and only while it holds it. Nothing else here can be reached. A day
 * later the copy is deleted.
 *
 * Since 1.10.0 it also hands over the phone's own files (the Files box without an Atlas server), as
 * content://com.vittorionetti.atlas.launcher.files/phone/<the path under the phone's storage>: read only, to the app it
 * was given to, and never anything under Android/ or outside the phone's shared storage.
 */
class SharedFiles : ContentProvider() {
    companion object {
        const val AUTHORITY = "com.vittorionetti.atlas.launcher.files"
        fun dir(c: Context) = File(c.cacheDir, "open")
        fun uri(f: File): Uri = Uri.Builder().scheme("content").authority(AUTHORITY).appendPath(f.parentFile!!.name).appendPath(f.name).build()
        /** A file on the phone's storage, by its path under it (PhoneFiles). */
        fun phoneUri(rel: String): Uri = Uri.Builder().scheme("content").authority(AUTHORITY).appendPath("phone")
            .apply { rel.split('/').filter { it.isNotEmpty() }.forEach { appendPath(it) } }.build()
        fun mime(name: String): String =
            MimeTypeMap.getSingleton().getMimeTypeFromExtension(name.substringAfterLast('.', "").lowercase()) ?: "application/octet-stream"
    }

    override fun onCreate() = true

    private fun file(uri: Uri): File {
        val seg = uri.pathSegments
        if (seg.size >= 2 && seg[0] == "phone") return phoneFile(seg.drop(1))
        if (seg.size != 2) throw FileNotFoundException()
        val root = dir(context!!).canonicalFile
        val f = File(File(root, seg[0]), seg[1]).canonicalFile
        if (f.parentFile?.parentFile != root || !f.isFile) throw FileNotFoundException()
        return f
    }

    private fun phoneFile(seg: List<String>): File {
        if (!Environment.isExternalStorageManager() || seg.any { it == ".." || it.isEmpty() }) throw FileNotFoundException()
        val root = Environment.getExternalStorageDirectory().canonicalFile
        val f = File(root, seg.joinToString("/")).canonicalFile
        val p = f.path; val r = root.path
        if (!p.startsWith("$r/") || p == "$r/Android" || p.startsWith("$r/Android/") || !f.isFile) throw FileNotFoundException()
        return f
    }

    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        if (mode != "r") throw SecurityException("read only")
        return ParcelFileDescriptor.open(file(uri), ParcelFileDescriptor.MODE_READ_ONLY)
    }

    override fun getType(uri: Uri): String = mime(uri.lastPathSegment ?: "")

    override fun query(uri: Uri, projection: Array<out String>?, selection: String?, selectionArgs: Array<out String>?, sortOrder: String?): Cursor {
        val f = file(uri)
        val cols = projection?.filter { it == OpenableColumns.DISPLAY_NAME || it == OpenableColumns.SIZE }?.toTypedArray()
            ?: arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE)
        return MatrixCursor(cols, 1).apply { addRow(cols.map { if (it == OpenableColumns.SIZE) f.length() else f.name }) }
    }

    override fun insert(uri: Uri, values: ContentValues?): Uri? = null
    override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?): Int = 0
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int = 0
}
