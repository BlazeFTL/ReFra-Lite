"""Features switched off for good: merge albums by name, group similar photos, monthly highlights, story cards,
visual search. Their settings rows are removed in patch_settings.py."""
from patchlib import rep, done

DIST = "app/commonApp/src/androidMain/kotlin/com/dot/gallery/core/MediaDistributorImpl.kt"
KEYS = "app/core/domain/src/commonMain/kotlin/com/dot/gallery/domain/settings/SettingsKeys.kt"
SETTINGS = "app/core/ui/src/androidMain/kotlin/com/dot/gallery/core/Settings.kt"
POLICY = "app/feature/viewer/src/commonMain/kotlin/com/dot/gallery/feature/viewer/MediaActionCapabilityPolicy.kt"

# Merge albums by name: constant off.
rep(
    DIST,
    '''    override val mergeAlbumsByName: StateFlow<Boolean> =
        repository.getSetting(Settings.Album.MERGE_ALBUMS_BY_NAME, true)
            .stateIn(appScope, prioritySharingMethod, true)
''',
    "    override val mergeAlbumsByName: StateFlow<Boolean> = MutableStateFlow(false)\n",
)
rep(
    KEYS,
    'val mergeAlbumsByName = PrefKey.bool("merge_albums_by_name", default = true)',
    'val mergeAlbumsByName = PrefKey.bool("merge_albums_by_name", default = false)',
)

# Group similar photos: constant off.
rep(
    DIST,
    '''    override val groupSimilarMedia: StateFlow<Boolean> =
        repository.getSetting(Settings.Misc.GROUP_SIMILAR_MEDIA, true)
            .distinctUntilChanged()
            .stateIn(appScope, prioritySharingMethod, true)
''',
    "    override val groupSimilarMedia: StateFlow<Boolean> = MutableStateFlow(false)\n",
)
rep(
    KEYS,
    'val groupSimilarMedia = PrefKey.bool("group_similar_media", default = true)',
    'val groupSimilarMedia = PrefKey.bool("group_similar_media", default = false)',
)

# Monthly highlights: default off.
rep(
    KEYS,
    'val timelineMonthHighlights = PrefKey.bool("timeline_month_highlights", default = true)',
    'val timelineMonthHighlights = PrefKey.bool("timeline_month_highlights", default = false)',
)

# Story cards: always disabled, whatever an old config says.
rep(
    SETTINGS,
    '''            context.activeDataStore.data.map {
                it[STORY_CARDS_CONFIG]?.let { json ->''',
    '''            context.activeDataStore.data.map {
                (it[STORY_CARDS_CONFIG]?.let { json ->''',
)
rep(
    SETTINGS,
    "                } ?: com.dot.gallery.domain.model.StoryCardsConfig()\n",
    "                } ?: com.dot.gallery.domain.model.StoryCardsConfig()).copy(enabled = false)\n",
)

# Visual search: no icon in the viewer (bottom bar, top slots and every other place read this flag).
rep(
    POLICY,
    "visualSearch = exportAllowed && (input.isImage || input.isVideo),",
    "visualSearch = false,",
)

done()
