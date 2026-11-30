"""Album page: cover/name/stats/Slideshow/Sort-and-filter header removed from the grid. The top bar always shows
"Name (count)" with "size · date range" under it (name ellipsized first) and keeps Slideshow + Sort and filter
visible without scrolling. Albums merged banner removed."""
from patchlib import rep, sub, add_import, done

SCREEN = "app/commonApp/src/androidMain/kotlin/com/dot/gallery/app/presentation/albumtimeline/AlbumTimelineScreen.kt"
PAGEBAR = "app/core/ui/src/commonMain/kotlin/com/dot/gallery/core/presentation/components/GalleryPageTopBar.kt"
DETAILBAR = "app/core/ui/src/commonMain/kotlin/com/dot/gallery/core/presentation/components/GalleryDetailHeader.kt"

# 1. GalleryPageTopBar: optional second line under the title. Default null = unchanged for every other page.
rep(
    PAGEBAR,
    '''    blurStyle: HazeBlurStyle? = null,
    actions: (@Composable RowScope.() -> Unit)? = null,
) {''',
    '''    blurStyle: HazeBlurStyle? = null,
    subtitle: String? = null,
    actions: (@Composable RowScope.() -> Unit)? = null,
) {''',
)
rep(
    PAGEBAR,
    '''            Row(
                modifier = Modifier
                    .weight(1f)
                    .then(
''',
    '''            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.Center) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .then(
''',
)
rep(
    PAGEBAR,
    '''                if (titleTrailing != null) {
                    Box(modifier = Modifier.align(Alignment.CenterVertically)) { titleTrailing() }
                }
            }
''',
    '''                if (titleTrailing != null) {
                    Box(modifier = Modifier.align(Alignment.CenterVertically)) { titleTrailing() }
                }
            }
            if (!subtitle.isNullOrBlank()) {
                Text(
                    text = subtitle,
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(start = 4.dp),
                )
            }
            }
''',
)
add_import(PAGEBAR, "import androidx.compose.foundation.layout.Column")

# 2. GalleryDetailTopBar passes the subtitle through (shown once collapsed, like the title).
rep(
    DETAILBAR,
    '''    count: String? = null,
    onBack: (() -> Unit)? = null,
    navigationIcon: ImageVector? = null,
    collapsedActions''',
    '''    count: String? = null,
    subtitle: String? = null,
    onBack: (() -> Unit)? = null,
    navigationIcon: ImageVector? = null,
    collapsedActions''',
)
rep(
    DETAILBAR,
    "            count = count?.takeIf { collapsed },\n",
    "            count = count?.takeIf { collapsed },\n"
    "            subtitle = subtitle?.takeIf { collapsed },\n",
)

# 3. Album screen: no header item (this also drops the Albums merged banner).
sub(
    SCREEN,
    r"    // The detail header is the grid's first item; merged-album info follows it\.\n"
    r"    val headerContent: @Composable \(\) -> Unit = \{.*?\n    \}\n\n(?=    val emptyContent)",
    "    // Name, count, size and dates live in the top bar; the grid's first item is only a small gap.\n"
    "    val headerContent: @Composable () -> Unit = {\n"
    "        Spacer(Modifier.height(4.dp))\n"
    "    }\n\n",
)
add_import(SCREEN, "import androidx.compose.foundation.layout.Spacer")
add_import(SCREEN, "import androidx.compose.foundation.layout.height")

# 4. Top bar always in its titled state, so Slideshow and Sort and filter never wait for a scroll.
rep(
    SCREEN,
    '''            title = resolvedAlbumName,
            count = media.size.toString(),
            collapsed = headerCollapsed,
''',
    '''            title = resolvedAlbumName,
            count = "(${media.size})",
            subtitle = listOfNotNull(exactSize, dateRange).joinToString(" · ").ifBlank { null },
            collapsed = true,
''',
)

done()
