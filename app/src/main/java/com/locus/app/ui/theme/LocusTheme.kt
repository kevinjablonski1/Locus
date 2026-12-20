package com.locus.app.ui.theme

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
    val accentWeek: Color,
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
    accentWeek = Color(0xFF4F6D8A),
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
    accentWeek = Color(0xFF7B9EC2),
    accentIdeas = Color(0xFFD9A04C),
    accentCommonplace = Color(0xFFCF7B68),
    danger = Color(0xFFE07060),
    isDark = true
)

val CuratedPalette = listOf(
    "Forest" to "#2E5E4E",
    "Sage" to "#5A8F69",
    "Olive" to "#7A8B3B",
    "Moss" to "#3D6B35",
    "Deep Teal" to "#2E7D82",
    "Slate" to "#527196",
    "Cobalt" to "#3B62A8",
    "Steel" to "#6D8A9E",
    "Plum" to "#7A5278",
    "Berry" to "#9E4768",
    "Crimson" to "#B84343",
    "Terracotta" to "#C46345",
    "Burnt Orange" to "#CC7A29",
    "Ochre" to "#C99A2E",
    "Warm Clay" to "#9C7158",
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
