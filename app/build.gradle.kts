plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.google.devtools.ksp")
}

android {
    namespace = "com.locus.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.locus.app"
        minSdk = 29
        targetSdk = 35
        versionCode = 101
        versionName = "1.0.1"
    }

    signingConfigs {
        val releaseStoreFile = rootProject.file("app/locus-release.jks")
        val storePass = System.getenv("LOCUS_KEYSTORE_PASSWORD")
        val keyAliasEnv = System.getenv("LOCUS_KEY_ALIAS")
        val keyPass = System.getenv("LOCUS_KEY_PASSWORD")
        if (releaseStoreFile.exists() && !storePass.isNullOrBlank() && !keyAliasEnv.isNullOrBlank() && !keyPass.isNullOrBlank()) {
            create("release") {
                storeFile = releaseStoreFile
                storePassword = storePass
                keyAlias = keyAliasEnv
                keyPassword = keyPass
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfigs.findByName("release")?.let { signingConfig = it }
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.10.01")
    implementation(composeBom)

    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.7")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.7")

    // Jetpack Compose & Material 3
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")

    // Room (Local SQLite Database)
    val roomVersion = "2.6.1"
    implementation("androidx.room:room-runtime:$roomVersion")
    implementation("androidx.room:room-ktx:$roomVersion")
    ksp("androidx.room:room-compiler:$roomVersion")

    // DataStore Preferences (Theme & Font Scaling)
    implementation("androidx.datastore:datastore-preferences:1.1.1")

    // Storage Access Framework tree folders (Auto-Backup)
    implementation("androidx.documentfile:documentfile:1.0.1")

    // WorkManager (Weekly Auto-Backup)
    implementation("androidx.work:work-runtime-ktx:2.9.1")

    // Jetpack Glance (Pixel 9 Home Screen Widgets)
    implementation("androidx.glance:glance-appwidget:1.1.1")
    implementation("androidx.glance:glance-material3:1.1.1")

    // Offline ML Kit Text Recognition (Commonplace OCR)
    implementation("com.google.mlkit:text-recognition:16.0.1")

    // Android Auto Media Service (One-tap Record Idea in real vehicles via Unknown Sources)
    implementation("androidx.media:media:1.7.0")

    // On-device Whisper via Sherpa-ONNX (downloaded into app/libs/ during CI build)
    implementation(fileTree(mapOf("dir" to "libs", "include" to listOf("*.aar"))))
}
