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
import com.locus.app.data.local.CommonplaceEntryWithTags
import com.locus.app.data.local.LocusDatabase
import com.locus.app.data.local.TaskEntity
import com.locus.app.data.preferences.LocusPreferences
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

private val TaskIdKey = ActionParameters.Key<Long>("task_id")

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
            val taskCats = db.categoryDao().getAllSnapshot().filter { it.module == AppModule.TASKS }
            val cycleList: List<Long?> = listOf(null) + taskCats.map { it.id }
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

        val (initialCats, initialTasks, initialSelId) = withContext(Dispatchers.IO) {
            Triple(
                db.categoryDao().getAllSnapshot(),
                db.taskDao().getAllSnapshot(),
                prefs.getWidgetTaskCategoryId()
            )
        }

        provideContent {
            val allCats by db.categoryDao().observeAll().collectAsState(initial = initialCats)
            val allTasks by db.taskDao().observeAll().collectAsState(initial = initialTasks)
            val selectedCatId by prefs.widgetTaskCategoryId.collectAsState(initial = initialSelId)

            val taskCats = allCats.filter { it.module == AppModule.TASKS }
            val activeCat = taskCats.find { it.id == selectedCatId }
            val catLabel = activeCat?.name ?: "All Tasks"
            val effectiveCatId = activeCat?.id
            val visibleTasks = allTasks
                .filter { effectiveCatId == null || it.categoryId == effectiveCatId }
                .filter { !it.completed }
                .take(5)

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

            TasksWidgetContent(
                categoryLabel = catLabel,
                tasks = visibleTasks,
                openTasksIntent = openTasksIntent,
                quickAddIntent = quickAddIntent
            )
        }
    }
}

@Composable
private fun TasksWidgetContent(
    categoryLabel: String,
    tasks: List<TaskEntity>,
    openTasksIntent: Intent,
    quickAddIntent: Intent
) {
    val bg = ColorProvider(Color(0xFFFFFFFF))
    val pillBg = ColorProvider(Color(0xFFE6EFEA))
    val accent = ColorProvider(Color(0xFF5A7D6C))
    val textMain = ColorProvider(Color(0xFF1F1E1C))
    val textMuted = ColorProvider(Color(0xFF6B6863))

    Column(
        modifier = GlanceModifier
            .fillMaxSize()
            .background(bg)
            .clickable(actionStartActivity(openTasksIntent))
            .padding(14.dp)
    ) {
        Row(
            modifier = GlanceModifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Box(
                modifier = GlanceModifier
                    .background(pillBg)
                    .padding(horizontal = 10.dp, vertical = 5.dp)
                    .clickable(actionRunCallback<CycleWidgetTaskCategoryCallback>())
            ) {
                Text(
                    text = "$categoryLabel ▾",
                    style = TextStyle(color = accent, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                )
            }
            Spacer(
                GlanceModifier
                    .defaultWeight()
                    .height(28.dp)
                    .clickable(actionStartActivity(openTasksIntent))
            )
            Box(
                modifier = GlanceModifier
                    .size(30.dp)
                    .background(pillBg)
                    .clickable(actionStartActivity(quickAddIntent)),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    text = "+",
                    style = TextStyle(color = accent, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                )
            }
        }

        Spacer(GlanceModifier.height(6.dp))

        if (tasks.isEmpty()) {
            Box(
                modifier = GlanceModifier
                    .fillMaxWidth()
                    .defaultWeight()
                    .clickable(actionStartActivity(openTasksIntent)),
                contentAlignment = Alignment.CenterStart
            ) {
                Text(
                    text = "All clear in $categoryLabel · Tap to open",
                    style = TextStyle(color = textMuted, fontSize = 13.sp)
                )
            }
        } else {
            tasks.forEach { task ->
                Row(
                    modifier = GlanceModifier
                        .fillMaxWidth()
                        .padding(vertical = 2.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Box(
                        modifier = GlanceModifier
                            .size(32.dp)
                            .clickable(
                                actionRunCallback<ToggleWidgetTaskCallback>(
                                    actionParametersOf(TaskIdKey to task.id)
                                )
                            ),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(
                            text = "○",
                            style = TextStyle(color = accent, fontSize = 16.sp, fontWeight = FontWeight.Bold)
                        )
                    }
                    Spacer(GlanceModifier.width(4.dp))
                    Text(
                        text = task.title,
                        maxLines = 1,
                        modifier = GlanceModifier
                            .defaultWeight()
                            .padding(vertical = 4.dp)
                            .clickable(actionStartActivity(openTasksIntent)),
                        style = TextStyle(color = textMain, fontSize = 13.5.sp)
                    )
                }
            }
        }
    }
}

class LocusCommonplaceWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val db = LocusDatabase.getInstance(context)
        val prefs = LocusPreferences(context)

        val (initialEntries, initialIdx) = withContext(Dispatchers.IO) {
            db.commonplaceDao().getAllWithTagsSnapshot() to prefs.getWidgetCommonplaceIndex()
        }

        provideContent {
            val entries by db.commonplaceDao().observeAllWithTags().collectAsState(initial = initialEntries)
            val rawIdx by prefs.widgetCommonplaceIndex.collectAsState(initial = initialIdx)

            val chosen = if (entries.isNotEmpty()) {
                entries[Math.floorMod(rawIdx, entries.size)]
            } else {
                null
            }

            val openAppIntent = Intent(context, MainActivity::class.java).apply {
                action = MainActivity.ACTION_OPEN_COMMONPLACE
                putExtra(MainActivity.EXTRA_COMMONPLACE_ID, chosen?.entry?.id ?: -1L)
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            }

            CommonplaceWidgetContent(
                entry = chosen,
                openIntent = openAppIntent
            )
        }
    }
}

@Composable
private fun CommonplaceWidgetContent(
    entry: CommonplaceEntryWithTags?,
    openIntent: Intent
) {
    val bg = ColorProvider(Color(0xFFFFFFFF))
    val accent = ColorProvider(Color(0xFFB55D4C))
    val textMain = ColorProvider(Color(0xFF1F1E1C))
    val textSub = ColorProvider(Color(0xFF6B6863))

    Column(
        modifier = GlanceModifier
            .fillMaxSize()
            .background(bg)
            .padding(14.dp)
            .clickable(actionStartActivity(openIntent))
    ) {
        Row(
            modifier = GlanceModifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = "COMMONPLACE",
                style = TextStyle(color = accent, fontSize = 10.sp, fontWeight = FontWeight.Bold)
            )
            Spacer(GlanceModifier.defaultWeight())
            Text(
                text = "↻ Shuffle",
                modifier = GlanceModifier.clickable(actionRunCallback<ShuffleWidgetCommonplaceCallback>()),
                style = TextStyle(color = textSub, fontSize = 11.sp, fontWeight = FontWeight.Medium)
            )
        }

        Spacer(GlanceModifier.height(6.dp))

        if (entry == null) {
            Text(
                text = "Tap to open Commonplace and save a passage.",
                style = TextStyle(color = textSub, fontSize = 13.sp)
            )
        } else {
            Text(
                text = entry.entry.text,
                maxLines = 4,
                style = TextStyle(color = textMain, fontSize = 14.sp)
            )
            Spacer(GlanceModifier.height(6.dp))
            Text(
                text = "— ${entry.entry.author}",
                maxLines = 1,
                style = TextStyle(color = textSub, fontSize = 12.sp, fontStyle = FontStyle.Italic)
            )
        }
    }
}
