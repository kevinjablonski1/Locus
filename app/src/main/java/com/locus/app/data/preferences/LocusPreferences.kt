package com.locus.app.data.preferences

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
