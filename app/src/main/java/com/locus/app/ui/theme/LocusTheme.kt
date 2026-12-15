package com.locus.app.ui.theme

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
