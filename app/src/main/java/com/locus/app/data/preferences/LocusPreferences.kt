package com.locus.app.data.preferences

import android.content.Context
import androidx.datastore.preferences.core.*
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.locusDataStore by preferencesDataStore(name = "locus_prefs")

enum class FontScaleOption(
    val shortLabel: String,
    val fullLabel: String,
    val multiplier: Float
) {
    SMALL("S", "Small", 0.88f),
    DEFAULT("M", "Default", 1.0f),
    LARGE("L", "Large", 1.15f),
    EXTRA_LARGE("XL", "Extra Large", 1.30f);

    fun next(): FontScaleOption {
        val vals = entries
        return vals[(ordinal + 1) % vals.size]
    }
}

data class UserPrefs(
    val darkMode: Boolean = false,
    val fontScale: FontScaleOption = FontScaleOption.DEFAULT,
    val backupFolderUri: String? = null,
    val weeklyAutoBackup: Boolean = false,
    val lastBackupEpochMs: Long? = null
)

class LocusPreferences(private val context: Context) {
    private object Keys {
        val DARK_MODE = booleanPreferencesKey("dark_mode")
        val FONT_SCALE = stringPreferencesKey("font_scale")
        val BACKUP_FOLDER_URI = stringPreferencesKey("backup_folder_uri")
        val WEEKLY_AUTO_BACKUP = booleanPreferencesKey("weekly_auto_backup")
        val LAST_BACKUP_EPOCH_MS = longPreferencesKey("last_backup_epoch_ms")
    }

    val userPrefs: Flow<UserPrefs> = context.locusDataStore.data.map { p ->
        UserPrefs(
            darkMode = p[Keys.DARK_MODE] ?: false,
            fontScale = p[Keys.FONT_SCALE]?.let {
                runCatching { FontScaleOption.valueOf(it) }.getOrNull()
            } ?: FontScaleOption.DEFAULT,
            backupFolderUri = p[Keys.BACKUP_FOLDER_URI],
            weeklyAutoBackup = p[Keys.WEEKLY_AUTO_BACKUP] ?: false,
            lastBackupEpochMs = p[Keys.LAST_BACKUP_EPOCH_MS]
        )
    }

    suspend fun setDarkMode(enabled: Boolean) {
        context.locusDataStore.edit { it[Keys.DARK_MODE] = enabled }
    }

    suspend fun setFontScale(option: FontScaleOption) {
        context.locusDataStore.edit { it[Keys.FONT_SCALE] = option.name }
    }

    suspend fun setBackupFolderUri(uri: String?) {
        context.locusDataStore.edit {
            if (uri == null) it.remove(Keys.BACKUP_FOLDER_URI) else it[Keys.BACKUP_FOLDER_URI] = uri
        }
    }

    suspend fun setWeeklyAutoBackup(enabled: Boolean) {
        context.locusDataStore.edit { it[Keys.WEEKLY_AUTO_BACKUP] = enabled }
    }

    suspend fun setLastBackupEpochMs(epochMs: Long) {
        context.locusDataStore.edit { it[Keys.LAST_BACKUP_EPOCH_MS] = epochMs }
    }
}
