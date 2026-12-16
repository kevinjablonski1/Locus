#!/usr/bin/env python3
"""
Locus — Phase 1 Android Project Scaffolder (No Android Studio Required)

Run this script inside GitHub Codespaces (or any terminal with Python 3):
    python3 setup_locus.py

It generates:
  - .gitignore & .github/workflows/build-apk.yml (cloud APK builds)
  - Complete Gradle / Kotlin 2.0 / Jetpack Compose / Room / DataStore setup
  - Warm Minimalist Light/Dark theme + 4-level adjustable font scaling
  - All 3 modules: Tasks (with Shopping List Mode & Recurring Tasks),
    Ideas (with Archive & Promote to Task), and Commonplace (with Serif Reader,
    Poem line-break support, Marginalia, Multi-tags, and Random Shuffle)
  - Global Search & Customizable Categories Manager
"""

from pathlib import Path

FILES: dict[str, str] = {}

# ==============================================================================
# 1. GITIGNORE & GITHUB ACTIONS WORKFLOW
# ==============================================================================

FILES[".gitignore"] = r"""# Android / Gradle build outputs
*.iml
.gradle
/local.properties
/.idea/
.DS_Store
/build
/app/build
/captures
.externalNativeBuild
.cxx

# Signing keys & secrets (NEVER commit)
*.jks
*.keystore
keystore.properties
app/locus-release.jks

# On-device Whisper models (Phase 2 — too large for Git)
app/src/main/assets/models/*.bin
app/src/main/assets/models/*.onnx
app/libs/*.aar
"""

FILES[".github/workflows/build-apk.yml"] = r"""name: Build Locus APK

on:
  push:
    branches: [ main ]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    env:
      LOCUS_KEYSTORE_BASE64: ${{ secrets.LOCUS_KEYSTORE_BASE64 }}
      LOCUS_KEYSTORE_PASSWORD: ${{ secrets.LOCUS_KEYSTORE_PASSWORD }}
      LOCUS_KEY_ALIAS: ${{ secrets.LOCUS_KEY_ALIAS }}
      LOCUS_KEY_PASSWORD: ${{ secrets.LOCUS_KEY_PASSWORD }}

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'

      - name: Setup Gradle
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.9'

      - name: Download Sherpa-ONNX Android AAR
        run: |
          mkdir -p app/libs
          curl -fSL -o app/libs/sherpa-onnx.aar https://github.com/k2-fsa/sherpa-onnx/releases/download/v2.0.3/sherpa-onnx-2.0.3.aar

      - name: Build Signed Release APK
        run: |
          if [ -z "$LOCUS_KEYSTORE_BASE64" ] || [ -z "$LOCUS_KEYSTORE_PASSWORD" ] || [ -z "$LOCUS_KEY_ALIAS" ] || [ -z "$LOCUS_KEY_PASSWORD" ]; then
            echo "Error: Release signing secrets are missing. Run bash scripts/setup_signing_secrets.sh once." >&2
            exit 1
          fi
          echo "$LOCUS_KEYSTORE_BASE64" | base64 -d > app/locus-release.jks
          gradle assembleRelease

      - name: Upload Signed Release APK Artifact
        uses: actions/upload-artifact@v4
        with:
          name: locus-release-apk
          path: app/build/outputs/apk/release/app-release.apk
          retention-days: 30
"""

# ==============================================================================
# 2. GRADLE CONFIGURATION
# ==============================================================================

FILES["gradle.properties"] = r"""org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
"""

FILES["settings.gradle.kts"] = r"""pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "Locus"
include(":app")
"""

FILES["build.gradle.kts"] = r"""plugins {
    id("com.android.application") version "8.7.2" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.0.21" apply false
    id("com.google.devtools.ksp") version "2.0.21-1.0.27" apply false
}
"""

FILES["app/build.gradle.kts"] = r"""plugins {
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
        versionCode = 10
        versionName = "0.3.6"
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

    // Android Auto (One-tap Record Idea on car dashboard)
    implementation("androidx.car.app:app:1.4.0")

    // On-device Whisper via Sherpa-ONNX (downloaded into app/libs/ during CI build)
    implementation(fileTree(mapOf("dir" to "libs", "include" to listOf("*.aar"))))
}
"""

FILES["app/proguard-rules.pro"] = r"""# Keep Room entities & DAOs
-keep class com.locus.app.data.local.** { *; }
-keep class com.k2fsa.sherpa.onnx.** { *; }
"""

# ==============================================================================
# 3. ANDROID MANIFEST & RESOURCES
# ==============================================================================

FILES["app/src/main/AndroidManifest.xml"] = r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <!-- Used only for one-time download of the Whisper small.en model in Settings -->
    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:allowBackup="true"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:label="@string/app_name"
        android:supportsRtl="true"
        android:theme="@style/Theme.Locus">

        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="${applicationId}.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data
                android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/file_paths" />
        </provider>

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTop"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
            <!-- Android Share Sheet target for Commonplace & Ideas -->
            <intent-filter>
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="text/plain" />
            </intent-filter>
        </activity>

        <!-- Pixel 9 Quick Settings Tile: Record Idea (Locus) -->
        <service
            android:name=".tiles.RecordIdeaTileService"
            android:exported="true"
            android:icon="@drawable/ic_qs_mic"
            android:label="Record Idea"
            android:permission="android.permission.BIND_QUICK_SETTINGS_TILE">
            <intent-filter>
                <action android:name="android.service.quicksettings.action.QS_TILE" />
            </intent-filter>
        </service>

        <!-- Pixel 9 Home Screen Widget 1: Tasks / Shopping List -->
        <receiver
            android:name=".widgets.LocusTasksWidgetReceiver"
            android:label="Locus Tasks"
            android:exported="true">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/widget_tasks_info" />
        </receiver>

        <!-- Pixel 9 Home Screen Widget 2: Commonplace Passage -->
        <receiver
            android:name=".widgets.LocusCommonplaceWidgetReceiver"
            android:label="Locus Commonplace"
            android:exported="true">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/widget_commonplace_info" />
        </receiver>

        <!-- Widget Settings Dialog (accessible via ⚙ on widget or long-press Edit) -->
        <activity
            android:name=".widgets.TaskWidgetConfigActivity"
            android:exported="true"
            android:theme="@style/Theme.Locus.Dialog">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_CONFIGURE" />
            </intent-filter>
        </activity>

        <!-- Android Auto: One-tap Record Idea on Car Dashboard -->
        <meta-data
            android:name="com.google.android.gms.car.application"
            android:resource="@xml/automotive_app_desc" />
        <meta-data
            android:name="androidx.car.app.minCarApiLevel"
            android:value="1" />
        <service
            android:name=".car.LocusCarAppService"
            android:exported="true"
            android:label="@string/app_name">
            <intent-filter>
                <action android:name="androidx.car.app.CarAppService" />
                <category android:name="androidx.car.app.category.POI" />
            </intent-filter>
        </service>
    </application>

</manifest>
"""

FILES["app/src/main/res/xml/automotive_app_desc.xml"] = r"""<?xml version="1.0" encoding="utf-8"?>
<automotiveApp>
    <uses name="template" />
</automotiveApp>
"""

FILES["app/src/main/res/xml/file_paths.xml"] = r"""<?xml version="1.0" encoding="utf-8"?>
<paths>
    <cache-path name="ocr_cache" path="ocr/" />
    <files-path name="voice_memos" path="voice_memos/" />
</paths>
"""

FILES["app/src/main/res/drawable/ic_qs_mic.xml"] = r"""<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M12,14c1.66,0 3,-1.34 3,-3V5c0,-1.66 -1.34,-3 -3,-3S9,3.34 9,5v6C9,12.66 10.34,14 12,14zM17.91,11c-0.49,0 -0.9,0.36 -0.98,0.85C16.52,14.2 14.47,16 12,16s-4.52,-1.8 -4.93,-4.15c-0.08,-0.49 -0.49,-0.85 -0.98,-0.85c-0.61,0 -1.09,0.54 -1,1.14c0.49,3 2.89,5.35 5.91,5.78V20c0,0.55 0.45,1 1,1s1,-0.45 1,-1v-2.08c3.02,-0.43 5.42,-2.78 5.91,-5.78C19,11.54 18.52,11 17.91,11z" />
</vector>
"""

FILES["app/src/main/res/xml/widget_tasks_info.xml"] = r"""<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:initialLayout="@layout/glance_default_loading_layout"
    android:configure="com.locus.app.widgets.TaskWidgetConfigActivity"
    android:widgetFeatures="reconfigurable|configuration_optional"
    android:minWidth="250dp"
    android:minHeight="130dp"
    android:targetCellWidth="4"
    android:targetCellHeight="3"
    android:updatePeriodMillis="86400000"
    android:resizeMode="horizontal|vertical"
    android:widgetCategory="home_screen"
    android:description="@string/widget_tasks_desc" />
"""

FILES["app/src/main/res/xml/widget_commonplace_info.xml"] = r"""<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:initialLayout="@layout/glance_default_loading_layout"
    android:minWidth="250dp"
    android:minHeight="110dp"
    android:targetCellWidth="4"
    android:targetCellHeight="2"
    android:updatePeriodMillis="86400000"
    android:resizeMode="horizontal|vertical"
    android:widgetCategory="home_screen"
    android:description="@string/widget_commonplace_desc" />
"""

FILES["app/src/main/res/values/strings.xml"] = r"""<resources>
    <string name="app_name">Locus</string>
    <string name="widget_tasks_desc">Interactive Locus Tasks and Shopping List widget.</string>
    <string name="widget_commonplace_desc">Rotating quote and poem passage from your Commonplace book.</string>
</resources>
"""

FILES["app/src/main/res/values/themes.xml"] = r"""<resources>
    <style name="Theme.Locus" parent="android:Theme.Material.Light.NoActionBar">
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
    </style>

    <style name="Theme.Locus.Dialog" parent="android:Theme.Material.Light.NoActionBar">
        <item name="android:windowIsTranslucent">true</item>
        <item name="android:windowBackground">@android:color/transparent</item>
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
    </style>
</resources>
"""

FILES["app/src/main/res/drawable/ic_launcher_background.xml"] = r"""<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <gradient
        android:angle="135"
        android:startColor="#486855"
        android:endColor="#1D2D24"
        android:type="linear" />
</shape>
"""

FILES["app/src/main/res/drawable/ic_launcher_foreground.xml"] = r"""<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">

    <!-- Soft warm glow behind the bulb -->
    <path
        android:fillColor="#26F2D28B"
        android:pathData="M54,26 A25,25 0 1,1 53.99,26 Z" />

    <!-- Radiating inspiration rays around the top star -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#B8E8C476"
        android:strokeWidth="1.2"
        android:strokeLineCap="round"
        android:pathData="M43,18 L46,21 M65,18 L62,21 M39,25 L43,25.5 M69,25 L65,25.5 M44,32 L47,29 M64,32 L61,29" />

    <!-- Bold four-point star above the bulb -->
    <path
        android:fillColor="#F5D993"
        android:pathData="M54,15 L56.8,22.2 L64,25 L56.8,27.8 L54,35 L51.2,27.8 L44,25 L51.2,22.2 Z" />
    <path
        android:fillColor="#FFF5D6"
        android:pathData="M54,20.5 L55.4,23.6 L58.5,25 L55.4,26.4 L54,29.5 L52.6,26.4 L49.5,25 L52.6,23.6 Z" />

    <!-- Bold golden lightbulb glass outline (scaled up to fill the icon safe zone) -->
    <path
        android:fillColor="#16F5D993"
        android:strokeColor="#F2D28B"
        android:strokeWidth="2.8"
        android:strokeLineCap="round"
        android:strokeLineJoin="round"
        android:pathData="M47,32.5 C38,35.5 34.5,43.5 35.5,51.5 C36.5,58 42,61.5 44.5,67 C45.2,68.6 45.6,70.5 46,72 L62,72 C62.4,70.5 62.8,68.6 63.5,67 C66,61.5 71.5,58 72.5,51.5 C73.5,43.5 70,35.5 61,32.5" />

    <!-- Subtle glass highlight arc -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#66FFF5D6"
        android:strokeWidth="1.6"
        android:strokeLineCap="round"
        android:pathData="M41.5,40.5 C39.5,43.5 39,47.5 39.8,51" />

    <!-- Lightbulb screw base -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#E0B15E"
        android:strokeWidth="2.2"
        android:strokeLineCap="round"
        android:pathData="M47,75.2 L61,75.2 M49.5,78.4 L58.5,78.4" />

    <!-- Hardwood tree canopy (layered rounded oak/maple foliage inside bulb) -->
    <path
        android:fillColor="#D9A854"
        android:pathData="M42.5,50 C39.5,49 39,44.5 42,42.5 C42,39 46,37 49.5,38.5 C51.5,35.5 56.5,35.5 58.5,38.5 C62,37 66,39 66,42.5 C69,44.5 68.5,49 65.5,50 C66.5,53 63.5,56 60,55.5 C57.5,57 50.5,57 48,55.5 C44.5,56 41.5,53 42.5,50 Z" />
    <path
        android:fillColor="#F5DC9B"
        android:pathData="M44.5,48.5 C42.2,47.5 42.2,44 44.5,42.5 C45,39.8 48,38.5 50.5,39.8 C52.2,37.5 55.8,37.5 57.5,39.8 C60,38.5 63,39.8 63.5,42.5 C65.8,44 65.8,47.5 63.5,48.5 C64,51 61.5,53.2 58.8,52.8 C56.5,54 51.5,54 49.2,52.8 C46.5,53.2 44,51 44.5,48.5 Z" />

    <!-- Sturdy hardwood trunk, roots, and spreading boughs -->
    <path
        android:fillColor="#344E3F"
        android:pathData="M48.5,71 C51.2,69 52.2,65 52.3,59.5 L52.3,52.5 L47.2,47.5 L48.6,46.2 L52.5,49.8 L52.5,44.2 L54,44.2 L55.5,44.2 L55.5,49.8 L59.4,46.2 L60.8,47.5 L55.7,52.5 L55.7,59.5 C55.8,65 56.8,69 59.5,71 Z" />
    <path
        android:fillColor="#E6B865"
        android:pathData="M49.5,71 C51.8,69 52.7,65 52.8,59.5 L52.8,52.5 L47.8,47.8 L48.9,46.8 L53,50.5 L53,44.8 L55,44.8 L55,50.5 L59.1,46.8 L60.2,47.8 L55.2,52.5 L55.2,59.5 C55.3,65 56.2,69 58.5,71 Z" />

    <!-- Curved warm terracotta farm rows grounding the base -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#C97B4B"
        android:strokeWidth="2.8"
        android:strokeLineCap="round"
        android:pathData="M23,78 Q39,73 53,81" />
    <path
        android:fillColor="#00000000"
        android:strokeColor="#A85E35"
        android:strokeWidth="2.6"
        android:strokeLineCap="round"
        android:pathData="M27,83 Q40,79 49,85" />
    <path
        android:fillColor="#00000000"
        android:strokeColor="#D98E5C"
        android:strokeWidth="3.0"
        android:strokeLineCap="round"
        android:pathData="M39,87 Q62,74 85,78" />
    <path
        android:fillColor="#00000000"
        android:strokeColor="#BF6E40"
        android:strokeWidth="2.8"
        android:strokeLineCap="round"
        android:pathData="M47,89.5 Q66,79.5 82,83" />
    <path
        android:fillColor="#00000000"
        android:strokeColor="#9E552F"
        android:strokeWidth="2.4"
        android:strokeLineCap="round"
        android:pathData="M56,91 Q69,85 78,87.5" />
</vector>
"""

FILES["app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml"] = r"""<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
"""

FILES["app/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml"] = r"""<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_launcher_foreground" />
</adaptive-icon>
"""

# ==============================================================================
# 4. DATA LAYER: ROOM DATABASE & PREFERENCES
# ==============================================================================

FILES["app/src/main/java/com/locus/app/data/local/LocusDatabase.kt"] = r"""package com.locus.app.data.local

import android.content.Context
import androidx.room.*
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.launch
import java.time.DayOfWeek
import java.time.LocalDate

enum class AppModule { TASKS, IDEAS, COMMONPLACE }

enum class RecurrenceRule(val label: String) {
    NONE("None"),
    DAILY("Daily"),
    WEEKDAYS("Weekdays"),
    WEEKLY("Weekly"),
    MONTHLY("Monthly"),
    YEARLY("Yearly")
}

fun formatRecurrenceLabel(rule: RecurrenceRule, interval: Int = 1): String {
    val n = interval.coerceAtLeast(1)
    return when (rule) {
        RecurrenceRule.NONE -> "None"
        RecurrenceRule.WEEKDAYS -> "Weekdays"
        RecurrenceRule.DAILY -> if (n == 1) "Daily" else "Every $n days"
        RecurrenceRule.WEEKLY -> when (n) {
            1 -> "Weekly"
            2 -> "Biweekly"
            else -> "Every $n weeks"
        }
        RecurrenceRule.MONTHLY -> when (n) {
            1 -> "Monthly"
            3 -> "Quarterly"
            else -> "Every $n months"
        }
        RecurrenceRule.YEARLY -> if (n == 1) "Yearly" else "Every $n years"
    }
}

enum class TranscriptionStatus { NONE, PENDING, DONE, FAILED }

class LocusTypeConverters {
    @TypeConverter fun fromModule(value: AppModule): String = value.name
    @TypeConverter fun toModule(value: String): AppModule = AppModule.valueOf(value)

    @TypeConverter fun fromRecurrence(value: RecurrenceRule): String = value.name
    @TypeConverter fun toRecurrence(value: String): RecurrenceRule =
        runCatching { RecurrenceRule.valueOf(value) }.getOrDefault(RecurrenceRule.NONE)

    @TypeConverter fun fromTranscription(value: TranscriptionStatus): String = value.name
    @TypeConverter fun toTranscription(value: String): TranscriptionStatus = TranscriptionStatus.valueOf(value)
}

@Entity(tableName = "categories")
data class CategoryEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val module: AppModule,
    val name: String,
    val colorHex: String,
    val shoppingMode: Boolean = false,
    val sortOrder: Int = 0
)

@Entity(
    tableName = "tasks",
    foreignKeys = [
        ForeignKey(
            entity = CategoryEntity::class,
            parentColumns = ["id"],
            childColumns = ["categoryId"],
            onDelete = ForeignKey.SET_NULL
        )
    ],
    indices = [Index("categoryId")]
)
data class TaskEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val title: String,
    val categoryId: Long?,
    val dueDateEpochDay: Long? = null,
    val recurrence: RecurrenceRule = RecurrenceRule.NONE,
    val recurrenceInterval: Int = 1,
    val completed: Boolean = false,
    val notes: String = "",
    val createdAt: Long = System.currentTimeMillis()
)

@Entity(
    tableName = "ideas",
    foreignKeys = [
        ForeignKey(
            entity = CategoryEntity::class,
            parentColumns = ["id"],
            childColumns = ["categoryId"],
            onDelete = ForeignKey.SET_NULL
        )
    ],
    indices = [Index("categoryId")]
)
data class IdeaEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val text: String,
    val categoryId: Long?,
    val audioFilePath: String? = null,
    val audioDurationSec: Int? = null,
    val transcriptionStatus: TranscriptionStatus = TranscriptionStatus.NONE,
    val archived: Boolean = false,
    val createdAt: Long = System.currentTimeMillis(),
    val deletedAt: Long? = null
)

@Entity(tableName = "commonplace_entries")
data class CommonplaceEntryEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val text: String,
    val isPoem: Boolean = false,
    val author: String = "Unknown",
    val source: String = "",
    val marginalia: String = "",
    val createdAt: Long = System.currentTimeMillis(),
    val deletedAt: Long? = null
)

@Entity(
    tableName = "commonplace_entry_tags",
    primaryKeys = ["entryId", "categoryId"],
    foreignKeys = [
        ForeignKey(
            entity = CommonplaceEntryEntity::class,
            parentColumns = ["id"],
            childColumns = ["entryId"],
            onDelete = ForeignKey.CASCADE
        ),
        ForeignKey(
            entity = CategoryEntity::class,
            parentColumns = ["id"],
            childColumns = ["categoryId"],
            onDelete = ForeignKey.CASCADE
        )
    ],
    indices = [Index("entryId"), Index("categoryId")]
)
data class CommonplaceEntryTagCrossRef(
    val entryId: Long,
    val categoryId: Long
)

data class CommonplaceEntryWithTags(
    @Embedded val entry: CommonplaceEntryEntity,
    @Relation(
        parentColumn = "id",
        entityColumn = "id",
        associateBy = Junction(
            value = CommonplaceEntryTagCrossRef::class,
            parentColumn = "entryId",
            entityColumn = "categoryId"
        )
    )
    val tags: List<CategoryEntity>
)

@Dao
interface CategoryDao {
    @Query("SELECT * FROM categories WHERE module = :module ORDER BY sortOrder ASC, id ASC")
    fun observeByModule(module: AppModule): Flow<List<CategoryEntity>>

    @Query("SELECT * FROM categories ORDER BY module ASC, sortOrder ASC, id ASC")
    fun observeAll(): Flow<List<CategoryEntity>>

    @Query("SELECT * FROM categories ORDER BY module ASC, sortOrder ASC, id ASC")
    suspend fun getAllSnapshot(): List<CategoryEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(category: CategoryEntity): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAll(categories: List<CategoryEntity>)

    @Update
    suspend fun update(category: CategoryEntity)

    @Delete
    suspend fun delete(category: CategoryEntity)
}

@Dao
interface TaskDao {
    @Query("SELECT * FROM tasks ORDER BY completed ASC, CASE WHEN dueDateEpochDay IS NULL THEN 1 ELSE 0 END, dueDateEpochDay ASC, createdAt DESC")
    fun observeAll(): Flow<List<TaskEntity>>

    @Query("SELECT * FROM tasks ORDER BY createdAt ASC")
    suspend fun getAllSnapshot(): List<TaskEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(task: TaskEntity): Long

    @Delete
    suspend fun delete(task: TaskEntity)

    @Query("UPDATE tasks SET completed = 0 WHERE (:categoryId IS NULL OR categoryId = :categoryId) AND completed = 1")
    suspend fun uncheckCompleted(categoryId: Long?)

    @Query("DELETE FROM tasks WHERE (:categoryId IS NULL OR categoryId = :categoryId) AND completed = 1")
    suspend fun clearCompleted(categoryId: Long?)

    @Transaction
    suspend fun toggleTaskCompletion(task: TaskEntity) {
        if (!task.completed && task.recurrence != RecurrenceRule.NONE) {
            val baseDate = task.dueDateEpochDay?.let { LocalDate.ofEpochDay(it) } ?: LocalDate.now()
            val step = task.recurrenceInterval.coerceAtLeast(1).toLong()
            val nextDate = when (task.recurrence) {
                RecurrenceRule.DAILY -> baseDate.plusDays(step)
                RecurrenceRule.WEEKDAYS -> {
                    var d = baseDate.plusDays(1)
                    while (d.dayOfWeek == DayOfWeek.SATURDAY || d.dayOfWeek == DayOfWeek.SUNDAY) {
                        d = d.plusDays(1)
                    }
                    d
                }
                RecurrenceRule.WEEKLY -> baseDate.plusWeeks(step)
                RecurrenceRule.MONTHLY -> baseDate.plusMonths(step)
                RecurrenceRule.YEARLY -> baseDate.plusYears(step)
                RecurrenceRule.NONE -> baseDate
            }
            upsert(task.copy(dueDateEpochDay = nextDate.toEpochDay(), completed = false))
        } else {
            upsert(task.copy(completed = !task.completed))
        }
    }
}

@Dao
interface IdeaDao {
    @Query("SELECT * FROM ideas ORDER BY createdAt DESC")
    fun observeAll(): Flow<List<IdeaEntity>>

    @Query("SELECT * FROM ideas ORDER BY createdAt ASC")
    suspend fun getAllSnapshot(): List<IdeaEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(idea: IdeaEntity): Long

    @Delete
    suspend fun delete(idea: IdeaEntity)
}

@Dao
interface CommonplaceDao {
    @Transaction
    @Query("SELECT * FROM commonplace_entries ORDER BY createdAt DESC")
    fun observeAllWithTags(): Flow<List<CommonplaceEntryWithTags>>

    @Transaction
    @Query("SELECT * FROM commonplace_entries ORDER BY createdAt ASC")
    suspend fun getAllWithTagsSnapshot(): List<CommonplaceEntryWithTags>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertEntry(entry: CommonplaceEntryEntity): Long

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertTagRefs(refs: List<CommonplaceEntryTagCrossRef>)

    @Query("DELETE FROM commonplace_entry_tags WHERE entryId = :entryId")
    suspend fun clearTagsForEntry(entryId: Long)

    @Transaction
    suspend fun saveEntryWithTags(entry: CommonplaceEntryEntity, tagCategoryIds: List<Long>): Long {
        val entryId = if (entry.id == 0L) upsertEntry(entry) else {
            upsertEntry(entry)
            entry.id
        }
        clearTagsForEntry(entryId)
        if (tagCategoryIds.isNotEmpty()) {
            insertTagRefs(tagCategoryIds.map { CommonplaceEntryTagCrossRef(entryId, it) })
        }
        return entryId
    }

    @Delete
    suspend fun deleteEntry(entry: CommonplaceEntryEntity)
}

@Database(
    entities = [
        CategoryEntity::class,
        TaskEntity::class,
        IdeaEntity::class,
        CommonplaceEntryEntity::class,
        CommonplaceEntryTagCrossRef::class
    ],
    version = 3,
    exportSchema = false
)
@TypeConverters(LocusTypeConverters::class)
abstract class LocusDatabase : RoomDatabase() {

    abstract fun categoryDao(): CategoryDao
    abstract fun taskDao(): TaskDao
    abstract fun ideaDao(): IdeaDao
    abstract fun commonplaceDao(): CommonplaceDao

    companion object {
        @Volatile
        private var INSTANCE: LocusDatabase? = null

        private val MIGRATION_1_2 = object : Migration(1, 2) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE tasks ADD COLUMN recurrenceInterval INTEGER NOT NULL DEFAULT 1")
            }
        }

        private val MIGRATION_2_3 = object : Migration(2, 3) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE ideas ADD COLUMN deletedAt INTEGER DEFAULT NULL")
                db.execSQL("ALTER TABLE commonplace_entries ADD COLUMN deletedAt INTEGER DEFAULT NULL")
            }
        }

        fun getInstance(context: Context): LocusDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    LocusDatabase::class.java,
                    "locus.db"
                )
                    .addMigrations(MIGRATION_1_2, MIGRATION_2_3)
                    .addCallback(SeedCallback(context.applicationContext))
                    .build()
                    .also { INSTANCE = it }
            }
        }
    }

    private class SeedCallback(private val appContext: Context) : Callback() {
        override fun onCreate(db: SupportSQLiteDatabase) {
            super.onCreate(db)
            CoroutineScope(Dispatchers.IO).launch {
                val database = getInstance(appContext)
                val catDao = database.categoryDao()

                val personalId = catDao.insert(CategoryEntity(module = AppModule.TASKS, name = "Personal", colorHex = "#4A7C59", shoppingMode = false, sortOrder = 0))
                catDao.insert(CategoryEntity(module = AppModule.TASKS, name = "Work", colorHex = "#5A738E", shoppingMode = false, sortOrder = 1))
                val groceriesId = catDao.insert(CategoryEntity(module = AppModule.TASKS, name = "Groceries", colorHex = "#6E7F4F", shoppingMode = true, sortOrder = 2))

                val inboxId = catDao.insert(CategoryEntity(module = AppModule.IDEAS, name = "Inbox", colorHex = "#575550", sortOrder = 0))
                catDao.insert(CategoryEntity(module = AppModule.IDEAS, name = "Writing", colorHex = "#7C5873", sortOrder = 1))
                catDao.insert(CategoryEntity(module = AppModule.IDEAS, name = "Projects", colorHex = "#B87D2B", sortOrder = 2))

                val poemsId = catDao.insert(CategoryEntity(module = AppModule.COMMONPLACE, name = "Poems", colorHex = "#A85542", sortOrder = 0))
                val booksId = catDao.insert(CategoryEntity(module = AppModule.COMMONPLACE, name = "Books", colorHex = "#5A738E", sortOrder = 1))
                catDao.insert(CategoryEntity(module = AppModule.COMMONPLACE, name = "Magazines", colorHex = "#B87D2B", sortOrder = 2))

                // Starter examples so the first launch feels alive
                database.taskDao().upsert(
                    TaskEntity(
                        title = "Try checking off a weekly recurring task",
                        categoryId = personalId,
                        dueDateEpochDay = LocalDate.now().toEpochDay(),
                        recurrence = RecurrenceRule.WEEKLY,
                        notes = "Checking this off advances its due date by 1 week automatically."
                    )
                )
                database.taskDao().upsert(
                    TaskEntity(title = "Coffee beans", categoryId = groceriesId)
                )
                database.ideaDao().upsert(
                    IdeaEntity(
                        text = "Welcome to Locus. Tap any idea to edit, archive, or promote it into a Task.",
                        categoryId = inboxId
                    )
                )
                database.commonplaceDao().saveEntryWithTags(
                    CommonplaceEntryEntity(
                        text = "Simplicity is about subtracting the obvious and adding the meaningful.",
                        isPoem = false,
                        author = "John Maeda",
                        source = "The Laws of Simplicity",
                        marginalia = "A good north star for keeping Locus calm and uncluttered."
                    ),
                    listOf(booksId)
                )
                database.commonplaceDao().saveEntryWithTags(
                    CommonplaceEntryEntity(
                        text = "I don't know exactly what a prayer is.\nI do know how to pay attention, how to fall down\ninto the grass, how to kneel down in the grass,\nhow to be idle and blessed, how to stroll through the fields.",
                        isPoem = true,
                        author = "Mary Oliver",
                        source = "The Summer Day",
                        marginalia = "Poems preserve exact line breaks in the reader."
                    ),
                    listOf(poemsId)
                )
            }
        }
    }
}
"""

FILES["app/src/main/java/com/locus/app/data/preferences/LocusPreferences.kt"] = r"""package com.locus.app.data.preferences

import android.content.Context
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.core.longPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map

private val Context.dataStore by preferencesDataStore(name = "locus_prefs")

enum class FontScaleOption(val shortLabel: String, val fullLabel: String, val multiplier: Float) {
    SMALL("S", "Small", 0.88f),
    MEDIUM("M", "Default", 1.0f),
    LARGE("L", "Large", 1.15f),
    XL("XL", "Extra Large", 1.30f);

    fun next(): FontScaleOption {
        val all = entries
        return all[(ordinal + 1) % all.size]
    }
}

enum class WidgetTextSize(val shortLabel: String, val fullLabel: String, val sp: Float) {
    SMALL("S", "Small", 13.5f),
    MEDIUM("M", "Medium", 15.5f),
    LARGE("L", "Large", 18.0f),
    XL("XL", "Extra Large", 20.5f)
}

enum class WidgetThemeMode(val label: String) {
    MATCH_APP("Match App"),
    LIGHT("Paper Light"),
    DARK("Soft OLED")
}

data class UserPrefs(
    val darkMode: Boolean = false,
    val fontScale: FontScaleOption = FontScaleOption.MEDIUM,
    val backupFolderUri: String? = null,
    val weeklyAutoBackup: Boolean = false,
    val lastBackupEpochMs: Long? = null
)

class LocusPreferences(private val context: Context) {
    private val KEY_DARK_MODE = booleanPreferencesKey("dark_mode")
    private val KEY_FONT_SCALE = stringPreferencesKey("font_scale")
    private val KEY_BACKUP_FOLDER_URI = stringPreferencesKey("backup_folder_uri")
    private val KEY_WEEKLY_AUTO_BACKUP = booleanPreferencesKey("weekly_auto_backup")
    private val KEY_LAST_BACKUP_MS = longPreferencesKey("last_backup_ms")
    private val KEY_WIDGET_TASK_CAT_ID = longPreferencesKey("widget_task_cat_id")
    private val KEY_WIDGET_TASK_TEXT_SIZE = stringPreferencesKey("widget_task_text_size")
    private val KEY_WIDGET_TASK_THEME = stringPreferencesKey("widget_task_theme")
    private val KEY_WIDGET_CP_INDEX = intPreferencesKey("widget_cp_index")

    val userPrefs: Flow<UserPrefs> = context.dataStore.data.map { prefs ->
        val dark = prefs[KEY_DARK_MODE] ?: false
        val scaleName = prefs[KEY_FONT_SCALE] ?: FontScaleOption.MEDIUM.name
        val scale = runCatching { FontScaleOption.valueOf(scaleName) }.getOrDefault(FontScaleOption.MEDIUM)
        val folderUri = prefs[KEY_BACKUP_FOLDER_URI]
        val autoBackup = prefs[KEY_WEEKLY_AUTO_BACKUP] ?: false
        val lastBackup = prefs[KEY_LAST_BACKUP_MS]
        UserPrefs(
            darkMode = dark,
            fontScale = scale,
            backupFolderUri = folderUri,
            weeklyAutoBackup = autoBackup,
            lastBackupEpochMs = lastBackup
        )
    }

    suspend fun setDarkMode(enabled: Boolean) {
        context.dataStore.edit { it[KEY_DARK_MODE] = enabled }
    }

    suspend fun setFontScale(option: FontScaleOption) {
        context.dataStore.edit { it[KEY_FONT_SCALE] = option.name }
    }

    suspend fun setBackupFolderUri(uriString: String?) {
        context.dataStore.edit {
            if (uriString.isNullOrBlank()) it.remove(KEY_BACKUP_FOLDER_URI)
            else it[KEY_BACKUP_FOLDER_URI] = uriString
        }
    }

    suspend fun setWeeklyAutoBackup(enabled: Boolean) {
        context.dataStore.edit { it[KEY_WEEKLY_AUTO_BACKUP] = enabled }
    }

    suspend fun setLastBackupEpochMs(epochMs: Long) {
        context.dataStore.edit { it[KEY_LAST_BACKUP_MS] = epochMs }
    }

    suspend fun setWidgetTaskCategoryId(categoryId: Long?) {
        context.dataStore.edit {
            if (categoryId == null) it.remove(KEY_WIDGET_TASK_CAT_ID)
            else it[KEY_WIDGET_TASK_CAT_ID] = categoryId
        }
    }

    val widgetTaskCategoryId: Flow<Long?> = context.dataStore.data.map { it[KEY_WIDGET_TASK_CAT_ID] }

    suspend fun getWidgetTaskCategoryId(): Long? {
        return context.dataStore.data.map { it[KEY_WIDGET_TASK_CAT_ID] }.first()
    }

    val widgetTaskTextSize: Flow<WidgetTextSize> = context.dataStore.data.map { prefs ->
        val raw = prefs[KEY_WIDGET_TASK_TEXT_SIZE] ?: WidgetTextSize.MEDIUM.name
        runCatching { WidgetTextSize.valueOf(raw) }.getOrDefault(WidgetTextSize.MEDIUM)
    }

    suspend fun getWidgetTaskTextSize(): WidgetTextSize = widgetTaskTextSize.first()

    suspend fun setWidgetTaskTextSize(size: WidgetTextSize) {
        context.dataStore.edit { it[KEY_WIDGET_TASK_TEXT_SIZE] = size.name }
    }

    val widgetTaskTheme: Flow<WidgetThemeMode> = context.dataStore.data.map { prefs ->
        val raw = prefs[KEY_WIDGET_TASK_THEME] ?: WidgetThemeMode.MATCH_APP.name
        runCatching { WidgetThemeMode.valueOf(raw) }.getOrDefault(WidgetThemeMode.MATCH_APP)
    }

    suspend fun getWidgetTaskTheme(): WidgetThemeMode = widgetTaskTheme.first()

    suspend fun setWidgetTaskTheme(mode: WidgetThemeMode) {
        context.dataStore.edit { it[KEY_WIDGET_TASK_THEME] = mode.name }
    }

    suspend fun setWidgetCommonplaceIndex(index: Int) {
        context.dataStore.edit { it[KEY_WIDGET_CP_INDEX] = index }
    }

    val widgetCommonplaceIndex: Flow<Int> = context.dataStore.data.map { it[KEY_WIDGET_CP_INDEX] ?: 0 }

    suspend fun getWidgetCommonplaceIndex(): Int {
        return context.dataStore.data.map { it[KEY_WIDGET_CP_INDEX] ?: 0 }.first()
    }
}
"""

# ==============================================================================
# 4A0. ONE-COMMAND AUTOMATED RELEASE SIGNING KEY & GITHUB SECRETS SETUP
# ==============================================================================

FILES["scripts/setup_signing_secrets.sh"] = r"""#!/usr/bin/env bash
set -euo pipefail

# Generates a random release keystore & passwords automatically and stores them
# in GitHub Encrypted Secrets so future locus-release-apk builds keep your
# Room database, voice memos, and Whisper model across updates without you
# having to pick or memorize any passwords.

if ! command -v keytool >/dev/null 2>&1; then
  echo "Error: keytool not found. Install JDK 17+ first." >&2
  exit 1
fi

if ! command -v gh >/dev/null 2>&1; then
  echo "Error: GitHub CLI (gh) not found." >&2
  exit 1
fi

# In GitHub Codespaces, the pre-injected GITHUB_TOKEN cannot write Actions secrets (HTTP 403).
# Unsetting GH_TOKEN and GITHUB_TOKEN only for gh lets you authorize gh via browser once
# without disturbing Codespaces' built-in git push credentials.
GH_CMD=(gh)
if [ "${CODESPACES:-}" = "true" ]; then
  GH_CMD=(env -u GH_TOKEN -u GITHUB_TOKEN gh)
  if ! "${GH_CMD[@]}" auth status >/dev/null 2>&1; then
    echo "One-time GitHub authorization needed to save encrypted secrets from Codespaces..."
    "${GH_CMD[@]}" auth login --hostname github.com --git-protocol https --web
  fi
fi

ORIGIN_URL="$(git remote get-url origin)"
REPO_SLUG="$(python3 -c '
import re, sys
m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", sys.argv[1].strip())
if not m:
    sys.exit(1)
print(m.group(1))
' "$ORIGIN_URL")"

TMP_DIR="$(mktemp -d)"
TMP_KS="$TMP_DIR/locus-release.jks"
trap 'rm -rf "$TMP_DIR"' EXIT

ALIAS="locus_key"
STORE_PASS="$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
KEY_PASS="$STORE_PASS"

keytool -genkeypair \
  -v \
  -keystore "$TMP_KS" \
  -alias "$ALIAS" \
  -keyalg RSA \
  -keysize 2048 \
  -validity 10000 \
  -storepass "$STORE_PASS" \
  -keypass "$KEY_PASS" \
  -dname "CN=Locus User, OU=Personal, O=Locus, L=Ithaca, ST=NY, C=US"

KS_B64="$(python3 -c 'import base64, sys; print(base64.b64encode(open(sys.argv[1], "rb").read()).decode("ascii"))' "$TMP_KS")"

echo "Saving encrypted signing secrets to $REPO_SLUG..."
"${GH_CMD[@]}" secret set LOCUS_KEYSTORE_BASE64 --app actions --repo "$REPO_SLUG" --body "$KS_B64"
"${GH_CMD[@]}" secret set LOCUS_KEYSTORE_PASSWORD --app actions --repo "$REPO_SLUG" --body "$STORE_PASS"
"${GH_CMD[@]}" secret set LOCUS_KEY_ALIAS --app actions --repo "$REPO_SLUG" --body "$ALIAS"
"${GH_CMD[@]}" secret set LOCUS_KEY_PASSWORD --app actions --repo "$REPO_SLUG" --body "$KEY_PASS"

echo "Done! Permanent signing secrets are configured for $REPO_SLUG."
echo "Next: push to main (or re-run 'Build Locus APK' in GitHub Actions) and install locus-release-apk."
"""

# ==============================================================================
# 4A1. PIXEL 9 QUICK SETTINGS TILE & HOME SCREEN WIDGETS (GLANCE)
# ==============================================================================

FILES["app/src/main/java/com/locus/app/tiles/RecordIdeaTileService.kt"] = r"""package com.locus.app.tiles

import android.app.PendingIntent
import android.content.Intent
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import com.locus.app.MainActivity

/**
 * Adds a "Record Idea" tile to the Pixel 9 Quick Settings shade so you can jump
 * straight into the voice memo recorder from anywhere.
 */
class RecordIdeaTileService : TileService() {

    override fun onStartListening() {
        super.onStartListening()
        qsTile?.apply {
            label = "Record Idea"
            subtitle = "Locus"
            state = Tile.STATE_INACTIVE
            updateTile()
        }
    }

    override fun onClick() {
        super.onClick()
        val intent = Intent(this, MainActivity::class.java).apply {
            action = MainActivity.ACTION_OPEN_VOICE_RECORDER
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or
                Intent.FLAG_ACTIVITY_CLEAR_TOP or
                Intent.FLAG_ACTIVITY_SINGLE_TOP
        }

        if (Build.VERSION.SDK_INT >= 34) {
            val pending = PendingIntent.getActivity(
                this,
                1001,
                intent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
            startActivityAndCollapse(pending)
        } else {
            @Suppress("DEPRECATION")
            startActivityAndCollapse(intent)
        }
    }
}
"""

FILES["app/src/main/java/com/locus/app/widgets/LocusWidgets.kt"] = r"""package com.locus.app.widgets

import android.content.Context
import android.content.Intent
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.*
import androidx.glance.action.ActionParameters
import androidx.glance.action.actionParametersOf
import androidx.glance.action.clickable
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.GlanceAppWidgetManager
import androidx.glance.appwidget.GlanceAppWidgetReceiver
import androidx.glance.appwidget.action.ActionCallback
import androidx.glance.appwidget.action.actionRunCallback
import androidx.glance.appwidget.action.actionStartActivity
import androidx.glance.appwidget.cornerRadius
import androidx.glance.appwidget.lazy.LazyColumn
import androidx.glance.appwidget.lazy.items
import androidx.glance.appwidget.provideContent
import androidx.glance.background
import androidx.glance.layout.*
import androidx.glance.text.FontStyle
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.unit.ColorProvider
import com.locus.app.MainActivity
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.CategoryEntity
import com.locus.app.data.local.CommonplaceEntryWithTags
import com.locus.app.data.local.LocusDatabase
import com.locus.app.data.local.TaskEntity
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.data.preferences.WidgetTextSize
import com.locus.app.data.preferences.WidgetThemeMode
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withContext
import java.time.LocalDate
import java.time.format.DateTimeFormatter

private val TaskIdKey = ActionParameters.Key<Long>("task_id")

private fun parseWidgetColor(hex: String?, fallback: Color): Color {
    if (hex.isNullOrBlank()) return fallback
    return runCatching { Color(android.graphics.Color.parseColor(hex)) }.getOrDefault(fallback)
}

private fun formatWidgetDue(epochDay: Long?): Pair<String, Boolean>? {
    if (epochDay == null) return null
    val date = LocalDate.ofEpochDay(epochDay)
    val today = LocalDate.now()
    return when {
        date.isEqual(today) -> "Today" to false
        date.isEqual(today.plusDays(1)) -> "Tomorrow" to false
        date.isEqual(today.minusDays(1)) -> "Yesterday" to true
        date.isBefore(today) -> date.format(DateTimeFormatter.ofPattern("MMM d")) to true
        else -> date.format(DateTimeFormatter.ofPattern("MMM d")) to false
    }
}

suspend fun refreshAllLocusWidgets(context: Context) {
    val manager = GlanceAppWidgetManager(context)
    val taskIds = manager.getGlanceIds(LocusTasksWidget::class.java)
    taskIds.forEach { LocusTasksWidget().update(context, it) }

    val cpIds = manager.getGlanceIds(LocusCommonplaceWidget::class.java)
    cpIds.forEach { LocusCommonplaceWidget().update(context, it) }
}

class LocusTasksWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = LocusTasksWidget()
}

class LocusCommonplaceWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = LocusCommonplaceWidget()
}

class ToggleWidgetTaskCallback : ActionCallback {
    override suspend fun onAction(
        context: Context,
        glanceId: GlanceId,
        parameters: ActionParameters
    ) {
        val taskId = parameters[TaskIdKey] ?: return
        withContext(Dispatchers.IO) {
            val db = LocusDatabase.getInstance(context)
            val task = db.taskDao().getAllSnapshot().find { it.id == taskId } ?: return@withContext
            db.taskDao().toggleTaskCompletion(task)
        }
        refreshAllLocusWidgets(context)
    }
}

class CycleWidgetTaskCategoryCallback : ActionCallback {
    override suspend fun onAction(
        context: Context,
        glanceId: GlanceId,
        parameters: ActionParameters
    ) {
        withContext(Dispatchers.IO) {
            val db = LocusDatabase.getInstance(context)
            val prefs = LocusPreferences(context)
            val shoppingCats = db.categoryDao().getAllSnapshot()
                .filter { it.module == AppModule.TASKS && it.shoppingMode }
            val cycleList: List<Long?> = listOf(null) + shoppingCats.map { it.id }
            val current = prefs.getWidgetTaskCategoryId()
            val idx = cycleList.indexOf(current)
            val next = cycleList[(idx + 1).coerceAtLeast(0) % cycleList.size]
            prefs.setWidgetTaskCategoryId(next)
        }
        LocusTasksWidget().update(context, glanceId)
    }
}

class ShuffleWidgetCommonplaceCallback : ActionCallback {
    override suspend fun onAction(
        context: Context,
        glanceId: GlanceId,
        parameters: ActionParameters
    ) {
        withContext(Dispatchers.IO) {
            val prefs = LocusPreferences(context)
            val nextIdx = prefs.getWidgetCommonplaceIndex() + 1
            prefs.setWidgetCommonplaceIndex(nextIdx)
        }
        LocusCommonplaceWidget().update(context, glanceId)
    }
}

class LocusTasksWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val db = LocusDatabase.getInstance(context)
        val prefs = LocusPreferences(context)

        val initialCats = withContext(Dispatchers.IO) { db.categoryDao().getAllSnapshot() }
        val initialTasks = withContext(Dispatchers.IO) { db.taskDao().getAllSnapshot() }
        val initialSelId = withContext(Dispatchers.IO) { prefs.getWidgetTaskCategoryId() }
        val initialTextSize = withContext(Dispatchers.IO) { prefs.getWidgetTaskTextSize() }
        val initialThemeMode = withContext(Dispatchers.IO) { prefs.getWidgetTaskTheme() }
        val initialUserPrefs = withContext(Dispatchers.IO) { prefs.userPrefs.first() }

        provideContent {
            val allCats by db.categoryDao().observeAll().collectAsState(initial = initialCats)
            val allTasks by db.taskDao().observeAll().collectAsState(initial = initialTasks)
            val selectedCatId by prefs.widgetTaskCategoryId.collectAsState(initial = initialSelId)
            val textSize by prefs.widgetTaskTextSize.collectAsState(initial = initialTextSize)
            val themeMode by prefs.widgetTaskTheme.collectAsState(initial = initialThemeMode)
            val userPrefs by prefs.userPrefs.collectAsState(initial = initialUserPrefs)

            val isDark = when (themeMode) {
                WidgetThemeMode.DARK -> true
                WidgetThemeMode.LIGHT -> false
                WidgetThemeMode.MATCH_APP -> userPrefs.darkMode
            }

            val taskCats = allCats.filter { it.module == AppModule.TASKS }
            val shoppingCats = taskCats.filter { it.shoppingMode }
            val catMap = taskCats.associateBy { it.id }
            val activeCat = shoppingCats.find { it.id == selectedCatId }
            val catLabel = activeCat?.name ?: "All Tasks"
            val effectiveCatId = activeCat?.id
            val todayEpoch = LocalDate.now().toEpochDay()
            val pendingTasks = if (effectiveCatId == null) {
                allTasks.filter { !it.completed && it.dueDateEpochDay != null && it.dueDateEpochDay <= todayEpoch }
            } else {
                allTasks.filter { !it.completed && it.categoryId == effectiveCatId }
            }

            val openTasksIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_TASKS
                putExtra(MainActivity.EXTRA_CATEGORY_ID, effectiveCatId ?: -1L)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            }

            val quickAddIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_NEW_TASK
                putExtra(MainActivity.EXTRA_CATEGORY_ID, effectiveCatId ?: -1L)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            }

            val configIntent = Intent(context, TaskWidgetConfigActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK
            }

            TasksWidgetContent(
                categoryLabel = catLabel,
                activeCategory = activeCat,
                catMap = catMap,
                tasks = pendingTasks.take(15),
                totalPendingCount = pendingTasks.size,
                textSize = textSize,
                isDark = isDark,
                openTasksIntent = openTasksIntent,
                quickAddIntent = quickAddIntent,
                configIntent = configIntent
            )
        }
    }
}

@Composable
private fun TasksWidgetContent(
    categoryLabel: String,
    activeCategory: CategoryEntity?,
    catMap: Map<Long, CategoryEntity>,
    tasks: List<TaskEntity>,
    totalPendingCount: Int,
    textSize: WidgetTextSize,
    isDark: Boolean,
    openTasksIntent: Intent,
    quickAddIntent: Intent,
    configIntent: Intent
) {
    val defaultAccent = if (isDark) Color(0xFF6EA37D) else Color(0xFF5A7D6C)
    val accentColor = parseWidgetColor(activeCategory?.colorHex, defaultAccent)

    val bgOuter = ColorProvider(if (isDark) Color(0xFF1A1917) else Color(0xFFFAF9F6))
    val bgCard = ColorProvider(if (isDark) Color(0xFF252420) else Color(0xFFFFFFFF))
    val bgSubtle = ColorProvider(if (isDark) Color(0xFF2E2C27) else Color(0xFFEFECE6))
    val pillBg = ColorProvider(accentColor.copy(alpha = if (isDark) 0.24f else 0.14f))
    val accent = ColorProvider(accentColor)
    val textMain = ColorProvider(if (isDark) Color(0xFFEAE7E1) else Color(0xFF1F1E1C))
    val textMuted = ColorProvider(if (isDark) Color(0xFF9C9890) else Color(0xFF6B6863))
    val danger = ColorProvider(if (isDark) Color(0xFFE07060) else Color(0xFFB84A39))

    val titleSp = textSize.sp.sp
    val metaSp = (textSize.sp - 3f).coerceAtLeast(10.5f).sp

    Column(
        modifier = GlanceModifier
            .fillMaxSize()
            .background(bgOuter)
            .cornerRadius(24.dp)
            .clickable(actionStartActivity(openTasksIntent))
    ) {
        // Warm top accent ribbon
        Box(
            modifier = GlanceModifier
                .fillMaxWidth()
                .height(4.dp)
                .background(accent)
        ) {}

        Column(
            modifier = GlanceModifier
                .fillMaxSize()
                .padding(horizontal = 14.dp, vertical = 12.dp)
        ) {
            // Header row: Category pill, count, Settings gear, Quick-add +
            Row(
                modifier = GlanceModifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    modifier = GlanceModifier
                        .background(pillBg)
                        .cornerRadius(999.dp)
                        .padding(horizontal = 11.dp, vertical = 6.dp)
                        .clickable(actionRunCallback<CycleWidgetTaskCategoryCallback>()),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        modifier = GlanceModifier
                            .size(8.dp)
                            .cornerRadius(4.dp)
                            .background(accent)
                    ) {}
                    Spacer(GlanceModifier.width(6.dp))
                    Text(
                        text = "$categoryLabel ▾",
                        maxLines = 1,
                        style = TextStyle(color = accent, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    )
                }

                Spacer(GlanceModifier.width(8.dp))

                if (totalPendingCount > 0) {
                    Text(
                        text = "$totalPendingCount",
                        style = TextStyle(color = textMuted, fontSize = 12.sp, fontWeight = FontWeight.Medium)
                    )
                }

                Spacer(
                    GlanceModifier
                        .defaultWeight()
                        .height(30.dp)
                        .clickable(actionStartActivity(openTasksIntent))
                )

                Box(
                    modifier = GlanceModifier
                        .size(30.dp)
                        .background(bgSubtle)
                        .cornerRadius(10.dp)
                        .clickable(actionStartActivity(configIntent)),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = "⚙",
                        style = TextStyle(color = textMuted, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                    )
                }

                Spacer(GlanceModifier.width(6.dp))

                Box(
                    modifier = GlanceModifier
                        .size(30.dp)
                        .background(accent)
                        .cornerRadius(10.dp)
                        .clickable(actionStartActivity(quickAddIntent)),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = "+",
                        style = TextStyle(color = ColorProvider(Color.White), fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    )
                }
            }

            Spacer(GlanceModifier.height(10.dp))

            if (tasks.isEmpty()) {
                Box(
                    modifier = GlanceModifier
                        .fillMaxWidth()
                        .defaultWeight()
                        .background(bgCard)
                        .cornerRadius(16.dp)
                        .padding(14.dp)
                        .clickable(actionStartActivity(openTasksIntent)),
                    contentAlignment = Alignment.CenterStart
                ) {
                    Text(
                        text = if (activeCategory == null) "No tasks due today" else "All clear in $categoryLabel · Tap + to add",
                        style = TextStyle(color = textMuted, fontSize = titleSp)
                    )
                }
            } else {
                LazyColumn(
                    modifier = GlanceModifier
                        .fillMaxWidth()
                        .defaultWeight()
                ) {
                    items(tasks, itemId = { it.id }) { task ->
                        val taskCat = task.categoryId?.let { catMap[it] }
                        val rowAccentColor = parseWidgetColor(taskCat?.colorHex, accentColor)
                        val rowAccent = ColorProvider(rowAccentColor)
                        val isShoppingView = activeCategory?.shoppingMode == true || taskCat?.shoppingMode == true
                        val rawDue = if (!isShoppingView) formatWidgetDue(task.dueDateEpochDay) else null
                        val dueInfo = if (activeCategory == null) {
                            rawDue?.takeIf { it.second }
                        } else {
                            rawDue
                        }

                        Column(modifier = GlanceModifier.fillMaxWidth()) {
                            Row(
                                modifier = GlanceModifier
                                    .fillMaxWidth()
                                    .background(bgCard)
                                    .cornerRadius(13.dp)
                                    .padding(horizontal = 8.dp, vertical = 7.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                // Interactive check button
                                Box(
                                    modifier = GlanceModifier
                                        .size(30.dp)
                                        .background(ColorProvider(rowAccentColor.copy(alpha = if (isDark) 0.20f else 0.12f)))
                                        .cornerRadius(15.dp)
                                        .clickable(
                                            actionRunCallback<ToggleWidgetTaskCallback>(
                                                actionParametersOf(TaskIdKey to task.id)
                                            )
                                        ),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text(
                                        text = "○",
                                        style = TextStyle(color = rowAccent, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                                    )
                                }

                                Spacer(GlanceModifier.width(8.dp))

                                // Show category dot when viewing All Tasks
                                if (activeCategory == null && taskCat != null) {
                                    Box(
                                        modifier = GlanceModifier
                                            .size(7.dp)
                                            .cornerRadius(4.dp)
                                            .background(rowAccent)
                                    ) {}
                                    Spacer(GlanceModifier.width(6.dp))
                                }

                                Text(
                                    text = task.title,
                                    maxLines = 2,
                                    modifier = GlanceModifier
                                        .defaultWeight()
                                        .clickable(actionStartActivity(openTasksIntent)),
                                    style = TextStyle(
                                        color = textMain,
                                        fontSize = titleSp,
                                        fontWeight = FontWeight.Medium
                                    )
                                )

                                if (dueInfo != null) {
                                    Spacer(GlanceModifier.width(6.dp))
                                    Box(
                                        modifier = GlanceModifier
                                            .background(
                                                ColorProvider(
                                                    if (dueInfo.second) {
                                                        (if (isDark) Color(0xFFE07060) else Color(0xFFB84A39)).copy(alpha = 0.16f)
                                                    } else {
                                                        if (isDark) Color(0xFF2E2C27) else Color(0xFFEFECE6)
                                                    }
                                                )
                                            )
                                            .cornerRadius(8.dp)
                                            .padding(horizontal = 7.dp, vertical = 3.dp)
                                    ) {
                                        Text(
                                            text = dueInfo.first,
                                            style = TextStyle(
                                                color = if (dueInfo.second) danger else textMuted,
                                                fontSize = metaSp,
                                                fontWeight = if (dueInfo.second) FontWeight.Bold else FontWeight.Medium
                                            )
                                        )
                                    }
                                }
                            }
                            Spacer(GlanceModifier.height(6.dp))
                        }
                    }
                }
            }
        }
    }
}

class LocusCommonplaceWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val db = LocusDatabase.getInstance(context)
        val prefs = LocusPreferences(context)

        val initialEntries = withContext(Dispatchers.IO) { db.commonplaceDao().getAllWithTagsSnapshot() }
        val initialIdx = withContext(Dispatchers.IO) { prefs.getWidgetCommonplaceIndex() }
        val initialUserPrefs = withContext(Dispatchers.IO) { prefs.userPrefs.first() }

        provideContent {
            val allEntries by db.commonplaceDao().observeAllWithTags().collectAsState(initial = initialEntries)
            val entries = allEntries.filter { it.entry.deletedAt == null }
            val idx by prefs.widgetCommonplaceIndex.collectAsState(initial = initialIdx)
            val userPrefs by prefs.userPrefs.collectAsState(initial = initialUserPrefs)

            val dayShift = LocalDate.now().toEpochDay().toInt()
            val entry = if (entries.isEmpty()) null else entries[Math.floorMod(idx + dayShift, entries.size)]

            val openIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_COMMONPLACE
                putExtra(MainActivity.EXTRA_COMMONPLACE_ID, entry?.entry?.id ?: -1L)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            }

            CommonplaceWidgetContent(
                entry = entry,
                isDark = userPrefs.darkMode,
                openIntent = openIntent
            )
        }
    }
}

@Composable
private fun CommonplaceWidgetContent(
    entry: CommonplaceEntryWithTags?,
    isDark: Boolean,
    openIntent: Intent
) {
    val bgOuter = ColorProvider(if (isDark) Color(0xFF1A1917) else Color(0xFFFAF9F6))
    val accent = ColorProvider(if (isDark) Color(0xFFCF7B68) else Color(0xFFB55D4C))
    val textMain = ColorProvider(if (isDark) Color(0xFFEAE7E1) else Color(0xFF1F1E1C))
    val textMuted = ColorProvider(if (isDark) Color(0xFF9C9890) else Color(0xFF6B6863))
    val bgSubtle = ColorProvider(if (isDark) Color(0xFF2E2C27) else Color(0xFFEFECE6))

    Row(
        modifier = GlanceModifier
            .fillMaxSize()
            .background(bgOuter)
            .cornerRadius(24.dp)
            .clickable(actionStartActivity(openIntent))
    ) {
        Box(
            modifier = GlanceModifier
                .width(5.dp)
                .fillMaxHeight()
                .background(accent)
        ) {}

        Column(
            modifier = GlanceModifier
                .fillMaxSize()
                .padding(horizontal = 14.dp, vertical = 12.dp)
        ) {
            Row(
                modifier = GlanceModifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "COMMONPLACE",
                    style = TextStyle(color = accent, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                )
                Spacer(GlanceModifier.defaultWeight())
                Box(
                    modifier = GlanceModifier
                        .size(28.dp)
                        .background(bgSubtle)
                        .cornerRadius(9.dp)
                        .clickable(actionRunCallback<ShuffleWidgetCommonplaceCallback>()),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = "↻",
                        style = TextStyle(color = textMuted, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                    )
                }
            }

            Spacer(GlanceModifier.height(8.dp))

            if (entry == null) {
                Text(
                    text = "Add a quote or poem in Locus to see it here.",
                    style = TextStyle(color = textMuted, fontSize = 14.sp)
                )
            } else {
                Text(
                    text = entry.entry.text,
                    maxLines = 4,
                    style = TextStyle(color = textMain, fontSize = 14.5.sp)
                )
                Spacer(GlanceModifier.height(6.dp))
                Text(
                    text = buildString {
                        append("— ${entry.entry.author}")
                        if (entry.entry.source.isNotBlank()) append(", ${entry.entry.source}")
                    },
                    maxLines = 1,
                    style = TextStyle(color = textMuted, fontSize = 12.sp, fontStyle = FontStyle.Italic)
                )
            }
        }
    }
}
"""

FILES["app/src/main/java/com/locus/app/widgets/TaskWidgetConfigActivity.kt"] = r"""package com.locus.app.widgets

import android.app.Activity
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.LocusDatabase
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.data.preferences.WidgetTextSize
import com.locus.app.data.preferences.WidgetThemeMode
import com.locus.app.ui.theme.LocalLocusColors
import com.locus.app.ui.theme.LocusTheme
import com.locus.app.ui.theme.parseHexColor
import kotlinx.coroutines.launch

class TaskWidgetConfigActivity : ComponentActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val appWidgetId = intent?.extras?.getInt(
            AppWidgetManager.EXTRA_APPWIDGET_ID,
            AppWidgetManager.INVALID_APPWIDGET_ID
        ) ?: AppWidgetManager.INVALID_APPWIDGET_ID

        if (appWidgetId != AppWidgetManager.INVALID_APPWIDGET_ID) {
            setResult(
                Activity.RESULT_CANCELED,
                Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
            )
        }

        val db = LocusDatabase.getInstance(this)
        val prefs = LocusPreferences(this)

        setContent {
            val userPrefs by prefs.userPrefs.collectAsStateWithLifecycle(initialValue = UserPrefs())
            val taskCats by db.categoryDao().observeByModule(AppModule.TASKS).collectAsStateWithLifecycle(initialValue = emptyList())
            val savedCatId by prefs.widgetTaskCategoryId.collectAsStateWithLifecycle(initialValue = null)
            val savedTextSize by prefs.widgetTaskTextSize.collectAsStateWithLifecycle(initialValue = WidgetTextSize.MEDIUM)
            val savedTheme by prefs.widgetTaskTheme.collectAsStateWithLifecycle(initialValue = WidgetThemeMode.MATCH_APP)

            val shoppingCats = remember(taskCats) { taskCats.filter { it.shoppingMode } }
            val validSavedCatId = remember(savedCatId, shoppingCats) {
                if (shoppingCats.any { it.id == savedCatId }) savedCatId else null
            }

            var selectedCatId by remember(validSavedCatId) { mutableStateOf(validSavedCatId) }
            var selectedTextSize by remember(savedTextSize) { mutableStateOf(savedTextSize) }
            var selectedTheme by remember(savedTheme) { mutableStateOf(savedTheme) }
            val scope = rememberCoroutineScope()

            LocusTheme(darkTheme = userPrefs.darkMode, fontScale = userPrefs.fontScale.multiplier) {
                val colors = LocalLocusColors.current
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(Color.Black.copy(alpha = 0.45f))
                        .clickable { finish() }
                        .padding(20.dp),
                    contentAlignment = Alignment.Center
                ) {
                    Surface(
                        shape = RoundedCornerShape(24.dp),
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier
                            .fillMaxWidth()
                            .clickable(enabled = false) {}
                    ) {
                        Column(
                            modifier = Modifier
                                .padding(20.dp)
                                .verticalScroll(rememberScrollState()),
                            verticalArrangement = Arrangement.spacedBy(14.dp)
                        ) {
                            Text(
                                text = "Tasks Widget Settings",
                                fontSize = 18.sp,
                                fontWeight = FontWeight.Bold,
                                color = colors.textPrimary
                            )

                            // Text Size
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text("Text Size", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                                Text(selectedTextSize.fullLabel, fontSize = 12.sp, color = colors.textMuted)
                            }
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                WidgetTextSize.entries.forEach { size ->
                                    val sel = selectedTextSize == size
                                    Surface(
                                        shape = RoundedCornerShape(10.dp),
                                        color = if (sel) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                        border = BorderStroke(1.dp, if (sel) colors.accentTasks else colors.border),
                                        modifier = Modifier.weight(1f).clickable { selectedTextSize = size }
                                    ) {
                                        Box(modifier = Modifier.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                                            Text(
                                                size.shortLabel,
                                                fontWeight = if (sel) FontWeight.Bold else FontWeight.Medium,
                                                color = if (sel) colors.accentTasks else colors.textSecondary
                                            )
                                        }
                                    }
                                }
                            }

                            // Live Preview
                            val previewDark = when (selectedTheme) {
                                WidgetThemeMode.DARK -> true
                                WidgetThemeMode.LIGHT -> false
                                WidgetThemeMode.MATCH_APP -> userPrefs.darkMode
                            }
                            Surface(
                                shape = RoundedCornerShape(14.dp),
                                color = if (previewDark) Color(0xFF252420) else Color(0xFFFFFFFF),
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Row(
                                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                                ) {
                                    Text("○", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = colors.accentTasks)
                                    Text(
                                        text = "Pick up coffee beans",
                                        fontSize = selectedTextSize.sp.sp,
                                        fontWeight = FontWeight.Medium,
                                        color = if (previewDark) Color(0xFFEAE7E1) else Color(0xFF1F1E1C)
                                    )
                                }
                            }

                            // Theme Mode
                            Text("Widget Theme", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                                WidgetThemeMode.entries.forEach { mode ->
                                    val sel = selectedTheme == mode
                                    Surface(
                                        shape = RoundedCornerShape(10.dp),
                                        color = if (sel) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                        border = BorderStroke(1.dp, if (sel) colors.accentTasks else colors.border),
                                        modifier = Modifier.weight(1f).clickable { selectedTheme = mode }
                                    ) {
                                        Box(modifier = Modifier.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                                            Text(
                                                mode.label,
                                                fontSize = 11.5.sp,
                                                fontWeight = if (sel) FontWeight.Bold else FontWeight.Medium,
                                                color = if (sel) colors.accentTasks else colors.textSecondary
                                            )
                                        }
                                    }
                                }
                            }

                            // List to Display (All Tasks due today, or any Shopping List)
                            Text("List to Display", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                            @OptIn(ExperimentalLayoutApi::class)
                            FlowRow(
                                horizontalArrangement = Arrangement.spacedBy(8.dp),
                                verticalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                val allSel = selectedCatId == null
                                Surface(
                                    shape = CircleShape,
                                    color = if (allSel) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                    border = BorderStroke(1.dp, if (allSel) colors.accentTasks else colors.border),
                                    modifier = Modifier.clickable { selectedCatId = null }
                                ) {
                                    Text(
                                        "All Tasks (Due Today)",
                                        fontSize = 12.5.sp,
                                        fontWeight = if (allSel) FontWeight.Bold else FontWeight.Medium,
                                        color = if (allSel) colors.accentTasks else colors.textSecondary,
                                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp)
                                    )
                                }
                                shoppingCats.forEach { cat ->
                                    val sel = selectedCatId == cat.id
                                    Surface(
                                        shape = CircleShape,
                                        color = if (sel) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                        border = BorderStroke(1.dp, if (sel) colors.accentTasks else colors.border),
                                        modifier = Modifier.clickable { selectedCatId = cat.id }
                                    ) {
                                        Row(
                                            modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(6.dp)
                                        ) {
                                            Box(
                                                modifier = Modifier
                                                    .size(8.dp)
                                                    .clip(CircleShape)
                                                    .background(parseHexColor(cat.colorHex))
                                            )
                                            Text(
                                                cat.name,
                                                fontSize = 12.5.sp,
                                                fontWeight = if (sel) FontWeight.Bold else FontWeight.Medium,
                                                color = if (sel) colors.accentTasks else colors.textSecondary
                                            )
                                        }
                                    }
                                }
                            }

                            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                                OutlinedButton(
                                    onClick = { finish() },
                                    shape = RoundedCornerShape(12.dp),
                                    modifier = Modifier.weight(1f)
                                ) {
                                    Text("Cancel")
                                }
                                Button(
                                    onClick = {
                                        scope.launch {
                                            prefs.setWidgetTaskCategoryId(selectedCatId)
                                            prefs.setWidgetTaskTextSize(selectedTextSize)
                                            prefs.setWidgetTaskTheme(selectedTheme)
                                            refreshAllLocusWidgets(this@TaskWidgetConfigActivity)
                                            if (appWidgetId != AppWidgetManager.INVALID_APPWIDGET_ID) {
                                                setResult(
                                                    Activity.RESULT_OK,
                                                    Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
                                                )
                                            }
                                            finish()
                                        }
                                    },
                                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                                    shape = RoundedCornerShape(12.dp),
                                    modifier = Modifier.weight(1.3f)
                                ) {
                                    Text("Save")
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
"""

# ==============================================================================
# 4A2. ANDROID AUTO: ONE-TAP "RECORD IDEA" CAR DASHBOARD SCREEN
# ==============================================================================

FILES["app/src/main/java/com/locus/app/car/LocusCarAppService.kt"] = r"""package com.locus.app.car

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import androidx.car.app.CarAppService
import androidx.car.app.CarContext
import androidx.car.app.CarToast
import androidx.car.app.Screen
import androidx.car.app.Session
import androidx.car.app.model.Action
import androidx.car.app.model.CarColor
import androidx.car.app.model.CarIcon
import androidx.car.app.model.MessageTemplate
import androidx.car.app.model.Template
import androidx.car.app.validation.HostValidator
import androidx.core.content.ContextCompat
import androidx.core.graphics.drawable.IconCompat
import androidx.lifecycle.DefaultLifecycleObserver
import androidx.lifecycle.LifecycleOwner
import com.locus.app.R
import com.locus.app.audio.WavAudioRecorder
import com.locus.app.audio.WhisperEngine
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.IdeaEntity
import com.locus.app.data.local.LocusDatabase
import com.locus.app.data.local.TranscriptionStatus
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

/**
 * Minimal Android Auto CarAppService exposing a single-tap "Record Idea" screen.
 * Saves 16 kHz WAV memos straight to Room and transcribes offline with Whisper small.en.
 */
class LocusCarAppService : CarAppService() {

    override fun createHostValidator(): HostValidator {
        // Allows sideloaded personal APK when Unknown Sources is enabled in Android Auto
        return HostValidator.ALLOW_ALL_HOSTS_VALIDATOR
    }

    override fun onCreateSession(): Session {
        return object : Session() {
            override fun onCreateScreen(intent: Intent): Screen {
                return LocusCarRecordScreen(carContext)
            }
        }
    }
}

private class LocusCarRecordScreen(carContext: CarContext) : Screen(carContext) {

    private val uiScope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val backgroundScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private var recorder: WavAudioRecorder? = null
    private var timerJob: Job? = null
    private var isRecording: Boolean = false
    private var elapsedSec: Int = 0
    private var statusMessage: String = "Tap below to record a voice idea hands-free."

    init {
        lifecycle.addObserver(object : DefaultLifecycleObserver {
            override fun onDestroy(owner: LifecycleOwner) {
                timerJob?.cancel()
                if (isRecording) {
                    recorder?.cancel()
                    isRecording = false
                }
                uiScope.cancel()
            }
        })
    }

    override fun onGetTemplate(): Template {
        val micIcon = CarIcon.Builder(
            IconCompat.createWithResource(carContext, R.drawable.ic_qs_mic)
        ).setTint(if (isRecording) CarColor.RED else CarColor.PRIMARY).build()

        return if (isRecording) {
            val stopAction = Action.Builder()
                .setTitle("Stop & Save")
                .setBackgroundColor(CarColor.RED)
                .setOnClickListener { stopAndSaveRecording() }
                .build()

            val cancelAction = Action.Builder()
                .setTitle("Cancel")
                .setOnClickListener { cancelRecording() }
                .build()

            MessageTemplate.Builder("Listening · ${formatCarSeconds(elapsedSec)}\nTap Stop & Save when finished.")
                .setTitle("Recording Idea")
                .setHeaderAction(Action.APP_ICON)
                .setIcon(micIcon)
                .addAction(stopAction)
                .addAction(cancelAction)
                .build()
        } else {
            val recordAction = Action.Builder()
                .setTitle("Record Idea")
                .setBackgroundColor(CarColor.PRIMARY)
                .setOnClickListener { startRecording() }
                .build()

            MessageTemplate.Builder(statusMessage)
                .setTitle("Locus")
                .setHeaderAction(Action.APP_ICON)
                .setIcon(micIcon)
                .addAction(recordAction)
                .build()
        }
    }

    private fun startRecording() {
        val hasPerm = ContextCompat.checkSelfPermission(
            carContext,
            Manifest.permission.RECORD_AUDIO
        ) == PackageManager.PERMISSION_GRANTED

        if (!hasPerm) {
            statusMessage = "Open Locus on your phone once and allow microphone access."
            CarToast.makeText(carContext, "Microphone permission needed on phone", CarToast.LENGTH_LONG).show()
            invalidate()
            return
        }

        val rec = WavAudioRecorder(carContext)
        if (!rec.start()) {
            statusMessage = "Could not access microphone. Try again."
            invalidate()
            return
        }

        recorder = rec
        isRecording = true
        elapsedSec = 0
        timerJob?.cancel()
        timerJob = uiScope.launch {
            while (isActive && isRecording) {
                delay(1000)
                elapsedSec++
                invalidate()
            }
        }
        invalidate()
    }

    private fun cancelRecording() {
        timerJob?.cancel()
        recorder?.cancel()
        recorder = null
        isRecording = false
        statusMessage = "Recording cancelled. Tap below to record an idea."
        invalidate()
    }

    private fun stopAndSaveRecording() {
        timerJob?.cancel()
        val saved = recorder?.stopAndSave()
        recorder = null
        isRecording = false

        if (saved == null) {
            statusMessage = "Could not save recording. Tap to try again."
            invalidate()
            return
        }

        val (relativePath, durationSec) = saved
        val appCtx = carContext.applicationContext
        val whisperReady = WhisperEngine.isModelReady(appCtx)

        statusMessage = if (whisperReady) {
            "Saved (${formatCarSeconds(durationSec)}). Transcribing offline…"
        } else {
            "Voice memo saved (${formatCarSeconds(durationSec)}) to Ideas."
        }
        CarToast.makeText(carContext, "Idea saved", CarToast.LENGTH_SHORT).show()
        invalidate()

        backgroundScope.launch {
            val db = LocusDatabase.getInstance(appCtx)
            val ideaCats = db.categoryDao().getAllSnapshot().filter { it.module == AppModule.IDEAS }
            val inboxCatId = ideaCats.find { it.name.equals("Inbox", ignoreCase = true) }?.id
                ?: ideaCats.firstOrNull()?.id

            val initialText = if (whisperReady) {
                "Transcribing car voice memo offline…"
            } else {
                "Car voice memo (${durationSec}s)"
            }
            val ideaId = db.ideaDao().upsert(
                IdeaEntity(
                    text = initialText,
                    categoryId = inboxCatId,
                    audioFilePath = relativePath,
                    audioDurationSec = durationSec,
                    transcriptionStatus = if (whisperReady) TranscriptionStatus.PENDING else TranscriptionStatus.NONE
                )
            )

            if (whisperReady) {
                val res = WhisperEngine.transcribeWav(appCtx, relativePath)
                val current = db.ideaDao().getAllSnapshot().find { it.id == ideaId }
                if (current != null) {
                    res.onSuccess { transcript ->
                        val finalText = transcript.ifBlank { current.text }
                        db.ideaDao().upsert(
                            current.copy(text = finalText, transcriptionStatus = TranscriptionStatus.DONE)
                        )
                        uiScope.launch {
                            if (!isRecording) {
                                statusMessage = "Transcribed & saved to Ideas.\nTap below to record another."
                                invalidate()
                            }
                        }
                    }.onFailure {
                        db.ideaDao().upsert(current.copy(transcriptionStatus = TranscriptionStatus.FAILED))
                    }
                }
            }
        }
    }

    private fun formatCarSeconds(sec: Int): String {
        val s = sec.coerceAtLeast(0)
        return "%d:%02d".format(s / 60, s % 60)
    }
}
"""

# ==============================================================================
# 4B. BACKUPS (JSON + MARKDOWN + WEEKLY WORKMANAGER)
# ==============================================================================

FILES["app/src/main/java/com/locus/app/data/backup/BackupManager.kt"] = r"""package com.locus.app.data.backup

import android.content.Context
import android.net.Uri
import androidx.documentfile.provider.DocumentFile
import androidx.room.withTransaction
import androidx.work.*
import com.locus.app.data.local.*
import com.locus.app.data.preferences.LocusPreferences
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.concurrent.TimeUnit

object BackupManager {
    private const val WORK_NAME = "locus_weekly_auto_backup"

    suspend fun buildJsonBackup(db: LocusDatabase): String = withContext(Dispatchers.IO) {
        val categories = db.categoryDao().getAllSnapshot()
        val tasks = db.taskDao().getAllSnapshot()
        val ideas = db.ideaDao().getAllSnapshot()
        val commonplace = db.commonplaceDao().getAllWithTagsSnapshot()

        val root = JSONObject()
        root.put("app", "Locus")
        root.put("schemaVersion", 2)
        root.put("exportedAt", Instant.now().toString())

        val catArr = JSONArray()
        categories.forEach { c ->
            catArr.put(JSONObject().apply {
                put("id", c.id)
                put("module", c.module.name)
                put("name", c.name)
                put("colorHex", c.colorHex)
                put("shoppingMode", c.shoppingMode)
                put("sortOrder", c.sortOrder)
            })
        }
        root.put("categories", catArr)

        val taskArr = JSONArray()
        tasks.forEach { t ->
            taskArr.put(JSONObject().apply {
                put("title", t.title)
                if (t.categoryId != null) put("categoryId", t.categoryId)
                if (t.dueDateEpochDay != null) put("dueDateEpochDay", t.dueDateEpochDay)
                put("recurrence", t.recurrence.name)
                put("recurrenceInterval", t.recurrenceInterval)
                put("completed", t.completed)
                put("notes", t.notes)
                put("createdAt", t.createdAt)
            })
        }
        root.put("tasks", taskArr)

        val ideaArr = JSONArray()
        ideas.forEach { i ->
            ideaArr.put(JSONObject().apply {
                put("text", i.text)
                if (i.categoryId != null) put("categoryId", i.categoryId)
                if (i.audioFilePath != null) put("audioFilePath", i.audioFilePath)
                if (i.audioDurationSec != null) put("audioDurationSec", i.audioDurationSec)
                put("transcriptionStatus", i.transcriptionStatus.name)
                put("archived", i.archived)
                put("createdAt", i.createdAt)
                if (i.deletedAt != null) put("deletedAt", i.deletedAt)
            })
        }
        root.put("ideas", ideaArr)

        val cpArr = JSONArray()
        commonplace.forEach { item ->
            val tagIds = JSONArray()
            item.tags.forEach { tagIds.put(it.id) }
            cpArr.put(JSONObject().apply {
                put("text", item.entry.text)
                put("isPoem", item.entry.isPoem)
                put("author", item.entry.author)
                put("source", item.entry.source)
                put("marginalia", item.entry.marginalia)
                put("createdAt", item.entry.createdAt)
                if (item.entry.deletedAt != null) put("deletedAt", item.entry.deletedAt)
                put("tagIds", tagIds)
            })
        }
        root.put("commonplace", cpArr)

        root.toString(2)
    }

    suspend fun buildMarkdownExport(db: LocusDatabase): String = withContext(Dispatchers.IO) {
        val categories = db.categoryDao().getAllSnapshot().associateBy { it.id }
        val tasks = db.taskDao().getAllSnapshot()
        val ideas = db.ideaDao().getAllSnapshot()
        val commonplace = db.commonplaceDao().getAllWithTagsSnapshot()
        val dateStr = LocalDate.now().format(DateTimeFormatter.ISO_LOCAL_DATE)

        buildString {
            appendLine("# Locus Export")
            appendLine("_Exported ${dateStr}_")
            appendLine()
            appendLine("## Tasks")
            tasks.forEach { t ->
                val catName = t.categoryId?.let { categories[it]?.name } ?: "General"
                val box = if (t.completed) "x" else " "
                val due = t.dueDateEpochDay?.let { " · ${LocalDate.ofEpochDay(it)}" } ?: ""
                val rec = if (t.recurrence != RecurrenceRule.NONE) " · ${formatRecurrenceLabel(t.recurrence, t.recurrenceInterval)}" else ""
                appendLine("- [$box] ${t.title} _(${catName}${due}${rec})_")
                if (t.notes.isNotBlank()) appendLine("  - ${t.notes.replace("\n", " ")}")
            }
            appendLine()
            appendLine("## Ideas")
            ideas.filter { !it.archived && it.deletedAt == null }.forEach { i ->
                val catName = i.categoryId?.let { categories[it]?.name } ?: "Inbox"
                val ts = DateTimeFormatter.ofPattern("MMM d, yyyy").withZone(ZoneId.systemDefault())
                    .format(Instant.ofEpochMilli(i.createdAt))
                appendLine("- **$catName** ($ts): ${i.text.replace("\n", " ")}")
            }
            appendLine()
            appendLine("## Commonplace Book")
            commonplace.filter { it.entry.deletedAt == null }.forEach { item ->
                item.entry.text.lines().forEach { line -> appendLine("> $line") }
                val src = if (item.entry.source.isNotBlank()) ", ${item.entry.source}" else ""
                appendLine("> — *${item.entry.author}$src*")
                if (item.tags.isNotEmpty()) {
                    appendLine("\n_Themes:_ ${item.tags.joinToString(", ") { it.name }}")
                }
                if (item.entry.marginalia.isNotBlank()) {
                    appendLine("\n_Why this mattered:_ ${item.entry.marginalia}")
                }
                appendLine("\n---\n")
            }
        }
    }

    suspend fun writeBackupToFolder(context: Context, folderUri: Uri, db: LocusDatabase): Boolean = withContext(Dispatchers.IO) {
        val tree = DocumentFile.fromTreeUri(context, folderUri) ?: return@withContext false
        if (!tree.canWrite()) return@withContext false

        val json = buildJsonBackup(db)
        val md = buildMarkdownExport(db)

        writeFileInTree(context, tree, "locus-backup.json", "application/json", json) &&
            writeFileInTree(context, tree, "locus-export.md", "text/markdown", md)
    }

    private fun writeFileInTree(
        context: Context,
        tree: DocumentFile,
        fileName: String,
        mime: String,
        content: String
    ): Boolean {
        val existing = tree.findFile(fileName)
        val target = existing ?: tree.createFile(mime, fileName) ?: return false
        context.contentResolver.openOutputStream(target.uri, "wt")?.use { out ->
            out.write(content.toByteArray(Charsets.UTF_8))
        } ?: return false
        return true
    }

    suspend fun restoreFromJson(db: LocusDatabase, jsonText: String): Int = withContext(Dispatchers.IO) {
        val root = JSONObject(jsonText)
        var restoredCount = 0

        db.withTransaction {
            val catIdMap = mutableMapOf<Long, Long>()
            val existingCats = db.categoryDao().getAllSnapshot()

            val catArr = root.optJSONArray("categories") ?: JSONArray()
            for (i in 0 until catArr.length()) {
                val obj = catArr.getJSONObject(i)
                val oldId = obj.optLong("id", -1L)
                val module = runCatching { AppModule.valueOf(obj.getString("module")) }.getOrDefault(AppModule.TASKS)
                val name = obj.getString("name")
                val match = existingCats.find { it.module == module && it.name.equals(name, ignoreCase = true) }
                val newId = match?.id ?: db.categoryDao().insert(
                    CategoryEntity(
                        module = module,
                        name = name,
                        colorHex = obj.optString("colorHex", "#5A7D6C"),
                        shoppingMode = obj.optBoolean("shoppingMode", false),
                        sortOrder = obj.optInt("sortOrder", i)
                    )
                )
                if (oldId != -1L) catIdMap[oldId] = newId
            }

            val taskArr = root.optJSONArray("tasks") ?: JSONArray()
            for (i in 0 until taskArr.length()) {
                val obj = taskArr.getJSONObject(i)
                val oldCat = if (obj.has("categoryId") && !obj.isNull("categoryId")) obj.getLong("categoryId") else null
                val due = if (obj.has("dueDateEpochDay") && !obj.isNull("dueDateEpochDay")) obj.getLong("dueDateEpochDay") else null
                val rec = runCatching { RecurrenceRule.valueOf(obj.optString("recurrence", "NONE")) }
                    .getOrDefault(RecurrenceRule.NONE)
                val recInterval = obj.optInt("recurrenceInterval", 1).coerceAtLeast(1)
                db.taskDao().upsert(
                    TaskEntity(
                        title = obj.getString("title"),
                        categoryId = oldCat?.let { catIdMap[it] },
                        dueDateEpochDay = due,
                        recurrence = rec,
                        recurrenceInterval = recInterval,
                        completed = obj.optBoolean("completed", false),
                        notes = obj.optString("notes", ""),
                        createdAt = obj.optLong("createdAt", System.currentTimeMillis())
                    )
                )
                restoredCount++
            }

            val ideaArr = root.optJSONArray("ideas") ?: JSONArray()
            for (i in 0 until ideaArr.length()) {
                val obj = ideaArr.getJSONObject(i)
                val oldCat = if (obj.has("categoryId") && !obj.isNull("categoryId")) obj.getLong("categoryId") else null
                db.ideaDao().upsert(
                    IdeaEntity(
                        text = obj.getString("text"),
                        categoryId = oldCat?.let { catIdMap[it] },
                        audioFilePath = if (obj.has("audioFilePath") && !obj.isNull("audioFilePath")) obj.getString("audioFilePath") else null,
                        audioDurationSec = if (obj.has("audioDurationSec") && !obj.isNull("audioDurationSec")) obj.getInt("audioDurationSec") else null,
                        transcriptionStatus = runCatching {
                            TranscriptionStatus.valueOf(obj.optString("transcriptionStatus", "NONE"))
                        }.getOrDefault(TranscriptionStatus.NONE),
                        archived = obj.optBoolean("archived", false),
                        createdAt = obj.optLong("createdAt", System.currentTimeMillis()),
                        deletedAt = if (obj.has("deletedAt") && !obj.isNull("deletedAt")) obj.getLong("deletedAt") else null
                    )
                )
                restoredCount++
            }

            val cpArr = root.optJSONArray("commonplace") ?: JSONArray()
            for (i in 0 until cpArr.length()) {
                val obj = cpArr.getJSONObject(i)
                val tagIdsJson = obj.optJSONArray("tagIds") ?: JSONArray()
                val mappedTags = mutableListOf<Long>()
                for (j in 0 until tagIdsJson.length()) {
                    catIdMap[tagIdsJson.getLong(j)]?.let { mappedTags.add(it) }
                }
                db.commonplaceDao().saveEntryWithTags(
                    CommonplaceEntryEntity(
                        text = obj.getString("text"),
                        isPoem = obj.optBoolean("isPoem", false),
                        author = obj.optString("author", "Unknown"),
                        source = obj.optString("source", ""),
                        marginalia = obj.optString("marginalia", ""),
                        createdAt = obj.optLong("createdAt", System.currentTimeMillis()),
                        deletedAt = if (obj.has("deletedAt") && !obj.isNull("deletedAt")) obj.getLong("deletedAt") else null
                    ),
                    mappedTags
                )
                restoredCount++
            }
        }
        restoredCount
    }

    fun syncWeeklySchedule(context: Context, enabled: Boolean) {
        val wm = WorkManager.getInstance(context)
        if (enabled) {
            val req = PeriodicWorkRequestBuilder<WeeklyBackupWorker>(7, TimeUnit.DAYS).build()
            wm.enqueueUniquePeriodicWork(WORK_NAME, ExistingPeriodicWorkPolicy.UPDATE, req)
        } else {
            wm.cancelUniqueWork(WORK_NAME)
        }
    }
}

class WeeklyBackupWorker(
    appContext: Context,
    params: WorkerParameters
) : CoroutineWorker(appContext, params) {
    override suspend fun doWork(): Result {
        val prefs = LocusPreferences(applicationContext)
        val userPrefs = prefs.userPrefs.first()
        val uriStr = userPrefs.backupFolderUri ?: return Result.success()
        val db = LocusDatabase.getInstance(applicationContext)
        val ok = BackupManager.writeBackupToFolder(applicationContext, Uri.parse(uriStr), db)
        if (ok) {
            prefs.setLastBackupEpochMs(System.currentTimeMillis())
            return Result.success()
        }
        return Result.retry()
    }
}
"""

# ==============================================================================
# 4C. VOICE RECORDING (16 kHz MONO WAV) & OFFLINE WHISPER (SHERPA-ONNX)
# ==============================================================================

FILES["app/src/main/java/com/locus/app/audio/WavAudioRecorder.kt"] = r"""package com.locus.app.audio

import android.annotation.SuppressLint
import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.io.File
import java.io.FileOutputStream
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.abs

/**
 * Records 16 kHz, 16-bit mono PCM WAV directly so Whisper can transcribe it
 * with zero format conversion.
 */
class WavAudioRecorder(private val context: Context) {
    private val sampleRate = 16000
    private var audioRecord: AudioRecord? = null
    private var recordingThread: Thread? = null
    @Volatile private var isRecording = false
    private var outputFile: File? = null
    private var startTimeMs: Long = 0L

    private val _amplitude = MutableStateFlow(0.15f)
    val amplitude: StateFlow<Float> = _amplitude

    @SuppressLint("MissingPermission")
    fun start(): Boolean {
        val dir = File(context.filesDir, "voice_memos").apply { mkdirs() }
        val file = File(dir, "idea_${System.currentTimeMillis()}.wav")
        outputFile = file

        val minBuf = AudioRecord.getMinBufferSize(
            sampleRate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT
        ).coerceAtLeast(4096)

        val recorder = AudioRecord(
            MediaRecorder.AudioSource.MIC,
            sampleRate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            minBuf * 2
        )
        if (recorder.state != AudioRecord.STATE_INITIALIZED) {
            recorder.release()
            return false
        }

        audioRecord = recorder
        isRecording = true
        startTimeMs = System.currentTimeMillis()
        recorder.startRecording()

        recordingThread = Thread {
            FileOutputStream(file).use { fos ->
                fos.write(ByteArray(44)) // placeholder WAV header
                val pcmBuffer = ShortArray(minBuf / 2)
                val byteBuffer = ByteArray(pcmBuffer.size * 2)
                var totalBytes = 0L

                while (isRecording) {
                    val read = recorder.read(pcmBuffer, 0, pcmBuffer.size)
                    if (read > 0) {
                        var peak = 0
                        for (i in 0 until read) {
                            val s = pcmBuffer[i]
                            val a = abs(s.toInt())
                            if (a > peak) peak = a
                            byteBuffer[i * 2] = (s.toInt() and 0xFF).toByte()
                            byteBuffer[i * 2 + 1] = ((s.toInt() shr 8) and 0xFF).toByte()
                        }
                        _amplitude.value = (peak / 18000f).coerceIn(0.12f, 1.0f)
                        fos.write(byteBuffer, 0, read * 2)
                        totalBytes += read * 2
                    }
                }
                fos.flush()
                writeWavHeader(file, totalBytes, sampleRate)
            }
        }.apply { start() }

        return true
    }

    fun stopAndSave(): Pair<String, Int>? {
        if (!isRecording) return null
        isRecording = false
        runCatching {
            audioRecord?.stop()
            recordingThread?.join(1500)
            audioRecord?.release()
        }
        audioRecord = null
        recordingThread = null

        val file = outputFile ?: return null
        val durationSec = ((System.currentTimeMillis() - startTimeMs) / 1000L).toInt().coerceAtLeast(1)
        return "voice_memos/${file.name}" to durationSec
    }

    fun cancel() {
        isRecording = false
        runCatching {
            audioRecord?.stop()
            recordingThread?.join(1000)
            audioRecord?.release()
        }
        audioRecord = null
        recordingThread = null
        outputFile?.delete()
        outputFile = null
    }

    private fun writeWavHeader(file: File, totalAudioLen: Long, sampleRate: Int) {
        val totalDataLen = totalAudioLen + 36
        val byteRate = sampleRate * 2L
        val header = ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN).apply {
            put("RIFF".toByteArray(Charsets.US_ASCII))
            putInt(totalDataLen.toInt())
            put("WAVE".toByteArray(Charsets.US_ASCII))
            put("fmt ".toByteArray(Charsets.US_ASCII))
            putInt(16)
            putShort(1)
            putShort(1)
            putInt(sampleRate)
            putInt(byteRate.toInt())
            putShort(2)
            putShort(16)
            put("data".toByteArray(Charsets.US_ASCII))
            putInt(totalAudioLen.toInt())
        }.array()

        RandomAccessFile(file, "rw").use { raf ->
            raf.seek(0)
            raf.write(header)
        }
    }
}
"""

FILES["app/src/main/java/com/locus/app/audio/WhisperEngine.kt"] = r"""package com.locus.app.audio

import android.content.Context
import com.k2fsa.sherpa.onnx.OfflineModelConfig
import com.k2fsa.sherpa.onnx.OfflineRecognizer
import com.k2fsa.sherpa.onnx.OfflineRecognizerConfig
import com.k2fsa.sherpa.onnx.OfflineWhisperModelConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.nio.ByteBuffer
import java.nio.ByteOrder

object WhisperEngine {
    private const val BASE_URL = "https://huggingface.co/csukuangfj/sherpa-onnx-whisper-small.en/resolve/main"
    private val MODEL_FILES = listOf(
        "small.en-encoder.int8.onnx",
        "small.en-decoder.int8.onnx",
        "small.en-tokens.txt"
    )

    private fun modelDir(context: Context): File = File(context.filesDir, "whisper_small_en")

    fun isModelReady(context: Context): Boolean {
        val dir = modelDir(context)
        return MODEL_FILES.all { File(dir, it).let { f -> f.exists() && f.length() > 100 } }
    }

    fun deleteModel(context: Context) {
        modelDir(context).deleteRecursively()
    }

    suspend fun downloadModel(
        context: Context,
        onProgress: (Float, String) -> Unit
    ): Result<Unit> = withContext(Dispatchers.IO) {
        runCatching {
            val dir = modelDir(context).apply { mkdirs() }
            MODEL_FILES.forEachIndexed { idx, fileName ->
                val target = File(dir, fileName)
                val tmp = File(dir, "$fileName.part")
                val conn = (URL("$BASE_URL/$fileName").openConnection() as HttpURLConnection).apply {
                    instanceFollowRedirects = true
                    connectTimeout = 20_000
                    readTimeout = 60_000
                }
                val total = conn.contentLengthLong.coerceAtLeast(1L)
                var downloaded = 0L
                conn.inputStream.use { input ->
                    FileOutputStream(tmp).use { output ->
                        val buf = ByteArray(16 * 1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n <= 0) break
                            output.write(buf, 0, n)
                            downloaded += n
                            val fileFrac = (downloaded.toFloat() / total.toFloat()).coerceIn(0f, 1f)
                            val overall = ((idx + fileFrac) / MODEL_FILES.size.toFloat()).coerceIn(0f, 1f)
                            onProgress(overall, "Downloading $fileName (${(fileFrac * 100).toInt()}%)…")
                        }
                    }
                }
                conn.disconnect()
                if (target.exists()) target.delete()
                tmp.renameTo(target)
            }
            onProgress(1f, "Whisper small.en ready (100% offline)")
        }
    }

    suspend fun transcribeWav(context: Context, relativeWavPath: String): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            require(isModelReady(context)) { "Whisper model not installed" }
            val wavFile = File(context.filesDir, relativeWavPath)
            require(wavFile.exists()) { "Audio file missing" }

            val samples = readWav16kMono(wavFile)
            val dir = modelDir(context)
            val config = OfflineRecognizerConfig(
                modelConfig = OfflineModelConfig(
                    whisper = OfflineWhisperModelConfig(
                        encoder = File(dir, "small.en-encoder.int8.onnx").absolutePath,
                        decoder = File(dir, "small.en-decoder.int8.onnx").absolutePath,
                        language = "en",
                        task = "transcribe"
                    ),
                    tokens = File(dir, "small.en-tokens.txt").absolutePath,
                    numThreads = 2,
                    provider = "cpu"
                )
            )
            val recognizer = OfflineRecognizer(assetManager = null, config = config)
            try {
                val stream = recognizer.createStream()
                try {
                    stream.acceptWaveform(samples, sampleRate = 16000)
                    recognizer.decode(stream)
                    recognizer.getResult(stream).text.trim()
                } finally {
                    stream.release()
                }
            } finally {
                recognizer.release()
            }
        }
    }

    private fun readWav16kMono(file: File): FloatArray {
        val bytes = file.readBytes()
        if (bytes.size <= 44) return FloatArray(0)
        val count = (bytes.size - 44) / 2
        val bb = ByteBuffer.wrap(bytes, 44, count * 2).order(ByteOrder.LITTLE_ENDIAN)
        return FloatArray(count) { bb.short / 32768.0f }
    }
}
"""

# ==============================================================================
# 4D. OFFLINE ML KIT OCR HELPER (COMMONPLACE)
# ==============================================================================

FILES["app/src/main/java/com/locus/app/ocr/OcrHelper.kt"] = r"""package com.locus.app.ocr

import android.content.Context
import android.net.Uri
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlin.coroutines.resume

data class OcrBlock(
    val id: Int,
    val proseText: String,
    val linePreservedText: String
)

object OcrHelper {
    suspend fun recognizeFromUri(context: Context, uri: Uri): List<OcrBlock> =
        suspendCancellableCoroutine { cont ->
            val image = runCatching { InputImage.fromFilePath(context, uri) }.getOrNull()
            if (image == null) {
                cont.resume(emptyList())
                return@suspendCancellableCoroutine
            }
            val recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
            recognizer.process(image)
                .addOnSuccessListener { visionText ->
                    val blocks = visionText.textBlocks.mapIndexedNotNull { idx, block ->
                        val lines = block.lines.map { it.text.trim() }.filter { it.isNotBlank() }
                        if (lines.isEmpty()) null
                        else OcrBlock(
                            id = idx,
                            proseText = lines.joinToString(" "),
                            linePreservedText = lines.joinToString("\n")
                        )
                    }
                    recognizer.close()
                    if (cont.isActive) cont.resume(blocks)
                }
                .addOnFailureListener {
                    recognizer.close()
                    if (cont.isActive) cont.resume(emptyList())
                }
        }
}
"""

# ==============================================================================
# 5. WARM MINIMALIST THEME & CURATED PALETTE
# ==============================================================================

FILES["app/src/main/java/com/locus/app/ui/theme/LocusTheme.kt"] = r"""package com.locus.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import com.locus.app.data.local.AppModule

data class LocusColors(
    val bgApp: Color,
    val bgSurface: Color,
    val bgSurfaceAlt: Color,
    val border: Color,
    val textPrimary: Color,
    val textSecondary: Color,
    val textMuted: Color,
    val accentTasks: Color,
    val accentIdeas: Color,
    val accentCommonplace: Color,
    val danger: Color,
    val isDark: Boolean
) {
    fun accentFor(module: AppModule): Color = when (module) {
        AppModule.TASKS -> accentTasks
        AppModule.IDEAS -> accentIdeas
        AppModule.COMMONPLACE -> accentCommonplace
    }
}

val LightLocusColors = LocusColors(
    bgApp = Color(0xFFFAF9F6),
    bgSurface = Color(0xFFFFFFFF),
    bgSurfaceAlt = Color(0xFFF3F1EC),
    border = Color(0xFFE5E1D8),
    textPrimary = Color(0xFF1F1E1C),
    textSecondary = Color(0xFF6B6863),
    textMuted = Color(0xFF9A968E),
    accentTasks = Color(0xFF5A7D6C),
    accentIdeas = Color(0xFFC88A36),
    accentCommonplace = Color(0xFFB55D4C),
    danger = Color(0xFFB84A39),
    isDark = false
)

val DarkLocusColors = LocusColors(
    bgApp = Color(0xFF141413),
    bgSurface = Color(0xFF1E1D1B),
    bgSurfaceAlt = Color(0xFF272522),
    border = Color(0xFF2E2D2A),
    textPrimary = Color(0xFFEAE7E1),
    textSecondary = Color(0xFF9C9890),
    textMuted = Color(0xFF6E6A63),
    accentTasks = Color(0xFF6EA37D),
    accentIdeas = Color(0xFFD9A04C),
    accentCommonplace = Color(0xFFCF7B68),
    danger = Color(0xFFE07060),
    isDark = true
)

val CuratedPalette = listOf(
    "Sage" to "#4A7C59",
    "Slate" to "#5A738E",
    "Ochre" to "#B87D2B",
    "Terracotta" to "#A85542",
    "Plum" to "#7C5873",
    "Olive" to "#6E7F4F",
    "Clay" to "#9E7462",
    "Charcoal" to "#575550"
)

fun parseHexColor(hex: String, fallback: Color = Color(0xFF5A7D6C)): Color {
    return runCatching { Color(android.graphics.Color.parseColor(hex)) }.getOrDefault(fallback)
}

val LocalLocusColors = staticCompositionLocalOf { LightLocusColors }
val LocalFontScale = staticCompositionLocalOf { 1.0f }

@Composable
fun LocusTheme(
    darkTheme: Boolean,
    fontScale: Float,
    content: @Composable () -> Unit
) {
    val locusColors = if (darkTheme) DarkLocusColors else LightLocusColors
    val m3Scheme = if (darkTheme) {
        darkColorScheme(
            primary = locusColors.accentTasks,
            background = locusColors.bgApp,
            surface = locusColors.bgSurface,
            onBackground = locusColors.textPrimary,
            onSurface = locusColors.textPrimary
        )
    } else {
        lightColorScheme(
            primary = locusColors.accentTasks,
            background = locusColors.bgApp,
            surface = locusColors.bgSurface,
            onBackground = locusColors.textPrimary,
            onSurface = locusColors.textPrimary
        )
    }

    CompositionLocalProvider(
        LocalLocusColors provides locusColors,
        LocalFontScale provides fontScale
    ) {
        MaterialTheme(colorScheme = m3Scheme, content = content)
    }
}

@Composable
fun LocusSwitch(
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
    accent: Color
) {
    val colors = LocalLocusColors.current
    Switch(
        checked = checked,
        onCheckedChange = onCheckedChange,
        colors = SwitchDefaults.colors(
            checkedThumbColor = Color.White,
            checkedTrackColor = accent,
            checkedBorderColor = accent,
            uncheckedThumbColor = if (colors.isDark) Color(0xFFB5B0A6) else Color(0xFF575550),
            uncheckedTrackColor = if (colors.isDark) Color(0xFF2B2926) else Color(0xFFE3DFD7),
            uncheckedBorderColor = if (colors.isDark) Color(0xFF575550) else Color(0xFF8C877E)
        )
    )
}
"""

# ==============================================================================
# 6. VIEWMODEL (ALL MODULES, AUDIO, WHISPER, BACKUPS & WIDGET REFRESH)
# ==============================================================================

FILES["app/src/main/java/com/locus/app/ui/LocusViewModel.kt"] = r"""package com.locus.app.ui

import android.app.Application
import android.content.Intent
import android.media.MediaPlayer
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.locus.app.audio.WhisperEngine
import com.locus.app.data.backup.BackupManager
import com.locus.app.data.local.*
import com.locus.app.data.preferences.FontScaleOption
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.widgets.refreshAllLocusWidgets
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.time.LocalDate

enum class UndoAction { NONE, TASK, IDEA_TRASH, COMMONPLACE_TRASH }

data class ToastEvent(
    val message: String,
    val undoAction: UndoAction = UndoAction.NONE,
    val id: Long = System.nanoTime()
)

class LocusViewModel(application: Application) : AndroidViewModel(application) {
    private val appContext = application.applicationContext
    private val db = LocusDatabase.getInstance(appContext)
    private val prefs = LocusPreferences(appContext)

    val userPrefs: StateFlow<UserPrefs> = prefs.userPrefs
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), UserPrefs())

    val allCategories: StateFlow<List<CategoryEntity>> = db.categoryDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val tasks: StateFlow<List<TaskEntity>> = db.taskDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val ideas: StateFlow<List<IdeaEntity>> = db.ideaDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val commonplace: StateFlow<List<CommonplaceEntryWithTags>> = db.commonplaceDao().observeAllWithTags()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    private val _playingIdeaId = MutableStateFlow<Long?>(null)
    val playingIdeaId: StateFlow<Long?> = _playingIdeaId.asStateFlow()

    private val _whisperReady = MutableStateFlow(WhisperEngine.isModelReady(appContext))
    val whisperReady: StateFlow<Boolean> = _whisperReady.asStateFlow()

    private val _whisperProgress = MutableStateFlow<Float?>(null)
    val whisperProgress: StateFlow<Float?> = _whisperProgress.asStateFlow()

    private val _whisperStatus = MutableStateFlow("")
    val whisperStatus: StateFlow<String> = _whisperStatus.asStateFlow()

    private val _toastEvent = MutableStateFlow<ToastEvent?>(null)
    val toastEvent: StateFlow<ToastEvent?> = _toastEvent.asStateFlow()

    private var lastToggledTaskSnapshot: TaskEntity? = null
    private var lastTrashedIdeaSnapshot: IdeaEntity? = null
    private var lastTrashedCommonplaceSnapshot: CommonplaceEntryEntity? = null
    private var mediaPlayer: MediaPlayer? = null

    fun clearToast() {
        _toastEvent.value = null
    }

    private fun showToast(msg: String, undoAction: UndoAction = UndoAction.NONE) {
        _toastEvent.value = ToastEvent(message = msg, undoAction = undoAction)
    }

    private fun refreshWidgets() {
        viewModelScope.launch {
            runCatching { refreshAllLocusWidgets(appContext) }
        }
    }

    // ---- Preferences ----
    fun setDarkMode(enabled: Boolean) = viewModelScope.launch {
        prefs.setDarkMode(enabled)
        refreshWidgets()
    }

    fun setFontScale(option: FontScaleOption) = viewModelScope.launch {
        prefs.setFontScale(option)
    }

    fun cycleFontScale() = viewModelScope.launch {
        val next = userPrefs.value.fontScale.next()
        prefs.setFontScale(next)
        showToast("Text size: ${next.fullLabel}")
    }

    // ---- Categories ----
    fun addCategory(module: AppModule, name: String, colorHex: String, shoppingMode: Boolean) = viewModelScope.launch {
        val existing = allCategories.value.filter { it.module == module }
        val nextOrder = (existing.maxOfOrNull { it.sortOrder } ?: -1) + 1
        db.categoryDao().insert(
            CategoryEntity(
                module = module,
                name = name.trim(),
                colorHex = colorHex,
                shoppingMode = if (module == AppModule.TASKS) shoppingMode else false,
                sortOrder = nextOrder
            )
        )
        refreshWidgets()
        showToast("Added \"${name.trim()}\"")
    }

    fun updateCategory(cat: CategoryEntity) = viewModelScope.launch {
        db.categoryDao().update(cat)
        refreshWidgets()
    }

    fun moveCategory(cat: CategoryEntity, delta: Int) = viewModelScope.launch {
        val list = allCategories.value.filter { it.module == cat.module }.toMutableList()
        val idx = list.indexOfFirst { it.id == cat.id }
        val targetIdx = idx + delta
        if (idx == -1 || targetIdx !in list.indices) return@launch
        val moved = list.removeAt(idx)
        list.add(targetIdx, moved)
        list.forEachIndexed { order, item ->
            db.categoryDao().update(item.copy(sortOrder = order))
        }
        refreshWidgets()
    }

    fun deleteCategory(cat: CategoryEntity) = viewModelScope.launch {
        db.categoryDao().delete(cat)
        refreshWidgets()
    }

    // ---- Tasks ----
    fun saveTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().upsert(task.copy(title = task.title.trim(), notes = task.notes.trim()))
        refreshWidgets()
    }

    fun toggleTask(task: TaskEntity) = viewModelScope.launch {
        val checkingOff = !task.completed
        if (checkingOff) {
            lastToggledTaskSnapshot = task
        } else {
            lastToggledTaskSnapshot = null
        }
        db.taskDao().toggleTaskCompletion(task)
        refreshWidgets()
        if (checkingOff) {
            val msg = if (task.recurrence != RecurrenceRule.NONE) {
                "Recurring task advanced"
            } else {
                "Task completed"
            }
            showToast(msg, undoAction = UndoAction.TASK)
        } else {
            showToast("Task restored")
        }
    }

    fun performUndo(action: UndoAction) = viewModelScope.launch {
        when (action) {
            UndoAction.TASK -> {
                val prev = lastToggledTaskSnapshot ?: return@launch
                lastToggledTaskSnapshot = null
                db.taskDao().upsert(prev)
                refreshWidgets()
                showToast("Task restored")
            }
            UndoAction.IDEA_TRASH -> {
                val prev = lastTrashedIdeaSnapshot ?: return@launch
                lastTrashedIdeaSnapshot = null
                db.ideaDao().upsert(prev.copy(deletedAt = null))
                showToast("Idea restored")
            }
            UndoAction.COMMONPLACE_TRASH -> {
                val prev = lastTrashedCommonplaceSnapshot ?: return@launch
                lastTrashedCommonplaceSnapshot = null
                db.commonplaceDao().upsertEntry(prev.copy(deletedAt = null))
                refreshWidgets()
                showToast("Passage restored")
            }
            UndoAction.NONE -> Unit
        }
    }

    fun clearPendingUndo(action: UndoAction) {
        when (action) {
            UndoAction.TASK -> lastToggledTaskSnapshot = null
            UndoAction.IDEA_TRASH -> lastTrashedIdeaSnapshot = null
            UndoAction.COMMONPLACE_TRASH -> lastTrashedCommonplaceSnapshot = null
            UndoAction.NONE -> Unit
        }
    }

    fun deleteTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().delete(task)
        refreshWidgets()
    }

    fun uncheckCompleted(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().uncheckCompleted(categoryId)
        refreshWidgets()
        showToast("Items unchecked for next trip")
    }

    fun clearCompleted(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().clearCompleted(categoryId)
        refreshWidgets()
        showToast("Completed items cleared")
    }

    // ---- Ideas & Voice Memos ----
    fun saveIdea(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().upsert(idea.copy(text = idea.text.trim()))
    }

    fun trashIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (_playingIdeaId.value == idea.id) stopAudio()
        lastTrashedIdeaSnapshot = idea
        db.ideaDao().upsert(idea.copy(deletedAt = System.currentTimeMillis()))
        showToast("Idea moved to Trash", undoAction = UndoAction.IDEA_TRASH)
    }

    fun restoreIdeaFromTrash(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().upsert(idea.copy(deletedAt = null))
        showToast("Idea restored")
    }

    fun permanentlyDeleteIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (_playingIdeaId.value == idea.id) stopAudio()
        idea.audioFilePath?.let { File(appContext.filesDir, it).delete() }
        db.ideaDao().delete(idea)
        showToast("Idea permanently deleted")
    }

    fun toggleArchiveIdea(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().upsert(idea.copy(archived = !idea.archived))
        showToast(if (!idea.archived) "Idea archived" else "Idea restored")
    }

    fun promoteIdeaToTask(idea: IdeaEntity) = viewModelScope.launch {
        val firstTaskCat = allCategories.value.firstOrNull { it.module == AppModule.TASKS }?.id
        val firstLine = idea.text.lines().firstOrNull()?.take(80)?.ifBlank { "New Task" } ?: "New Task"
        db.taskDao().upsert(
            TaskEntity(
                title = firstLine,
                categoryId = firstTaskCat,
                dueDateEpochDay = LocalDate.now().toEpochDay(),
                notes = idea.text
            )
        )
        refreshWidgets()
        showToast("Promoted to Tasks")
    }

    fun saveVoiceIdea(relativePath: String, durationSec: Int, categoryId: Long?, quickNote: String) = viewModelScope.launch {
        val ready = WhisperEngine.isModelReady(appContext)
        val initialText = when {
            quickNote.isNotBlank() -> quickNote.trim()
            ready -> "Transcribing voice memo offline…"
            else -> "Voice memo (${durationSec}s) — install Whisper in Settings to transcribe offline."
        }
        val status = if (ready) TranscriptionStatus.PENDING else TranscriptionStatus.NONE
        val id = db.ideaDao().upsert(
            IdeaEntity(
                text = initialText,
                categoryId = categoryId,
                audioFilePath = relativePath,
                audioDurationSec = durationSec,
                transcriptionStatus = status
            )
        )
        if (ready) {
            transcribeIdeaById(id, relativePath, quickNote.trim())
        } else {
            showToast("Voice memo saved")
        }
    }

    fun transcribeIdea(idea: IdeaEntity) = viewModelScope.launch {
        val path = idea.audioFilePath ?: return@launch
        db.ideaDao().upsert(idea.copy(transcriptionStatus = TranscriptionStatus.PENDING))
        transcribeIdeaById(idea.id, path, "")
    }

    private fun transcribeIdeaById(ideaId: Long, relativePath: String, prefixNote: String) = viewModelScope.launch {
        val result = WhisperEngine.transcribeWav(appContext, relativePath)
        val current = db.ideaDao().getAllSnapshot().find { it.id == ideaId } ?: return@launch
        result.onSuccess { transcript ->
            val combined = when {
                transcript.isBlank() -> current.text
                prefixNote.isNotBlank() -> "$prefixNote\n\n$transcript"
                else -> transcript
            }
            db.ideaDao().upsert(current.copy(text = combined, transcriptionStatus = TranscriptionStatus.DONE))
            showToast("Offline transcription complete")
        }.onFailure { err ->
            db.ideaDao().upsert(current.copy(transcriptionStatus = TranscriptionStatus.FAILED))
            showToast("Transcription failed: ${err.message ?: "unknown error"}")
        }
    }

    fun togglePlayIdeaAudio(idea: IdeaEntity) {
        val path = idea.audioFilePath ?: return
        if (_playingIdeaId.value == idea.id) {
            stopAudio()
            return
        }
        stopAudio()
        val file = File(appContext.filesDir, path)
        if (!file.exists()) {
            showToast("Audio file not found")
            return
        }
        runCatching {
            val mp = MediaPlayer().apply {
                setDataSource(file.absolutePath)
                prepare()
                setOnCompletionListener { stopAudio() }
                start()
            }
            mediaPlayer = mp
            _playingIdeaId.value = idea.id
        }.onFailure {
            showToast("Could not play audio")
        }
    }

    fun rewindPlaying10s() {
        mediaPlayer?.let { mp ->
            runCatching { mp.seekTo((mp.currentPosition - 10_000).coerceAtLeast(0)) }
        }
    }

    fun deleteIdeaAudio(idea: IdeaEntity) = viewModelScope.launch {
        if (_playingIdeaId.value == idea.id) stopAudio()
        idea.audioFilePath?.let { File(appContext.filesDir, it).delete() }
        db.ideaDao().upsert(idea.copy(audioFilePath = null, audioDurationSec = null, transcriptionStatus = TranscriptionStatus.NONE))
        showToast("Audio deleted, text kept")
    }

    private fun stopAudio() {
        runCatching {
            mediaPlayer?.stop()
            mediaPlayer?.release()
        }
        mediaPlayer = null
        _playingIdeaId.value = null
    }

    // ---- Whisper Model ----
    fun downloadWhisperModel() = viewModelScope.launch {
        if (_whisperProgress.value != null) return@launch
        _whisperProgress.value = 0.01f
        val res = WhisperEngine.downloadModel(appContext) { prog, status ->
            _whisperProgress.value = prog
            _whisperStatus.value = status
        }
        _whisperProgress.value = null
        _whisperReady.value = WhisperEngine.isModelReady(appContext)
        res.onSuccess {
            showToast("Whisper small.en installed")
        }.onFailure { err ->
            _whisperStatus.value = "Download failed: ${err.message}"
            showToast("Whisper download failed")
        }
    }

    fun deleteWhisperModel() = viewModelScope.launch {
        withContext(Dispatchers.IO) { WhisperEngine.deleteModel(appContext) }
        _whisperReady.value = false
        _whisperStatus.value = ""
        showToast("Whisper model removed")
    }

    // ---- Commonplace ----
    fun saveCommonplace(entry: CommonplaceEntryEntity, tagIds: List<Long>) = viewModelScope.launch {
        db.commonplaceDao().saveEntryWithTags(
            entry.copy(
                author = entry.author.trim().ifBlank { "Unknown" },
                source = entry.source.trim(),
                marginalia = entry.marginalia.trim()
            ),
            tagIds
        )
        refreshWidgets()
    }

    fun trashCommonplace(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        lastTrashedCommonplaceSnapshot = entry
        db.commonplaceDao().upsertEntry(entry.copy(deletedAt = System.currentTimeMillis()))
        refreshWidgets()
        showToast("Passage moved to Trash", undoAction = UndoAction.COMMONPLACE_TRASH)
    }

    fun restoreCommonplaceFromTrash(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        db.commonplaceDao().upsertEntry(entry.copy(deletedAt = null))
        refreshWidgets()
        showToast("Passage restored")
    }

    fun permanentlyDeleteCommonplace(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        db.commonplaceDao().deleteEntry(entry)
        refreshWidgets()
        showToast("Passage permanently deleted")
    }

    fun emptyTrash() = viewModelScope.launch {
        val trashedIdeas = ideas.value.filter { it.deletedAt != null }
        trashedIdeas.forEach { idea ->
            if (_playingIdeaId.value == idea.id) stopAudio()
            idea.audioFilePath?.let { File(appContext.filesDir, it).delete() }
            db.ideaDao().delete(idea)
        }
        val trashedCp = commonplace.value.filter { it.entry.deletedAt != null }
        trashedCp.forEach { db.commonplaceDao().deleteEntry(it.entry) }
        refreshWidgets()
        showToast("Trash emptied")
    }

    // ---- Backups & Restore ----
    fun setBackupFolder(uri: Uri?) = viewModelScope.launch {
        if (uri == null) return@launch
        runCatching {
            appContext.contentResolver.takePersistableUriPermission(
                uri,
                Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
            )
        }
        prefs.setBackupFolderUri(uri.toString())
        showToast("Auto-backup folder saved")
    }

    fun setWeeklyAutoBackup(enabled: Boolean) = viewModelScope.launch {
        prefs.setWeeklyAutoBackup(enabled)
        BackupManager.syncWeeklySchedule(appContext, enabled)
        showToast(if (enabled) "Weekly auto-backup enabled" else "Weekly auto-backup paused")
    }

    fun backupToFolderNow() = viewModelScope.launch {
        val uriStr = userPrefs.value.backupFolderUri ?: return@launch
        val ok = BackupManager.writeBackupToFolder(appContext, Uri.parse(uriStr), db)
        if (ok) {
            prefs.setLastBackupEpochMs(System.currentTimeMillis())
            showToast("Backed up JSON & Markdown")
        } else {
            showToast("Backup failed — re-select folder")
        }
    }

    fun exportJsonToUri(uri: Uri?) = viewModelScope.launch {
        if (uri == null) return@launch
        val json = BackupManager.buildJsonBackup(db)
        withContext(Dispatchers.IO) {
            appContext.contentResolver.openOutputStream(uri)?.use { it.write(json.toByteArray()) }
        }
        prefs.setLastBackupEpochMs(System.currentTimeMillis())
        showToast("Exported locus-backup.json")
    }

    fun exportMarkdownToUri(uri: Uri?) = viewModelScope.launch {
        if (uri == null) return@launch
        val md = BackupManager.buildMarkdownExport(db)
        withContext(Dispatchers.IO) {
            appContext.contentResolver.openOutputStream(uri)?.use { it.write(md.toByteArray()) }
        }
        prefs.setLastBackupEpochMs(System.currentTimeMillis())
        showToast("Exported locus-export.md")
    }

    fun restoreJsonFromUri(uri: Uri?) = viewModelScope.launch {
        if (uri == null) return@launch
        val res = runCatching {
            val text = withContext(Dispatchers.IO) {
                appContext.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() } ?: ""
            }
            BackupManager.restoreFromJson(db, text)
        }
        res.onSuccess { count ->
            refreshWidgets()
            showToast("Restored $count items")
        }.onFailure {
            showToast("Could not restore backup file")
        }
    }

    override fun onCleared() {
        super.onCleared()
        stopAudio()
    }
}
"""

# ==============================================================================
# 7. MAIN COMPOSE UI (TASKS, IDEAS, COMMONPLACE, SEARCH & SETTINGS)
# ==============================================================================

FILES["app/src/main/java/com/locus/app/ui/LocusApp.kt"] = r"""package com.locus.app.ui

import android.Manifest
import android.content.pm.PackageManager
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.locus.app.audio.WavAudioRecorder
import com.locus.app.data.local.*
import com.locus.app.data.preferences.FontScaleOption
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.ocr.OcrBlock
import com.locus.app.ocr.OcrHelper
import com.locus.app.ui.theme.*
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.io.File
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

data class WidgetLaunchAction(
    val type: String,
    val categoryId: Long = -1L,
    val commonplaceId: Long = -1L,
    val nonce: Long = 0L
)

private fun formatSeconds(sec: Int?): String {
    val s = (sec ?: 0).coerceAtLeast(0)
    return "%d:%02d".format(s / 60, s % 60)
}

private fun formatTimestamp(epochMs: Long): String {
    val date = Instant.ofEpochMilli(epochMs).atZone(ZoneId.systemDefault()).toLocalDate()
    val today = LocalDate.now()
    return when {
        date.isEqual(today) -> DateTimeFormatter.ofPattern("h:mm a").withZone(ZoneId.systemDefault())
            .format(Instant.ofEpochMilli(epochMs))
        date.isEqual(today.minusDays(1)) -> "Yesterday"
        else -> date.format(DateTimeFormatter.ofPattern("MMM d"))
    }
}

private fun formatDueDate(epochDay: Long?): Pair<String, Boolean>? {
    if (epochDay == null) return null
    val date = LocalDate.ofEpochDay(epochDay)
    val today = LocalDate.now()
    return when {
        date.isEqual(today) -> "Today" to false
        date.isEqual(today.plusDays(1)) -> "Tomorrow" to false
        date.isEqual(today.minusDays(1)) -> "Yesterday" to true
        date.isBefore(today) -> date.format(DateTimeFormatter.ofPattern("MMM d")) to true
        else -> date.format(DateTimeFormatter.ofPattern("MMM d")) to false
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun LocusApp(
    viewModel: LocusViewModel,
    sharedText: String? = null,
    onConsumeSharedText: () -> Unit = {},
    widgetAction: WidgetLaunchAction? = null,
    onConsumeWidgetAction: () -> Unit = {}
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    val userPrefs by viewModel.userPrefs.collectAsStateWithLifecycle()
    val allCategories by viewModel.allCategories.collectAsStateWithLifecycle()
    val tasks by viewModel.tasks.collectAsStateWithLifecycle()
    val ideas by viewModel.ideas.collectAsStateWithLifecycle()
    val commonplace by viewModel.commonplace.collectAsStateWithLifecycle()
    val playingIdeaId by viewModel.playingIdeaId.collectAsStateWithLifecycle()
    val whisperReady by viewModel.whisperReady.collectAsStateWithLifecycle()
    val whisperProgress by viewModel.whisperProgress.collectAsStateWithLifecycle()
    val whisperStatus by viewModel.whisperStatus.collectAsStateWithLifecycle()
    val toastEvent by viewModel.toastEvent.collectAsStateWithLifecycle()

    var currentTab by remember { mutableStateOf(AppModule.TASKS) }
    var selectedTaskCat by remember { mutableStateOf<Long?>(null) }
    var selectedIdeaCat by remember { mutableStateOf<Long?>(null) }
    var selectedCpCat by remember { mutableStateOf<Long?>(null) }
    var showArchivedIdeas by remember { mutableStateOf(false) }

    // Overlays & Sheets
    var showSearch by remember { mutableStateOf(false) }
    var showSettings by remember { mutableStateOf(false) }
    var showTrash by remember { mutableStateOf(false) }
    var editingTask by remember { mutableStateOf<TaskEntity?>(null) }
    var showNewTaskSheet by remember { mutableStateOf(false) }
    var showVoiceRecorder by remember { mutableStateOf(false) }
    var showNewIdeaSheet by remember { mutableStateOf(false) }
    var prefillIdeaText by remember { mutableStateOf("") }
    var activeIdeaId by remember { mutableStateOf<Long?>(null) }
    var activeCpId by remember { mutableStateOf<Long?>(null) }
    var editingCp by remember { mutableStateOf<CommonplaceEntryWithTags?>(null) }
    var showNewCpSheet by remember { mutableStateOf(false) }
    var prefillCpText by remember { mutableStateOf("") }
    var prefillCpPoem by remember { mutableStateOf(false) }
    var cpFabMenuOpen by remember { mutableStateOf(false) }
    var ocrBlocks by remember { mutableStateOf<List<OcrBlock>?>(null) }
    var pendingShareText by remember { mutableStateOf<String?>(null) }
    var pendingOcrPhotoUri by remember { mutableStateOf<Uri?>(null) }

    val snackbarHostState = remember { SnackbarHostState() }

    LaunchedEffect(toastEvent?.id) {
        val ev = toastEvent ?: return@LaunchedEffect
        val hasUndo = ev.undoAction != UndoAction.NONE
        val result = snackbarHostState.showSnackbar(
            message = ev.message,
            actionLabel = if (hasUndo) "Undo" else null,
            duration = SnackbarDuration.Short
        )
        if (result == SnackbarResult.ActionPerformed && hasUndo) {
            viewModel.performUndo(ev.undoAction)
        } else if (hasUndo) {
            viewModel.clearPendingUndo(ev.undoAction)
        }
        if (toastEvent?.id == ev.id) {
            viewModel.clearToast()
        }
    }

    LaunchedEffect(sharedText) {
        if (!sharedText.isNullOrBlank()) {
            pendingShareText = sharedText
            onConsumeSharedText()
        }
    }

    val micPermLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) showVoiceRecorder = true
    }

    fun launchVoiceRecorder() {
        val hasPerm = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) ==
            PackageManager.PERMISSION_GRANTED
        if (hasPerm) showVoiceRecorder = true
        else micPermLauncher.launch(Manifest.permission.RECORD_AUDIO)
    }

    val ocrCameraLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.TakePicture()
    ) { success ->
        val uri = pendingOcrPhotoUri
        if (success && uri != null) {
            scope.launch {
                val blocks = OcrHelper.recognizeFromUri(context, uri)
                if (blocks.isNotEmpty()) {
                    ocrBlocks = blocks
                } else {
                    snackbarHostState.showSnackbar("No text detected in photo")
                }
            }
        }
    }

    fun launchOcrCamera() {
        val dir = File(context.cacheDir, "ocr").apply { mkdirs() }
        val file = File(dir, "scan_${System.currentTimeMillis()}.jpg")
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
        pendingOcrPhotoUri = uri
        ocrCameraLauncher.launch(uri)
    }

    LaunchedEffect(widgetAction) {
        val action = widgetAction ?: return@LaunchedEffect
        when (action.type) {
            "VOICE" -> {
                currentTab = AppModule.IDEAS
                launchVoiceRecorder()
            }
            "TASKS" -> {
                currentTab = AppModule.TASKS
                selectedTaskCat = if (action.categoryId > 0L) action.categoryId else null
            }
            "NEW_TASK" -> {
                currentTab = AppModule.TASKS
                selectedTaskCat = if (action.categoryId > 0L) action.categoryId else null
                showNewTaskSheet = true
            }
            "COMMONPLACE" -> {
                currentTab = AppModule.COMMONPLACE
                if (action.commonplaceId > 0L) activeCpId = action.commonplaceId
            }
        }
        onConsumeWidgetAction()
    }

    LocusTheme(darkTheme = userPrefs.darkMode, fontScale = userPrefs.fontScale.multiplier) {
        val colors = LocalLocusColors.current
        val activeAccent = colors.accentFor(currentTab)

        val taskCats = remember(allCategories) { allCategories.filter { it.module == AppModule.TASKS } }
        val ideaCats = remember(allCategories) { allCategories.filter { it.module == AppModule.IDEAS } }
        val cpCats = remember(allCategories) { allCategories.filter { it.module == AppModule.COMMONPLACE } }

        val activeCats = when (currentTab) {
            AppModule.TASKS -> taskCats
            AppModule.IDEAS -> ideaCats
            AppModule.COMMONPLACE -> cpCats
        }
        val activeCatId = when (currentTab) {
            AppModule.TASKS -> selectedTaskCat
            AppModule.IDEAS -> selectedIdeaCat
            AppModule.COMMONPLACE -> selectedCpCat
        }
        val activeCommonplace = remember(commonplace) { commonplace.filter { it.entry.deletedAt == null } }
        val trashedIdeas = remember(ideas) { ideas.filter { it.deletedAt != null } }
        val trashedCommonplace = remember(commonplace) { commonplace.filter { it.entry.deletedAt != null } }
        val totalTrashedCount = trashedIdeas.size + trashedCommonplace.size

        Box(modifier = Modifier.fillMaxSize().background(colors.bgApp)) {
            Scaffold(
                containerColor = colors.bgApp,
                snackbarHost = { SnackbarHost(snackbarHostState) },
                topBar = {
                    Column(modifier = Modifier.statusBarsPadding()) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(start = 20.dp, end = 12.dp, top = 10.dp, bottom = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Column {
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    Box(
                                        modifier = Modifier
                                            .size(6.dp)
                                            .clip(CircleShape)
                                            .background(activeAccent)
                                    )
                                    Text(
                                        text = "LOCUS",
                                        fontFamily = FontFamily.Serif,
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.Bold,
                                        letterSpacing = 2.2.sp,
                                        color = colors.textMuted
                                    )
                                }
                                Text(
                                    text = when (currentTab) {
                                        AppModule.TASKS -> "Tasks"
                                        AppModule.IDEAS -> "Ideas"
                                        AppModule.COMMONPLACE -> "Commonplace"
                                    },
                                    fontSize = 25.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = colors.textPrimary
                                )
                            }
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                if (currentTab == AppModule.COMMONPLACE && activeCommonplace.isNotEmpty()) {
                                    IconButton(onClick = { activeCpId = activeCommonplace.random().entry.id }) {
                                        Icon(Icons.Rounded.Shuffle, contentDescription = "Random Passage", tint = colors.textSecondary)
                                    }
                                }
                                IconButton(onClick = { showSearch = true }) {
                                    Icon(Icons.Rounded.Search, contentDescription = "Search", tint = colors.textSecondary)
                                }
                                IconButton(onClick = { showSettings = true }) {
                                    Icon(Icons.Rounded.Settings, contentDescription = "Settings", tint = colors.textSecondary)
                                }
                            }
                        }

                        // Multi-row wrapped Category Filter Pills
                        FlowRow(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(horizontal = 20.dp, vertical = 6.dp),
                            horizontalArrangement = Arrangement.spacedBy(7.dp),
                            verticalArrangement = Arrangement.spacedBy(7.dp)
                        ) {
                            CategoryFilterChip(
                                label = "All",
                                colorHex = null,
                                selected = activeCatId == null,
                                accent = activeAccent,
                                onClick = {
                                    when (currentTab) {
                                        AppModule.TASKS -> selectedTaskCat = null
                                        AppModule.IDEAS -> selectedIdeaCat = null
                                        AppModule.COMMONPLACE -> selectedCpCat = null
                                    }
                                }
                            )
                            activeCats.forEach { cat ->
                                CategoryFilterChip(
                                    label = cat.name,
                                    colorHex = cat.colorHex,
                                    selected = activeCatId == cat.id,
                                    accent = activeAccent,
                                    onClick = {
                                        when (currentTab) {
                                            AppModule.TASKS -> selectedTaskCat = cat.id
                                            AppModule.IDEAS -> selectedIdeaCat = cat.id
                                            AppModule.COMMONPLACE -> selectedCpCat = cat.id
                                        }
                                    }
                                )
                            }
                        }
                    }
                },
                floatingActionButton = {
                    when (currentTab) {
                        AppModule.TASKS -> {
                            FloatingActionButton(
                                onClick = { showNewTaskSheet = true },
                                containerColor = colors.accentTasks,
                                contentColor = Color.White,
                                shape = RoundedCornerShape(18.dp)
                            ) {
                                Icon(Icons.Rounded.Add, contentDescription = "New Task")
                            }
                        }
                        AppModule.IDEAS -> {
                            Column(
                                horizontalAlignment = Alignment.End,
                                verticalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                SmallFloatingActionButton(
                                    onClick = {
                                        prefillIdeaText = ""
                                        showNewIdeaSheet = true
                                    },
                                    containerColor = colors.bgSurface,
                                    contentColor = colors.textPrimary,
                                    shape = RoundedCornerShape(14.dp)
                                ) {
                                    Icon(Icons.Rounded.Edit, contentDescription = "Type Idea", modifier = Modifier.size(19.dp))
                                }
                                FloatingActionButton(
                                    onClick = { launchVoiceRecorder() },
                                    containerColor = colors.accentIdeas,
                                    contentColor = Color.White,
                                    shape = RoundedCornerShape(18.dp)
                                ) {
                                    Icon(Icons.Rounded.Mic, contentDescription = "Record Voice Idea")
                                }
                            }
                        }
                        AppModule.COMMONPLACE -> {
                            Column(
                                horizontalAlignment = Alignment.End,
                                verticalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                if (cpFabMenuOpen) {
                                    Surface(
                                        shape = CircleShape,
                                        color = colors.bgSurface,
                                        border = BorderStroke(1.dp, colors.border),
                                        shadowElevation = 4.dp,
                                        modifier = Modifier.clickable {
                                            cpFabMenuOpen = false
                                            launchOcrCamera()
                                        }
                                    ) {
                                        Row(
                                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                                        ) {
                                            Icon(Icons.Rounded.DocumentScanner, contentDescription = null, tint = colors.accentCommonplace, modifier = Modifier.size(18.dp))
                                            Text("Scan Page (OCR)", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                                        }
                                    }
                                    Surface(
                                        shape = CircleShape,
                                        color = colors.bgSurface,
                                        border = BorderStroke(1.dp, colors.border),
                                        shadowElevation = 4.dp,
                                        modifier = Modifier.clickable {
                                            cpFabMenuOpen = false
                                            prefillCpText = ""
                                            prefillCpPoem = false
                                            showNewCpSheet = true
                                        }
                                    ) {
                                        Row(
                                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                                        ) {
                                            Icon(Icons.Rounded.Edit, contentDescription = null, tint = colors.accentCommonplace, modifier = Modifier.size(18.dp))
                                            Text("Type Passage", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                                        }
                                    }
                                    Surface(
                                        shape = CircleShape,
                                        color = colors.bgSurface,
                                        border = BorderStroke(1.dp, colors.border),
                                        shadowElevation = 4.dp,
                                        modifier = Modifier.clickable {
                                            cpFabMenuOpen = false
                                            prefillCpText = ""
                                            prefillCpPoem = true
                                            showNewCpSheet = true
                                        }
                                    ) {
                                        Row(
                                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                                        ) {
                                            Icon(Icons.Rounded.FormatQuote, contentDescription = null, tint = colors.accentCommonplace, modifier = Modifier.size(18.dp))
                                            Text("Add Poem", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                                        }
                                    }
                                }
                                FloatingActionButton(
                                    onClick = { cpFabMenuOpen = !cpFabMenuOpen },
                                    containerColor = colors.accentCommonplace,
                                    contentColor = Color.White,
                                    shape = RoundedCornerShape(18.dp)
                                ) {
                                    Icon(
                                        if (cpFabMenuOpen) Icons.Rounded.Close else Icons.Rounded.Add,
                                        contentDescription = "Add Commonplace"
                                    )
                                }
                            }
                        }
                    }
                },
                bottomBar = {
                    NavigationBar(containerColor = colors.bgSurface, tonalElevation = 0.dp) {
                        val tabs = listOf(
                            Triple(AppModule.TASKS, "Tasks", Icons.Rounded.CheckCircleOutline),
                            Triple(AppModule.IDEAS, "Ideas", Icons.Rounded.Lightbulb),
                            Triple(AppModule.COMMONPLACE, "Commonplace", Icons.Rounded.MenuBook)
                        )
                        tabs.forEach { (mod, label, icon) ->
                            val selected = currentTab == mod
                            val modAccent = colors.accentFor(mod)
                            NavigationBarItem(
                                selected = selected,
                                onClick = {
                                    currentTab = mod
                                    cpFabMenuOpen = false
                                },
                                icon = { Icon(icon, contentDescription = label) },
                                label = { Text(label, fontSize = 11.5.sp, fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium) },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = modAccent,
                                    selectedTextColor = modAccent,
                                    indicatorColor = modAccent.copy(alpha = 0.14f),
                                    unselectedIconColor = colors.textSecondary,
                                    unselectedTextColor = colors.textSecondary
                                )
                            )
                        }
                    }
                }
            ) { innerPadding ->
                Box(modifier = Modifier.fillMaxSize().padding(innerPadding)) {
                    when (currentTab) {
                        AppModule.TASKS -> TasksFeed(
                            tasks = tasks,
                            categories = taskCats,
                            selectedCatId = selectedTaskCat,
                            onToggleTask = viewModel::toggleTask,
                            onEditTask = { editingTask = it },
                            onUncheckCompleted = { viewModel.uncheckCompleted(selectedTaskCat) },
                            onClearCompleted = { viewModel.clearCompleted(selectedTaskCat) }
                        )
                        AppModule.IDEAS -> IdeasFeed(
                            ideas = ideas,
                            categories = ideaCats,
                            selectedCatId = selectedIdeaCat,
                            showArchived = showArchivedIdeas,
                            playingIdeaId = playingIdeaId,
                            onToggleShowArchived = { showArchivedIdeas = !showArchivedIdeas },
                            onOpenTrash = { showTrash = true },
                            onTogglePlay = viewModel::togglePlayIdeaAudio,
                            onOpenIdea = { activeIdeaId = it.id }
                        )
                        AppModule.COMMONPLACE -> CommonplaceFeed(
                            entries = commonplace,
                            selectedCatId = selectedCpCat,
                            onOpenTrash = { showTrash = true },
                            onOpenEntry = { activeCpId = it.entry.id }
                        )
                    }
                }
            }

            // ---- Bottom Sheets ----
            if (showNewTaskSheet || editingTask != null) {
                TaskEditorSheet(
                    existing = editingTask,
                    categories = taskCats,
                    defaultCatId = selectedTaskCat ?: taskCats.firstOrNull()?.id,
                    onDismiss = {
                        showNewTaskSheet = false
                        editingTask = null
                    },
                    onSave = { entity, keepOpen ->
                        viewModel.saveTask(entity)
                        if (!keepOpen) {
                            showNewTaskSheet = false
                            editingTask = null
                        }
                    },
                    onDelete = { entity ->
                        viewModel.deleteTask(entity)
                        showNewTaskSheet = false
                        editingTask = null
                    }
                )
            }

            if (showVoiceRecorder) {
                VoiceRecorderSheet(
                    categories = ideaCats,
                    defaultCatId = selectedIdeaCat ?: ideaCats.firstOrNull()?.id,
                    whisperReady = whisperReady,
                    onDismiss = { showVoiceRecorder = false },
                    onSave = { relPath, durSec, catId, quickNote ->
                        viewModel.saveVoiceIdea(relPath, durSec, catId, quickNote)
                        showVoiceRecorder = false
                    }
                )
            }

            if (showNewIdeaSheet) {
                IdeaCaptureSheet(
                    initialText = prefillIdeaText,
                    categories = ideaCats,
                    defaultCatId = selectedIdeaCat ?: ideaCats.firstOrNull()?.id,
                    onDismiss = {
                        showNewIdeaSheet = false
                        prefillIdeaText = ""
                    },
                    onSave = { text, catId ->
                        viewModel.saveIdea(IdeaEntity(text = text, categoryId = catId))
                        showNewIdeaSheet = false
                        prefillIdeaText = ""
                    }
                )
            }

            if (showNewCpSheet || editingCp != null) {
                CommonplaceEditorSheet(
                    existing = editingCp,
                    initialText = prefillCpText,
                    initialIsPoem = prefillCpPoem,
                    categories = cpCats,
                    defaultTagId = selectedCpCat,
                    onDismiss = {
                        showNewCpSheet = false
                        editingCp = null
                        prefillCpText = ""
                        prefillCpPoem = false
                    },
                    onSave = { entry, tagIds ->
                        viewModel.saveCommonplace(entry, tagIds)
                        showNewCpSheet = false
                        editingCp = null
                        prefillCpText = ""
                        prefillCpPoem = false
                    }
                )
            }

            if (pendingShareText != null) {
                ShareChooserDialog(
                    sharedText = pendingShareText!!,
                    onDismiss = { pendingShareText = null },
                    onSaveToIdeas = { txt ->
                        pendingShareText = null
                        currentTab = AppModule.IDEAS
                        prefillIdeaText = txt
                        showNewIdeaSheet = true
                    },
                    onSaveToCommonplace = { txt ->
                        pendingShareText = null
                        currentTab = AppModule.COMMONPLACE
                        prefillCpText = txt
                        prefillCpPoem = false
                        showNewCpSheet = true
                    }
                )
            }

            // ---- Full-Screen Overlays ----
            val activeIdea = activeIdeaId?.let { id -> ideas.find { it.id == id } }
            if (activeIdea != null) {
                IdeaDetailScreen(
                    idea = activeIdea,
                    categories = ideaCats,
                    isPlaying = playingIdeaId == activeIdea.id,
                    whisperReady = whisperReady,
                    onBack = { activeIdeaId = null },
                    onTogglePlay = { viewModel.togglePlayIdeaAudio(activeIdea) },
                    onRewind10s = viewModel::rewindPlaying10s,
                    onDeleteAudio = { viewModel.deleteIdeaAudio(activeIdea) },
                    onTranscribe = { viewModel.transcribeIdea(activeIdea) },
                    onSave = { updated ->
                        viewModel.saveIdea(updated)
                        activeIdeaId = null
                    },
                    onToggleArchive = {
                        viewModel.toggleArchiveIdea(activeIdea)
                        activeIdeaId = null
                    },
                    onPromoteToTask = {
                        viewModel.promoteIdeaToTask(activeIdea)
                        activeIdeaId = null
                    },
                    onDelete = {
                        viewModel.trashIdea(activeIdea)
                        activeIdeaId = null
                    }
                )
            }

            val activeCp = activeCpId?.let { id -> commonplace.find { it.entry.id == id } }
            if (activeCp != null) {
                CommonplaceReaderScreen(
                    item = activeCp,
                    onBack = { activeCpId = null },
                    onCycleFont = viewModel::cycleFontScale,
                    onEdit = {
                        editingCp = activeCp
                        activeCpId = null
                    },
                    onDelete = {
                        viewModel.trashCommonplace(activeCp.entry)
                        activeCpId = null
                    }
                )
            }

            if (ocrBlocks != null) {
                OcrSelectionScreen(
                    blocks = ocrBlocks!!,
                    onCancel = { ocrBlocks = null },
                    onRetake = {
                        ocrBlocks = null
                        launchOcrCamera()
                    },
                    onExtract = { extracted, isPoem ->
                        ocrBlocks = null
                        prefillCpText = extracted
                        prefillCpPoem = isPoem
                        showNewCpSheet = true
                    }
                )
            }

            if (showSearch) {
                GlobalSearchScreen(
                    tasks = tasks,
                    ideas = ideas.filter { it.deletedAt == null },
                    commonplace = activeCommonplace,
                    onClose = { showSearch = false },
                    onSelectTask = { t ->
                        showSearch = false
                        currentTab = AppModule.TASKS
                        editingTask = t
                    },
                    onSelectIdea = { i ->
                        showSearch = false
                        currentTab = AppModule.IDEAS
                        activeIdeaId = i.id
                    },
                    onSelectCommonplace = { c ->
                        showSearch = false
                        currentTab = AppModule.COMMONPLACE
                        activeCpId = c.entry.id
                    }
                )
            }

            if (showSettings) {
                SettingsScreen(
                    userPrefs = userPrefs,
                    allCategories = allCategories,
                    initialModule = currentTab,
                    trashedCount = totalTrashedCount,
                    whisperReady = whisperReady,
                    whisperProgress = whisperProgress,
                    whisperStatus = whisperStatus,
                    onDownloadWhisper = viewModel::downloadWhisperModel,
                    onDeleteWhisper = viewModel::deleteWhisperModel,
                    onOpenTrash = {
                        showSettings = false
                        showTrash = true
                    },
                    onPickBackupFolder = viewModel::setBackupFolder,
                    onToggleWeeklyBackup = viewModel::setWeeklyAutoBackup,
                    onBackupNow = viewModel::backupToFolderNow,
                    onExportJson = viewModel::exportJsonToUri,
                    onExportMarkdown = viewModel::exportMarkdownToUri,
                    onRestoreJson = viewModel::restoreJsonFromUri,
                    onBack = { showSettings = false },
                    onToggleDark = viewModel::setDarkMode,
                    onSetFontScale = viewModel::setFontScale,
                    onAddCategory = viewModel::addCategory,
                    onUpdateCategory = viewModel::updateCategory,
                    onMoveCategory = viewModel::moveCategory,
                    onDeleteCategory = viewModel::deleteCategory
                )
            }

            if (showTrash) {
                TrashScreen(
                    trashedIdeas = trashedIdeas,
                    trashedCommonplace = trashedCommonplace,
                    onBack = { showTrash = false },
                    onRestoreIdea = viewModel::restoreIdeaFromTrash,
                    onDeleteIdeaForever = viewModel::permanentlyDeleteIdea,
                    onRestoreCommonplace = viewModel::restoreCommonplaceFromTrash,
                    onDeleteCommonplaceForever = viewModel::permanentlyDeleteCommonplace,
                    onEmptyTrash = viewModel::emptyTrash
                )
            }
        }
    }
}

@Composable
private fun CategoryFilterChip(
    label: String,
    colorHex: String?,
    selected: Boolean,
    accent: Color,
    onClick: () -> Unit
) {
    val colors = LocalLocusColors.current
    Surface(
        shape = CircleShape,
        color = if (selected) accent.copy(alpha = 0.14f) else colors.bgSurface,
        border = BorderStroke(1.dp, if (selected) accent else colors.border),
        modifier = Modifier.clickable(onClick = onClick)
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            if (!colorHex.isNullOrBlank()) {
                Box(modifier = Modifier.size(8.dp).clip(CircleShape).background(parseHexColor(colorHex)))
            }
            Text(
                text = label,
                fontSize = 12.5.sp,
                fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium,
                color = if (selected) accent else colors.textSecondary
            )
        }
    }
}

/* ============================================================================
   MODULE 1: TASKS FEED & EDITOR
   ============================================================================ */

@Composable
private fun TasksFeed(
    tasks: List<TaskEntity>,
    categories: List<CategoryEntity>,
    selectedCatId: Long?,
    onToggleTask: (TaskEntity) -> Unit,
    onEditTask: (TaskEntity) -> Unit,
    onUncheckCompleted: () -> Unit,
    onClearCompleted: () -> Unit
) {
    val colors = LocalLocusColors.current
    val catMap = remember(categories) { categories.associateBy { it.id } }
    val activeCat = selectedCatId?.let { catMap[it] }
    val isShopping = activeCat?.shoppingMode == true

    val filtered = remember(tasks, selectedCatId) {
        tasks.filter { selectedCatId == null || it.categoryId == selectedCatId }
    }
    val pending = remember(filtered) { filtered.filter { !it.completed } }
    val completed = remember(filtered) { filtered.filter { it.completed } }
    val todayEpoch = remember { LocalDate.now().toEpochDay() }
    val dueToday = remember(pending, todayEpoch) {
        pending.filter { it.dueDateEpochDay != null && it.dueDateEpochDay <= todayEpoch }
    }
    val dueThisWeek = remember(pending, todayEpoch) {
        pending.filter { it.dueDateEpochDay != null && it.dueDateEpochDay > todayEpoch && it.dueDateEpochDay <= todayEpoch + 7 }
    }
    val dueLater = remember(pending, todayEpoch) {
        pending.filter { it.dueDateEpochDay == null || it.dueDateEpochDay > todayEpoch + 7 }
    }
    var completedExpanded by remember { mutableStateOf(true) }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 100.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        if (isShopping) {
            item {
                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = colors.accentTasks.copy(alpha = 0.13f),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 9.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Shopping List Mode · Due dates hidden", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.accentTasks)
                        Text("Rapid add", fontSize = 11.5.sp, color = colors.accentTasks)
                    }
                }
            }
        }

        if (pending.isEmpty() && completed.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text("No tasks here yet. Tap + to add one.", color = colors.textMuted, fontSize = 14.sp)
                }
            }
        } else {
            if (pending.isNotEmpty()) {
                if (isShopping) {
                    item {
                        Surface(
                            shape = RoundedCornerShape(16.dp),
                            color = colors.bgSurface,
                            border = BorderStroke(1.dp, colors.border)
                        ) {
                            Column {
                                pending.forEachIndexed { idx, task ->
                                    val taskCat = task.categoryId?.let { catMap[it] }
                                    TaskRowItem(
                                        task = task,
                                        category = taskCat,
                                        hideDue = true,
                                        onToggle = { onToggleTask(task) },
                                        onClick = { onEditTask(task) }
                                    )
                                    if (idx < pending.lastIndex) HorizontalDivider(color = colors.border)
                                }
                            }
                        }
                    }
                } else {
                    val sections = listOf(
                        "Due today" to dueToday,
                        "Due this week" to dueThisWeek,
                        "Due later" to dueLater
                    ).filter { it.second.isNotEmpty() }

                    sections.forEach { (sectionTitle, sectionTasks) ->
                        item(key = "section_$sectionTitle") {
                            Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                                Text(
                                    text = sectionTitle.uppercase(),
                                    fontSize = 11.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    letterSpacing = 0.6.sp,
                                    color = if (sectionTitle == "Due today") colors.accentTasks else colors.textMuted,
                                    modifier = Modifier.padding(start = 6.dp)
                                )
                                Surface(
                                    shape = RoundedCornerShape(16.dp),
                                    color = colors.bgSurface,
                                    border = BorderStroke(1.dp, colors.border)
                                ) {
                                    Column {
                                        sectionTasks.forEachIndexed { idx, task ->
                                            val taskCat = task.categoryId?.let { catMap[it] }
                                            TaskRowItem(
                                                task = task,
                                                category = taskCat,
                                                hideDue = taskCat?.shoppingMode == true,
                                                onToggle = { onToggleTask(task) },
                                                onClick = { onEditTask(task) }
                                            )
                                            if (idx < sectionTasks.lastIndex) HorizontalDivider(color = colors.border)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            } else {
                item {
                    Box(modifier = Modifier.fillMaxWidth().padding(vertical = 24.dp), contentAlignment = Alignment.Center) {
                        Text("All items checked off!", color = colors.textMuted, fontSize = 14.sp)
                    }
                }
            }

            if (completed.isNotEmpty()) {
                item {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = "${if (completedExpanded) "▾" else "▸"} Completed (${completed.size})",
                            fontSize = 13.sp,
                            fontWeight = FontWeight.SemiBold,
                            color = colors.textSecondary,
                            modifier = Modifier.clickable { completedExpanded = !completedExpanded }
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            if (isShopping) {
                                Text(
                                    "Uncheck All",
                                    fontSize = 12.5.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = colors.accentTasks,
                                    modifier = Modifier.clickable(onClick = onUncheckCompleted)
                                )
                            }
                            Text(
                                "Clear",
                                fontSize = 12.5.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.danger,
                                modifier = Modifier.clickable(onClick = onClearCompleted)
                            )
                        }
                    }
                }

                if (completedExpanded) {
                    item {
                        Surface(
                            shape = RoundedCornerShape(16.dp),
                            color = colors.bgSurface,
                            border = BorderStroke(1.dp, colors.border)
                        ) {
                            Column {
                                completed.forEachIndexed { idx, task ->
                                    val taskCat = task.categoryId?.let { catMap[it] }
                                    TaskRowItem(
                                        task = task,
                                        category = taskCat,
                                        hideDue = isShopping || taskCat?.shoppingMode == true,
                                        onToggle = { onToggleTask(task) },
                                        onClick = { onEditTask(task) }
                                    )
                                    if (idx < completed.lastIndex) HorizontalDivider(color = colors.border)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun TaskRowItem(
    task: TaskEntity,
    category: CategoryEntity?,
    hideDue: Boolean,
    onToggle: () -> Unit,
    onClick: () -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val dueInfo = if (!hideDue) formatDueDate(task.dueDateEpochDay) else null

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 13.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(11.dp)
    ) {
        Box(
            modifier = Modifier
                .size(23.dp)
                .clip(CircleShape)
                .background(if (task.completed) colors.accentTasks else Color.Transparent)
                .border(1.8.dp, if (task.completed) colors.accentTasks else colors.textMuted, CircleShape)
                .clickable(onClick = onToggle),
            contentAlignment = Alignment.Center
        ) {
            if (task.completed) {
                Icon(Icons.Rounded.Check, contentDescription = "Completed", tint = Color.White, modifier = Modifier.size(14.dp))
            }
        }

        if (category != null) {
            Box(modifier = Modifier.size(8.dp).clip(CircleShape).background(parseHexColor(category.colorHex)))
        }

        Column(modifier = Modifier.weight(1f)) {
            Text(
                text = task.title,
                fontSize = (14.5 * scale).sp,
                fontWeight = FontWeight.Medium,
                color = if (task.completed) colors.textMuted else colors.textPrimary,
                textDecoration = if (task.completed) TextDecoration.LineThrough else TextDecoration.None,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
            if (!hideDue && task.recurrence != RecurrenceRule.NONE) {
                Text(
                    text = "↻ ${formatRecurrenceLabel(task.recurrence, task.recurrenceInterval)}",
                    fontSize = (11.5 * scale).sp,
                    color = colors.accentTasks,
                    fontWeight = FontWeight.Medium
                )
            }
        }

        if (dueInfo != null) {
            Text(
                text = dueInfo.first,
                fontSize = (12 * scale).sp,
                fontWeight = if (dueInfo.second) FontWeight.SemiBold else FontWeight.Medium,
                color = if (dueInfo.second) colors.danger else colors.textMuted
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun TaskEditorSheet(
    existing: TaskEntity?,
    categories: List<CategoryEntity>,
    defaultCatId: Long?,
    onDismiss: () -> Unit,
    onSave: (TaskEntity, Boolean) -> Unit,
    onDelete: (TaskEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    var title by remember { mutableStateOf(existing?.title ?: "") }
    var categoryId by remember { mutableStateOf(existing?.categoryId ?: defaultCatId) }
    var dueDate by remember { mutableStateOf(existing?.dueDateEpochDay) }
    var recurrence by remember { mutableStateOf(existing?.recurrence ?: RecurrenceRule.NONE) }
    var recurrenceInterval by remember { mutableStateOf((existing?.recurrenceInterval ?: 1).coerceAtLeast(1)) }
    var notes by remember { mutableStateOf(existing?.notes ?: "") }
    var showDatePicker by remember { mutableStateOf(false) }

    val selectedCat = categories.find { it.id == categoryId }
    val isShopping = selectedCat?.shoppingMode == true
    val today = remember { LocalDate.now().toEpochDay() }
    val presetEpochs = remember(today) { setOf<Long?>(null, today, today + 1, today + 7) }
    val isCustomDate = dueDate != null && !presetEpochs.contains(dueDate)
    val customDateLabel = remember(dueDate) {
        if (dueDate == null) "Pick Date…"
        else LocalDate.ofEpochDay(dueDate!!).format(DateTimeFormatter.ofPattern("MMM d, yyyy"))
    }

    if (showDatePicker) {
        val initialMillis = (dueDate ?: today).let {
            LocalDate.ofEpochDay(it).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli()
        }
        val datePickerState = rememberDatePickerState(initialSelectedDateMillis = initialMillis)
        DatePickerDialog(
            onDismissRequest = { showDatePicker = false },
            confirmButton = {
                TextButton(onClick = {
                    datePickerState.selectedDateMillis?.let { millis ->
                        dueDate = Instant.ofEpochMilli(millis).atZone(ZoneOffset.UTC).toLocalDate().toEpochDay()
                    }
                    showDatePicker = false
                }) {
                    Text("Set Date", color = colors.accentTasks, fontWeight = FontWeight.Bold)
                }
            },
            dismissButton = {
                TextButton(onClick = { showDatePicker = false }) {
                    Text("Cancel", color = colors.textSecondary)
                }
            }
        ) {
            DatePicker(state = datePickerState)
        }
    }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text(
                text = if (existing != null) "Edit Task" else if (isShopping) "Add Grocery Item" else "New Task",
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold,
                color = colors.textPrimary
            )

            OutlinedTextField(
                value = title,
                onValueChange = { title = it },
                placeholder = { Text(if (isShopping) "e.g., Oat milk (Enter = rapid add)" else "What needs to get done?") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
                keyboardActions = KeyboardActions(onDone = {
                    if (title.isNotBlank()) {
                        val entity = (existing ?: TaskEntity(title = title, categoryId = categoryId)).copy(
                            title = title,
                            categoryId = categoryId,
                            dueDateEpochDay = if (isShopping) null else dueDate,
                            recurrence = if (isShopping) RecurrenceRule.NONE else recurrence,
                            recurrenceInterval = if (isShopping || recurrence == RecurrenceRule.NONE || recurrence == RecurrenceRule.WEEKDAYS) 1 else recurrenceInterval,
                            notes = notes
                        )
                        val rapid = isShopping && existing == null
                        onSave(entity, rapid)
                        if (rapid) title = ""
                    }
                }),
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )

            Text("Category", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = categoryId == cat.id,
                        accent = colors.accentTasks,
                        onClick = { categoryId = cat.id }
                    )
                }
            }

            if (!isShopping) {
                Text("Due Date", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    val options = listOf(
                        "No Date" to null,
                        "Today" to today,
                        "Tomorrow" to today + 1,
                        "Next Week" to today + 7
                    )
                    options.forEach { (label, epoch) ->
                        CategoryFilterChip(
                            label = label,
                            colorHex = null,
                            selected = dueDate == epoch,
                            accent = colors.accentTasks,
                            onClick = { dueDate = epoch }
                        )
                    }
                    Surface(
                        shape = CircleShape,
                        color = if (isCustomDate) colors.accentTasks.copy(alpha = 0.14f) else colors.bgSurface,
                        border = BorderStroke(1.dp, if (isCustomDate) colors.accentTasks else colors.border),
                        modifier = Modifier.clickable { showDatePicker = true }
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(5.dp)
                        ) {
                            Icon(
                                Icons.Rounded.CalendarMonth,
                                contentDescription = "Pick Date",
                                tint = if (isCustomDate) colors.accentTasks else colors.textSecondary,
                                modifier = Modifier.size(15.dp)
                            )
                            Text(
                                text = if (isCustomDate) customDateLabel else "Pick Date…",
                                fontSize = 12.5.sp,
                                fontWeight = if (isCustomDate) FontWeight.SemiBold else FontWeight.Medium,
                                color = if (isCustomDate) colors.accentTasks else colors.textSecondary
                            )
                        }
                    }
                }

                Text("Repeat", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    RecurrenceRule.entries.forEach { rule ->
                        CategoryFilterChip(
                            label = rule.label,
                            colorHex = null,
                            selected = recurrence == rule,
                            accent = colors.accentTasks,
                            onClick = {
                                recurrence = rule
                                if (rule == RecurrenceRule.NONE || rule == RecurrenceRule.WEEKDAYS) {
                                    recurrenceInterval = 1
                                }
                            }
                        )
                    }
                }

                if (recurrence != RecurrenceRule.NONE && recurrence != RecurrenceRule.WEEKDAYS) {
                    val unitLabel = when (recurrence) {
                        RecurrenceRule.DAILY -> if (recurrenceInterval == 1) "day" else "days"
                        RecurrenceRule.WEEKLY -> if (recurrenceInterval == 1) "week" else "weeks"
                        RecurrenceRule.MONTHLY -> if (recurrenceInterval == 1) "month" else "months"
                        RecurrenceRule.YEARLY -> if (recurrenceInterval == 1) "year" else "years"
                        else -> ""
                    }
                    Surface(
                        shape = RoundedCornerShape(12.dp),
                        color = colors.bgSurfaceAlt,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                text = "Repeats: ${formatRecurrenceLabel(recurrence, recurrenceInterval)}",
                                fontSize = 13.sp,
                                fontWeight = FontWeight.Medium,
                                color = colors.textPrimary
                            )
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                Surface(
                                    shape = CircleShape,
                                    color = colors.bgSurface,
                                    border = BorderStroke(1.dp, colors.border),
                                    modifier = Modifier.size(28.dp).clickable {
                                        if (recurrenceInterval > 1) recurrenceInterval--
                                    }
                                ) {
                                    Box(contentAlignment = Alignment.Center) {
                                        Text("−", fontWeight = FontWeight.Bold, color = colors.textPrimary)
                                    }
                                }
                                Text(
                                    text = "$recurrenceInterval $unitLabel",
                                    fontSize = 12.5.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = colors.accentTasks
                                )
                                Surface(
                                    shape = CircleShape,
                                    color = colors.bgSurface,
                                    border = BorderStroke(1.dp, colors.border),
                                    modifier = Modifier.size(28.dp).clickable {
                                        if (recurrenceInterval < 30) recurrenceInterval++
                                    }
                                ) {
                                    Box(contentAlignment = Alignment.Center) {
                                        Text("+", fontWeight = FontWeight.Bold, color = colors.textPrimary)
                                    }
                                }
                            }
                        }
                    }
                }

                OutlinedTextField(
                    value = notes,
                    onValueChange = { notes = it },
                    label = { Text("Notes (optional)") },
                    minLines = 2,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                )
            }

            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                if (existing != null) {
                    OutlinedButton(
                        onClick = { onDelete(existing) },
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text("Delete")
                    }
                    if (existing.completed) {
                        OutlinedButton(
                            onClick = {
                                onSave(existing.copy(completed = false), false)
                            },
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.accentTasks),
                            shape = RoundedCornerShape(12.dp)
                        ) {
                            Text("Restore")
                        }
                    }
                }
                Button(
                    onClick = {
                        if (title.isNotBlank()) {
                            val entity = (existing ?: TaskEntity(title = title, categoryId = categoryId)).copy(
                                title = title,
                                categoryId = categoryId,
                                dueDateEpochDay = if (isShopping) null else dueDate,
                                recurrence = if (isShopping) RecurrenceRule.NONE else recurrence,
                                recurrenceInterval = if (isShopping || recurrence == RecurrenceRule.NONE || recurrence == RecurrenceRule.WEEKDAYS) 1 else recurrenceInterval,
                                notes = notes
                            )
                            onSave(entity, false)
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text(if (existing != null) "Save Changes" else "Save Task")
                }
            }
        }
    }
}

/* ============================================================================
   MODULE 2: IDEAS FEED, VOICE RECORDER, CAPTURE & DETAIL
   ============================================================================ */

@Composable
private fun IdeasFeed(
    ideas: List<IdeaEntity>,
    categories: List<CategoryEntity>,
    selectedCatId: Long?,
    showArchived: Boolean,
    playingIdeaId: Long?,
    onToggleShowArchived: () -> Unit,
    onOpenTrash: () -> Unit,
    onTogglePlay: (IdeaEntity) -> Unit,
    onOpenIdea: (IdeaEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val catMap = remember(categories) { categories.associateBy { it.id } }
    val activeIdeas = remember(ideas) { ideas.filter { it.deletedAt == null } }
    val trashedCount = remember(ideas) { ideas.count { it.deletedAt != null } }
    val archivedCount = remember(activeIdeas) { activeIdeas.count { it.archived } }
    val filtered = remember(activeIdeas, selectedCatId, showArchived) {
        activeIdeas.filter { it.archived == showArchived && (selectedCatId == null || it.categoryId == selectedCatId) }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 120.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        if (archivedCount > 0 || showArchived || trashedCount > 0) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        if (showArchived) "Archived Ideas" else "Active Ideas",
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = colors.textSecondary
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                        if (archivedCount > 0 || showArchived) {
                            Text(
                                if (showArchived) "Back to Active" else "Archived ($archivedCount)",
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.accentIdeas,
                                modifier = Modifier.clickable(onClick = onToggleShowArchived)
                            )
                        }
                        if (trashedCount > 0) {
                            Text(
                                "Trash ($trashedCount)",
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.textMuted,
                                modifier = Modifier.clickable(onClick = onOpenTrash)
                            )
                        }
                    }
                }
            }
        }

        if (filtered.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text(
                        if (showArchived) "No archived ideas." else "No ideas yet. Tap the mic or pencil to capture one.",
                        color = colors.textMuted,
                        fontSize = 14.sp
                    )
                }
            }
        } else {
            items(filtered, key = { it.id }) { idea ->
                val cat = idea.categoryId?.let { catMap[it] }
                val playing = playingIdeaId == idea.id
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = colors.bgSurface,
                    border = BorderStroke(
                        1.dp,
                        if (idea.transcriptionStatus == TranscriptionStatus.PENDING) colors.accentIdeas else colors.border
                    ),
                    modifier = Modifier.fillMaxWidth().clickable { onOpenIdea(idea) }
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        if (idea.audioFilePath != null) {
                            Surface(
                                shape = CircleShape,
                                color = if (playing) colors.accentIdeas else colors.accentIdeas.copy(alpha = 0.14f),
                                modifier = Modifier.clickable { onTogglePlay(idea) }
                            ) {
                                Text(
                                    text = when {
                                        idea.transcriptionStatus == TranscriptionStatus.PENDING -> "🎙 Transcribing…"
                                        playing -> "❚❚ Playing (${formatSeconds(idea.audioDurationSec)})"
                                        else -> "▶ ${formatSeconds(idea.audioDurationSec)}"
                                    },
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = if (playing) Color.White else colors.accentIdeas,
                                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                                )
                            }
                        }

                        Text(
                            text = idea.text,
                            fontSize = (14.5 * scale).sp,
                            lineHeight = (21 * scale).sp,
                            color = colors.textPrimary,
                            maxLines = 4,
                            overflow = TextOverflow.Ellipsis
                        )

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                if (cat != null) {
                                    Box(modifier = Modifier.size(8.dp).clip(CircleShape).background(parseHexColor(cat.colorHex)))
                                    Text(cat.name, fontSize = 12.sp, fontWeight = FontWeight.Medium, color = colors.textSecondary)
                                }
                            }
                            Text(formatTimestamp(idea.createdAt), fontSize = 11.5.sp, color = colors.textMuted)
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun VoiceRecorderSheet(
    categories: List<CategoryEntity>,
    defaultCatId: Long?,
    whisperReady: Boolean,
    onDismiss: () -> Unit,
    onSave: (String, Int, Long?, String) -> Unit
) {
    val context = LocalContext.current
    val colors = LocalLocusColors.current
    val recorder = remember { WavAudioRecorder(context) }
    val amplitude by recorder.amplitude.collectAsStateWithLifecycle()
    var elapsedSec by remember { mutableStateOf(0) }
    var selectedCatId by remember { mutableStateOf(defaultCatId) }
    var quickNote by remember { mutableStateOf("") }
    var started by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        started = recorder.start()
        while (started) {
            delay(1000)
            elapsedSec++
        }
    }

    DisposableEffect(Unit) {
        onDispose { recorder.cancel() }
    }

    ModalBottomSheet(
        onDismissRequest = {
            recorder.cancel()
            onDismiss()
        },
        containerColor = colors.bgSurface,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text(
                text = if (started) "RECORDING VOICE IDEA" else "MICROPHONE UNAVAILABLE",
                fontSize = 11.5.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.sp,
                color = colors.accentIdeas
            )
            Text(
                text = formatSeconds(elapsedSec),
                fontSize = 34.sp,
                fontWeight = FontWeight.Bold,
                color = colors.textPrimary
            )

            // Live amplitude bars
            Row(
                modifier = Modifier.height(42.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(5.dp)
            ) {
                val weights = listOf(0.45f, 0.7f, 0.95f, 0.6f, 1.0f, 0.8f, 0.9f, 0.55f, 0.75f, 0.45f)
                weights.forEach { w ->
                    val barH = (8 + (32 * amplitude * w)).dp
                    Box(
                        modifier = Modifier
                            .width(4.dp)
                            .height(barH)
                            .clip(CircleShape)
                            .background(colors.accentIdeas)
                    )
                }
            }

            Text(
                text = if (whisperReady) "Will transcribe offline with Whisper small.en"
                else "Saves audio locally · Download Whisper in Settings for offline transcription",
                fontSize = 12.sp,
                color = colors.textMuted
            )

            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = selectedCatId == cat.id,
                        accent = colors.accentIdeas,
                        onClick = { selectedCatId = cat.id }
                    )
                }
            }

            OutlinedTextField(
                value = quickNote,
                onValueChange = { quickNote = it },
                placeholder = { Text("Optional label or note…") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )

            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                OutlinedButton(
                    onClick = {
                        recorder.cancel()
                        onDismiss()
                    },
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Cancel")
                }
                Button(
                    onClick = {
                        val saved = recorder.stopAndSave()
                        if (saved != null) {
                            onSave(saved.first, saved.second, selectedCatId, quickNote)
                        } else {
                            onDismiss()
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1.5f)
                ) {
                    Text(if (whisperReady) "Save & Transcribe" else "Save Voice Note")
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun IdeaCaptureSheet(
    initialText: String = "",
    categories: List<CategoryEntity>,
    defaultCatId: Long?,
    onDismiss: () -> Unit,
    onSave: (String, Long?) -> Unit
) {
    val colors = LocalLocusColors.current
    var text by remember(initialText) { mutableStateOf(initialText) }
    var catId by remember { mutableStateOf(defaultCatId) }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text("Capture Idea", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = colors.textPrimary)
            OutlinedTextField(
                value = text,
                onValueChange = { text = it },
                placeholder = { Text("Jot down a thought…") },
                minLines = 4,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = catId == cat.id,
                        accent = colors.accentIdeas,
                        onClick = { catId = cat.id }
                    )
                }
            }
            Button(
                onClick = { if (text.isNotBlank()) onSave(text, catId) },
                colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                shape = RoundedCornerShape(12.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Save Idea")
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun IdeaDetailScreen(
    idea: IdeaEntity,
    categories: List<CategoryEntity>,
    isPlaying: Boolean,
    whisperReady: Boolean,
    onBack: () -> Unit,
    onTogglePlay: () -> Unit,
    onRewind10s: () -> Unit,
    onDeleteAudio: () -> Unit,
    onTranscribe: () -> Unit,
    onSave: (IdeaEntity) -> Unit,
    onToggleArchive: () -> Unit,
    onPromoteToTask: () -> Unit,
    onDelete: () -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    var text by remember(idea.id, idea.text) { mutableStateOf(idea.text) }
    var catId by remember(idea.id, idea.categoryId) { mutableStateOf(idea.categoryId) }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(colors.bgSurface)
                    .padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                Text("Idea", fontWeight = FontWeight.SemiBold, fontSize = 16.sp, color = colors.textPrimary)
                TextButton(onClick = { onSave(idea.copy(text = text, categoryId = catId)) }) {
                    Text("Save", color = colors.accentIdeas, fontWeight = FontWeight.Bold)
                }
            }
            HorizontalDivider(color = colors.border)

            Column(
                modifier = Modifier
                    .weight(1f)
                    .imePadding()
                    .verticalScroll(rememberScrollState())
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                if (idea.audioFilePath != null) {
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Button(
                                        onClick = onTogglePlay,
                                        colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                                        shape = CircleShape,
                                        contentPadding = PaddingValues(horizontal = 14.dp, vertical = 6.dp)
                                    ) {
                                        Text(if (isPlaying) "❚❚ Pause" else "▶ ${formatSeconds(idea.audioDurationSec)}", fontSize = 12.5.sp)
                                    }
                                    if (isPlaying) {
                                        OutlinedButton(
                                            onClick = onRewind10s,
                                            shape = CircleShape,
                                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 6.dp)
                                        ) {
                                            Text("↺ 10s", fontSize = 12.sp)
                                        }
                                    }
                                }
                                TextButton(onClick = onDeleteAudio) {
                                    Text("Delete Audio", color = colors.danger, fontSize = 12.sp)
                                }
                            }
                            if (whisperReady && idea.transcriptionStatus != TranscriptionStatus.PENDING) {
                                OutlinedButton(
                                    onClick = onTranscribe,
                                    shape = RoundedCornerShape(10.dp),
                                    modifier = Modifier.fillMaxWidth()
                                ) {
                                    Text(
                                        if (idea.transcriptionStatus == TranscriptionStatus.DONE) "Re-transcribe Offline (Whisper)"
                                        else "Transcribe Offline (Whisper)",
                                        fontSize = 12.5.sp
                                    )
                                }
                            }
                        }
                    }
                }

                OutlinedTextField(
                    value = text,
                    onValueChange = { text = it },
                    textStyle = LocalTextStyle.current.copy(fontSize = (15.5 * scale).sp, lineHeight = (23 * scale).sp),
                    minLines = 7,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp)
                )

                Text("Category", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    categories.forEach { cat ->
                        CategoryFilterChip(
                            label = cat.name,
                            colorHex = cat.colorHex,
                            selected = catId == cat.id,
                            accent = colors.accentIdeas,
                            onClick = { catId = cat.id }
                        )
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                    OutlinedButton(onClick = onToggleArchive, shape = RoundedCornerShape(12.dp), modifier = Modifier.weight(1f)) {
                        Text(if (idea.archived) "Restore" else "Archive")
                    }
                    Button(
                        onClick = onPromoteToTask,
                        colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1.3f)
                    ) {
                        Text("Promote to Task")
                    }
                }

                TextButton(
                    onClick = onDelete,
                    colors = ButtonDefaults.textButtonColors(contentColor = colors.danger),
                    modifier = Modifier.align(Alignment.CenterHorizontally)
                ) {
                    Text("Move to Trash")
                }
            }
        }
    }
}

/* ============================================================================
   MODULE 3: COMMONPLACE FEED, READER, EDITOR, OCR & SHARE CHOOSER
   ============================================================================ */

@Composable
private fun CommonplaceFeed(
    entries: List<CommonplaceEntryWithTags>,
    selectedCatId: Long?,
    onOpenTrash: () -> Unit,
    onOpenEntry: (CommonplaceEntryWithTags) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val activeEntries = remember(entries) { entries.filter { it.entry.deletedAt == null } }
    val trashedCount = remember(entries) { entries.count { it.entry.deletedAt != null } }
    val filtered = remember(activeEntries, selectedCatId) {
        activeEntries.filter { item -> selectedCatId == null || item.tags.any { it.id == selectedCatId } }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 100.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        if (trashedCount > 0) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.End,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        "Trash ($trashedCount)",
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = colors.textMuted,
                        modifier = Modifier.clickable(onClick = onOpenTrash)
                    )
                }
            }
        }
        if (filtered.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text("No passages in this theme yet. Tap + to add or scan one.", color = colors.textMuted, fontSize = 14.sp)
                }
            }
        } else {
            items(filtered, key = { it.entry.id }) { item ->
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = colors.bgSurface,
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier.fillMaxWidth().clickable { onOpenEntry(item) }
                ) {
                    Row(modifier = Modifier.height(IntrinsicSize.Min)) {
                        Box(modifier = Modifier.width(4.dp).fillMaxHeight().background(colors.accentCommonplace))
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text(
                                text = item.entry.text,
                                fontFamily = FontFamily.Serif,
                                fontSize = (16 * scale).sp,
                                lineHeight = (24 * scale).sp,
                                color = colors.textPrimary,
                                maxLines = 5,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                text = buildString {
                                    append("— ${item.entry.author}")
                                    if (item.entry.source.isNotBlank()) append(", ${item.entry.source}")
                                },
                                fontFamily = FontFamily.Serif,
                                fontStyle = FontStyle.Italic,
                                fontSize = (13.5 * scale).sp,
                                color = colors.textSecondary
                            )
                            if (item.tags.isNotEmpty()) {
                                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    item.tags.forEach { tag ->
                                        Surface(shape = CircleShape, color = colors.bgSurfaceAlt) {
                                            Text(
                                                tag.name,
                                                fontSize = 11.sp,
                                                color = colors.textSecondary,
                                                modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.dp)
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun CommonplaceReaderScreen(
    item: CommonplaceEntryWithTags,
    onBack: () -> Unit,
    onCycleFont: () -> Unit,
    onEdit: () -> Unit,
    onDelete: () -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(colors.bgSurface)
                    .padding(horizontal = 8.dp, vertical = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = onCycleFont) {
                        Text("Aa", fontWeight = FontWeight.Bold, color = colors.textPrimary)
                    }
                    IconButton(onClick = onEdit) {
                        Icon(Icons.Rounded.Edit, contentDescription = "Edit", tint = colors.textSecondary)
                    }
                    IconButton(onClick = onDelete) {
                        Icon(Icons.Rounded.DeleteOutline, contentDescription = "Move to Trash", tint = colors.danger)
                    }
                }
            }
            HorizontalDivider(color = colors.border)

            Column(
                modifier = Modifier
                    .weight(1f)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 24.dp, vertical = 28.dp),
                verticalArrangement = Arrangement.spacedBy(18.dp)
            ) {
                Text(
                    text = item.entry.text,
                    fontFamily = FontFamily.Serif,
                    fontSize = (19.5 * scale).sp,
                    lineHeight = (30 * scale).sp,
                    color = colors.textPrimary
                )
                Text(
                    text = buildString {
                        append("— ${item.entry.author}")
                        if (item.entry.source.isNotBlank()) append(", ${item.entry.source}")
                    },
                    fontFamily = FontFamily.Serif,
                    fontStyle = FontStyle.Italic,
                    fontSize = (15 * scale).sp,
                    color = colors.textSecondary
                )

                if (item.tags.isNotEmpty()) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        item.tags.forEach { tag ->
                            Surface(shape = CircleShape, color = colors.bgSurfaceAlt) {
                                Text(
                                    tag.name,
                                    fontSize = 12.sp,
                                    color = colors.textSecondary,
                                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                                )
                            }
                        }
                    }
                }

                if (item.entry.marginalia.isNotBlank()) {
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text(
                                "WHY THIS MATTERED",
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                letterSpacing = 0.8.sp,
                                color = colors.accentCommonplace
                            )
                            Text(
                                item.entry.marginalia,
                                fontSize = (14 * scale).sp,
                                lineHeight = (21 * scale).sp,
                                color = colors.textSecondary
                            )
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun CommonplaceEditorSheet(
    existing: CommonplaceEntryWithTags?,
    initialText: String = "",
    initialIsPoem: Boolean = false,
    categories: List<CategoryEntity>,
    defaultTagId: Long?,
    onDismiss: () -> Unit,
    onSave: (CommonplaceEntryEntity, List<Long>) -> Unit
) {
    val colors = LocalLocusColors.current
    var text by remember(existing, initialText) { mutableStateOf(existing?.entry?.text ?: initialText) }
    var isPoem by remember(existing, initialIsPoem) { mutableStateOf(existing?.entry?.isPoem ?: initialIsPoem) }
    var author by remember(existing) { mutableStateOf(existing?.entry?.author ?: "") }
    var source by remember(existing) { mutableStateOf(existing?.entry?.source ?: "") }
    var marginalia by remember(existing) { mutableStateOf(existing?.entry?.marginalia ?: "") }
    var selectedTagIds by remember(existing, defaultTagId) {
        mutableStateOf(
            existing?.tags?.map { it.id }?.toSet()
                ?: setOfNotNull(defaultTagId)
        )
    }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text(
                if (existing != null) "Edit Passage" else "Add Passage or Poem",
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold,
                color = colors.textPrimary
            )
            OutlinedTextField(
                value = text,
                onValueChange = { text = it },
                placeholder = { Text("Type or paste passage…") },
                minLines = 4,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text("Poem (preserve exact line breaks)", fontSize = 13.sp, color = colors.textPrimary)
                LocusSwitch(
                    checked = isPoem,
                    onCheckedChange = { isPoem = it },
                    accent = colors.accentCommonplace
                )
            }
            OutlinedTextField(
                value = author,
                onValueChange = { author = it },
                label = { Text("Author") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            OutlinedTextField(
                value = source,
                onValueChange = { source = it },
                label = { Text("Source / Page") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            OutlinedTextField(
                value = marginalia,
                onValueChange = { marginalia = it },
                label = { Text("Why This Mattered (Marginalia)") },
                minLines = 2,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            Text("Themes (multi-select)", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    val sel = selectedTagIds.contains(cat.id)
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = sel,
                        accent = colors.accentCommonplace,
                        onClick = {
                            selectedTagIds = if (sel) selectedTagIds - cat.id else selectedTagIds + cat.id
                        }
                    )
                }
            }
            Button(
                onClick = {
                    if (text.isNotBlank()) {
                        val entity = (existing?.entry ?: CommonplaceEntryEntity(text = text)).copy(
                            text = text,
                            isPoem = isPoem,
                            author = author,
                            source = source,
                            marginalia = marginalia
                        )
                        onSave(entity, selectedTagIds.toList())
                    }
                },
                colors = ButtonDefaults.buttonColors(containerColor = colors.accentCommonplace),
                shape = RoundedCornerShape(12.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Save to Commonplace")
            }
        }
    }
}

@Composable
private fun OcrSelectionScreen(
    blocks: List<OcrBlock>,
    onCancel: () -> Unit,
    onRetake: () -> Unit,
    onExtract: (String, Boolean) -> Unit
) {
    val colors = LocalLocusColors.current
    var selectedIds by remember(blocks) { mutableStateOf(blocks.firstOrNull()?.let { setOf(it.id) } ?: emptySet()) }
    var preserveLineBreaks by remember { mutableStateOf(false) }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onCancel) {
                    Icon(Icons.Rounded.Close, contentDescription = "Close", tint = colors.textPrimary)
                }
                Text("Tap Passages to Extract", fontWeight = FontWeight.Bold, fontSize = 15.sp, color = colors.textPrimary)
                TextButton(onClick = onRetake) {
                    Text("Retake", color = colors.accentCommonplace)
                }
            }
            HorizontalDivider(color = colors.border)

            LazyColumn(
                modifier = Modifier.weight(1f),
                contentPadding = PaddingValues(20.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                items(blocks, key = { it.id }) { block ->
                    val sel = selectedIds.contains(block.id)
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = if (sel) colors.accentCommonplace.copy(alpha = 0.14f) else colors.bgSurface,
                        border = BorderStroke(if (sel) 2.dp else 1.dp, if (sel) colors.accentCommonplace else colors.border),
                        modifier = Modifier.fillMaxWidth().clickable {
                            selectedIds = if (sel) selectedIds - block.id else selectedIds + block.id
                        }
                    ) {
                        Text(
                            text = if (preserveLineBreaks) block.linePreservedText else block.proseText,
                            fontFamily = FontFamily.Serif,
                            fontSize = 15.sp,
                            color = colors.textPrimary,
                            modifier = Modifier.padding(14.dp)
                        )
                    }
                }
            }

            Surface(color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                Column(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Preserve Line Breaks (Poems)", fontSize = 13.5.sp, color = colors.textPrimary)
                        LocusSwitch(
                            checked = preserveLineBreaks,
                            onCheckedChange = { preserveLineBreaks = it },
                            accent = colors.accentCommonplace
                        )
                    }
                    Button(
                        onClick = {
                            val chosen = blocks.filter { selectedIds.contains(it.id) }
                            val joined = chosen.joinToString("\n\n") {
                                if (preserveLineBreaks) it.linePreservedText else it.proseText
                            }
                            if (joined.isNotBlank()) onExtract(joined, preserveLineBreaks)
                        },
                        enabled = selectedIds.isNotEmpty(),
                        colors = ButtonDefaults.buttonColors(containerColor = colors.accentCommonplace),
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("Extract to Commonplace Editor")
                    }
                }
            }
        }
    }
}

@Composable
private fun ShareChooserDialog(
    sharedText: String,
    onDismiss: () -> Unit,
    onSaveToIdeas: (String) -> Unit,
    onSaveToCommonplace: (String) -> Unit
) {
    val colors = LocalLocusColors.current
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        title = { Text("Save to Locus", color = colors.textPrimary, fontWeight = FontWeight.Bold) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(
                    sharedText.take(180) + if (sharedText.length > 180) "…" else "",
                    fontFamily = FontFamily.Serif,
                    fontSize = 14.sp,
                    color = colors.textSecondary
                )
                Button(
                    onClick = { onSaveToCommonplace(sharedText) },
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentCommonplace),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Save to Commonplace")
                }
                OutlinedButton(
                    onClick = { onSaveToIdeas(sharedText) },
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Save to Ideas", color = colors.accentIdeas)
                }
            }
        },
        confirmButton = {},
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Cancel", color = colors.textMuted) }
        }
    )
}

/* ============================================================================
   GLOBAL SEARCH, SETTINGS & TRASH
   ============================================================================ */

@Composable
private fun GlobalSearchScreen(
    tasks: List<TaskEntity>,
    ideas: List<IdeaEntity>,
    commonplace: List<CommonplaceEntryWithTags>,
    onClose: () -> Unit,
    onSelectTask: (TaskEntity) -> Unit,
    onSelectIdea: (IdeaEntity) -> Unit,
    onSelectCommonplace: (CommonplaceEntryWithTags) -> Unit
) {
    val colors = LocalLocusColors.current
    var query by remember { mutableStateOf("") }
    val q = query.trim().lowercase()

    val matchedTasks = remember(tasks, q) {
        if (q.isEmpty()) emptyList()
        else tasks.filter { it.title.lowercase().contains(q) || it.notes.lowercase().contains(q) }
    }
    val matchedIdeas = remember(ideas, q) {
        if (q.isEmpty()) emptyList()
        else ideas.filter { it.text.lowercase().contains(q) }
    }
    val matchedCp = remember(commonplace, q) {
        if (q.isEmpty()) emptyList()
        else commonplace.filter {
            it.entry.text.lowercase().contains(q) ||
                it.entry.author.lowercase().contains(q) ||
                it.entry.source.lowercase().contains(q) ||
                it.entry.marginalia.lowercase().contains(q)
        }
    }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(colors.bgSurface)
                    .padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = onClose) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it },
                    placeholder = { Text("Search tasks, ideas, commonplace…") },
                    singleLine = true,
                    modifier = Modifier.weight(1f).padding(end = 8.dp),
                    shape = RoundedCornerShape(12.dp)
                )
            }
            HorizontalDivider(color = colors.border)

            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(20.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                if (q.isEmpty()) {
                    item { Text("Type to search across all three modules.", color = colors.textMuted, fontSize = 14.sp) }
                } else if (matchedTasks.isEmpty() && matchedIdeas.isEmpty() && matchedCp.isEmpty()) {
                    item { Text("No matches for \"$query\".", color = colors.textMuted, fontSize = 14.sp) }
                } else {
                    if (matchedTasks.isNotEmpty()) {
                        item { Text("TASKS (${matchedTasks.size})", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = colors.textMuted) }
                        items(matchedTasks) { t ->
                            Surface(
                                shape = RoundedCornerShape(12.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth().clickable { onSelectTask(t) }
                            ) {
                                Text(t.title, modifier = Modifier.padding(14.dp), color = colors.textPrimary)
                            }
                        }
                    }
                    if (matchedIdeas.isNotEmpty()) {
                        item { Text("IDEAS (${matchedIdeas.size})", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = colors.textMuted, modifier = Modifier.padding(top = 8.dp)) }
                        items(matchedIdeas) { i ->
                            Surface(
                                shape = RoundedCornerShape(12.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth().clickable { onSelectIdea(i) }
                            ) {
                                Text(i.text, maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(14.dp), color = colors.textPrimary)
                            }
                        }
                    }
                    if (matchedCp.isNotEmpty()) {
                        item { Text("COMMONPLACE (${matchedCp.size})", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = colors.textMuted, modifier = Modifier.padding(top = 8.dp)) }
                        items(matchedCp) { c ->
                            Surface(
                                shape = RoundedCornerShape(12.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth().clickable { onSelectCommonplace(c) }
                            ) {
                                Column(modifier = Modifier.padding(14.dp)) {
                                    Text(c.entry.text, fontFamily = FontFamily.Serif, maxLines = 2, overflow = TextOverflow.Ellipsis, color = colors.textPrimary)
                                    Text("— ${c.entry.author}", fontFamily = FontFamily.Serif, fontStyle = FontStyle.Italic, fontSize = 12.sp, color = colors.textSecondary)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SettingsScreen(
    userPrefs: UserPrefs,
    allCategories: List<CategoryEntity>,
    initialModule: AppModule,
    trashedCount: Int,
    whisperReady: Boolean,
    whisperProgress: Float?,
    whisperStatus: String,
    onDownloadWhisper: () -> Unit,
    onDeleteWhisper: () -> Unit,
    onOpenTrash: () -> Unit,
    onPickBackupFolder: (Uri?) -> Unit,
    onToggleWeeklyBackup: (Boolean) -> Unit,
    onBackupNow: () -> Unit,
    onExportJson: (Uri?) -> Unit,
    onExportMarkdown: (Uri?) -> Unit,
    onRestoreJson: (Uri?) -> Unit,
    onBack: () -> Unit,
    onToggleDark: (Boolean) -> Unit,
    onSetFontScale: (FontScaleOption) -> Unit,
    onAddCategory: (AppModule, String, String, Boolean) -> Unit,
    onUpdateCategory: (CategoryEntity) -> Unit,
    onMoveCategory: (CategoryEntity, Int) -> Unit,
    onDeleteCategory: (CategoryEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    var selectedMod by remember { mutableStateOf(initialModule) }
    var newCatName by remember { mutableStateOf("") }
    var newCatColor by remember { mutableStateOf(CuratedPalette.first().second) }
    var newCatShopping by remember { mutableStateOf(false) }

    val folderPickerLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocumentTree()
    ) { uri -> onPickBackupFolder(uri) }

    val exportJsonLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("application/json")
    ) { uri -> onExportJson(uri) }

    val exportMdLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("text/markdown")
    ) { uri -> onExportMarkdown(uri) }

    val restoreJsonLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocument()
    ) { uri -> onRestoreJson(uri) }

    val modCats = remember(allCategories, selectedMod) { allCategories.filter { it.module == selectedMod } }
    val lastBackupText = remember(userPrefs.lastBackupEpochMs) {
        val ms = userPrefs.lastBackupEpochMs
        if (ms == null) "Never backed up yet"
        else {
            val fmt = DateTimeFormatter.ofPattern("MMM d, h:mm a").withZone(ZoneId.systemDefault())
            "Last backup: ${fmt.format(Instant.ofEpochMilli(ms))}"
        }
    }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                Text("Settings & Categories", fontWeight = FontWeight.Bold, fontSize = 16.sp, color = colors.textPrimary)
            }
            HorizontalDivider(color = colors.border)

            Column(
                modifier = Modifier
                    .weight(1f)
                    .imePadding()
                    .verticalScroll(rememberScrollState())
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(20.dp)
            ) {
                // Appearance Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                        Text("Appearance", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("Dark Mode (Soft OLED)", fontSize = 14.sp, color = colors.textPrimary)
                            LocusSwitch(
                                checked = userPrefs.darkMode,
                                onCheckedChange = onToggleDark,
                                accent = colors.accentTasks
                            )
                        }

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("Text Size", fontSize = 14.sp, color = colors.textPrimary)
                            Text(userPrefs.fontScale.fullLabel, fontSize = 12.sp, color = colors.textMuted)
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            FontScaleOption.entries.forEach { opt ->
                                val selected = userPrefs.fontScale == opt
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = if (selected) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                    border = BorderStroke(1.dp, if (selected) colors.accentTasks else colors.border),
                                    modifier = Modifier.weight(1f).clickable { onSetFontScale(opt) }
                                ) {
                                    Box(modifier = Modifier.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                                        Text(
                                            opt.shortLabel,
                                            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                            color = if (selected) colors.accentTasks else colors.textSecondary
                                        )
                                    }
                                }
                            }
                        }
                    }
                }

                // Offline Voice Transcription (Whisper) Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text("Offline Voice Transcription (Whisper)", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)
                        Text(
                            text = when {
                                whisperStatus.isNotBlank() -> whisperStatus
                                whisperReady -> "Whisper small.en installed (100% offline)"
                                else -> "Download Whisper small.en (~375 MB) once to transcribe voice memos completely offline."
                            },
                            fontSize = 12.5.sp,
                            color = colors.textSecondary
                        )
                        if (whisperProgress != null) {
                            LinearProgressIndicator(
                                progress = { whisperProgress.coerceIn(0f, 1f) },
                                color = colors.accentIdeas,
                                trackColor = colors.bgSurfaceAlt,
                                modifier = Modifier.fillMaxWidth().clip(CircleShape)
                            )
                        } else if (whisperReady) {
                            OutlinedButton(
                                onClick = onDeleteWhisper,
                                colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Text("Remove Whisper Model")
                            }
                        } else {
                            Button(
                                onClick = onDownloadWhisper,
                                colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Text("Download Whisper small.en (~375 MB)")
                            }
                        }
                    }
                }

                // Backups & Restore Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("Backups & Restore", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)
                        Text(lastBackupText, fontSize = 12.sp, color = colors.textMuted)

                        OutlinedButton(
                            onClick = { folderPickerLauncher.launch(null) },
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text(if (userPrefs.backupFolderUri.isNullOrBlank()) "Choose Auto-Backup Folder" else "Change Auto-Backup Folder")
                        }

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("Weekly Auto-Backup", fontSize = 13.5.sp, color = colors.textPrimary)
                            LocusSwitch(
                                checked = userPrefs.weeklyAutoBackup,
                                onCheckedChange = onToggleWeeklyBackup,
                                accent = colors.accentTasks
                            )
                        }

                        if (!userPrefs.backupFolderUri.isNullOrBlank()) {
                            Button(
                                onClick = onBackupNow,
                                colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Text("Back Up to Folder Now (JSON + Markdown)")
                            }
                        }

                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            OutlinedButton(
                                onClick = { exportJsonLauncher.launch("locus-backup.json") },
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.weight(1f)
                            ) {
                                Text("Export JSON", fontSize = 12.5.sp)
                            }
                            OutlinedButton(
                                onClick = { exportMdLauncher.launch("locus-export.md") },
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.weight(1f)
                            ) {
                                Text("Export .md", fontSize = 12.5.sp)
                            }
                        }

                        OutlinedButton(
                            onClick = { restoreJsonLauncher.launch(arrayOf("application/json", "text/plain", "*/*")) },
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Restore from locus-backup.json")
                        }

                        HorizontalDivider(color = colors.border)

                        OutlinedButton(
                            onClick = onOpenTrash,
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Icon(Icons.Rounded.DeleteOutline, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(8.dp))
                            Text(if (trashedCount > 0) "Trash ($trashedCount deleted items)" else "Trash (Empty)")
                        }
                    }
                }

                // Category Manager Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("Customizable Categories", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)

                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                            AppModule.entries.forEach { mod ->
                                val sel = selectedMod == mod
                                val modAccent = colors.accentFor(mod)
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = if (sel) modAccent.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                    border = BorderStroke(1.dp, if (sel) modAccent else colors.border),
                                    modifier = Modifier.weight(1f).clickable { selectedMod = mod }
                                ) {
                                    Box(modifier = Modifier.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                                        Text(
                                            when (mod) {
                                                AppModule.TASKS -> "Tasks"
                                                AppModule.IDEAS -> "Ideas"
                                                AppModule.COMMONPLACE -> "Common."
                                            },
                                            fontSize = 12.sp,
                                            fontWeight = if (sel) FontWeight.Bold else FontWeight.Medium,
                                            color = if (sel) modAccent else colors.textSecondary
                                        )
                                    }
                                }
                            }
                        }

                        modCats.forEachIndexed { idx, cat ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(12.dp))
                                    .background(colors.bgSurfaceAlt)
                                    .padding(horizontal = 12.dp, vertical = 10.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                Box(modifier = Modifier.size(10.dp).clip(CircleShape).background(parseHexColor(cat.colorHex)))
                                Text(cat.name, modifier = Modifier.weight(1f), fontSize = 14.sp, color = colors.textPrimary)
                                if (selectedMod == AppModule.TASKS) {
                                    Text(
                                        text = if (cat.shoppingMode) "Shopping" else "Standard",
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.SemiBold,
                                        color = if (cat.shoppingMode) colors.accentTasks else colors.textMuted,
                                        modifier = Modifier
                                            .clip(CircleShape)
                                            .background(if (cat.shoppingMode) colors.accentTasks.copy(alpha = 0.14f) else colors.bgSurface)
                                            .clickable { onUpdateCategory(cat.copy(shoppingMode = !cat.shoppingMode)) }
                                            .padding(horizontal = 8.dp, vertical = 4.dp)
                                    )
                                }
                                if (idx > 0) {
                                    Icon(
                                        Icons.Rounded.KeyboardArrowUp,
                                        contentDescription = "Move Up",
                                        tint = colors.textSecondary,
                                        modifier = Modifier.size(20.dp).clickable { onMoveCategory(cat, -1) }
                                    )
                                }
                                if (idx < modCats.lastIndex) {
                                    Icon(
                                        Icons.Rounded.KeyboardArrowDown,
                                        contentDescription = "Move Down",
                                        tint = colors.textSecondary,
                                        modifier = Modifier.size(20.dp).clickable { onMoveCategory(cat, 1) }
                                    )
                                }
                                if (modCats.size > 1) {
                                    Icon(
                                        Icons.Rounded.Close,
                                        contentDescription = "Delete Category",
                                        tint = colors.danger,
                                        modifier = Modifier.size(18.dp).clickable { onDeleteCategory(cat) }
                                    )
                                }
                            }
                        }

                        HorizontalDivider(color = colors.border)

                        OutlinedTextField(
                            value = newCatName,
                            onValueChange = { newCatName = it },
                            placeholder = { Text("New category name…") },
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(12.dp)
                        )

                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            CuratedPalette.forEach { (_, hex) ->
                                val picked = newCatColor == hex
                                Box(
                                    modifier = Modifier
                                        .size(26.dp)
                                        .clip(CircleShape)
                                        .background(parseHexColor(hex))
                                        .border(
                                            width = if (picked) 2.5.dp else 0.dp,
                                            color = if (picked) colors.textPrimary else Color.Transparent,
                                            shape = CircleShape
                                        )
                                        .clickable { newCatColor = hex }
                                )
                            }
                        }

                        if (selectedMod == AppModule.TASKS) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text("Shopping List Mode", fontSize = 13.5.sp, color = colors.textPrimary)
                                LocusSwitch(
                                    checked = newCatShopping,
                                    onCheckedChange = { newCatShopping = it },
                                    accent = colors.accentTasks
                                )
                            }
                        }

                        Button(
                            onClick = {
                                if (newCatName.isNotBlank()) {
                                    onAddCategory(selectedMod, newCatName, newCatColor, newCatShopping)
                                    newCatName = ""
                                    newCatShopping = false
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = colors.accentFor(selectedMod)),
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Add Category")
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun TrashScreen(
    trashedIdeas: List<IdeaEntity>,
    trashedCommonplace: List<CommonplaceEntryWithTags>,
    onBack: () -> Unit,
    onRestoreIdea: (IdeaEntity) -> Unit,
    onDeleteIdeaForever: (IdeaEntity) -> Unit,
    onRestoreCommonplace: (CommonplaceEntryEntity) -> Unit,
    onDeleteCommonplaceForever: (CommonplaceEntryEntity) -> Unit,
    onEmptyTrash: () -> Unit
) {
    val colors = LocalLocusColors.current
    val isEmpty = trashedIdeas.isEmpty() && trashedCommonplace.isEmpty()
    var confirmEmpty by remember { mutableStateOf(false) }

    if (confirmEmpty) {
        AlertDialog(
            onDismissRequest = { confirmEmpty = false },
            containerColor = colors.bgSurface,
            title = { Text("Empty Trash?", color = colors.textPrimary, fontWeight = FontWeight.Bold) },
            text = {
                Text(
                    "This will permanently delete all trashed ideas, voice recordings, and commonplace passages.",
                    color = colors.textSecondary
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    confirmEmpty = false
                    onEmptyTrash()
                }) {
                    Text("Empty Trash", color = colors.danger, fontWeight = FontWeight.Bold)
                }
            },
            dismissButton = {
                TextButton(onClick = { confirmEmpty = false }) {
                    Text("Cancel", color = colors.textSecondary)
                }
            }
        )
    }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                    }
                    Text("Trash", fontWeight = FontWeight.Bold, fontSize = 16.sp, color = colors.textPrimary)
                }
                if (!isEmpty) {
                    TextButton(onClick = { confirmEmpty = true }) {
                        Text("Empty", color = colors.danger, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
            HorizontalDivider(color = colors.border)

            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                if (isEmpty) {
                    item {
                        Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                            Text("Trash is empty.", color = colors.textMuted, fontSize = 14.sp)
                        }
                    }
                } else {
                    if (trashedIdeas.isNotEmpty()) {
                        item {
                            Text(
                                "IDEAS (${trashedIdeas.size})",
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                color = colors.textMuted
                            )
                        }
                        items(trashedIdeas, key = { "trash_idea_${it.id}" }) { idea ->
                            Surface(
                                shape = RoundedCornerShape(14.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Text(
                                        text = idea.text,
                                        color = colors.textPrimary,
                                        fontSize = 14.sp,
                                        maxLines = 3,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        OutlinedButton(
                                            onClick = { onRestoreIdea(idea) },
                                            shape = RoundedCornerShape(10.dp),
                                            modifier = Modifier.weight(1f)
                                        ) {
                                            Text("Restore", fontSize = 12.5.sp, color = colors.accentIdeas)
                                        }
                                        OutlinedButton(
                                            onClick = { onDeleteIdeaForever(idea) },
                                            colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                                            shape = RoundedCornerShape(10.dp),
                                            modifier = Modifier.weight(1f)
                                        ) {
                                            Text("Delete Forever", fontSize = 12.5.sp)
                                        }
                                    }
                                }
                            }
                        }
                    }

                    if (trashedCommonplace.isNotEmpty()) {
                        item {
                            Text(
                                "COMMONPLACE (${trashedCommonplace.size})",
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                color = colors.textMuted,
                                modifier = Modifier.padding(top = if (trashedIdeas.isNotEmpty()) 6.dp else 0.dp)
                            )
                        }
                        items(trashedCommonplace, key = { "trash_cp_${it.entry.id}" }) { item ->
                            Surface(
                                shape = RoundedCornerShape(14.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Text(
                                        text = item.entry.text,
                                        fontFamily = FontFamily.Serif,
                                        color = colors.textPrimary,
                                        fontSize = 15.sp,
                                        maxLines = 3,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    Text(
                                        text = "— ${item.entry.author}",
                                        fontFamily = FontFamily.Serif,
                                        fontStyle = FontStyle.Italic,
                                        color = colors.textSecondary,
                                        fontSize = 12.5.sp
                                    )
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        OutlinedButton(
                                            onClick = { onRestoreCommonplace(item.entry) },
                                            shape = RoundedCornerShape(10.dp),
                                            modifier = Modifier.weight(1f)
                                        ) {
                                            Text("Restore", fontSize = 12.5.sp, color = colors.accentCommonplace)
                                        }
                                        OutlinedButton(
                                            onClick = { onDeleteCommonplaceForever(item.entry) },
                                            colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                                            shape = RoundedCornerShape(10.dp),
                                            modifier = Modifier.weight(1f)
                                        ) {
                                            Text("Delete Forever", fontSize = 12.5.sp)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
"""

# ==============================================================================
# 8. MAIN ACTIVITY
# ==============================================================================

FILES["app/src/main/java/com/locus/app/MainActivity.kt"] = r"""package com.locus.app

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.viewmodel.compose.viewModel
import com.locus.app.ui.LocusApp
import com.locus.app.ui.LocusViewModel
import com.locus.app.ui.WidgetLaunchAction

class MainActivity : ComponentActivity() {

    companion object {
        const val ACTION_OPEN_VOICE_RECORDER = "com.locus.app.action.OPEN_VOICE_RECORDER"
        const val ACTION_OPEN_TASKS = "com.locus.app.action.OPEN_TASKS"
        const val ACTION_OPEN_NEW_TASK = "com.locus.app.action.OPEN_NEW_TASK"
        const val ACTION_OPEN_COMMONPLACE = "com.locus.app.action.OPEN_COMMONPLACE"
        const val EXTRA_CATEGORY_ID = "extra_category_id"
        const val EXTRA_COMMONPLACE_ID = "extra_commonplace_id"
    }

    private var incomingSharedText by mutableStateOf<String?>(null)
    private var incomingWidgetAction by mutableStateOf<WidgetLaunchAction?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        handleIntent(intent)
        enableEdgeToEdge()
        setContent {
            val vm: LocusViewModel = viewModel()
            LocusApp(
                viewModel = vm,
                sharedText = incomingSharedText,
                onConsumeSharedText = { incomingSharedText = null },
                widgetAction = incomingWidgetAction,
                onConsumeWidgetAction = { incomingWidgetAction = null }
            )
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: Intent?) {
        when (intent?.action) {
            Intent.ACTION_SEND -> {
                if (intent.type == "text/plain") {
                    val text = intent.getStringExtra(Intent.EXTRA_TEXT)?.trim()
                    if (!text.isNullOrBlank()) {
                        incomingSharedText = text
                    }
                }
            }
            ACTION_OPEN_VOICE_RECORDER -> {
                incomingWidgetAction = WidgetLaunchAction("VOICE", nonce = System.nanoTime())
            }
            ACTION_OPEN_TASKS -> {
                val catId = intent.getLongExtra(EXTRA_CATEGORY_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction("TASKS", categoryId = catId, nonce = System.nanoTime())
            }
            ACTION_OPEN_NEW_TASK -> {
                val catId = intent.getLongExtra(EXTRA_CATEGORY_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction("NEW_TASK", categoryId = catId, nonce = System.nanoTime())
            }
            ACTION_OPEN_COMMONPLACE -> {
                val cpId = intent.getLongExtra(EXTRA_COMMONPLACE_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction("COMMONPLACE", commonplaceId = cpId, nonce = System.nanoTime())
            }
        }
    }
}
"""

# ==============================================================================
# WRITE ALL FILES
# ==============================================================================

def main() -> None:
    root = Path.cwd()
    # Remove any stale Kotlin files from earlier versions (e.g., OcrProcessor.kt)
    java_root = root / "app/src/main/java"
    if java_root.exists():
        expected_kt = {root / p for p in FILES if p.endswith(".kt")}
        for existing_kt in java_root.rglob("*.kt"):
            if existing_kt not in expected_kt:
                existing_kt.unlink()
                print(f"  ✗ removed stale {existing_kt.relative_to(root)}")

    created = 0
    for rel_path, content in FILES.items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        if rel_path.endswith(".sh"):
            target.chmod(0o755)
        created += 1
        print(f"  ✓ {rel_path}")

    print(f"\nGenerated {created} files for Locus (Phase 3B) in {root}")
    print("\nNext steps in GitHub Codespaces:")
    print("  1. bash scripts/setup_signing_secrets.sh   # one-time permanent signing key setup")
    print("  2. git add .")
    print('  3. git commit -m "Phase 3B: Widgets, Quick Settings tile & automated signing"')
    print("  4. git push origin main")
    print("\nThen open the Actions tab on GitHub to download locus-release-apk for your Pixel 9!")


if __name__ == "__main__":
    main()