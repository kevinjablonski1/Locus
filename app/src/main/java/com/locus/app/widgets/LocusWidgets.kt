package com.locus.app.widgets

import android.content.Context
import android.content.Intent
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.*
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
import androidx.glance.background
import androidx.glance.layout.*
import androidx.glance.text.FontStyle
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.unit.ColorProvider
import com.locus.app.MainActivity
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.CategoryEntity
import com.locus.app.data.local.CommonplaceEntryWithTags
import com.locus.app.data.local.LocusDatabase
import com.locus.app.data.local.TaskEntity
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.data.preferences.WidgetTextSize
import com.locus.app.data.preferences.WidgetThemeMode
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withContext
import java.time.LocalDate
import java.time.format.DateTimeFormatter

private val TaskIdKey = ActionParameters.Key<Long>("task_id")

private fun parseWidgetColor(hex: String?, fallback: Color): Color {
    if (hex.isNullOrBlank()) return fallback
    return runCatching { Color(android.graphics.Color.parseColor(hex)) }.getOrDefault(fallback)
}

private fun formatWidgetDue(epochDay: Long?): Pair<String, Boolean>? {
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

suspend fun refreshAllLocusWidgets(context: Context) {
    val manager = GlanceAppWidgetManager(context)
    val taskIds = manager.getGlanceIds(LocusTasksWidget::class.java)
    taskIds.forEach { LocusTasksWidget().update(context, it) }

    val cpIds = manager.getGlanceIds(LocusCommonplaceWidget::class.java)
    cpIds.forEach { LocusCommonplaceWidget().update(context, it) }
}

class LocusTasksWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = LocusTasksWidget()
}

class LocusCommonplaceWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = LocusCommonplaceWidget()
}

class ToggleWidgetTaskCallback : ActionCallback {
    override suspend fun onAction(
        context: Context,
        glanceId: GlanceId,
        parameters: ActionParameters
    ) {
        val taskId = parameters[TaskIdKey] ?: return
        withContext(Dispatchers.IO) {
            val db = LocusDatabase.getInstance(context)
            val task = db.taskDao().getAllSnapshot().find { it.id == taskId } ?: return@withContext
            db.taskDao().toggleTaskCompletion(task)
        }
        refreshAllLocusWidgets(context)
    }
}

class CycleWidgetTaskCategoryCallback : ActionCallback {
    override suspend fun onAction(
        context: Context,
        glanceId: GlanceId,
        parameters: ActionParameters
    ) {
        withContext(Dispatchers.IO) {
            val db = LocusDatabase.getInstance(context)
            val prefs = LocusPreferences(context)
            val shoppingCats = db.categoryDao().getAllSnapshot()
                .filter { it.module == AppModule.TASKS && it.shoppingMode }
            val cycleList: List<Long?> = listOf(null) + shoppingCats.map { it.id }
            val current = prefs.getWidgetTaskCategoryId()
            val idx = cycleList.indexOf(current)
            val next = cycleList[(idx + 1).coerceAtLeast(0) % cycleList.size]
            prefs.setWidgetTaskCategoryId(next)
        }
        LocusTasksWidget().update(context, glanceId)
    }
}

class ShuffleWidgetCommonplaceCallback : ActionCallback {
    override suspend fun onAction(
        context: Context,
        glanceId: GlanceId,
        parameters: ActionParameters
    ) {
        withContext(Dispatchers.IO) {
            val prefs = LocusPreferences(context)
            val nextIdx = prefs.getWidgetCommonplaceIndex() + 1
            prefs.setWidgetCommonplaceIndex(nextIdx)
        }
        LocusCommonplaceWidget().update(context, glanceId)
    }
}

class LocusTasksWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val db = LocusDatabase.getInstance(context)
        val prefs = LocusPreferences(context)

        val initialCats = withContext(Dispatchers.IO) { db.categoryDao().getAllSnapshot() }
        val initialTasks = withContext(Dispatchers.IO) { db.taskDao().getAllSnapshot() }
        val initialSelId = withContext(Dispatchers.IO) { prefs.getWidgetTaskCategoryId() }
        val initialTextSize = withContext(Dispatchers.IO) { prefs.getWidgetTaskTextSize() }
        val initialThemeMode = withContext(Dispatchers.IO) { prefs.getWidgetTaskTheme() }
        val initialUserPrefs = withContext(Dispatchers.IO) { prefs.userPrefs.first() }

        provideContent {
            val allCats by db.categoryDao().observeAll().collectAsState(initial = initialCats)
            val allTasks by db.taskDao().observeAll().collectAsState(initial = initialTasks)
            val selectedCatId by prefs.widgetTaskCategoryId.collectAsState(initial = initialSelId)
            val textSize by prefs.widgetTaskTextSize.collectAsState(initial = initialTextSize)
            val themeMode by prefs.widgetTaskTheme.collectAsState(initial = initialThemeMode)
            val userPrefs by prefs.userPrefs.collectAsState(initial = initialUserPrefs)

            val isDark = when (themeMode) {
                WidgetThemeMode.DARK -> true
                WidgetThemeMode.LIGHT -> false
                WidgetThemeMode.MATCH_APP -> userPrefs.darkMode
            }

            val taskCats = allCats.filter { it.module == AppModule.TASKS }
            val shoppingCats = taskCats.filter { it.shoppingMode }
            val catMap = taskCats.associateBy { it.id }
            val activeCat = shoppingCats.find { it.id == selectedCatId }
            val catLabel = activeCat?.name ?: "All Tasks"
            val effectiveCatId = activeCat?.id
            val todayEpoch = LocalDate.now().toEpochDay()
            val pendingTasks = if (effectiveCatId == null) {
                allTasks.filter { !it.completed && it.dueDateEpochDay != null && it.dueDateEpochDay <= todayEpoch }
            } else {
                allTasks.filter { !it.completed && it.categoryId == effectiveCatId }
            }

            val openTasksIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_TASKS
                putExtra(MainActivity.EXTRA_CATEGORY_ID, effectiveCatId ?: -1L)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            }

            val quickAddIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_NEW_TASK
                putExtra(MainActivity.EXTRA_CATEGORY_ID, effectiveCatId ?: -1L)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            }

            val configIntent = Intent(context, TaskWidgetConfigActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK
            }

            TasksWidgetContent(
                categoryLabel = catLabel,
                activeCategory = activeCat,
                catMap = catMap,
                tasks = pendingTasks.take(15),
                totalPendingCount = pendingTasks.size,
                textSize = textSize,
                isDark = isDark,
                openTasksIntent = openTasksIntent,
                quickAddIntent = quickAddIntent,
                configIntent = configIntent
            )
        }
    }
}

@Composable
private fun TasksWidgetContent(
    categoryLabel: String,
    activeCategory: CategoryEntity?,
    catMap: Map<Long, CategoryEntity>,
    tasks: List<TaskEntity>,
    totalPendingCount: Int,
    textSize: WidgetTextSize,
    isDark: Boolean,
    openTasksIntent: Intent,
    quickAddIntent: Intent,
    configIntent: Intent
) {
    val defaultAccent = if (isDark) Color(0xFF6EA37D) else Color(0xFF5A7D6C)
    val accentColor = parseWidgetColor(activeCategory?.colorHex, defaultAccent)

    val bgOuter = ColorProvider(if (isDark) Color(0xFF1A1917) else Color(0xFFFAF9F6))
    val bgCard = ColorProvider(if (isDark) Color(0xFF252420) else Color(0xFFFFFFFF))
    val bgSubtle = ColorProvider(if (isDark) Color(0xFF2E2C27) else Color(0xFFEFECE6))
    val pillBg = ColorProvider(accentColor.copy(alpha = if (isDark) 0.24f else 0.14f))
    val accent = ColorProvider(accentColor)
    val textMain = ColorProvider(if (isDark) Color(0xFFEAE7E1) else Color(0xFF1F1E1C))
    val textMuted = ColorProvider(if (isDark) Color(0xFF9C9890) else Color(0xFF6B6863))
    val danger = ColorProvider(if (isDark) Color(0xFFE07060) else Color(0xFFB84A39))

    val titleSp = textSize.sp.sp
    val metaSp = (textSize.sp - 3f).coerceAtLeast(10.5f).sp

    Column(
        modifier = GlanceModifier
            .fillMaxSize()
            .background(bgOuter)
            .cornerRadius(24.dp)
            .clickable(actionStartActivity(openTasksIntent))
    ) {
        // Warm top accent ribbon
        Box(
            modifier = GlanceModifier
                .fillMaxWidth()
                .height(4.dp)
                .background(accent)
        ) {}

        Column(
            modifier = GlanceModifier
                .fillMaxSize()
                .padding(horizontal = 14.dp, vertical = 12.dp)
        ) {
            // Header row: Category pill, count, Settings gear, Quick-add +
            Row(
                modifier = GlanceModifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    modifier = GlanceModifier
                        .background(pillBg)
                        .cornerRadius(999.dp)
                        .padding(horizontal = 11.dp, vertical = 6.dp)
                        .clickable(actionRunCallback<CycleWidgetTaskCategoryCallback>()),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        modifier = GlanceModifier
                            .size(8.dp)
                            .cornerRadius(4.dp)
                            .background(accent)
                    ) {}
                    Spacer(GlanceModifier.width(6.dp))
                    Text(
                        text = "$categoryLabel ▾",
                        maxLines = 1,
                        style = TextStyle(color = accent, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    )
                }

                Spacer(GlanceModifier.width(8.dp))

                if (totalPendingCount > 0) {
                    Text(
                        text = "$totalPendingCount",
                        style = TextStyle(color = textMuted, fontSize = 12.sp, fontWeight = FontWeight.Medium)
                    )
                }

                Spacer(
                    GlanceModifier
                        .defaultWeight()
                        .height(30.dp)
                        .clickable(actionStartActivity(openTasksIntent))
                )

                Box(
                    modifier = GlanceModifier
                        .size(30.dp)
                        .background(bgSubtle)
                        .cornerRadius(10.dp)
                        .clickable(actionStartActivity(configIntent)),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = "⚙",
                        style = TextStyle(color = textMuted, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                    )
                }

                Spacer(GlanceModifier.width(6.dp))

                Box(
                    modifier = GlanceModifier
                        .size(30.dp)
                        .background(accent)
                        .cornerRadius(10.dp)
                        .clickable(actionStartActivity(quickAddIntent)),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = "+",
                        style = TextStyle(color = ColorProvider(Color.White), fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    )
                }
            }

            Spacer(GlanceModifier.height(10.dp))

            if (tasks.isEmpty()) {
                Box(
                    modifier = GlanceModifier
                        .fillMaxWidth()
                        .defaultWeight()
                        .background(bgCard)
                        .cornerRadius(16.dp)
                        .padding(14.dp)
                        .clickable(actionStartActivity(openTasksIntent)),
                    contentAlignment = Alignment.CenterStart
                ) {
                    Text(
                        text = if (activeCategory == null) "No tasks due today" else "All clear in $categoryLabel · Tap + to add",
                        style = TextStyle(color = textMuted, fontSize = titleSp)
                    )
                }
            } else {
                LazyColumn(
                    modifier = GlanceModifier
                        .fillMaxWidth()
                        .defaultWeight()
                ) {
                    items(tasks, itemId = { it.id }) { task ->
                        val taskCat = task.categoryId?.let { catMap[it] }
                        val rowAccentColor = parseWidgetColor(taskCat?.colorHex, accentColor)
                        val rowAccent = ColorProvider(rowAccentColor)
                        val isShoppingView = activeCategory?.shoppingMode == true || taskCat?.shoppingMode == true
                        val rawDue = if (!isShoppingView) formatWidgetDue(task.dueDateEpochDay) else null
                        val dueInfo = if (activeCategory == null) {
                            rawDue?.takeIf { it.second }
                        } else {
                            rawDue
                        }

                        Column(modifier = GlanceModifier.fillMaxWidth()) {
                            Row(
                                modifier = GlanceModifier
                                    .fillMaxWidth()
                                    .background(bgCard)
                                    .cornerRadius(13.dp)
                                    .padding(horizontal = 8.dp, vertical = 7.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                // Interactive check button
                                Box(
                                    modifier = GlanceModifier
                                        .size(30.dp)
                                        .background(ColorProvider(rowAccentColor.copy(alpha = if (isDark) 0.20f else 0.12f)))
                                        .cornerRadius(15.dp)
                                        .clickable(
                                            actionRunCallback<ToggleWidgetTaskCallback>(
                                                actionParametersOf(TaskIdKey to task.id)
                                            )
                                        ),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text(
                                        text = "○",
                                        style = TextStyle(color = rowAccent, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                                    )
                                }

                                Spacer(GlanceModifier.width(8.dp))

                                // Show category dot when viewing All Tasks
                                if (activeCategory == null && taskCat != null) {
                                    Box(
                                        modifier = GlanceModifier
                                            .size(7.dp)
                                            .cornerRadius(4.dp)
                                            .background(rowAccent)
                                    ) {}
                                    Spacer(GlanceModifier.width(6.dp))
                                }

                                Text(
                                    text = task.title,
                                    maxLines = 2,
                                    modifier = GlanceModifier
                                        .defaultWeight()
                                        .clickable(actionStartActivity(openTasksIntent)),
                                    style = TextStyle(
                                        color = textMain,
                                        fontSize = titleSp,
                                        fontWeight = FontWeight.Medium
                                    )
                                )

                                if (dueInfo != null) {
                                    Spacer(GlanceModifier.width(6.dp))
                                    Box(
                                        modifier = GlanceModifier
                                            .background(
                                                ColorProvider(
                                                    if (dueInfo.second) {
                                                        (if (isDark) Color(0xFFE07060) else Color(0xFFB84A39)).copy(alpha = 0.16f)
                                                    } else {
                                                        if (isDark) Color(0xFF2E2C27) else Color(0xFFEFECE6)
                                                    }
                                                )
                                            )
                                            .cornerRadius(8.dp)
                                            .padding(horizontal = 7.dp, vertical = 3.dp)
                                    ) {
                                        Text(
                                            text = dueInfo.first,
                                            style = TextStyle(
                                                color = if (dueInfo.second) danger else textMuted,
                                                fontSize = metaSp,
                                                fontWeight = if (dueInfo.second) FontWeight.Bold else FontWeight.Medium
                                            )
                                        )
                                    }
                                }
                            }
                            Spacer(GlanceModifier.height(6.dp))
                        }
                    }
                }
            }
        }
    }
}

class LocusCommonplaceWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val db = LocusDatabase.getInstance(context)
        val prefs = LocusPreferences(context)

        val initialEntries = withContext(Dispatchers.IO) { db.commonplaceDao().getAllWithTagsSnapshot() }
        val initialIdx = withContext(Dispatchers.IO) { prefs.getWidgetCommonplaceIndex() }
        val initialUserPrefs = withContext(Dispatchers.IO) { prefs.userPrefs.first() }

        provideContent {
            val allEntries by db.commonplaceDao().observeAllWithTags().collectAsState(initial = initialEntries)
            val entries = allEntries.filter { it.entry.deletedAt == null }
            val idx by prefs.widgetCommonplaceIndex.collectAsState(initial = initialIdx)
            val userPrefs by prefs.userPrefs.collectAsState(initial = initialUserPrefs)

            val dayShift = LocalDate.now().toEpochDay().toInt()
            val entry = if (entries.isEmpty()) null else entries[Math.floorMod(idx + dayShift, entries.size)]

            val openIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_COMMONPLACE
                putExtra(MainActivity.EXTRA_COMMONPLACE_ID, entry?.entry?.id ?: -1L)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            }

            CommonplaceWidgetContent(
                entry = entry,
                isDark = userPrefs.darkMode,
                openIntent = openIntent
            )
        }
    }
}

@Composable
private fun CommonplaceWidgetContent(
    entry: CommonplaceEntryWithTags?,
    isDark: Boolean,
    openIntent: Intent
) {
    val bgOuter = ColorProvider(if (isDark) Color(0xFF1A1917) else Color(0xFFFAF9F6))
    val accent = ColorProvider(if (isDark) Color(0xFFCF7B68) else Color(0xFFB55D4C))
    val textMain = ColorProvider(if (isDark) Color(0xFFEAE7E1) else Color(0xFF1F1E1C))
    val textMuted = ColorProvider(if (isDark) Color(0xFF9C9890) else Color(0xFF6B6863))
    val bgSubtle = ColorProvider(if (isDark) Color(0xFF2E2C27) else Color(0xFFEFECE6))

    Row(
        modifier = GlanceModifier
            .fillMaxSize()
            .background(bgOuter)
            .cornerRadius(24.dp)
            .clickable(actionStartActivity(openIntent))
    ) {
        Box(
            modifier = GlanceModifier
                .width(5.dp)
                .fillMaxHeight()
                .background(accent)
        ) {}

        Column(
            modifier = GlanceModifier
                .fillMaxSize()
                .padding(horizontal = 14.dp, vertical = 12.dp)
        ) {
            Row(
                modifier = GlanceModifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "COMMONPLACE",
                    style = TextStyle(color = accent, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                )
                Spacer(GlanceModifier.defaultWeight())
                Box(
                    modifier = GlanceModifier
                        .size(28.dp)
                        .background(bgSubtle)
                        .cornerRadius(9.dp)
                        .clickable(actionRunCallback<ShuffleWidgetCommonplaceCallback>()),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = "↻",
                        style = TextStyle(color = textMuted, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                    )
                }
            }

            Spacer(GlanceModifier.height(8.dp))

            if (entry == null) {
                Text(
                    text = "Add a quote or poem in Locus to see it here.",
                    style = TextStyle(color = textMuted, fontSize = 14.sp)
                )
            } else {
                Text(
                    text = entry.entry.text,
                    maxLines = 4,
                    style = TextStyle(color = textMain, fontSize = 14.5.sp)
                )
                Spacer(GlanceModifier.height(6.dp))
                Text(
                    text = buildString {
                        append("— ${entry.entry.author}")
                        if (entry.entry.source.isNotBlank()) append(", ${entry.entry.source}")
                    },
                    maxLines = 1,
                    style = TextStyle(color = textMuted, fontSize = 12.sp, fontStyle = FontStyle.Italic)
                )
            }
        }
    }
}
