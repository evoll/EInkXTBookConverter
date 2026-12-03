plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val projectVersion = Regex("""(?m)^version\s*=\s*"([^"]+)"\s*$""")
    .find(rootProject.file("../pyproject.toml").readText())
    ?.groupValues?.get(1) ?: error("Cannot read project version from pyproject.toml")
val versionCodeFromProject = projectVersion.split(".").fold(0) { acc, part -> acc * 1000 + part.toInt() }

val androidKeystorePath = System.getenv("EINKXT_ANDROID_KEYSTORE_PATH")
val androidKeystorePassword = System.getenv("EINKXT_ANDROID_KEYSTORE_PASSWORD")
val androidKeyAlias = System.getenv("EINKXT_ANDROID_KEY_ALIAS")
val androidKeyPassword = System.getenv("EINKXT_ANDROID_KEY_PASSWORD")
val androidSigningValues = listOf(
    androidKeystorePath,
    androidKeystorePassword,
    androidKeyAlias,
    androidKeyPassword
)
val androidSigningValueCount = androidSigningValues.count { !it.isNullOrBlank() }
if (androidSigningValueCount != 0 && androidSigningValueCount != androidSigningValues.size) {
    error("Android release signing requires the keystore path, keystore password, key alias and key password together.")
}
val androidReleaseSigningEnabled = androidSigningValueCount == androidSigningValues.size
if (androidReleaseSigningEnabled && !file(androidKeystorePath!!).isFile) {
    error("The configured Android release keystore file does not exist.")
}

android {
    namespace = "com.einkxt.bookconverter"
    signingConfigs {
        if (androidReleaseSigningEnabled) {
            create("release") {
                storeFile = file(androidKeystorePath!!)
                storePassword = androidKeystorePassword!!
                keyAlias = androidKeyAlias!!
                keyPassword = androidKeyPassword!!
            }
        }
    }
    compileSdk = 35

    defaultConfig {
        applicationId = "com.einkxt.bookconverter"
        minSdk = 28
        targetSdk = 35
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        versionCode = versionCodeFromProject
        versionName = projectVersion
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    testOptions {
        animationsDisabled = true
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            if (androidReleaseSigningEnabled) {
                signingConfig = signingConfigs.getByName("release")
            }
        }
    }
}

dependencies {
    implementation("androidx.activity:activity-ktx:1.10.1")
    implementation("androidx.webkit:webkit:1.12.1")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test:core:1.6.1")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
}
