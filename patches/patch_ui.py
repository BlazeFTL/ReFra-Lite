"""UI patches: Library is the only screen, no bottom bar, search in top bar, trimmed customize sheet,
no video editor entries in settings."""
from patchlib import rep, sub, done

APPBAR = "app/commonApp/src/androidMain/kotlin/com/dot/gallery/core/presentation/components/AppBar.kt"
ALBUMS = "app/feature/albums/src/commonMain/kotlin/com/dot/gallery/feature/albums/ui/AlbumsContent.kt"
LIBSCREEN = "app/commonApp/src/androidMain/kotlin/com/dot/gallery/app/presentation/library/LibraryScreen.kt"
LIBEDIT = "app/feature/library/src/commonMain/kotlin/com/dot/gallery/feature/library/ui/LibraryEditContent.kt"
SETTINGS_ED = "app/feature/settings/src/commonMain/kotlin/com/dot/gallery/feature/settings/ui/SettingsEditorsContent.kt"
SETTINGS_MV = "app/feature/settings/src/commonMain/kotlin/com/dot/gallery/feature/settings/ui/SettingsMediaViewerContent.kt"

# 1. Bottom bar / navigation rail removed.
rep(
    APPBAR,
    "            if (useOldNavbar) useNavRail && bottomBarState && anySelectedRoute\n"
    "            else useNavRail && !railHiddenRoute\n",
    "            false\n",
)
rep(
    APPBAR,
    "            useOldNavbar && !useNavRail &&\n"
    "                bottomBarState && (!isScrolling || !hideNavBarSetting) && anySelectedRoute\n",
    "            false\n",
)
rep(
    APPBAR,
    "            !useOldNavbar && !useNavRail && bottomBarState &&\n"
    "                (!isScrolling || !hideNavBarSetting) && anySelectedRoute\n",
    "            false\n",
)
# Album grid no longer reserves room for the dock.
rep(ALBUMS, "+ 16.dp + 64.dp", "+ 16.dp", count=3)

# 2. Search in the top bar (always visible).
rep(
    "app/core/ui/src/commonMain/kotlin/com/dot/gallery/core/presentation/components/HomeShortcutVisibility.kt",
    "    search = selectionActive,",
    "    search = true,",
)

# 3. Library is the default and only start screen.
rep(
    "app/core/ui/src/androidMain/kotlin/com/dot/gallery/core/Settings.kt",
    "                preferences[LAST_SCREEN]?.let(::normalizeLaunchRoute).takeIf {\n"
    "                    it == Routes.TIMELINE || it == Routes.LIBRARY\n"
    "                } ?: Routes.TIMELINE\n",
    "                Routes.LIBRARY\n",
)
rep(
    "app/commonApp/src/androidMain/kotlin/com/dot/gallery/core/presentation/components/NavigationComp.kt",
    "                    navController.navigate(Screen.TimelineScreen()) {\n"
    "                        popUpTo(Screen.SetupScreen()) { inclusive = true }",
    "                    navController.navigate(Screen.LibraryScreen()) {\n"
    "                        popUpTo(Screen.SetupScreen()) { inclusive = true }",
)

# 4. No shortcut header (Trash, Favorites, Vault, Locations, People...) above the albums.
rep(
    LIBSCREEN,
    "val sidePane = windowWidth >= SidePaneMinWidth && sections.count > 0",
    "val sidePane = false",
)
rep(
    LIBSCREEN,
    "                        if (sidePane) null else {\n"
    "                            { header(Modifier.padding(start = 8.dp, end = 8.dp, top = 8.dp)) }\n"
    "                        },\n",
    "                        null,\n",
)

# 5. No All / On device / Media types chips; no media-type albums.
rep(
    "app/feature/albums/src/commonMain/kotlin/com/dot/gallery/feature/albums/ui/util/AlbumsFilter.kt",
    "    return if (kinds.size < 2) emptyList() else listOf(AlbumsFilter.All) + kinds",
    "    return emptyList()",
)
rep(
    ALBUMS,
    "val showMediaTypeAlbums by rememberPreference(SettingsKeys.showMediaTypeAlbums)",
    "val showMediaTypeAlbums = false",
)

# 6. Customize library: only Pinned albums + Albums order remain.
rep(
    LIBEDIT,
    "    var showAllShortcuts by rememberPreference(SettingsKeys.showAllLibraryShortcuts)\n"
    "    var showMediaTypes by rememberPreference(SettingsKeys.showMediaTypeAlbums)\n"
    "    var groupAlbumsIntoSections by rememberPreference(SettingsKeys.albumSectionsEnabled)\n",
    "",
)
rep(
    LIBEDIT,
    "        EditLabel(stringResource(Res.string.library_customize_hint))\n"
    "        LibraryShortcuts(\n"
    "            state = state,\n"
    "            routes = routes,\n"
    "            editMode = true,\n"
    "            layout = layout,\n"
    "            mapContent = mapContent,\n"
    "            onNavigate = {},\n"
    "        )\n",
    "",
)
rep(
    LIBEDIT,
    "            showMediaTypes = showMediaTypes,\n"
    "            onMediaTypesChange = { showMediaTypes = it },\n"
    "            groupAlbumsIntoSections = groupAlbumsIntoSections,\n"
    "            onGroupAlbumsIntoSectionsChange = { groupAlbumsIntoSections = it },\n"
    "            showAllShortcuts = showAllShortcuts,\n"
    "            onShowAllShortcutsChange = { showAllShortcuts = it },\n",
    "",
)

# 7. No video editor entries in settings.
rep(SETTINGS_MV, '"$imageEditorLabel · $videoEditorLabel"', "imageEditorLabel")
sub(
    SETTINGS_ED,
    r'            item\(key = "video_editor_header"\) \{.*?(?=            item\(key = "save_quality_header"\) \{)',
    "",
)
rep(SETTINGS_ED, "                addAll(videoEditorOptions.map(EditorChoice::label))\n", "")
sub(
    "app/feature/help/src/commonMain/kotlin/com/dot/gallery/feature/help/domain/HelpSearchIndex.kt",
    r"^[ \t]*Toggle\(Res\.string\.default_video_editor,[^\n]*\n",
    "",
)

done()
