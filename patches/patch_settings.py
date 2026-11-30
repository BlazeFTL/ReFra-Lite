"""Settings trimmed: Security & privacy, Smart features, Set default screen, Classic navigation style, Hide navigation
bar on scroll, Group similar photos, Monthly highlights, Story Cards, Merge albums by name, Visual search.
Neighbouring rows get new Top/Bottom/Alone positions so the rounded groups stay correct. Settings search/help index
entries for the removed rows are dropped too."""
from patchlib import rep, sub, done

UI = "app/feature/settings/src/commonMain/kotlin/com/dot/gallery/feature/settings/ui"
ROOT = f"{UI}/SettingsScreenContent.kt"
APPEARANCE = f"{UI}/ColorPaletteContent.kt"
TIMELINE = f"{UI}/SettingsTimelineAlbumsContent.kt"
GENERAL = f"{UI}/SettingsGeneralContent.kt"
VIEWER = f"{UI}/SettingsMediaViewerContent.kt"
HELP = "app/feature/help/src/commonMain/kotlin/com/dot/gallery/feature/help/domain/HelpSearchIndex.kt"

# Root: no Security & privacy, no Smart features. General opens its group.
rep(
    ROOT,
    '''                mediaViewerPref, gesturesPref, editorsPref,
                securityPref, generalPref, backupPref,
            ).apply {
                if (cloudPref != null) add(cloudPref)
                addAll(listOf(smartPref, helpPref, developerPref))
''',
    '''                mediaViewerPref, gesturesPref, editorsPref,
                generalPref, backupPref,
            ).apply {
                if (cloudPref != null) add(cloudPref)
                addAll(listOf(helpPref, developerPref))
''',
)
rep(
    ROOT,
    '''            onClick = { actions.onNavigate(SettingsRoute.GENERAL) },
            screenPosition = Position.Middle
''',
    '''            onClick = { actions.onNavigate(SettingsRoute.GENERAL) },
            screenPosition = Position.Top
''',
)

# Appearance: no Classic navigation style, no Hide navigation bar on scroll.
rep(
    APPEARANCE,
    "        SettingsItem(item = oldNavbarPref)\n        SettingsItem(item = autoHideNavBarPref)\n",
    "",
)
rep(
    APPEARANCE,
    '''        onClick = { detailKey = DETAIL_DUAL_PANE },
        screenPosition = Position.Bottom
''',
    '''        onClick = { detailKey = DETAIL_DUAL_PANE },
        screenPosition = Position.Alone
''',
)

# Timeline & albums.
for pref in ("groupSimilarMediaPref", "monthHighlightsPref", "storyCardsPref", "mergeAlbumsByNamePref"):
    rep(TIMELINE, f"                add({pref})\n", "")
rep(
    TIMELINE,
    '''            summary = topBarSummary,
            onClick = { onDetailClick(DETAIL_TOP_BAR) },
            screenPosition = Position.Middle
''',
    '''            summary = topBarSummary,
            onClick = { onDetailClick(DETAIL_TOP_BAR) },
            screenPosition = Position.Bottom
''',
)
rep(
    TIMELINE,
    '''            onCheck = onAlbumLabelsOnCoverChange,
            screenPosition = Position.Middle
''',
    '''            onCheck = onAlbumLabelsOnCoverChange,
            screenPosition = Position.Top
''',
)

# General: no Set default screen.
rep(GENERAL, "            add(launchScreenPref)\n", "")
rep(
    GENERAL,
    '''        onClick = { onDetailClick(DETAIL_OPEN_KEYBOARD) },
        screenPosition = Position.Bottom
''',
    '''        onClick = { onDetailClick(DETAIL_OPEN_KEYBOARD) },
        screenPosition = Position.Alone
''',
)

# Media viewer: no Visual search row.
rep(VIEWER, "                add(visualSearchPref)\n", "")

# Settings search / help index.
for entry in ("settings_smart", "settings_security", "settings_ai_models"):
    sub(HELP, rf'^[ \t]*Entry\("{entry}",[^\n]*\n', "")
for name in (
    "set_default_screen", "old_navbar", "auto_hide_navigationbar", "visual_search_title",
    "group_similar_media_title", "merge_albums_by_name",
    "secure_mode_title", "security_metadata_isolation", "security_sandboxed_decode",
    "security_encryption_status", "security_private_folder", "vault_encrypt_behavior",
    "smart_features_include_ignored_albums", "ai_models_manager", "categories",
    "smart_scan_manager_title", "categories_exclude_videos", "refresh_metadata", "edit_backups",
):
    sub(HELP, rf'^[ \t]*Toggle\(Res\.string\.{name},[^\n]*\n', "")

done()
