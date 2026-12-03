"""Speed patches: cold-start grid, scrolling, viewer swipe. Run after patch_ui.py, before patch_rename.py."""
from patchlib import rep, add_import, new_file, done

APP = "app/commonApp/src/androidMain/kotlin/com/dot/gallery"
ALBUMS = "app/feature/albums/src/commonMain/kotlin/com/dot/gallery/feature/albums/ui/AlbumsContent.kt"

# 1. Albums screen collected the whole photo timeline only to print a footer count
#    (media-type albums are already off). Use the album counts instead.
rep(
    ALBUMS,
    '''    val timelineForTypeCards = remember(startupGate, distributor) {
        if (startupGate == null) distributor.timelineMediaFlow
        else flow {
            startupGate.awaitFirstContent()
            emitAll(distributor.timelineMediaFlow)
        }
    }
    val mediaState = timelineForTypeCards.collectAsState(
        context = Dispatchers.Default,
        initial = MediaState<UriMedia>()
    )
    val albumsState = distributor.albumsFlow.collectAsState()
''',
    '''    val albumsState = distributor.albumsFlow.collectAsState()
    val totalMediaCount = remember(albumsState.value.albums) {
        albumsState.value.albums.sumOf { it.count }
    }
''',
)
rep(ALBUMS, "val timelineMedia = mediaState.value.media\n", "val timelineMedia = emptyList<UriMedia>()\n")
rep(ALBUMS, "mediaState.value.media.isNotEmpty()", "totalMediaCount > 0", count=2)
rep(ALBUMS, "mediaState.value.media.size", "totalMediaCount", count=2)

# 2. Grid thumbnails: every JPEG paid an openFileDescriptor + EXIF parse (a front-camera quirk
#    check) on a loader thread before the platform thumbnail was even requested. Drop it and
#    keep the bypass memo large enough for big libraries.
GLIDE_LOADER = f"{APP}/core/decoder/glide/MediaStoreThumbnailModelLoader.kt"
rep(GLIDE_LOADER, "LruCache<String, Boolean>(512)", "LruCache<String, Boolean>(16384)")
rep(GLIDE_LOADER, "            val mime = contentResolver.getType(uri)\n", "")
rep(
    GLIDE_LOADER,
    '''                mime == "image/jpeg" -> {
                    contentResolver.openFileDescriptor(uri, "r")?.use { descriptor ->
                        val exif = ExifInterface(descriptor.fileDescriptor)
                        shouldBypassPlatformThumbnail(
                            hasEmbeddedThumbnail = exif.hasThumbnail(),
                            lensModel = exif.getAttribute(ExifInterface.TAG_LENS_MODEL),
                        )
                    } ?: false
                }
''',
    "",
)

SKETCH_DEC = f"{APP}/core/decoder/SketchThumbnailDecoders.kt"
rep(SKETCH_DEC, "LruCache<String, Boolean>(512)", "LruCache<String, Boolean>(16384)")
rep(SKETCH_DEC, "                val mime = resolver.getType(uri) ?: fetchedMime\n", "")
rep(
    SKETCH_DEC,
    '''                    mime == "image/jpeg" -> {
                        resolver.openFileDescriptor(uri, "r")?.use { descriptor ->
                            val exif = ExifInterface(descriptor.fileDescriptor)
                            shouldBypassPlatformThumbnail(
                                hasEmbeddedThumbnail = exif.hasThumbnail(),
                                lensModel = exif.getAttribute(ExifInterface.TAG_LENS_MODEL),
                            )
                        } ?: false
                    }
''',
    "",
)

# 3. Glide memory cache: default is 2 screens (~80 grid thumbnails), so any fling back re-decodes.
GLIDE_MOD = f"{APP}/injection/GlideModule.kt"
add_import(GLIDE_MOD, "import com.bumptech.glide.load.engine.cache.MemorySizeCalculator")
rep(
    GLIDE_MOD,
    "        val sourceThreads = cores.coerceIn(4, 6)\n",
    '''        val sourceThreads = cores.coerceIn(4, 6)
        builder.setMemorySizeCalculator(
            MemorySizeCalculator.Builder(context)
                .setMemoryCacheScreens(5f)
                .setBitmapPoolScreens(2f)
                .build()
        )
''',
)

# 4. Sketch memory cache took 70% of the heap next to Glide's; GC pressure and background kills
#    mean cold starts. 40% still holds several full-size neighbours.
rep(
    "app/androidApp/src/main/kotlin/com/dot/gallery/GalleryApp.kt",
    ".maxSizePercent(0.70)",
    ".maxSizePercent(0.40)",
)

# 5. Viewer: the HDR gain-map probe was a second full-resolution decode (caches off) on every
#    page change. Read the JPEG header instead; other formats keep the old probe.
VIEW = f"{APP}/app/presentation/mediaview"
new_file(
    f"{VIEW}/UltraHdrSniffer.kt",
    '''package com.dot.gallery.app.presentation.mediaview

import android.content.Context
import android.net.Uri

private const val SNIFF_BYTES = 256 * 1024

/** True/false from the JPEG header (Ultra HDR gain-map markers); null when the file cannot be read. */
internal fun sniffUltraHdr(context: Context, uriString: String): Boolean? = runCatching {
    context.contentResolver.openInputStream(Uri.parse(uriString))?.use { input ->
        val buffer = ByteArray(SNIFF_BYTES)
        var total = 0
        while (total < SNIFF_BYTES) {
            val n = input.read(buffer, total, SNIFF_BYTES - total)
            if (n < 0) break
            total += n
        }
        val head = String(buffer, 0, total, Charsets.ISO_8859_1)
        head.contains("hdrgm:Version") || head.contains("Item:Semantic=\\"GainMap\\"")
    }
}.getOrNull()
''',
)
rep(
    f"{VIEW}/MediaViewScreen.kt",
    '''                                // This probe is a second full decode. Let the visible image win
                                // the hardware decoder first; give up waiting after a cap.
                                withTimeoutOrNull(HDR_PROBE_MAX_WAIT_MS) {''',
    '''                                val sniffed = if (media.mimeType == "image/jpeg") {
                                    sniffUltraHdr(context, media.getUri().toString())
                                } else null
                                if (sniffed != null) {
                                    hdrCache[media.id] = sniffed
                                    withContext(Dispatchers.Main.immediate) {
                                        context.setHdrMode(sniffed)
                                    }
                                    return@collectLatest
                                }
                                // This probe is a second full decode. Let the visible image win
                                // the hardware decoder first; give up waiting after a cap.
                                withTimeoutOrNull(HDR_PROBE_MAX_WAIT_MS) {''',
)

done()
