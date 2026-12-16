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
