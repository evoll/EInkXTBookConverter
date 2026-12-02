plugins {
    id("com.android.application")
}

android {
    namespace = "com.einkxt.bookconverter"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.einkxt.bookconverter"
        minSdk = 28
        targetSdk = 35
        versionCode = 1
        versionName = "0.4.124"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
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
}
