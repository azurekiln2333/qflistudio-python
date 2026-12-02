plugins {
    id("com.android.application")
}

val toolchainStage = providers.gradleProperty("qfliToolchainStage")
    .orNull
    ?.let(::file)
    ?: error("Pass -PqfliToolchainStage=<absolute runner staging module>")
require(toolchainStage.isAbsolute && toolchainStage.isDirectory) {
    "qfliToolchainStage must be an existing absolute module staging directory"
}
val toolchainVersion = providers.gradleProperty("qfliToolchainVersion").orNull
    ?: error("Pass -PqfliToolchainVersion=<release version>")
require(Regex("[0-9][A-Za-z0-9._-]{0,63}").matches(toolchainVersion)) {
    "qfliToolchainVersion has an invalid release format"
}
val toolchainVersionCode = providers.gradleProperty("qfliToolchainVersionCode")
    .orNull
    ?.toIntOrNull()
    ?: error("Pass -PqfliToolchainVersionCode=<positive Android version code>")
require(toolchainVersionCode in 1..2_100_000_000) {
    "qfliToolchainVersionCode must be in 1..2100000000"
}
val toolchainCompileSdk = providers.gradleProperty("qfliToolchainCompileSdk")
    .orNull
    ?.toIntOrNull()
    ?: error("Pass -PqfliToolchainCompileSdk=<installed Android API>")
require(toolchainCompileSdk >= 29) { "The Python toolchain requires Android API 29 or newer" }

// Keep this candidate's outputs in the repository's normal ignored build tree.
layout.buildDirectory.set(rootProject.layout.projectDirectory.dir("../build/toolchain"))

android {
    namespace = "com.azurekiln.qfli.pyflow.toolchain"
    compileSdk = toolchainCompileSdk

    buildFeatures {
        buildConfig = false
        resValues = false
    }

    defaultConfig {
        applicationId = "com.azurekiln.qfli.pyflow.toolchain"
        minSdk = 29
        targetSdk = toolchainCompileSdk
        versionCode = toolchainVersionCode
        versionName = toolchainVersion
        ndk {
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }

    sourceSets {
        getByName("main") {
            manifest.srcFile(File(toolchainStage, "AndroidManifest.xml"))
            jniLibs.srcDirs(File(toolchainStage, "jniLibs"))
            assets.srcDirs(File(toolchainStage, "assets"))
        }
    }

    packaging {
        jniLibs {
            useLegacyPackaging = true
            keepDebugSymbols += setOf("**/*.so")
        }
    }

    buildTypes {
        getByName("release") {
            // AGP 8.11 application resource linking still generates R.class.
            // Remove unused generated classes before packaging, not DEX afterward.
            isMinifyEnabled = true
        }
    }
}
