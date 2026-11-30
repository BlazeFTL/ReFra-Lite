# ReFra-Lite

A slimmed-down, offline build of [ReFra](https://github.com/IacobIonut01/ReFra), the Jetpack Compose gallery app.

This fork does not rewrite upstream. It tracks upstream and applies a small set of patch scripts at build time. The goal is a smaller, simpler gallery that opens straight into your albums.

## What changes

**Smaller and offline**
- Offline variant: no maps, no cloud providers, no network permissions.
- No bundled AI/ML models and no ONNX Runtime.
- Video editor and its FFmpeg libraries removed.
- Compressed dex and native libraries inside the APK.

**Simpler interface**
- Library is the only start screen. No bottom bar.
- Search sits in the top bar.
- No shortcut row, filter chips or media-type albums above your albums.
- Album pages use a compact top bar: name, item count, size and date range, with Slideshow and Sort and filter always visible.

**Fewer features**
- Top-bar menu: Filter media replaces Backup & Sync. It hides all videos from albums and album contents.
- Switched off: merge albums by name, group similar photos, monthly highlights, story cards, visual search.
- Settings trimmed to match: Security & privacy, Smart features, default screen, classic navigation and related rows are gone.

## Identity

| | |
|:---|:---|
| App name | ReFra-Lite |
| Alternative name | Gallery (unchanged, selectable in Settings > Appearance) |
| Package | `com.dot.gallery.lite` |

The package differs from upstream, so ReFra-Lite installs next to the original app instead of replacing it.

## Builds

Run **Build Lite APK** from the Actions tab.

- arm64-v8a is always built.
- Tick **Also build armeabi-v7a (arm7)** to add a 32-bit build.
- Each ABI builds on its own runner and uploads its APK the moment it finishes, so the faster build is available first.
- APKs are uploaded directly, not zipped.
- Pushes to `main` build arm64 only. Markdown and `website/` changes do not trigger a build.

Add `SIGNING_KEY`, `ALIAS`, `KEY_PASSWORD` and `KEY_STORE_PASSWORD` as repository secrets to sign with your own key. Without them each build uses a throwaway key, and the APK cannot update over a previous build.

## Upstream sync

**Sync Upstream** runs every 24 hours and can also be started manually. It merges upstream's default branch into this one.

- On any conflict in `README.md`, this README is kept.
- Workflow files in `.github/workflows` are never taken from upstream.
- Any other conflict fails the run, so nothing is pushed half-merged.
- Pushes made by the sync do not start a build. Run **Build Lite APK** after a sync to build the new upstream code.

## Patches

All changes live in [`patches/`](patches). `patchlib.py` anchors each edit to exact upstream text and fails the build if the anchor moved. When upstream changes a file a patch touches, the build log names the patch and the anchor to update.

| Patch | Purpose |
|:---|:---|
| `patch_size.py` | Offline variant, video editor removal, compressed libs |
| `patch_noml.py` | Drops ONNX Runtime and AI cutout |
| `patch_ui.py` | Library-only layout, top-bar search, trimmed customize sheet |
| `patch_filter.py` | Filter media (hide videos) |
| `patch_library.py` | Loading skeleton position |
| `patch_features.py` | Switches off removed features |
| `patch_settings.py` | Removes matching settings rows |
| `patch_albumview.py` | Compact album page top bar |
| `patch_rename.py` | App name, package name, APK file name |

## License and credits

ReFra is created by [IacobIonut01](https://github.com/IacobIonut01) and contributors. This fork keeps the upstream [license](LICENSE) and is not affiliated with the upstream project.
