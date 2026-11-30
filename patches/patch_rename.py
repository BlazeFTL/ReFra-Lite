"""Identity patch: app name ReFra-Lite (launcher label + in-app), own application ID, APK file name.
The alternative name 'Gallery' (app_name_gallery) is left alone. The code namespace stays com.dot.gallery, so no
sources move and upstream merges stay clean. Only the application ID and its provider authorities change."""
import os
import re

import patchlib
from patchlib import ROOT, read, write, rep, done

APP_NAME = "ReFra-Lite"
OLD_ID = "com.dot.gallery"
NEW_ID = "com.dot.gallery.lite"

APP_GRADLE = "app/androidApp/build.gradle.kts"

# 1. app_name in every strings.xml (Android res + Compose resources, all locales).
pattern = re.compile(r'(<string name="app_name">)[^<]*(</string>)')
changed = 0
for base, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in (".git", ".gradle", "build", "node_modules")]
    if "strings.xml" not in files or not os.path.basename(base).startswith("values"):
        continue
    rel = os.path.relpath(os.path.join(base, "strings.xml"), ROOT)
    out, n = pattern.subn(lambda m: m.group(1) + APP_NAME + m.group(2), read(rel))
    if n:
        write(rel, out)
        changed += 1
if changed:
    print(f"ok   app_name -> {APP_NAME} in {changed} strings.xml files")
else:
    patchlib._fail("strings.xml", "no app_name entries found")

# 2. Name picker (Appearance > App icon & name) shows the new name for the ReFra entry. Gallery is unchanged.
for rel in (
    "app/core/ui/src/androidMain/kotlin/com/dot/gallery/core/Settings.kt",
    "app/core/domain/src/commonMain/kotlin/com/dot/gallery/domain/settings/SettingsKeys.kt",
):
    rep(rel, 'const val ALIAS_REFRA = "ReFra"', f'const val ALIAS_REFRA = "{APP_NAME}"')

# 3. Application ID, so the fork installs beside upstream instead of replacing it.
rep(APP_GRADLE, f'applicationId = "{OLD_ID}"', f'applicationId = "{NEW_ID}"')

# 4. Provider authorities must be unique per device, or install fails with CONFLICTING_PROVIDER.
for variant in ("", "debug.", "gplay."):
    rep(
        APP_GRADLE,
        f"{OLD_ID}.{variant}media_provider",
        f"{NEW_ID}.{variant}media_provider",
        count=2,
    )

# 5. APK file name.
rep(APP_GRADLE, 'variables.put("appName", "ReFra")', f'variables.put("appName", "{APP_NAME}")')

done()
