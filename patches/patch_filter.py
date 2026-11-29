"""Filter media: hide every video (all formats) from albums and album contents.
Menu: top-bar overflow > Filter media (replaces Backup & Sync)."""
from patchlib import rep, new_file, add_import, done

DOMAIN = "app/core/domain/src/androidMain/kotlin/com/dot/gallery/core/util/ext"
QUERIES = "app/core/data/src/androidMain/kotlin/com/dot/gallery/data/mediastore/queries"
NAV = "app/commonApp/src/androidMain/kotlin/com/dot/gallery/app/presentation/timeline/components/TimelineNavActions.kt"

new_file(
    f"{DOMAIN}/HideVideos.kt",
    '''package com.dot.gallery.core.util.ext

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Global "hide videos" switch. Queries read [hidden] on every load; [set] forces a re-query. */
object HideVideos {
    private const val PREFS = "media_filter"
    private const val KEY = "hide_videos"

    private val state = MutableStateFlow(false)
    val enabled: StateFlow<Boolean> = state.asStateFlow()
    val hidden: Boolean get() = state.value

    fun init(context: Context) {
        state.value = context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getBoolean(KEY, false)
    }

    fun set(context: Context, value: Boolean) {
        context.applicationContext
            .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit().putBoolean(KEY, value).apply()
        if (state.value != value) {
            state.value = value
            MediaStoreRequery.request()
        }
    }
}
''',
)

# After the isolated-process early return: isolated services share GalleryApp but have no UserManager,
# so getSharedPreferences() there throws NullPointerException.
rep(
    "app/androidApp/src/main/kotlin/com/dot/gallery/GalleryApp.kt",
    "        if (getProcessName() != packageName) return\n",
    "        if (getProcessName() != packageName) return\n"
    "        com.dot.gallery.core.util.ext.HideVideos.init(this)\n",
)

# Albums: skip video rows, so video-only albums vanish and counts/covers ignore videos.
rep(
    f"{QUERIES}/AlbumsFlow.kt",
    "                    val bucketId = it.getInt(albumIdIndex)\n",
    "                    val bucketId = it.getInt(albumIdIndex)\n"
    "                    if (HideVideos.hidden &&\n"
    "                        it.tryGetString(mimeTypeIndex).orEmpty().startsWith(\"video/\")\n"
    "                    ) {\n"
    "                        try {\n"
    "                            it.moveToNext()\n"
    "                        } catch (e: Exception) {\n"
    "                            break\n"
    "                        }\n"
    "                        continue\n"
    "                    }\n",
)
add_import(f"{QUERIES}/AlbumsFlow.kt", "import com.dot.gallery.core.util.ext.HideVideos")

# Media inside albums / timeline.
rep(
    f"{QUERIES}/MediaFlow.kt",
    "    override fun flowData() = flowCursor().mapEachRow(\n",
    "    override fun flowData() = withoutHiddenVideos(flowCursor().mapEachRow(\n",
)
rep(
    f"{QUERIES}/MediaFlow.kt",
    "            size = size,\n            mimeType = mimeType\n        )\n    }\n}",
    "            size = size,\n            mimeType = mimeType\n        )\n    })\n}\n\n"
    "private fun withoutHiddenVideos(source: Flow<List<UriMedia>>): Flow<List<UriMedia>> =\n"
    "    source.map { list ->\n"
    "        if (HideVideos.hidden) list.filterNot { it.mimeType.startsWith(\"video/\") } else list\n"
    "    }\n",
)
add_import(f"{QUERIES}/MediaFlow.kt", "import com.dot.gallery.core.util.ext.HideVideos")
add_import(f"{QUERIES}/MediaFlow.kt", "import kotlinx.coroutines.flow.map")

# Menu: Backup & Sync out, Filter media in.
rep(
    NAV,
    "        add(\n"
    "            OptionItem(\n"
    "                icon = Icons.Outlined.CloudUpload,\n"
    "                text = stringResource(Res.string.cloud_backup_dashboard_title),\n"
    "                onClick = { openRoute(Screen.CloudBackupDashboardScreen()) },\n"
    "            ),\n"
    "        )\n",
    "        add(\n"
    "            OptionItem(\n"
    "                icon = Icons.Outlined.FilterList,\n"
    "                text = \"Filter media\",\n"
    "                onClick = {\n"
    "                    scope.launch {\n"
    "                        sheetState.hide()\n"
    "                        showFilter = true\n"
    "                    }\n"
    "                },\n"
    "            ),\n"
    "        )\n",
)
rep(
    NAV,
    "    val sheetState = rememberAppBottomSheetState()\n    val scope = rememberCoroutineScope()\n",
    "    val sheetState = rememberAppBottomSheetState()\n    val scope = rememberCoroutineScope()\n"
    "    var showFilter by remember { mutableStateOf(false) }\n",
)
rep(
    NAV,
    "    if (sheetState.isVisible) {\n        ModalBottomSheet(",
    "    HideVideosDialog(visible = showFilter, onDismiss = { showFilter = false })\n"
    "    if (sheetState.isVisible) {\n        ModalBottomSheet(",
)
for imp in [
    "import androidx.compose.runtime.remember",
    "import androidx.compose.runtime.mutableStateOf",
    "import androidx.compose.runtime.collectAsState",
    "import androidx.compose.material.icons.outlined.FilterList",
    "import androidx.compose.material3.AlertDialog",
    "import androidx.compose.material3.Switch",
    "import androidx.compose.material3.TextButton",
    "import androidx.compose.foundation.layout.Row",
    "import androidx.compose.foundation.clickable",
    "import androidx.compose.ui.platform.LocalContext",
    "import com.dot.gallery.core.util.ext.HideVideos",
]:
    add_import(NAV, imp)

# Dialog appended at end of file.
import patchlib
_s = patchlib.read(NAV)
if "fun HideVideosDialog" not in _s:
    patchlib.write(
        NAV,
        _s.rstrip("\n")
        + '''

@Composable
private fun HideVideosDialog(visible: Boolean, onDismiss: () -> Unit) {
    if (!visible) return
    val context = LocalContext.current
    val hidden by HideVideos.enabled.collectAsState()
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Filter media") },
        text = {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable { HideVideos.set(context, !hidden) },
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(16.dp),
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text("Hide videos", style = MaterialTheme.typography.titleMedium)
                    Text(
                        "Every video format. Albums with only videos are hidden too.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Switch(checked = hidden, onCheckedChange = { HideVideos.set(context, it) })
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Done") } },
    )
}
''',
    )
    print(f"ok   {NAV} (dialog)")

done()
