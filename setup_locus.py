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

# On-device Whisper models (Phase 2 — too large for Git)
app/src/main/assets/models/*.bin
app/src/main/assets/models/*.onnx
"""

FILES[".github/workflows/build-apk.yml"] = r"""name: Build Locus APK

on:
  push:
    branches: [ main ]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest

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

      - name: Build Debug APK
        run: gradle assembleDebug

      - name: Upload APK Artifact
        uses: actions/upload-artifact@v4
        with:
          name: locus-debug-apk
          path: app/build/outputs/apk/debug/app-debug.apk
          retention-days: 14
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
        versionCode = 1
        versionName = "0.1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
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
}
"""

FILES["app/proguard-rules.pro"] = r"""# Keep Room entities & DAOs
-keep class com.locus.app.data.local.** { *; }
"""

# ==============================================================================
# 3. ANDROID MANIFEST & RESOURCES
# ==============================================================================

FILES["app/src/main/AndroidManifest.xml"] = r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <application
        android:allowBackup="true"
        android:icon="@mipmap/ic_launcher"
        android:roundIcon="@mipmap/ic_launcher_round"
        android:label="@string/app_name"
        android:supportsRtl="true"
        android:theme="@style/Theme.Locus">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>

</manifest>
"""

FILES["app/src/main/res/values/strings.xml"] = r"""<resources>
    <string name="app_name">Locus</string>
</resources>
"""

FILES["app/src/main/res/values/themes.xml"] = r"""<resources>
    <style name="Theme.Locus" parent="android:Theme.Material.Light.NoActionBar">
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
    </style>
</resources>
"""

FILES["app/src/main/res/drawable/ic_launcher_background.xml"] = r"""<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <solid android:color="#FAF9F6" />
</shape>
"""

FILES["app/src/main/res/drawable/ic_launcher_foreground.xml"] = r"""<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#5A7D6C"
        android:pathData="M34,26 L74,26 C77.3,26 80,28.7 80,32 L80,76 C80,79.3 77.3,82 74,82 L34,82 C30.7,82 28,79.3 28,76 L28,32 C28,28.7 30.7,26 34,26 Z" />
    <path
        android:fillColor="#FAF9F6"
        android:pathData="M36,34 L72,34 L72,74 L36,74 Z" />
    <path
        android:fillColor="#B55D4C"
        android:pathData="M58,34 L66,34 L66,54 L62,50 L58,54 Z" />
    <path
        android:fillColor="#5A7D6C"
        android:pathData="M42,44 L54,44 L54,47 L42,47 Z" />
    <path
        android:fillColor="#5A7D6C"
        android:pathData="M42,52 L54,52 L54,55 L42,55 Z" />
    <path
        android:fillColor="#5A7D6C"
        android:pathData="M42,60 L66,60 L66,63 L42,63 Z" />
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
import androidx.sqlite.db.SupportSQLiteDatabase
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.launch
import java.time.LocalDate

enum class AppModule { TASKS, IDEAS, COMMONPLACE }

enum class RecurrenceRule(val label: String) {
    NONE("None"),
    DAILY("Daily"),
    WEEKLY("Weekly"),
    MONTHLY("Monthly")
}

enum class TranscriptionStatus { NONE, PENDING, DONE, FAILED }

class LocusTypeConverters {
    @TypeConverter fun fromModule(value: AppModule): String = value.name
    @TypeConverter fun toModule(value: String): AppModule = AppModule.valueOf(value)

    @TypeConverter fun fromRecurrence(value: RecurrenceRule): String = value.name
    @TypeConverter fun toRecurrence(value: String): RecurrenceRule = RecurrenceRule.valueOf(value)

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
    val createdAt: Long = System.currentTimeMillis()
)

@Entity(tableName = "commonplace_entries")
data class CommonplaceEntryEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val text: String,
    val isPoem: Boolean = false,
    val author: String = "Unknown",
    val source: String = "",
    val marginalia: String = "",
    val createdAt: Long = System.currentTimeMillis()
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
            val nextDate = when (task.recurrence) {
                RecurrenceRule.DAILY -> baseDate.plusDays(1)
                RecurrenceRule.WEEKLY -> baseDate.plusWeeks(1)
                RecurrenceRule.MONTHLY -> baseDate.plusMonths(1)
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
    version = 1,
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

        fun getInstance(context: Context): LocusDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    LocusDatabase::class.java,
                    "locus.db"
                )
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
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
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

data class UserPrefs(
    val darkMode: Boolean = false,
    val fontScale: FontScaleOption = FontScaleOption.MEDIUM
)

class LocusPreferences(private val context: Context) {
    private val KEY_DARK_MODE = booleanPreferencesKey("dark_mode")
    private val KEY_FONT_SCALE = stringPreferencesKey("font_scale")

    val userPrefs: Flow<UserPrefs> = context.dataStore.data.map { prefs ->
        val dark = prefs[KEY_DARK_MODE] ?: false
        val scaleName = prefs[KEY_FONT_SCALE] ?: FontScaleOption.MEDIUM.name
        val scale = runCatching { FontScaleOption.valueOf(scaleName) }.getOrDefault(FontScaleOption.MEDIUM)
        UserPrefs(darkMode = dark, fontScale = scale)
    }

    suspend fun setDarkMode(enabled: Boolean) {
        context.dataStore.edit { it[KEY_DARK_MODE] = enabled }
    }

    suspend fun setFontScale(option: FontScaleOption) {
        context.dataStore.edit { it[KEY_FONT_SCALE] = option.name }
    }
}
"""

# ==============================================================================
# 5. THEME: WARM MINIMALIST (PAPER & INK / SOFT OLED)
# ==============================================================================

FILES["app/src/main/java/com/locus/app/ui/theme/LocusTheme.kt"] = r"""package com.locus.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import com.locus.app.data.local.AppModule
import com.locus.app.data.preferences.FontScaleOption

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
    val danger: Color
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
    border = Color(0xFFE8E5DF),
    textPrimary = Color(0xFF1F1E1C),
    textSecondary = Color(0xFF6B6863),
    textMuted = Color(0xFF9A968E),
    accentTasks = Color(0xFF5A7D6C),
    accentIdeas = Color(0xFFC88A36),
    accentCommonplace = Color(0xFFB55D4C),
    danger = Color(0xFFB84A39)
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
    danger = Color(0xFFE07060)
)

val LocalLocusColors = staticCompositionLocalOf { LightLocusColors }
val LocalFontScale = staticCompositionLocalOf { 1.0f }

fun parseHexColor(hex: String): Color =
    runCatching { Color(android.graphics.Color.parseColor(hex)) }.getOrDefault(Color(0xFF5A7D6C))

@Composable
fun LocusTheme(
    darkTheme: Boolean,
    fontScale: FontScaleOption,
    activeModule: AppModule,
    content: @Composable () -> Unit
) {
    val palette = if (darkTheme) DarkLocusColors else LightLocusColors
    val accent = palette.accentFor(activeModule)
    val s = fontScale.multiplier

    val m3Scheme = if (darkTheme) {
        darkColorScheme(
            primary = accent,
            onPrimary = Color.White,
            background = palette.bgApp,
            onBackground = palette.textPrimary,
            surface = palette.bgSurface,
            onSurface = palette.textPrimary,
            surfaceVariant = palette.bgSurfaceAlt,
            onSurfaceVariant = palette.textSecondary,
            outline = palette.border,
            error = palette.danger
        )
    } else {
        lightColorScheme(
            primary = accent,
            onPrimary = Color.White,
            background = palette.bgApp,
            onBackground = palette.textPrimary,
            surface = palette.bgSurface,
            onSurface = palette.textPrimary,
            surfaceVariant = palette.bgSurfaceAlt,
            onSurfaceVariant = palette.textSecondary,
            outline = palette.border,
            error = palette.danger
        )
    }

    val typography = Typography(
        headlineSmall = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Bold, fontSize = 24.sp),
        titleMedium = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.SemiBold, fontSize = (16 * s).sp),
        bodyLarge = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Normal, fontSize = (15 * s).sp, lineHeight = (22 * s).sp),
        bodyMedium = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Normal, fontSize = (14 * s).sp, lineHeight = (20 * s).sp),
        labelMedium = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Medium, fontSize = 12.sp)
    )

    CompositionLocalProvider(
        LocalLocusColors provides palette,
        LocalFontScale provides s
    ) {
        MaterialTheme(
            colorScheme = m3Scheme,
            typography = typography,
            content = content
        )
    }
}
"""

# ==============================================================================
# 6. VIEWMODEL
# ==============================================================================

FILES["app/src/main/java/com/locus/app/ui/LocusViewModel.kt"] = r"""package com.locus.app.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.locus.app.data.local.*
import com.locus.app.data.preferences.FontScaleOption
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.data.preferences.UserPrefs
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import java.time.LocalDate

class LocusViewModel(application: Application) : AndroidViewModel(application) {

    private val db = LocusDatabase.getInstance(application)
    private val prefs = LocusPreferences(application)

    val userPrefs: StateFlow<UserPrefs> = prefs.userPrefs
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), UserPrefs())

    val allCategories: StateFlow<List<CategoryEntity>> = db.categoryDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val tasks: StateFlow<List<TaskEntity>> = db.taskDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val ideas: StateFlow<List<IdeaEntity>> = db.ideaDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val commonplaceEntries: StateFlow<List<CommonplaceEntryWithTags>> = db.commonplaceDao().observeAllWithTags()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    // --- Preferences ---
    fun setDarkMode(enabled: Boolean) = viewModelScope.launch { prefs.setDarkMode(enabled) }
    fun setFontScale(option: FontScaleOption) = viewModelScope.launch { prefs.setFontScale(option) }
    fun cycleFontScale() = viewModelScope.launch { prefs.setFontScale(userPrefs.value.fontScale.next()) }

    // --- Categories ---
    fun addCategory(module: AppModule, name: String, colorHex: String, shoppingMode: Boolean) = viewModelScope.launch {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) return@launch
        val count = allCategories.value.count { it.module == module }
        db.categoryDao().insert(
            CategoryEntity(
                module = module,
                name = trimmed,
                colorHex = colorHex,
                shoppingMode = if (module == AppModule.TASKS) shoppingMode else false,
                sortOrder = count
            )
        )
    }

    fun updateCategory(category: CategoryEntity) = viewModelScope.launch {
        db.categoryDao().update(category)
    }

    fun deleteCategory(category: CategoryEntity) = viewModelScope.launch {
        val sameModuleCount = allCategories.value.count { it.module == category.module }
        if (sameModuleCount > 1) {
            db.categoryDao().delete(category)
        }
    }

    // --- Tasks ---
    fun saveTask(task: TaskEntity) = viewModelScope.launch {
        if (task.title.isBlank()) return@launch
        db.taskDao().upsert(task.copy(title = task.title.trim(), notes = task.notes.trim()))
    }

    fun toggleTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().toggleTaskCompletion(task)
    }

    fun deleteTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().delete(task)
    }

    fun uncheckCompletedTasks(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().uncheckCompleted(categoryId)
    }

    fun clearCompletedTasks(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().clearCompleted(categoryId)
    }

    // --- Ideas ---
    fun saveIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (idea.text.isBlank()) return@launch
        db.ideaDao().upsert(idea.copy(text = idea.text.trim()))
    }

    fun toggleArchiveIdea(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().upsert(idea.copy(archived = !idea.archived))
    }

    fun deleteIdea(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().delete(idea)
    }

    fun promoteIdeaToTask(idea: IdeaEntity) = viewModelScope.launch {
        val defaultTaskCat = allCategories.value.firstOrNull { it.module == AppModule.TASKS }?.id
        val firstLine = idea.text.lines().firstOrNull()?.take(80)?.trim().orEmpty()
        if (firstLine.isNotEmpty()) {
            db.taskDao().upsert(
                TaskEntity(
                    title = firstLine,
                    categoryId = defaultTaskCat,
                    dueDateEpochDay = LocalDate.now().toEpochDay(),
                    notes = idea.text
                )
            )
        }
    }

    // --- Commonplace ---
    fun saveCommonplace(entry: CommonplaceEntryEntity, tagIds: List<Long>) = viewModelScope.launch {
        if (entry.text.isBlank()) return@launch
        val cleaned = entry.copy(
            text = if (entry.isPoem) entry.text else entry.text.trim(),
            author = entry.author.trim().ifEmpty { "Unknown" },
            source = entry.source.trim(),
            marginalia = entry.marginalia.trim()
        )
        db.commonplaceDao().saveEntryWithTags(cleaned, tagIds)
    }

    fun deleteCommonplace(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        db.commonplaceDao().deleteEntry(entry)
    }
}
"""

# ==============================================================================
# 7. JETPACK COMPOSE UI (ALL 3 MODULES + SEARCH + SETTINGS)
# ==============================================================================

FILES["app/src/main/java/com/locus/app/ui/LocusApp.kt"] = r"""package com.locus.app.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.locus.app.data.local.*
import com.locus.app.data.preferences.FontScaleOption
import com.locus.app.ui.theme.*
import kotlinx.coroutines.launch
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LocusApp(viewModel: LocusViewModel) {
    val userPrefs by viewModel.userPrefs.collectAsStateWithLifecycle()
    val allCategories by viewModel.allCategories.collectAsStateWithLifecycle()
    val tasks by viewModel.tasks.collectAsStateWithLifecycle()
    val ideas by viewModel.ideas.collectAsStateWithLifecycle()
    val commonplaceEntries by viewModel.commonplaceEntries.collectAsStateWithLifecycle()

    var activeModule by remember { mutableStateOf(AppModule.TASKS) }
    var selectedTaskCatId by remember { mutableStateOf<Long?>(null) }
    var selectedIdeaCatId by remember { mutableStateOf<Long?>(null) }
    var selectedCpCatId by remember { mutableStateOf<Long?>(null) }

    var showArchivedIdeas by remember { mutableStateOf(false) }
    var completedExpanded by remember { mutableStateOf(true) }

    // Active Overlays / Modals
    var editingTask by remember { mutableStateOf<TaskEntity?>(null) }
    var showTaskSheet by remember { mutableStateOf(false) }

    var showNewIdeaSheet by remember { mutableStateOf(false) }
    var viewingIdeaId by remember { mutableStateOf<Long?>(null) }

    var viewingCpId by remember { mutableStateOf<Long?>(null) }
    var editingCp by remember { mutableStateOf<CommonplaceEntryWithTags?>(null) }
    var showCpEditor by remember { mutableStateOf(false) }

    var showSearch by remember { mutableStateOf(false) }
    var showSettings by remember { mutableStateOf(false) }

    val snackbarHostState = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    fun toast(msg: String) = scope.launch {
        snackbarHostState.currentSnackbarData?.dismiss()
        snackbarHostState.showSnackbar(msg, duration = SnackbarDuration.Short)
    }

    LocusTheme(
        darkTheme = userPrefs.darkMode,
        fontScale = userPrefs.fontScale,
        activeModule = activeModule
    ) {
        val colors = LocalLocusColors.current
        val accent = colors.accentFor(activeModule)

        val moduleCategories = remember(allCategories, activeModule) {
            allCategories.filter { it.module == activeModule }
        }
        val activeSelectedCatId = when (activeModule) {
            AppModule.TASKS -> selectedTaskCatId
            AppModule.IDEAS -> selectedIdeaCatId
            AppModule.COMMONPLACE -> selectedCpCatId
        }

        Scaffold(
            containerColor = colors.bgApp,
            snackbarHost = { SnackbarHost(snackbarHostState) },
            topBar = {
                Column(modifier = Modifier.background(colors.bgApp).statusBarsPadding()) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 20.dp, vertical = 12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(
                            text = when (activeModule) {
                                AppModule.TASKS -> "Tasks"
                                AppModule.IDEAS -> "Ideas"
                                AppModule.COMMONPLACE -> "Commonplace"
                            },
                            style = MaterialTheme.typography.headlineSmall,
                            color = colors.textPrimary
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            if (activeModule == AppModule.COMMONPLACE && commonplaceEntries.isNotEmpty()) {
                                IconButton(onClick = {
                                    viewingCpId = commonplaceEntries.random().entry.id
                                }) {
                                    Icon(Icons.Rounded.Shuffle, contentDescription = "Random Passage", tint = colors.textSecondary)
                                }
                            }
                            IconButton(onClick = { showSearch = true }) {
                                Icon(Icons.Rounded.Search, contentDescription = "Global Search", tint = colors.textSecondary)
                            }
                            IconButton(onClick = { showSettings = true }) {
                                Icon(Icons.Rounded.Settings, contentDescription = "Settings", tint = colors.textSecondary)
                            }
                        }
                    }

                    // Category Filter Strip
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState())
                            .padding(horizontal = 20.dp)
                            .padding(bottom = 12.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        CategoryFilterChip(
                            label = "All",
                            colorHex = null,
                            selected = activeSelectedCatId == null,
                            accent = accent,
                            onClick = {
                                when (activeModule) {
                                    AppModule.TASKS -> selectedTaskCatId = null
                                    AppModule.IDEAS -> selectedIdeaCatId = null
                                    AppModule.COMMONPLACE -> selectedCpCatId = null
                                }
                            }
                        )
                        moduleCategories.forEach { cat ->
                            CategoryFilterChip(
                                label = cat.name,
                                colorHex = cat.colorHex,
                                selected = activeSelectedCatId == cat.id,
                                accent = accent,
                                onClick = {
                                    when (activeModule) {
                                        AppModule.TASKS -> selectedTaskCatId = cat.id
                                        AppModule.IDEAS -> selectedIdeaCatId = cat.id
                                        AppModule.COMMONPLACE -> selectedCpCatId = cat.id
                                    }
                                }
                            )
                        }
                        Surface(
                            shape = CircleShape,
                            color = Color.Transparent,
                            border = BorderStroke(1.dp, colors.border),
                            modifier = Modifier.clickable { showSettings = true }
                        ) {
                            Text(
                                text = "+ Manage",
                                fontSize = 13.sp,
                                color = colors.textMuted,
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 7.dp)
                            )
                        }
                    }
                }
            },
            floatingActionButton = {
                FloatingActionButton(
                    onClick = {
                        when (activeModule) {
                            AppModule.TASKS -> {
                                editingTask = null
                                showTaskSheet = true
                            }
                            AppModule.IDEAS -> showNewIdeaSheet = true
                            AppModule.COMMONPLACE -> {
                                editingCp = null
                                showCpEditor = true
                            }
                        }
                    },
                    containerColor = accent,
                    contentColor = Color.White,
                    shape = RoundedCornerShape(18.dp)
                ) {
                    Icon(Icons.Rounded.Add, contentDescription = "Add")
                }
            },
            bottomBar = {
                NavigationBar(
                    containerColor = colors.bgSurface,
                    tonalElevation = 0.dp
                ) {
                    val items = listOf(
                        Triple(AppModule.TASKS, "Tasks", Icons.Rounded.TaskAlt),
                        Triple(AppModule.IDEAS, "Ideas", Icons.Rounded.Lightbulb),
                        Triple(AppModule.COMMONPLACE, "Commonplace", Icons.Rounded.Book)
                    )
                    items.forEach { (mod, label, icon) ->
                        val selected = activeModule == mod
                        val modAccent = colors.accentFor(mod)
                        NavigationBarItem(
                            selected = selected,
                            onClick = { activeModule = mod },
                            icon = { Icon(icon, contentDescription = label) },
                            label = { Text(label, fontSize = 11.sp, fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium) },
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
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(innerPadding)
            ) {
                when (activeModule) {
                    AppModule.TASKS -> TasksFeed(
                        tasks = tasks,
                        categories = allCategories.filter { it.module == AppModule.TASKS },
                        selectedCatId = selectedTaskCatId,
                        completedExpanded = completedExpanded,
                        onToggleCompletedExpanded = { completedExpanded = !completedExpanded },
                        onToggleTask = { task ->
                            viewModel.toggleTask(task)
                            if (!task.completed && task.recurrence != RecurrenceRule.NONE) {
                                toast("Recurring task advanced (${task.recurrence.label})")
                            }
                        },
                        onEditTask = { task ->
                            editingTask = task
                            showTaskSheet = true
                        },
                        onUncheckAll = {
                            viewModel.uncheckCompletedTasks(selectedTaskCatId)
                            toast("Items unchecked for next trip")
                        },
                        onClearCompleted = {
                            viewModel.clearCompletedTasks(selectedTaskCatId)
                            toast("Completed items cleared")
                        }
                    )

                    AppModule.IDEAS -> IdeasFeed(
                        ideas = ideas,
                        categories = allCategories.filter { it.module == AppModule.IDEAS },
                        selectedCatId = selectedIdeaCatId,
                        showArchived = showArchivedIdeas,
                        onToggleShowArchived = { showArchivedIdeas = !showArchivedIdeas },
                        onOpenIdea = { viewingIdeaId = it.id }
                    )

                    AppModule.COMMONPLACE -> CommonplaceFeed(
                        entries = commonplaceEntries,
                        selectedCatId = selectedCpCatId,
                        onOpenEntry = { viewingCpId = it.entry.id }
                    )
                }
            }
        }

        // --- TASK ADD/EDIT BOTTOM SHEET ---
        if (showTaskSheet) {
            val taskCats = allCategories.filter { it.module == AppModule.TASKS }
            TaskEditorSheet(
                existing = editingTask,
                categories = taskCats,
                defaultCatId = selectedTaskCatId ?: taskCats.firstOrNull()?.id,
                onDismiss = { showTaskSheet = false },
                onSave = { task, keepOpen ->
                    viewModel.saveTask(task)
                    if (!keepOpen) showTaskSheet = false
                    else toast("Added — keep typing")
                },
                onDelete = { task ->
                    viewModel.deleteTask(task)
                    showTaskSheet = false
                    toast("Task deleted")
                }
            )
        }

        // --- NEW IDEA BOTTOM SHEET ---
        if (showNewIdeaSheet) {
            val ideaCats = allCategories.filter { it.module == AppModule.IDEAS }
            NewIdeaSheet(
                categories = ideaCats,
                defaultCatId = selectedIdeaCatId ?: ideaCats.firstOrNull()?.id,
                onDismiss = { showNewIdeaSheet = false },
                onSave = { text, catId ->
                    viewModel.saveIdea(IdeaEntity(text = text, categoryId = catId))
                    showNewIdeaSheet = false
                    toast("Idea captured")
                }
            )
        }

        // --- IDEA DETAIL FULL SCREEN ---
        viewingIdeaId?.let { id ->
            val idea = ideas.find { it.id == id }
            if (idea != null) {
                IdeaDetailScreen(
                    idea = idea,
                    categories = allCategories.filter { it.module == AppModule.IDEAS },
                    onBack = { viewingIdeaId = null },
                    onSave = { updated ->
                        viewModel.saveIdea(updated)
                        viewingIdeaId = null
                        toast("Idea saved")
                    },
                    onToggleArchive = {
                        viewModel.toggleArchiveIdea(idea)
                        viewingIdeaId = null
                        toast(if (idea.archived) "Idea restored" else "Idea archived")
                    },
                    onPromoteToTask = {
                        viewModel.promoteIdeaToTask(idea)
                        viewingIdeaId = null
                        toast("Promoted to Tasks")
                    },
                    onDelete = {
                        viewModel.deleteIdea(idea)
                        viewingIdeaId = null
                        toast("Idea deleted")
                    }
                )
            }
        }

        // --- COMMONPLACE READER FULL SCREEN ---
        viewingCpId?.let { id ->
            val item = commonplaceEntries.find { it.entry.id == id }
            if (item != null) {
                CommonplaceReaderScreen(
                    item = item,
                    onBack = { viewingCpId = null },
                    onCycleFont = {
                        viewModel.cycleFontScale()
                        toast("Text size: ${userPrefs.fontScale.next().fullLabel}")
                    },
                    onEdit = {
                        viewingCpId = null
                        editingCp = item
                        showCpEditor = true
                    },
                    onDelete = {
                        viewModel.deleteCommonplace(item.entry)
                        viewingCpId = null
                        toast("Passage removed")
                    }
                )
            }
        }

        // --- COMMONPLACE EDITOR SHEET ---
        if (showCpEditor) {
            val cpCats = allCategories.filter { it.module == AppModule.COMMONPLACE }
            CommonplaceEditorSheet(
                existing = editingCp,
                categories = cpCats,
                defaultTagId = selectedCpCatId,
                onDismiss = { showCpEditor = false },
                onSave = { entry, tagIds ->
                    viewModel.saveCommonplace(entry, tagIds)
                    showCpEditor = false
                    toast("Saved to Commonplace")
                }
            )
        }

        // --- GLOBAL SEARCH OVERLAY ---
        if (showSearch) {
            GlobalSearchScreen(
                tasks = tasks,
                ideas = ideas,
                commonplace = commonplaceEntries,
                onClose = { showSearch = false },
                onSelectTask = {
                    showSearch = false
                    activeModule = AppModule.TASKS
                    editingTask = it
                    showTaskSheet = true
                },
                onSelectIdea = {
                    showSearch = false
                    activeModule = AppModule.IDEAS
                    viewingIdeaId = it.id
                },
                onSelectCommonplace = {
                    showSearch = false
                    activeModule = AppModule.COMMONPLACE
                    viewingCpId = it.entry.id
                }
            )
        }

        // --- SETTINGS & CUSTOMIZABLE CATEGORIES ---
        if (showSettings) {
            SettingsScreen(
                userPrefs = userPrefs,
                allCategories = allCategories,
                initialModule = activeModule,
                onBack = { showSettings = false },
                onToggleDark = { viewModel.setDarkMode(it) },
                onSetFontScale = { viewModel.setFontScale(it) },
                onAddCategory = { mod, name, hex, shop ->
                    viewModel.addCategory(mod, name, hex, shop)
                    toast("Added \"$name\"")
                },
                onUpdateCategory = { viewModel.updateCategory(it) },
                onDeleteCategory = {
                    viewModel.deleteCategory(it)
                    toast("Category removed")
                }
            )
        }
    }
}

/* ============================================================================
   SHARED CHIPS & FORMATTERS
   ============================================================================ */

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
            modifier = Modifier.padding(horizontal = 13.dp, vertical = 7.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            if (colorHex != null) {
                Box(
                    modifier = Modifier
                        .size(8.dp)
                        .clip(CircleShape)
                        .background(parseHexColor(colorHex))
                )
            }
            Text(
                text = label,
                fontSize = 13.sp,
                fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium,
                color = if (selected) accent else colors.textSecondary
            )
        }
    }
}

private fun formatEpochDay(epochDay: Long?): Pair<String, Boolean>? {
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

private fun formatTimestamp(millis: Long): String {
    val date = Instant.ofEpochMilli(millis).atZone(ZoneId.systemDefault()).toLocalDate()
    val today = LocalDate.now()
    return when {
        date.isEqual(today) -> "Today"
        date.isEqual(today.minusDays(1)) -> "Yesterday"
        else -> date.format(DateTimeFormatter.ofPattern("MMM d"))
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
    completedExpanded: Boolean,
    onToggleCompletedExpanded: () -> Unit,
    onToggleTask: (TaskEntity) -> Unit,
    onEditTask: (TaskEntity) -> Unit,
    onUncheckAll: () -> Unit,
    onClearCompleted: () -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val catMap = remember(categories) { categories.associateBy { it.id } }
    val activeCat = selectedCatId?.let { catMap[it] }
    val isShopping = activeCat?.shoppingMode == true

    val filtered = remember(tasks, selectedCatId) {
        tasks.filter { selectedCatId == null || it.categoryId == selectedCatId }
    }
    val pending = remember(filtered) { filtered.filter { !it.completed } }
    val completed = remember(filtered) { filtered.filter { it.completed } }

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
                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Shopping List Mode · Due dates hidden", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.accentTasks)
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
                item {
                    Surface(
                        shape = RoundedCornerShape(16.dp),
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border)
                    ) {
                        Column {
                            pending.forEachIndexed { idx, task ->
                                val cat = task.categoryId?.let { catMap[it] }
                                TaskRowItem(
                                    task = task,
                                    cat = cat,
                                    hideDue = isShopping || cat?.shoppingMode == true,
                                    scale = scale,
                                    onToggle = { onToggleTask(task) },
                                    onClick = { onEditTask(task) }
                                )
                                if (idx < pending.lastIndex) {
                                    HorizontalDivider(color = colors.border, thickness = 1.dp)
                                }
                            }
                        }
                    }
                }
            }

            if (completed.isNotEmpty()) {
                item {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Row(
                            modifier = Modifier.clickable(onClick = onToggleCompletedExpanded),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                if (completedExpanded) Icons.Rounded.ExpandMore else Icons.Rounded.ChevronRight,
                                contentDescription = null,
                                tint = colors.textSecondary,
                                modifier = Modifier.size(18.dp)
                            )
                            Text("Completed (${completed.size})", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            if (isShopping) {
                                Text(
                                    "Uncheck All",
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = colors.accentTasks,
                                    modifier = Modifier.clickable(onClick = onUncheckAll)
                                )
                            }
                            Text(
                                "Clear",
                                fontSize = 12.sp,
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
                                    val cat = task.categoryId?.let { catMap[it] }
                                    TaskRowItem(
                                        task = task,
                                        cat = cat,
                                        hideDue = isShopping || cat?.shoppingMode == true,
                                        scale = scale,
                                        onToggle = { onToggleTask(task) },
                                        onClick = { onEditTask(task) }
                                    )
                                    if (idx < completed.lastIndex) {
                                        HorizontalDivider(color = colors.border, thickness = 1.dp)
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
private fun TaskRowItem(
    task: TaskEntity,
    cat: CategoryEntity?,
    hideDue: Boolean,
    scale: Float,
    onToggle: () -> Unit,
    onClick: () -> Unit
) {
    val colors = LocalLocusColors.current
    val dueInfo = if (!hideDue) formatEpochDay(task.dueDateEpochDay) else null

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 13.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Box(
            modifier = Modifier
                .size(22.dp)
                .clip(CircleShape)
                .background(if (task.completed) colors.accentTasks else Color.Transparent)
                .border(1.8.dp, if (task.completed) colors.accentTasks else colors.textMuted, CircleShape)
                .clickable(onClick = onToggle),
            contentAlignment = Alignment.Center
        ) {
            if (task.completed) {
                Icon(Icons.Rounded.Check, contentDescription = null, tint = Color.White, modifier = Modifier.size(14.dp))
            }
        }

        if (cat != null) {
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(CircleShape)
                    .background(parseHexColor(cat.colorHex))
            )
        }

        Text(
            text = task.title,
            fontSize = (14.5 * scale).sp,
            fontWeight = FontWeight.Medium,
            color = if (task.completed) colors.textMuted else colors.textPrimary,
            textDecoration = if (task.completed) TextDecoration.LineThrough else TextDecoration.None,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f)
        )

        if (!hideDue && task.recurrence != RecurrenceRule.NONE) {
            Icon(
                Icons.Rounded.Repeat,
                contentDescription = task.recurrence.label,
                tint = colors.accentTasks,
                modifier = Modifier.size(15.dp)
            )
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

@OptIn(ExperimentalMaterial3Api::class)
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
    var notes by remember { mutableStateOf(existing?.notes ?: "") }

    val selectedCat = categories.find { it.id == categoryId }
    val isShopping = selectedCat?.shoppingMode == true
    val today = remember { LocalDate.now().toEpochDay() }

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
            Row(
                modifier = Modifier.horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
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
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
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
                }

                Text("Repeat", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    RecurrenceRule.entries.forEach { rule ->
                        CategoryFilterChip(
                            label = rule.label,
                            colorHex = null,
                            selected = recurrence == rule,
                            accent = colors.accentTasks,
                            onClick = { recurrence = rule }
                        )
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
                }
                Button(
                    onClick = {
                        if (title.isNotBlank()) {
                            val entity = (existing ?: TaskEntity(title = title, categoryId = categoryId)).copy(
                                title = title,
                                categoryId = categoryId,
                                dueDateEpochDay = if (isShopping) null else dueDate,
                                recurrence = if (isShopping) RecurrenceRule.NONE else recurrence,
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
   MODULE 2: IDEAS FEED, CAPTURE & DETAIL
   ============================================================================ */

@Composable
private fun IdeasFeed(
    ideas: List<IdeaEntity>,
    categories: List<CategoryEntity>,
    selectedCatId: Long?,
    showArchived: Boolean,
    onToggleShowArchived: () -> Unit,
    onOpenIdea: (IdeaEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val catMap = remember(categories) { categories.associateBy { it.id } }
    val archivedCount = remember(ideas) { ideas.count { it.archived } }
    val filtered = remember(ideas, selectedCatId, showArchived) {
        ideas.filter { it.archived == showArchived && (selectedCatId == null || it.categoryId == selectedCatId) }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 100.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        if (archivedCount > 0 || showArchived) {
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
                    Text(
                        if (showArchived) "Back to Active" else "Archived ($archivedCount)",
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = colors.accentIdeas,
                        modifier = Modifier.clickable(onClick = onToggleShowArchived)
                    )
                }
            }
        }

        if (filtered.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text(
                        if (showArchived) "No archived ideas." else "No ideas here yet. Tap + to capture one.",
                        color = colors.textMuted,
                        fontSize = 14.sp
                    )
                }
            }
        } else {
            items(filtered, key = { it.id }) { idea ->
                val cat = idea.categoryId?.let { catMap[it] }
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = colors.bgSurface,
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier.fillMaxWidth().clickable { onOpenIdea(idea) }
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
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
                            Text(formatTimestamp(idea.createdAt), fontSize = 12.sp, color = colors.textMuted)
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun NewIdeaSheet(
    categories: List<CategoryEntity>,
    defaultCatId: Long?,
    onDismiss: () -> Unit,
    onSave: (String, Long?) -> Unit
) {
    val colors = LocalLocusColors.current
    var text by remember { mutableStateOf("") }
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
            Text("Category", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
            Row(
                modifier = Modifier.horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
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

@Composable
private fun IdeaDetailScreen(
    idea: IdeaEntity,
    categories: List<CategoryEntity>,
    onBack: () -> Unit,
    onSave: (IdeaEntity) -> Unit,
    onToggleArchive: () -> Unit,
    onPromoteToTask: () -> Unit,
    onDelete: () -> Unit
) {
    val colors = LocalLocusColors.current
    var text by remember(idea.id) { mutableStateOf(idea.text) }
    var catId by remember(idea.id) { mutableStateOf(idea.categoryId) }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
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
                modifier = Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                OutlinedTextField(
                    value = text,
                    onValueChange = { text = it },
                    minLines = 7,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp)
                )

                Text("Category", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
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
                    OutlinedButton(
                        onClick = onToggleArchive,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f)
                    ) {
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
                    Text("Delete Idea")
                }
            }
        }
    }
}

/* ============================================================================
   MODULE 3: COMMONPLACE FEED, READER & EDITOR
   ============================================================================ */

@Composable
private fun CommonplaceFeed(
    entries: List<CommonplaceEntryWithTags>,
    selectedCatId: Long?,
    onOpenEntry: (CommonplaceEntryWithTags) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val filtered = remember(entries, selectedCatId) {
        entries.filter { item -> selectedCatId == null || item.tags.any { it.id == selectedCatId } }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 100.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        if (filtered.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text("No passages in this theme yet. Tap + to add one.", color = colors.textMuted, fontSize = 14.sp)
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
                        Box(
                            modifier = Modifier
                                .width(4.dp)
                                .fillMaxHeight()
                                .background(colors.accentCommonplace)
                        )
                        Column(
                            modifier = Modifier.padding(16.dp),
                            verticalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Text(
                                text = item.entry.text,
                                fontFamily = FontFamily.Serif,
                                fontSize = (16 * scale).sp,
                                lineHeight = (25 * scale).sp,
                                color = colors.textPrimary,
                                maxLines = 5,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                text = buildString {
                                    append("— ")
                                    append(item.entry.author)
                                    if (item.entry.source.isNotBlank()) {
                                        append(", ")
                                        append(item.entry.source)
                                    }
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
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                Row {
                    TextButton(onClick = onCycleFont) {
                        Text("Aa", fontWeight = FontWeight.Bold, color = colors.textPrimary)
                    }
                    IconButton(onClick = onEdit) {
                        Icon(Icons.Rounded.Edit, contentDescription = "Edit", tint = colors.textSecondary)
                    }
                    IconButton(onClick = onDelete) {
                        Icon(Icons.Rounded.Delete, contentDescription = "Delete", tint = colors.danger)
                    }
                }
            }
            HorizontalDivider(color = colors.border)

            Column(
                modifier = Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(24.dp),
                verticalArrangement = Arrangement.spacedBy(18.dp)
            ) {
                Text(
                    text = item.entry.text,
                    fontFamily = FontFamily.Serif,
                    fontSize = (19 * scale).sp,
                    lineHeight = (30 * scale).sp,
                    color = colors.textPrimary
                )
                Text(
                    text = buildString {
                        append("— ")
                        append(item.entry.author)
                        if (item.entry.source.isNotBlank()) {
                            append(", ")
                            append(item.entry.source)
                        }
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
                                color = colors.accentCommonplace
                            )
                            Text(
                                item.entry.marginalia,
                                fontSize = (13.5 * scale).sp,
                                lineHeight = (20 * scale).sp,
                                color = colors.textSecondary
                            )
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun CommonplaceEditorSheet(
    existing: CommonplaceEntryWithTags?,
    categories: List<CategoryEntity>,
    defaultTagId: Long?,
    onDismiss: () -> Unit,
    onSave: (CommonplaceEntryEntity, List<Long>) -> Unit
) {
    val colors = LocalLocusColors.current
    var text by remember { mutableStateOf(existing?.entry?.text ?: "") }
    var isPoem by remember { mutableStateOf(existing?.entry?.isPoem ?: false) }
    var author by remember { mutableStateOf(existing?.entry?.author ?: "") }
    var source by remember { mutableStateOf(existing?.entry?.source ?: "") }
    var marginalia by remember { mutableStateOf(existing?.entry?.marginalia ?: "") }
    var selectedTags by remember {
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
                label = { Text("Passage / Poem") },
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
                Switch(checked = isPoem, onCheckedChange = { isPoem = it })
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
                label = { Text("Why This Mattered (optional)") },
                minLines = 2,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            Text("Themes (multi-select)", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
            Row(
                modifier = Modifier.horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    val sel = selectedTags.contains(cat.id)
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = sel,
                        accent = colors.accentCommonplace,
                        onClick = {
                            selectedTags = if (sel) selectedTags - cat.id else selectedTags + cat.id
                        }
                    )
                }
            }
            Button(
                onClick = {
                    if (text.isNotBlank()) {
                        val base = existing?.entry ?: CommonplaceEntryEntity(text = text)
                        onSave(
                            base.copy(
                                text = text,
                                isPoem = isPoem,
                                author = author,
                                source = source,
                                marginalia = marginalia
                            ),
                            selectedTags.toList()
                        )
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

/* ============================================================================
   GLOBAL SEARCH & SETTINGS / CATEGORY MANAGER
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
        if (q.isEmpty()) emptyList() else tasks.filter { it.title.lowercase().contains(q) || it.notes.lowercase().contains(q) }
    }
    val matchedIdeas = remember(ideas, q) {
        if (q.isEmpty()) emptyList() else ideas.filter { it.text.lowercase().contains(q) }
    }
    val matchedCp = remember(commonplace, q) {
        if (q.isEmpty()) emptyList() else commonplace.filter {
            it.entry.text.lowercase().contains(q) ||
                it.entry.author.lowercase().contains(q) ||
                it.entry.source.lowercase().contains(q) ||
                it.entry.marginalia.lowercase().contains(q)
        }
    }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = onClose) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Close", tint = colors.textPrimary)
                }
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it },
                    placeholder = { Text("Search Tasks, Ideas & Commonplace…") },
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
    onBack: () -> Unit,
    onToggleDark: (Boolean) -> Unit,
    onSetFontScale: (FontScaleOption) -> Unit,
    onAddCategory: (AppModule, String, String, Boolean) -> Unit,
    onUpdateCategory: (CategoryEntity) -> Unit,
    onDeleteCategory: (CategoryEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    var selectedMod by remember { mutableStateOf(initialModule) }
    var newCatName by remember { mutableStateOf("") }
    var newCatColor by remember { mutableStateOf(CuratedPalette.first().second) }
    var newCatShopping by remember { mutableStateOf(false) }

    val modCats = remember(allCategories, selectedMod) { allCategories.filter { it.module == selectedMod } }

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
                modifier = Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp),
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
                            Switch(checked = userPrefs.darkMode, onCheckedChange = onToggleDark)
                        }

                        Text("Text Size (${userPrefs.fontScale.fullLabel})", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            FontScaleOption.entries.forEach { opt ->
                                val active = userPrefs.fontScale == opt
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = if (active) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                    border = BorderStroke(1.dp, if (active) colors.accentTasks else colors.border),
                                    modifier = Modifier.weight(1f).clickable { onSetFontScale(opt) }
                                ) {
                                    Box(modifier = Modifier.padding(vertical = 10.dp), contentAlignment = Alignment.Center) {
                                        Text(opt.shortLabel, fontWeight = FontWeight.Bold, color = if (active) colors.accentTasks else colors.textSecondary)
                                    }
                                }
                            }
                        }
                    }
                }

                // Customizable Categories Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("Customizable Categories", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)

                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                            AppModule.entries.forEach { mod ->
                                val active = selectedMod == mod
                                val label = when (mod) {
                                    AppModule.TASKS -> "Tasks"
                                    AppModule.IDEAS -> "Ideas"
                                    AppModule.COMMONPLACE -> "Commonplace"
                                }
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = if (active) colors.accentFor(mod).copy(alpha = 0.15f) else colors.bgSurfaceAlt,
                                    modifier = Modifier.weight(1f).clickable { selectedMod = mod }
                                ) {
                                    Box(modifier = Modifier.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                                        Text(
                                            label,
                                            fontSize = 12.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = if (active) colors.accentFor(mod) else colors.textSecondary
                                        )
                                    }
                                }
                            }
                        }

                        modCats.forEach { cat ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(12.dp))
                                    .background(colors.bgSurfaceAlt)
                                    .padding(horizontal = 12.dp, vertical = 10.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                Box(modifier = Modifier.size(11.dp).clip(CircleShape).background(parseHexColor(cat.colorHex)))
                                Text(cat.name, modifier = Modifier.weight(1f), fontWeight = FontWeight.Medium, color = colors.textPrimary)
                                if (selectedMod == AppModule.TASKS) {
                                    Surface(
                                        shape = CircleShape,
                                        color = if (cat.shoppingMode) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurface,
                                        modifier = Modifier.clickable { onUpdateCategory(cat.copy(shoppingMode = !cat.shoppingMode)) }
                                    ) {
                                        Text(
                                            if (cat.shoppingMode) "Shopping" else "Standard",
                                            fontSize = 11.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = if (cat.shoppingMode) colors.accentTasks else colors.textMuted,
                                            modifier = Modifier.padding(horizontal = 9.dp, vertical = 4.dp)
                                        )
                                    }
                                }
                                if (modCats.size > 1) {
                                    IconButton(onClick = { onDeleteCategory(cat) }, modifier = Modifier.size(28.dp)) {
                                        Icon(Icons.Rounded.Close, contentDescription = "Delete", tint = colors.danger, modifier = Modifier.size(16.dp))
                                    }
                                }
                            }
                        }

                        HorizontalDivider(color = colors.border)
                        Text("Add New Category", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                        OutlinedTextField(
                            value = newCatName,
                            onValueChange = { newCatName = it },
                            placeholder = { Text("Category name…") },
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(12.dp)
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            CuratedPalette.forEach { (_, hex) ->
                                val selected = newCatColor == hex
                                Box(
                                    modifier = Modifier
                                        .size(26.dp)
                                        .clip(CircleShape)
                                        .background(parseHexColor(hex))
                                        .border(
                                            width = if (selected) 2.5.dp else 0.dp,
                                            color = if (selected) colors.textPrimary else Color.Transparent,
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
                                Text("Shopping List Mode", fontSize = 13.sp, color = colors.textPrimary)
                                Switch(checked = newCatShopping, onCheckedChange = { newCatShopping = it })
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
"""

# ==============================================================================
# 8. MAIN ACTIVITY
# ==============================================================================

FILES["app/src/main/java/com/locus/app/MainActivity.kt"] = r"""package com.locus.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.lifecycle.viewmodel.compose.viewModel
import com.locus.app.ui.LocusApp
import com.locus.app.ui.LocusViewModel

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val vm: LocusViewModel = viewModel()
            LocusApp(viewModel = vm)
        }
    }
}
"""

# ==============================================================================
# WRITE ALL FILES
# ==============================================================================

def main() -> None:
    root = Path.cwd()
    created = 0
    for rel_path, content in FILES.items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        created += 1
        print(f"  ✓ {rel_path}")

    print(f"\nGenerated {created} files for Locus (Phase 1) in {root}")
    print("\nNext steps in GitHub Codespaces:")
    print("  1. git add .")
    print('  2. git commit -m "Phase 1: Locus core app"')
    print("  3. git push origin main")
    print("\nThen open the Actions tab on GitHub to download locus-debug-apk for your Pixel 9!")


if __name__ == "__main__":
    main()