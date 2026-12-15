package com.locus.app.data.preferences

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
