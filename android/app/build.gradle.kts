plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val projectVersion = Regex("""(?m)^version\s*=\s*"([^"]+)"\s*$""")
    .find(rootProject.file("../pyproject.toml").readText())
    ?.groupValues?.get(1) ?: error("Cannot read project version from pyproject.toml")
val versionCodeFromProject = projectVersion.split(".").fold(0) { acc, part -> acc * 1000 + part.toInt() }

android {
    namespace = "com.einkxt.bookconverter"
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
