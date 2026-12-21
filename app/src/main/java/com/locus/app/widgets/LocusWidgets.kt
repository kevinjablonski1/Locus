package com.locus.app.widgets

import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.longPreferencesKey
import androidx.glance.GlanceId
import androidx.glance.GlanceModifier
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
import androidx.glance.appwidget.state.updateAppWidgetState
import androidx.glance.background
import androidx.glance.currentState
import androidx.glance.layout.*
import androidx.glance.state.PreferencesGlanceStateDefinition
import androidx.glance.text.FontStyle
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.unit.ColorProvider
import com.locus.app.MainActivity
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.LocusDatabase
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.ui.theme.parseHexColor
import kotlinx.coroutines.flow.first
import java.time.LocalDate
import java.time.format.DateTimeFormatter

private val KEY_TASK_CAT_ID = longPreferencesKey("widget_task_cat_id")
private val KEY_CP_ENTRY_ID = longPreferencesKey("widget_cp_entry_id")
private val KEY_REFRESH_NONCE = longPreferencesKey("widget_refresh_nonce")
private val PARAM_TASK_ID = ActionParameters.Key<Long>("task_id")

/**
 * Forces every Locus Tasks widget instance to recompose and push fresh RemoteViews
 * by bumping a per-widget refresh nonce in Glance DataStore state.
 */
suspend fun refreshTasksWidgets(context: Context) {
    val manager = GlanceAppWidgetManager(context)
    val nonce = System.nanoTime()
    val taskIds = manager.getGlanceIds(LocusTasksWidget::class.java)
    taskIds.forEach { glanceId ->
        updateAppWidgetState(context, PreferencesGlanceStateDefinition, glanceId) { prefs ->
            prefs.toMutablePreferences().apply { this[KEY_REFRESH_NONCE] = nonce }
        }
        LocusTasksWidget().update(context, glanceId)
    }
}

/**
 * Forces every Locus Commonplace widget instance to recompose with fresh data.
 */
suspend fun refreshCommonplaceWidgets(context: Context) {
    val manager = GlanceAppWidgetManager(context)
    val nonce = System.nanoTime()
    val cpIds = manager.getGlanceIds(LocusCommonplaceWidget::class.java)
    cpIds.forEach { glanceId ->
        updateAppWidgetState(context, PreferencesGlanceStateDefinition, glanceId) { prefs ->
            prefs.toMutablePreferences().apply { this[KEY_REFRESH_NONCE] = nonce }
        }
        LocusCommonplaceWidget().update(context, glanceId)
    }
}

/**
 * Refreshes all Locus Home Screen widgets (Tasks + Commonplace).
 */
suspend fun refreshAllLocusWidgets(context: Context) {
    refreshTasksWidgets(context)
    refreshCommonplaceWidgets(context)
}

/**
 * Updates the selected list/category for a specific Tasks widget instance.
 */
suspend fun setTasksWidgetCategory(context: Context, appWidgetId: Int, categoryId: Long) {
    val manager = GlanceAppWidgetManager(context)
    val glanceId = runCatching { manager.getGlanceIdBy(appWidgetId) }.getOrNull() ?: return
    updateAppWidgetState(context, PreferencesGlanceStateDefinition, glanceId) { prefs ->
        prefs.toMutablePreferences().apply {
            this[KEY_TASK_CAT_ID] = categoryId
            this[KEY_REFRESH_NONCE] = System.nanoTime()
        }
    }
    LocusTasksWidget().update(context, glanceId)
}

/* ============================================================================
   WIDGET 1: TASKS (DUE TODAY + OVERDUE) & SHOPPING LISTS
   ============================================================================ */

class LocusTasksWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = LocusTasksWidget()
}

class LocusTasksWidget : GlanceAppWidget() {
    override val stateDefinition = PreferencesGlanceStateDefinition

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val db = LocusDatabase.getInstance(context)
        val prefsStore = LocusPreferences(context)

        // Initial snapshots ensure zero flicker on first composition
        val initialUserPrefs = prefsStore.userPrefs.first()
        val initialCategories = db.categoryDao().getAllSnapshot()
        val initialTasks = db.taskDao().getAllSnapshot()
        val appWidgetId = runCatching {
            GlanceAppWidgetManager(context).getAppWidgetId(id)
        }.getOrDefault(AppWidgetManager.INVALID_APPWIDGET_ID)

        provideContent {
            // Observe live Flows inside provideContent so active Glance sessions
            // react immediately to both widget check-offs and in-app edits.
            val userPrefs by prefsStore.userPrefs.collectAsState(initial = initialUserPrefs)
            val allCategories by db.categoryDao().observeAll().collectAsState(initial = initialCategories)
            val allTasks by db.taskDao().observeAll().collectAsState(initial = initialTasks)

            val widgetPrefs = currentState<Preferences>()
            // Reading the nonce subscribes this composition to explicit refresh triggers
            @Suppress("UNUSED_VARIABLE")
            val refreshNonce = widgetPrefs[KEY_REFRESH_NONCE] ?: 0L

            val darkMode = userPrefs.darkMode
            val categories = allCategories.filter { it.module == AppModule.TASKS }
            val catMap = categories.associateBy { it.id }
            val shoppingCats = categories.filter { it.shoppingMode }

            val storedCatId = widgetPrefs[KEY_TASK_CAT_ID] ?: -1L
            val activeShoppingCat = shoppingCats.find { it.id == storedCatId }
            val activeCatId = activeShoppingCat?.id ?: -1L
            val todayEpoch = LocalDate.now().toEpochDay()

            val displayTasks = if (activeShoppingCat != null) {
                allTasks.filter { !it.completed && it.categoryId == activeShoppingCat.id }
            } else {
                allTasks.filter {
                    !it.completed && it.dueDateEpochDay != null && it.dueDateEpochDay <= todayEpoch
                }
            }

            val bg = ColorProvider(if (darkMode) Color(0xFF1E1D1B) else Color(0xFFFAF9F6))
            val textPrimary = ColorProvider(if (darkMode) Color(0xFFEAE7E1) else Color(0xFF1F1E1C))
            val textMuted = ColorProvider(if (darkMode) Color(0xFF9C9890) else Color(0xFF6B6863))
            val accent = ColorProvider(if (darkMode) Color(0xFF6EA37D) else Color(0xFF5A7D6C))
            val accentSoft = ColorProvider(if (darkMode) Color(0xFF28352C) else Color(0xFFE8EFEA))
            val danger = ColorProvider(if (darkMode) Color(0xFFE07060) else Color(0xFFB84A39))

            val openAppIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_TASKS
                putExtra(MainActivity.EXTRA_CATEGORY_ID, activeCatId)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
            }
            val addIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_NEW_TASK
                putExtra(MainActivity.EXTRA_CATEGORY_ID, activeCatId)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
            }
            val configIntent = Intent(context, TaskWidgetConfigActivity::class.java).apply {
                putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }

            Column(
                modifier = GlanceModifier
                    .fillMaxSize()
                    .background(bg)
                    .cornerRadius(20.dp)
                    .padding(14.dp)
            ) {
                Row(
                    modifier = GlanceModifier.fillMaxWidth().padding(bottom = 10.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        modifier = GlanceModifier
                            .background(accentSoft)
                            .cornerRadius(14.dp)
                            .clickable(actionRunCallback<CycleTasksWidgetCategoryAction>())
                            .padding(horizontal = 10.dp, vertical = 5.dp)
                    ) {
                        Text(
                            text = if (activeShoppingCat != null) "${activeShoppingCat.name} ▾" else "All Tasks ▾",
                            style = TextStyle(color = accent, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                        )
                    }
                    Spacer(GlanceModifier.defaultWeight())
                    Box(
                        modifier = GlanceModifier
                            .clickable(actionStartActivity(configIntent))
                            .padding(horizontal = 6.dp, vertical = 4.dp)
                    ) {
                        Text("⚙", style = TextStyle(color = textMuted, fontSize = 14.sp))
                    }
                    Spacer(GlanceModifier.width(4.dp))
                    Box(
                        modifier = GlanceModifier
                            .background(accentSoft)
                            .cornerRadius(12.dp)
                            .clickable(actionStartActivity(addIntent))
                            .padding(horizontal = 10.dp, vertical = 4.dp)
                    ) {
                        Text("+", style = TextStyle(color = accent, fontSize = 15.sp, fontWeight = FontWeight.Bold))
                    }
                }

                if (displayTasks.isEmpty()) {
                    Box(
                        modifier = GlanceModifier.fillMaxSize().clickable(actionStartActivity(openAppIntent)),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            text = if (activeShoppingCat != null) "All items checked off!" else "No tasks due today",
                            style = TextStyle(color = textMuted, fontSize = 13.sp)
                        )
                    }
                } else {
                    LazyColumn(modifier = GlanceModifier.fillMaxSize()) {
                        items(displayTasks, itemId = { it.id }) { task ->
                            val overdueLabel = if (
                                activeShoppingCat == null &&
                                task.dueDateEpochDay != null &&
                                task.dueDateEpochDay < todayEpoch
                            ) {
                                LocalDate.ofEpochDay(task.dueDateEpochDay)
                                    .format(DateTimeFormatter.ofPattern("MMM d"))
                            } else null
                            val taskCat = if (activeShoppingCat == null) {
                                task.categoryId?.let { catMap[it] }
                            } else null

                            Row(
                                modifier = GlanceModifier
                                    .fillMaxWidth()
                                    .padding(vertical = 4.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Box(
                                    modifier = GlanceModifier
                                        .clickable(
                                            actionRunCallback<ToggleTaskWidgetAction>(
                                                actionParametersOf(PARAM_TASK_ID to task.id)
                                            )
                                        )
                                        .padding(end = 10.dp, top = 4.dp, bottom = 4.dp),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text(
                                        text = "○",
                                        style = TextStyle(
                                            color = accent,
                                            fontSize = 17.sp,
                                            fontWeight = FontWeight.Bold
                                        )
                                    )
                                }
                                Text(
                                    text = task.title,
                                    maxLines = 1,
                                    style = TextStyle(color = textPrimary, fontSize = 13.5.sp),
                                    modifier = GlanceModifier
                                        .defaultWeight()
                                        .clickable(actionStartActivity(openAppIntent))
                                )
                                if (taskCat != null) {
                                    val catColor = parseHexColor(taskCat.colorHex)
                                    val catTextColor = if (catColor.luminance() > 0.62f) {
                                        Color(0xFF1F1E1C)
                                    } else {
                                        Color.White
                                    }
                                    Spacer(GlanceModifier.width(6.dp))
                                    Box(
                                        modifier = GlanceModifier
                                            .background(ColorProvider(catColor.copy(alpha = if (darkMode) 0.85f else 0.90f)))
                                            .cornerRadius(8.dp)
                                            .clickable(actionStartActivity(openAppIntent))
                                            .padding(horizontal = 6.dp, vertical = 2.dp)
                                    ) {
                                        Text(
                                            text = taskCat.name,
                                            maxLines = 1,
                                            style = TextStyle(
                                                color = ColorProvider(catTextColor),
                                                fontSize = 10.sp,
                                                fontWeight = FontWeight.Medium
                                            )
                                        )
                                    }
                                }
                                if (overdueLabel != null) {
                                    Text(
                                        text = overdueLabel,
                                        style = TextStyle(color = danger, fontSize = 11.sp, fontWeight = FontWeight.Bold),
                                        modifier = GlanceModifier.padding(start = 6.dp)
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

class CycleTasksWidgetCategoryAction : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        val db = LocusDatabase.getInstance(context)
        val shoppingIds = db.categoryDao().getAllSnapshot()
            .filter { it.module == AppModule.TASKS && it.shoppingMode }
            .map { it.id }
        val options = listOf(-1L) + shoppingIds

        updateAppWidgetState(context, PreferencesGlanceStateDefinition, glanceId) { prefs ->
            val current = prefs[KEY_TASK_CAT_ID] ?: -1L
            val idx = options.indexOf(current).let { if (it == -1) 0 else it }
            val next = options[(idx + 1) % options.size]
            prefs.toMutablePreferences().apply {
                this[KEY_TASK_CAT_ID] = next
                this[KEY_REFRESH_NONCE] = System.nanoTime()
            }
        }
        LocusTasksWidget().update(context, glanceId)
    }
}

class ToggleTaskWidgetAction : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        val taskId = parameters[PARAM_TASK_ID] ?: return
        val db = LocusDatabase.getInstance(context)
        val task = db.taskDao().getAllSnapshot().find { it.id == taskId } ?: return
        db.taskDao().toggleTaskCompletion(task)
        refreshTasksWidgets(context)
    }
}

/* ============================================================================
   WIDGET 2: COMMONPLACE PASSAGE
   ============================================================================ */

class LocusCommonplaceWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = LocusCommonplaceWidget()
}

class LocusCommonplaceWidget : GlanceAppWidget() {
    override val stateDefinition = PreferencesGlanceStateDefinition

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val db = LocusDatabase.getInstance(context)
        val prefsStore = LocusPreferences(context)

        val initialUserPrefs = prefsStore.userPrefs.first()
        val initialEntries = db.commonplaceDao().getAllWithTagsSnapshot()

        provideContent {
            val userPrefs by prefsStore.userPrefs.collectAsState(initial = initialUserPrefs)
            val allEntries by db.commonplaceDao().observeAllWithTags().collectAsState(initial = initialEntries)
            val entries = allEntries.filter { it.entry.deletedAt == null }

            val widgetPrefs = currentState<Preferences>()
            @Suppress("UNUSED_VARIABLE")
            val refreshNonce = widgetPrefs[KEY_REFRESH_NONCE] ?: 0L

            val darkMode = userPrefs.darkMode
            val storedId = widgetPrefs[KEY_CP_ENTRY_ID]
            val selected = entries.find { it.entry.id == storedId } ?: entries.firstOrNull()

            val bg = ColorProvider(if (darkMode) Color(0xFF1E1D1B) else Color(0xFFFAF9F6))
            val textPrimary = ColorProvider(if (darkMode) Color(0xFFEAE7E1) else Color(0xFF1F1E1C))
            val textSecondary = ColorProvider(if (darkMode) Color(0xFF9C9890) else Color(0xFF6B6863))
            val accent = ColorProvider(if (darkMode) Color(0xFFCF7B68) else Color(0xFFB55D4C))

            val openIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_COMMONPLACE
                putExtra(MainActivity.EXTRA_COMMONPLACE_ID, selected?.entry?.id ?: -1L)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP)
            }

            Column(
                modifier = GlanceModifier
                    .fillMaxSize()
                    .background(bg)
                    .cornerRadius(20.dp)
                    .clickable(actionStartActivity(openIntent))
                    .padding(14.dp)
            ) {
                Row(
                    modifier = GlanceModifier.fillMaxWidth().padding(bottom = 8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "COMMONPLACE",
                        style = TextStyle(color = accent, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    )
                    Spacer(GlanceModifier.defaultWeight())
                    Box(
                        modifier = GlanceModifier
                            .clickable(actionRunCallback<ShuffleCommonplaceWidgetAction>())
                            .padding(horizontal = 6.dp, vertical = 2.dp)
                    ) {
                        Text("↻", style = TextStyle(color = textSecondary, fontSize = 15.sp, fontWeight = FontWeight.Bold))
                    }
                }

                if (selected == null) {
                    Box(modifier = GlanceModifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Text(
                            text = "Add passages to your Commonplace book",
                            style = TextStyle(color = textSecondary, fontSize = 13.sp)
                        )
                    }
                } else {
                    Text(
                        text = selected.entry.text,
                        maxLines = 4,
                        style = TextStyle(color = textPrimary, fontSize = 14.sp),
                        modifier = GlanceModifier.defaultWeight()
                    )
                    Text(
                        text = "— ${selected.entry.author}",
                        maxLines = 1,
                        style = TextStyle(color = textSecondary, fontSize = 12.sp, fontStyle = FontStyle.Italic),
                        modifier = GlanceModifier.padding(top = 6.dp)
                    )
                }
            }
        }
    }
}

class ShuffleCommonplaceWidgetAction : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        val db = LocusDatabase.getInstance(context)
        val entries = db.commonplaceDao().getAllWithTagsSnapshot().filter { it.entry.deletedAt == null }
        if (entries.isEmpty()) return

        updateAppWidgetState(context, PreferencesGlanceStateDefinition, glanceId) { prefs ->
            val current = prefs[KEY_CP_ENTRY_ID]
            val candidates = entries.filter { it.entry.id != current }.ifEmpty { entries }
            val next = candidates.random().entry.id
            prefs.toMutablePreferences().apply {
                this[KEY_CP_ENTRY_ID] = next
                this[KEY_REFRESH_NONCE] = System.nanoTime()
            }
        }
        LocusCommonplaceWidget().update(context, glanceId)
    }
}
