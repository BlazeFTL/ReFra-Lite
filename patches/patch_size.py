"""Build-size patches: offline, no ML, video editor stripped, compressed native libs."""
from patchlib import rep, sub, done

# Offline variant (no maps, no cloud, no network permissions).
sub("app.properties", r"^OFFLINE=.*$", "OFFLINE=true", flags=__import__("re").M)

# Video editor: stop bundling FFmpeg/JavaCPP natives (the bulk of the APK).
rep(
    "editor/video-codec/build.gradle.kts",
    'for (abi in listOf("android-arm64", "android-x86_64")) {',
    'for (abi in emptyList<String>()) {',
)

# Video editor: drop activities, intent filters and the mic permission.
sub(
    "app/androidApp/src/main/AndroidManifest.xml",
    r'\n\s*<!-- Standalone video editor:.*?</activity>\n',
    "\n",
)
sub(
    "app/androidApp/src/main/AndroidManifest.xml",
    r'\n\s*<activity\s+android:name="com\.dot\.gallery\.editor\.GalleryInternalVideoEditorActivity".*?/>\n',
    "\n",
)
sub(
    "editor/android/src/main/AndroidManifest.xml",
    r'\n\s*<!-- The library\'s exported filter covers only.*?</activity>\n',
    "\n",
)
sub(
    "editor/android/src/main/AndroidManifest.xml",
    r'\n\s*<!-- Voice-over recording:.*?<uses-permission android:name="android\.permission\.RECORD_AUDIO" />\n',
    "\n",
)

# No edit action for videos anywhere (viewer bar, viewer sheet, selection sheet).
rep(
    "app/feature/viewer/src/commonMain/kotlin/com/dot/gallery/feature/viewer/MediaActionCapabilityPolicy.kt",
    "edit = mutableLocalSource,",
    "edit = mutableLocalSource && !input.isVideo,",
)

# Compress dex + native libs inside the APK, drop duplicate root font copies (fonts load from assets/; strings and
# images load ONLY from the root composeResources classpath copy, so never exclude that),
# and keep FFmpeg libs out even if a dependency ships them.
rep(
    "app/androidApp/build.gradle.kts",
    '''        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }''',
    '''        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
            excludes += "/composeResources/*/font/**"
        }
        dex {
            useLegacyPackaging = true
        }
        jniLibs {
            useLegacyPackaging = true
            excludes += setOf(
                "**/libavcodec.so", "**/libavdevice.so", "**/libavfilter.so",
                "**/libavformat.so", "**/libavutil.so", "**/libswresample.so",
                "**/libswscale.so", "**/libpostproc.so",
                "**/libjniavcodec.so", "**/libjniavdevice.so", "**/libjniavfilter.so",
                "**/libjniavformat.so", "**/libjniavutil.so", "**/libjniswresample.so",
                "**/libjniswscale.so", "**/libjnijavacpp.so"
            )
        }
    }''',
)

done()
