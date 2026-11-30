"""Library: loading skeleton starts below the top bar (the shortcut row that used to push it down is gone)."""
from patchlib import rep, done

ALBUMS = "app/feature/albums/src/commonMain/kotlin/com/dot/gallery/feature/albums/ui/AlbumsContent.kt"

rep(
    ALBUMS,
    '''            MediaContentState.LOADING -> HeaderAbove(header, innerPaddingValues) {
                LoadingAlbum(grid = albumCellsList.size - lastCellIndex)
            }
''',
    '''            MediaContentState.LOADING -> HeaderAbove(header, innerPaddingValues) {
                LoadingAlbum(
                    grid = albumCellsList.size - lastCellIndex,
                    modifier = if (header == null) {
                        Modifier.padding(top = innerPaddingValues.calculateTopPadding())
                    } else Modifier,
                )
            }
''',
)

done()
