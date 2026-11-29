"""Drop ONNX Runtime natives (~12 MB). Run after patch_size.py. Models never exist in this build."""
from patchlib import rep, done

ML = "app/ml-models/src/androidMain/kotlin/com/dot/gallery"

# Make every eager OrtEnvironment lazy so nothing loads the native lib at construction.
rep(
    f"{ML}/app/presentation/search/helpers/SearchVisionHelper.kt",
    "    private val ortEnv = OrtEnvironment.getEnvironment()\n",
    "    private val ortEnv by lazy { OrtEnvironment.getEnvironment() }\n",
)
rep(
    f"{ML}/core/ml/FaceHelper.kt",
    "    private val ortEnv: OrtEnvironment = OrtEnvironment.getEnvironment()\n",
    "    private val ortEnv: OrtEnvironment by lazy { OrtEnvironment.getEnvironment() }\n",
)
rep(
    f"{ML}/core/ml/CutoutHelper.kt",
    "        private var env: OrtEnvironment = OrtEnvironment.getEnvironment()\n",
    "        private val env: OrtEnvironment by lazy { OrtEnvironment.getEnvironment() }\n",
)

# AI cutout action hidden in the viewer.
rep(
    "app/feature/viewer/src/commonMain/kotlin/com/dot/gallery/feature/viewer/MediaActionCapabilityPolicy.kt",
    "cutout = input.isImage && exportAllowed,",
    "cutout = false,",
)

# Keep the native libs out of the APK.
rep(
    "app/androidApp/build.gradle.kts",
    '"**/libjniswscale.so", "**/libjnijavacpp.so"\n',
    '"**/libjniswscale.so", "**/libjnijavacpp.so",\n'
    '                "**/libonnxruntime.so", "**/libonnxruntime4j_jni.so"\n',
)

done()
