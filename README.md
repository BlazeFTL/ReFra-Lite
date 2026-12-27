## **ARCHIVED:** This repository is no longer actively maintained but may be revived in the future.

---

<div align="center">

<img src=".github/assets/banner.svg" alt="ReFra-Lite" width="100%">

<br>

[![Release](https://img.shields.io/github/v/release/BlazeFTL/ReFra-Lite?style=for-the-badge&logo=github&logoColor=white&labelColor=0B1220&color=FE9921&label=release)](https://github.com/BlazeFTL/ReFra-Lite/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/BlazeFTL/ReFra-Lite/total?style=for-the-badge&logo=android&logoColor=white&labelColor=0B1220&color=488DE9)](https://github.com/BlazeFTL/ReFra-Lite/releases)
[![Android](https://img.shields.io/badge/Android-11%2B-3DDC84?style=for-the-badge&logo=android&logoColor=white&labelColor=0B1220)](#install)

[![Build](https://img.shields.io/github/actions/workflow/status/BlazeFTL/ReFra-Lite/build-lite.yml?style=flat-square&logo=githubactions&logoColor=white&labelColor=0B1220&label=build)](https://github.com/BlazeFTL/ReFra-Lite/actions/workflows/build-lite.yml)
[![Upstream sync](https://img.shields.io/github/actions/workflow/status/BlazeFTL/ReFra-Lite/sync-upstream.yml?style=flat-square&logo=git&logoColor=white&labelColor=0B1220&label=upstream%20sync)](https://github.com/BlazeFTL/ReFra-Lite/actions/workflows/sync-upstream.yml)
[![Last commit](https://img.shields.io/github/last-commit/BlazeFTL/ReFra-Lite?style=flat-square&labelColor=0B1220&color=488DE9)](https://github.com/BlazeFTL/ReFra-Lite/commits/main)
[![Stars](https://img.shields.io/github/stars/BlazeFTL/ReFra-Lite?style=flat-square&labelColor=0B1220&color=FE9921)](https://github.com/BlazeFTL/ReFra-Lite/stargazers)
[![License](https://img.shields.io/badge/license-Apache--2.0-488DE9?style=flat-square&labelColor=0B1220)](LICENSE)
[![Upstream](https://img.shields.io/badge/upstream-IacobIonut01%2FReFra-181717?style=flat-square&logo=github&labelColor=0B1220)](https://github.com/IacobIonut01/ReFra)

<br>

[<img alt="Get it on GitHub" src="./screenshots/items/get-it-on-github.png" height="80">](https://github.com/BlazeFTL/ReFra-Lite/releases/latest)
[<img alt="Get it on Obtainium" src="./screenshots/items/get-it-on-obtainium.png" height="80">](https://apps.obtainium.imranr.dev/redirect?r=obtainium://add/https://github.com/BlazeFTL/ReFra-Lite)

<br>

[Install](#install) &nbsp;&middot;&nbsp; [What changes](#what-changes) &nbsp;&middot;&nbsp; [How it works](#how-it-works) &nbsp;&middot;&nbsp; [Build](#build) &nbsp;&middot;&nbsp; [Upstream sync](#upstream-sync) &nbsp;&middot;&nbsp; [Patches](#patches)

</div>

<br>

> [!NOTE]
> ReFra-Lite is a fork of [ReFra](https://github.com/IacobIonut01/ReFra), the Jetpack Compose gallery app. It does not rewrite upstream. It tracks upstream and applies a small set of patch scripts at build time, to get a smaller, simpler gallery that opens straight into your albums.

## Install

1. Open the [latest release](https://github.com/BlazeFTL/ReFra-Lite/releases/latest).
2. Download the APK for your device:
   - **arm64-v8a** for nearly every phone made since 2016.
   - **armeabi-v7a** for older 32-bit devices.
3. Open the file and allow installs from your browser or file manager when Android asks.

ReFra-Lite uses its own package name, so it installs **next to** the original ReFra and never replaces it. Checksums are listed in each release's notes.

> [!TIP]
> Add the repository to [Obtainium](https://apps.obtainium.imranr.dev/redirect?r=obtainium://add/https://github.com/BlazeFTL/ReFra-Lite) with the button above to get updates automatically.

## What changes

### Smaller and offline

- Offline variant: no maps, no cloud providers, no network permissions.
- No bundled AI/ML models and no ONNX Runtime.
- Video editor and its FFmpeg libraries removed.
- Compressed dex and native libraries inside the APK.

### Simpler interface

- Library is the only start screen. No bottom bar.
- Search sits in the top bar.
- No shortcut row, filter chips or media-type albums above your albums.
- Album pages use a compact top bar: name, item count, size and date range, with Slideshow and Sort and filter always visible.

### Fewer features

- **Filter media** replaces Backup & Sync in the top-bar menu. It hides every video from albums and album contents.
- Switched off: merge albums by name, group similar photos, monthly highlights, story cards, visual search.
- Settings trimmed to match: Security & privacy, Smart features, default screen, classic navigation and related rows are gone.

### Identity

| | |
|:---|:---|
| App name | ReFra-Lite |
| Alternative name | Gallery (unchanged, switch it in Settings > Appearance) |
| Package | `com.dot.gallery.lite` |

## How it works

<div align="center">
  <img src=".github/assets/pipeline.svg" alt="Upstream ReFra is merged daily, patches are applied at build time, Build Lite APK builds arm64 and optionally arm7, and the APKs ship as direct files or a release." width="100%">
</div>

Nothing in the app's source is edited by hand. Every change lives in [`patches/`](patches) and is applied to a fresh checkout on each build. That keeps upstream merges clean and makes every difference between ReFra and ReFra-Lite readable in one place.

## Build

Open **Actions > Build Lite APK > Run workflow**.

| Option | Effect |
|:---|:---|
| Also build armeabi-v7a (arm7) | Adds a 32-bit build next to the arm64 one |
| Publish a GitHub release with the APKs | Creates a release with every APK that was built and their SHA-256 checksums |

- arm64-v8a is always built.
- Each ABI builds on its own runner and uploads its APK the moment it finishes, so the faster build is available first.
- APKs are uploaded directly, not zipped.
- A release is created once all builds have finished.
- Pushes to `main` build arm64 only. Markdown and `website/` changes do not trigger a build.

Add `SIGNING_KEY`, `ALIAS`, `KEY_PASSWORD` and `KEY_STORE_PASSWORD` as repository secrets to sign with your own key. Without them each build uses a throwaway key, and the APK cannot update over a previous build.

## Upstream sync

**Sync Upstream** runs every 24 hours and can also be started manually. It merges upstream's default branch into this one.

- On any conflict in `README.md`, this README is kept.
- Workflow files in `.github/workflows` are never taken from upstream.
- Any other conflict fails the run, so nothing is pushed half-merged.
- Pushes made by the sync do not start a build. Run **Build Lite APK** after a sync to build the new upstream code.

## Patches

[`patchlib.py`](patches/patchlib.py) anchors each edit to exact upstream text and fails the build if the anchor moved. When upstream changes a file a patch touches, the build log names the patch and the anchor to update.

<details>
<summary><b>All patches, in build order</b></summary>

<br>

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

</details>

## Credits

ReFra is created by [IacobIonut01](https://github.com/IacobIonut01) and contributors. This fork keeps the upstream [license](LICENSE) and is not affiliated with the upstream project.
