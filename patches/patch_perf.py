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

# 6. Album cells: every cell composed the full option sheet (about 20 string lookups, sheet
#    state, a DataStore collector, a flow collector and two sheets) although it is invisible
#    until a long press. Compose it on the first long press instead and keep it after that, so
#    the hide-then-act flows inside it behave as before.
ALBUM_CMP = "app/feature/albums/src/commonMain/kotlin/com/dot/gallery/feature/albums/ui/components/AlbumComponent.kt"
rep(
    ALBUM_CMP,
    "    val appBottomSheetState = rememberAppBottomSheetState()\n",
    "    val appBottomSheetState = rememberAppBottomSheetState()\n"
    "    var optionSheetUsed by remember { mutableStateOf(appBottomSheetState.isVisible) }\n",
    count=2,
)
rep(ALBUM_CMP, "appBottomSheetState.show()", "run { optionSheetUsed = true; appBottomSheetState.show() }", count=3)
rep(
    ALBUM_CMP,
    "        AlbumOptionSheet(\n            album = album,\n            appBottomSheetState = appBottomSheetState,\n",
    "        if (optionSheetUsed) AlbumOptionSheet(\n            album = album,\n            appBottomSheetState = appBottomSheetState,\n",
    count=2,
)

# 7. Heavy-format classifier memo (one getType binder call per Uri) was 1024 entries, so scrolling
#    a big library re-queried it constantly.
CLASSIFIER = "app/core/domain/src/androidMain/kotlin/com/dot/gallery/core/image/thumbnail/HeavyThumbnailClassifier.kt"
rep(CLASSIFIER, "LinkedHashMap<String, HeavyThumbFormat?>(1024, 0.75f, true)", "LinkedHashMap<String, HeavyThumbFormat?>(8192, 0.75f, true)")
rep(CLASSIFIER, "        ): Boolean = size > 1024\n", "        ): Boolean = size > 8192\n")

# 8. Hide videos: filter in SQL as well, so video rows are never read or mapped. Rebuilt on every
#    toggle (flatMapLatest), so turning the filter off brings videos back without a restart.
MEDIA_FLOW = "app/core/data/src/androidMain/kotlin/com/dot/gallery/data/mediastore/queries/MediaFlow.kt"
rep(
    MEDIA_FLOW,
    "    override fun flowCursor(): Flow<Cursor?> {\n        if (bucketIds.isEmpty()) return flowOf(null)\n",
    "    override fun flowCursor(): Flow<Cursor?> = flowCursor(HideVideos.hidden)\n\n"
    "    private fun flowCursor(hideVideos: Boolean): Flow<Cursor?> {\n        if (bucketIds.isEmpty()) return flowOf(null)\n",
)
rep(
    MEDIA_FLOW,
    "            else -> MediaQuery.Selection.imageOrVideo\n        }\n        val orderedBucketIds",
    "            else -> if (hideVideos) MediaQuery.Selection.image else MediaQuery.Selection.imageOrVideo\n        }\n        val orderedBucketIds",
)
rep(
    MEDIA_FLOW,
    "    override fun flowData() = withoutHiddenVideos(flowCursor().mapEachRow(\n",
    "    @OptIn(kotlinx.coroutines.ExperimentalCoroutinesApi::class)\n"
    "    override fun flowData() = withoutHiddenVideos(HideVideos.enabled.flatMapLatest { hidden -> flowCursor(hidden).mapEachRow(\n",
)
rep(MEDIA_FLOW, "    })\n}\n\nprivate fun withoutHiddenVideos", "    } })\n}\n\nprivate fun withoutHiddenVideos")
add_import(MEDIA_FLOW, "import kotlinx.coroutines.flow.flatMapLatest")

# 9. No background smart scan at start. Its METADATA phase opens every photo and video file and
#    writes the database several times per item while the grid is loading, and nothing in this
#    build reads the result (search, categories and faces are gone; the info sheet fetches on demand).
rep(
    "app/androidApp/src/main/kotlin/com/dot/gallery/GalleryApp.kt",
    "            if (!smartScanScheduler.resumeActiveRun()) {\n"
    "                smartScanScheduler.automaticIfNeeded(SmartScanFeature.ALL_MASK)\n"
    "            }\n",
    "",
)

# 10. Viewer: motion-photo parsing (and for motion photos a video extract plus a 12-frame filmstrip)
#     ran for every page the pager passed through. Wait until the page has settled.
MOTION = "app/feature/viewer/src/androidMain/kotlin/com/dot/gallery/feature/viewer/components/media/MotionPhotoViewer.kt"
rep(
    MOTION,
    "    LaunchedEffect(media?.id) {\n        viewModel.prepareMotionPhoto(media)\n    }\n",
    "    LaunchedEffect(media?.id) {\n        kotlinx.coroutines.delay(400)\n        viewModel.prepareMotionPhoto(media)\n    }\n",
)

# 11. Albums list: stale-while-revalidate. The startup cache was only valid while the MediaStore
#     generation was unchanged, and it moves on any change (other apps, downloads, rescans). On a
#     mismatch the skeleton stayed until the full query finished (10-15 s). Now the cached albums
#     show at once (only the permission grant must match) and the live query replaces them.
#     The cache is also written when the generation moved during the query, so it never goes stale.
CACHE = f"{APP}/core/startup/StartupMediaCache.kt"
rep(
    CACHE,
    "            validate = { dtos -> validateCachedAlbums(dtos) }\n        )?.map { it.toAlbum() }\n",
    "            validate = { dtos -> validateCachedAlbums(dtos) },\n            ignoreMediaVersion = true\n        )?.map { it.toAlbum() }\n",
)
rep(
    CACHE,
    "        val dtos = albums.map { it.toCachedStartupAlbum() }\n",
    "        if (albums.isEmpty()) {\n"
    "            removeEntry(ALBUMS_PAYLOAD_KEY, ALBUMS_STAMP_KEY, \"albums\")\n"
    "            return\n"
    "        }\n"
    "        val dtos = albums.map { it.toCachedStartupAlbum() }\n",
)
rep(
    CACHE,
    "            label = \"albums\"\n        )\n    }\n",
    "            label = \"albums\",\n            requireSameStamp = false\n        )\n    }\n",
)
rep(
    CACHE,
    "        decode: (String) -> T,\n        validate: (T) -> Boolean\n    ): T? {\n",
    "        decode: (String) -> T,\n        validate: (T) -> Boolean,\n        ignoreMediaVersion: Boolean = false\n    ): T? {\n",
)
rep(
    CACHE,
    "        if (!isStampUsable(storedStamp, stampBefore)) return null\n",
    "        val stampOk = if (ignoreMediaVersion) {\n"
    "            storedStamp.permissionMask == stampBefore.permissionMask\n"
    "        } else {\n"
    "            isStampUsable(storedStamp, stampBefore)\n"
    "        }\n"
    "        if (!stampOk) return null\n",
)
rep(
    CACHE,
    "        if (currentStamp() != stampBefore) return null\n",
    "        if (!ignoreMediaVersion && currentStamp() != stampBefore) return null\n",
)
rep(
    CACHE,
    "        encodedPayload: String,\n        label: String\n    ) {\n",
    "        encodedPayload: String,\n        label: String,\n        requireSameStamp: Boolean = true\n    ) {\n",
)
rep(CACHE, "                if (now != stamp) {\n", "                if (requireSameStamp && now != stamp) {\n")

# 12. Albums query: never scan the unclassified-extension (LIKE) clause for the list (it forced a
#     read of every non-media file row), and when videos are hidden leave them out in SQL instead of
#     reading each row and dropping it in a loop. Rebuilt when the toggle changes.
DATA_MS = "app/core/data/src/androidMain/kotlin/com/dot/gallery/data/mediastore"
rep(
    f"{DATA_MS}/MediaQuery.kt",
    "        val imageOrVideo: Query get() = image or video\n",
    "        val imageOrVideo: Query get() = image or video\n\n"
    "        /** Album list scan: indexed media types only, never the unclassified-extension LIKE scan. */\n"
    "        fun albumScan(hideVideos: Boolean): Query = if (hideVideos) imageType else imageType or video\n",
)
ALBUMS_FLOW = f"{DATA_MS}/queries/AlbumsFlow.kt"
rep(
    ALBUMS_FLOW,
    "    override fun flowCursor(): Flow<Cursor?> {\n        // Trash and Favorites are not supported on API 29\n",
    "    override fun flowCursor(): Flow<Cursor?> = flowCursor(HideVideos.hidden)\n\n"
    "    private fun flowCursor(hideVideos: Boolean): Flow<Cursor?> {\n        // Trash and Favorites are not supported on API 29\n",
)
rep(
    ALBUMS_FLOW,
    "            else -> MediaQuery.Selection.imageOrVideo\n        }\n        val rawMimeType",
    "            else -> MediaQuery.Selection.albumScan(hideVideos)\n        }\n        val rawMimeType",
)
rep(
    ALBUMS_FLOW,
    "    override fun flowData() = flowCursor().mapLatest { it ->\n",
    "    override fun flowData() = HideVideos.enabled.flatMapLatest { hidden -> flowCursor(hidden) }.mapLatest { it ->\n",
)
add_import(ALBUMS_FLOW, "import kotlinx.coroutines.flow.flatMapLatest")

# 13. MediaStore change bursts (a download or scan sends many notifications) each started a full
#     query. Coalesce them: wait 150 ms after the last notification, then run one query.
QUERY_EXT = "app/core/domain/src/androidMain/kotlin/com/dot/gallery/core/util/ext/ContentResolverQueryExt.kt"
rep(
    QUERY_EXT,
    """        override fun onChange(selfChange: Boolean) {
            launch(Dispatchers.IO) {
                mutex.withLock {
                    cancellationSignal.cancel()
                    cancellationSignal = CancellationSignal()
                }
                runCatching {
                    trySend(query(uri, projection, queryArgs, cancellationSignal))
                }
            }
        }
""",
    """        private val pending = java.util.concurrent.atomic.AtomicReference<kotlinx.coroutines.Job?>(null)

        override fun onChange(selfChange: Boolean) {
            val job = launch(Dispatchers.IO) {
                kotlinx.coroutines.delay(150)
                mutex.withLock {
                    cancellationSignal.cancel()
                    cancellationSignal = CancellationSignal()
                }
                runCatching {
                    trySend(query(uri, projection, queryArgs, cancellationSignal))
                }
            }
            pending.getAndSet(job)?.cancel()
        }
""",
    count=2,
)

# 14. Viewer: code scan ran on every settled photo (quick pass, then a second larger decode with
#     caches off when nothing was found). Use the existing "on tap" mode by default: the scan
#     button appears in the viewer instead. The OCR runtime (pack store catalog parse + prune) was
#     built on every viewer open; this build has no OCR models, so leave it out.
rep(
    "app/core/domain/src/commonMain/kotlin/com/dot/gallery/domain/settings/SettingsKeys.kt",
    'PrefKey.string("code_scan_mode", default = CODE_SCAN_MODE_AUTO)',
    'PrefKey.string("code_scan_mode", default = CODE_SCAN_MODE_ON_TAP)',
)
rep(
    f"{VIEW}/MediaViewScreen.kt",
    """    val ocrRuntime = remember {
        runCatching { WorkComponentHolder.component.let { OcrRuntime(it.ocrPackStore, it.ppOcrV5Engine, it.ocrRepository) } }
            .onFailure { printWarn("insight.ocr", "No OCR runtime for the viewer", mapOf("error" to it.toString())) }
            .getOrNull()
    }
""",
    "    val ocrRuntime = remember<OcrRuntime?> { null }\n",
)

# 15. updateInternalDatabase (run after every timeline load, i.e. whenever an album or the viewer
#     is open) still called smartScanScheduler.automaticIfNeeded, so the background metadata scan
#     (opens every photo and video) came back after patch 9 removed it from app start.
rep(
    "app/core/data/src/androidMain/kotlin/com/dot/gallery/data/repository/MediaRepositoryImpl.kt",
    "            smartScanScheduler.automaticIfNeeded(SmartScanFeature.ALL_MASK)\n        }\n        //workManager.scheduleMediaMigrationCheck()\n",
    "        }\n        //workManager.scheduleMediaMigrationCheck()\n",
)

# 16. Cached albums are shown before the live query returns. Drop any whose cover item is gone
#     (folder deleted outside the app) with one primary-key lookup, so it never flashes back.
REPO_IMPL = "app/core/data/src/androidMain/kotlin/com/dot/gallery/data/repository/MediaRepositoryImpl.kt"
rep(
    REPO_IMPL,
    "        readCache = { startupCache.readAlbums() },\n",
    "        readCache = { startupCache.readAlbums()?.let { withoutDeletedCovers(it) } },\n",
)
rep(
    REPO_IMPL,
    "    override fun getAlbum(albumId: Long): Flow<Resource<Album>> =\n",
    """    private suspend fun withoutDeletedCovers(albums: List<Album>): List<Album> = withContext(Dispatchers.IO) {
        val coverIds = albums.mapNotNull { album ->
            runCatching { android.content.ContentUris.parseId(album.uri) }.getOrNull()
        }.distinct()
        if (coverIds.isEmpty()) return@withContext albums
        val existing = HashSet<Long>()
        val filesUri = android.provider.MediaStore.Files.getContentUri(android.provider.MediaStore.VOLUME_EXTERNAL)
        for (chunk in coverIds.chunked(300)) {
            val cursor = try {
                contentResolver.query(
                    filesUri,
                    arrayOf(android.provider.MediaStore.Files.FileColumns._ID),
                    "_id IN (" + chunk.joinToString(",") + ")",
                    null,
                    null
                )
            } catch (e: Exception) {
                null
            } ?: return@withContext albums
            cursor.use { while (it.moveToNext()) existing.add(it.getLong(0)) }
        }
        albums.filter { album ->
            val id = runCatching { android.content.ContentUris.parseId(album.uri) }.getOrNull()
            id == null || id in existing
        }
    }

    override fun getAlbum(albumId: Long): Flow<Resource<Album>> =
""",
)

done()
