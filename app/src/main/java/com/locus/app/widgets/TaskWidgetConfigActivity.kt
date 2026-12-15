package com.locus.app.widgets

import android.app.Activity
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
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

/**
 * Floating Widget Settings dialog for the Locus Tasks widget.
 * Opens either from the ⚙ icon on the widget or via Pixel's long-press widget Edit action.
 */
class TaskWidgetConfigActivity : ComponentActivity() {

    @OptIn(ExperimentalLayoutApi::class)
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val appWidgetId = intent?.extras?.getInt(
            AppWidgetManager.EXTRA_APPWIDGET_ID,
            AppWidgetManager.INVALID_APPWIDGET_ID
        ) ?: AppWidgetManager.INVALID_APPWIDGET_ID

        if (appWidgetId != AppWidgetManager.INVALID_APPWIDGET_ID) {
            setResult(Activity.RESULT_OK, Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId))
        }

        val db = LocusDatabase.getInstance(this)
        val prefs = LocusPreferences(this)

        setContent {
            val userPrefs by prefs.userPrefs.collectAsStateWithLifecycle(initialValue = UserPrefs())
            val allCats by db.categoryDao().observeAll().collectAsStateWithLifecycle(initialValue = emptyList())
            val selectedCatId by prefs.widgetTaskCategoryId.collectAsStateWithLifecycle(initialValue = null)
            val textSize by prefs.widgetTaskTextSize.collectAsStateWithLifecycle(initialValue = WidgetTextSize.MEDIUM)
            val themeMode by prefs.widgetTaskTheme.collectAsStateWithLifecycle(initialValue = WidgetThemeMode.MATCH_APP)
            val taskCats = remember(allCats) { allCats.filter { it.module == AppModule.TASKS } }
            val scope = rememberCoroutineScope()

            LocusTheme(
                darkTheme = userPrefs.darkMode,
                fontScale = userPrefs.fontScale,
                activeModule = AppModule.TASKS
            ) {
                val colors = LocalLocusColors.current
                val previewDark = when (themeMode) {
                    WidgetThemeMode.DARK -> true
                    WidgetThemeMode.LIGHT -> false
                    WidgetThemeMode.MATCH_APP -> userPrefs.darkMode
                }

                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(Color.Black.copy(alpha = 0.45f))
                        .clickable(
                            interactionSource = remember { MutableInteractionSource() },
                            indication = null
                        ) { finish() }
                        .padding(20.dp),
                    contentAlignment = Alignment.Center
                ) {
                    Surface(
                        shape = RoundedCornerShape(24.dp),
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border),
                        shadowElevation = 12.dp,
                        modifier = Modifier
                            .fillMaxWidth()
                            .clickable(
                                interactionSource = remember { MutableInteractionSource() },
                                indication = null
                            ) {}
                    ) {
                        Column(
                            modifier = Modifier
                                .fillMaxWidth()
                                .verticalScroll(rememberScrollState())
                                .padding(20.dp),
                            verticalArrangement = Arrangement.spacedBy(16.dp)
                        ) {
                            Text(
                                text = "Tasks Widget Settings",
                                fontSize = 18.sp,
                                fontWeight = FontWeight.Bold,
                                color = colors.textPrimary
                            )

                            // Live preview of text size & theme
                            Surface(
                                shape = RoundedCornerShape(16.dp),
                                color = if (previewDark) Color(0xFF1A1917) else Color(0xFFFAF9F6),
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Text(
                                        text = "PREVIEW (${textSize.fullLabel})",
                                        fontSize = 10.sp,
                                        fontWeight = FontWeight.Bold,
                                        color = if (previewDark) Color(0xFF6EA37D) else Color(0xFF5A7D6C)
                                    )
                                    Surface(
                                        shape = RoundedCornerShape(12.dp),
                                        color = if (previewDark) Color(0xFF252420) else Color.White,
                                        modifier = Modifier.fillMaxWidth()
                                    ) {
                                        Row(
                                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 9.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                                        ) {
                                            Text("○", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = colors.accentTasks)
                                            Text(
                                                text = "Pick up coffee beans",
                                                fontSize = textSize.sp.sp,
                                                fontWeight = FontWeight.Medium,
                                                color = if (previewDark) Color(0xFFEAE7E1) else Color(0xFF1F1E1C),
                                                modifier = Modifier.weight(1f)
                                            )
                                            Text(
                                                text = "Today",
                                                fontSize = (textSize.sp - 3f).coerceAtLeast(10.5f).sp,
                                                color = if (previewDark) Color(0xFF9C9890) else Color(0xFF6B6863)
                                            )
                                        }
                                    }
                                }
                            }

                            // Text Size selector
                            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("Text Size", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    WidgetTextSize.entries.forEach { opt ->
                                        val selected = textSize == opt
                                        Surface(
                                            shape = RoundedCornerShape(12.dp),
                                            color = if (selected) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                            border = BorderStroke(1.dp, if (selected) colors.accentTasks else colors.border),
                                            modifier = Modifier.weight(1f).clickable {
                                                scope.launch {
                                                    prefs.setWidgetTaskTextSize(opt)
                                                    refreshAllLocusWidgets(this@TaskWidgetConfigActivity)
                                                }
                                            }
                                        ) {
                                            Box(modifier = Modifier.padding(vertical = 10.dp), contentAlignment = Alignment.Center) {
                                                Text(
                                                    text = opt.shortLabel,
                                                    fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                                    color = if (selected) colors.accentTasks else colors.textSecondary
                                                )
                                            }
                                        }
                                    }
                                }
                            }

                            // Widget Theme selector
                            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("Widget Theme", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                                    WidgetThemeMode.entries.forEach { mode ->
                                        val selected = themeMode == mode
                                        Surface(
                                            shape = RoundedCornerShape(12.dp),
                                            color = if (selected) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                            border = BorderStroke(1.dp, if (selected) colors.accentTasks else colors.border),
                                            modifier = Modifier.weight(1f).clickable {
                                                scope.launch {
                                                    prefs.setWidgetTaskTheme(mode)
                                                    refreshAllLocusWidgets(this@TaskWidgetConfigActivity)
                                                }
                                            }
                                        ) {
                                            Box(modifier = Modifier.padding(vertical = 9.dp, horizontal = 4.dp), contentAlignment = Alignment.Center) {
                                                Text(
                                                    text = mode.label,
                                                    fontSize = 12.sp,
                                                    fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                                    color = if (selected) colors.accentTasks else colors.textSecondary
                                                )
                                            }
                                        }
                                    }
                                }
                            }

                            // Category selector
                            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("Category", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                                FlowRow(
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                    verticalArrangement = Arrangement.spacedBy(8.dp)
                                ) {
                                    val allSelected = selectedCatId == null
                                    Surface(
                                        shape = CircleShape,
                                        color = if (allSelected) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                        border = BorderStroke(1.dp, if (allSelected) colors.accentTasks else colors.border),
                                        modifier = Modifier.clickable {
                                            scope.launch {
                                                prefs.setWidgetTaskCategoryId(null)
                                                refreshAllLocusWidgets(this@TaskWidgetConfigActivity)
                                            }
                                        }
                                    ) {
                                        Text(
                                            text = "All Tasks",
                                            fontSize = 12.5.sp,
                                            fontWeight = if (allSelected) FontWeight.SemiBold else FontWeight.Medium,
                                            color = if (allSelected) colors.accentTasks else colors.textSecondary,
                                            modifier = Modifier.padding(horizontal = 12.dp, vertical = 7.dp)
                                        )
                                    }

                                    taskCats.forEach { cat ->
                                        val sel = selectedCatId == cat.id
                                        Surface(
                                            shape = CircleShape,
                                            color = if (sel) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                            border = BorderStroke(1.dp, if (sel) colors.accentTasks else colors.border),
                                            modifier = Modifier.clickable {
                                                scope.launch {
                                                    prefs.setWidgetTaskCategoryId(cat.id)
                                                    refreshAllLocusWidgets(this@TaskWidgetConfigActivity)
                                                }
                                            }
                                        ) {
                                            Row(
                                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 7.dp),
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
                                                    text = cat.name,
                                                    fontSize = 12.5.sp,
                                                    fontWeight = if (sel) FontWeight.SemiBold else FontWeight.Medium,
                                                    color = if (sel) colors.accentTasks else colors.textSecondary
                                                )
                                            }
                                        }
                                    }
                                }
                            }

                            Button(
                                onClick = {
                                    scope.launch {
                                        refreshAllLocusWidgets(this@TaskWidgetConfigActivity)
                                        finish()
                                    }
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Text("Done")
                            }
                        }
                    }
                }
            }
        }
    }
}
