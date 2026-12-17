package com.locus.app.widgets

import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.lifecycleScope
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.CategoryEntity
import com.locus.app.data.local.LocusDatabase
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.ui.theme.LocalLocusColors
import com.locus.app.ui.theme.LocusTheme
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch

class TaskWidgetConfigActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val appWidgetId = intent?.extras?.getInt(
            AppWidgetManager.EXTRA_APPWIDGET_ID,
            AppWidgetManager.INVALID_APPWIDGET_ID
        ) ?: AppWidgetManager.INVALID_APPWIDGET_ID

        setResult(RESULT_CANCELED)
        if (appWidgetId == AppWidgetManager.INVALID_APPWIDGET_ID) {
            finish()
            return
        }

        lifecycleScope.launch {
            val db = LocusDatabase.getInstance(applicationContext)
            val prefs = LocusPreferences(applicationContext).userPrefs.first()
            val shoppingCats = db.categoryDao().getAllSnapshot()
                .filter { it.module == AppModule.TASKS && it.shoppingMode }

            setContent {
                LocusTheme(darkTheme = prefs.darkMode, fontScale = prefs.fontScale.multiplier) {
                    WidgetPickerDialog(
                        shoppingCats = shoppingCats,
                        onSelect = { catId ->
                            lifecycleScope.launch {
                                setTasksWidgetCategory(applicationContext, appWidgetId, catId)
                                val result = Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
                                setResult(RESULT_OK, result)
                                finish()
                            }
                        },
                        onCancel = { finish() }
                    )
                }
            }
        }
    }
}

@Composable
private fun WidgetPickerDialog(
    shoppingCats: List<CategoryEntity>,
    onSelect: (Long) -> Unit,
    onCancel: () -> Unit
) {
    val colors = LocalLocusColors.current
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Color.Black.copy(alpha = 0.45f))
            .clickable(onClick = onCancel),
        contentAlignment = Alignment.Center
    ) {
        Surface(
            shape = RoundedCornerShape(20.dp),
            color = colors.bgSurface,
            border = BorderStroke(1.dp, colors.border),
            modifier = Modifier
                .padding(24.dp)
                .fillMaxWidth()
                .clickable(enabled = false, onClick = {})
        ) {
            Column(
                modifier = Modifier.padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    text = "Widget List",
                    fontSize = 18.sp,
                    fontWeight = FontWeight.Bold,
                    color = colors.textPrimary
                )
                Text(
                    text = "Choose what to display in this widget:",
                    fontSize = 13.sp,
                    color = colors.textSecondary
                )
                Spacer(Modifier.height(4.dp))

                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = colors.bgSurfaceAlt,
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier.fillMaxWidth().clickable { onSelect(-1L) }
                ) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Text("All Tasks", fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                        Text("Shows overdue & due today", fontSize = 12.sp, color = colors.textMuted)
                    }
                }

                shoppingCats.forEach { cat ->
                    Surface(
                        shape = RoundedCornerShape(12.dp),
                        color = colors.bgSurfaceAlt,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.fillMaxWidth().clickable { onSelect(cat.id) }
                    ) {
                        Column(modifier = Modifier.padding(14.dp)) {
                            Text(cat.name, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                            Text("Shopping list", fontSize = 12.sp, color = colors.textMuted)
                        }
                    }
                }
            }
        }
    }
}
