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
            val catMap = taskCats.associateBy { it.id }
            val activeCat = taskCats.find { it.id == selectedCatId }
            val catLabel = activeCat?.name ?: "All Tasks"
            val effectiveCatId = activeCat?.id
            val pendingTasks = allTasks
                .filter { effectiveCatId == null || it.categoryId == effectiveCatId }
                .filter { !it.completed }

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
                        text = "All clear in $categoryLabel · Tap + to add",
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
                        val hideDue = activeCategory?.shoppingMode == true || taskCat?.shoppingMode == true
                        val dueInfo = if (!hideDue) formatWidgetDue(task.dueDateEpochDay) else null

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
            Text(
                text = dueInfo.first,
                fontSize = (12 * scale).sp,
                fontWeight = if (dueInfo.second) FontWeight.SemiBold else FontWeight.Medium,
                color = if (dueInfo.second) colors.danger else colors.textMuted
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun TaskEditorSheet(
    existing: TaskEntity?,
    categories: List<CategoryEntity>,
    defaultCatId: Long?,
    onDismiss: () -> Unit,
    onSave: (TaskEntity, Boolean) -> Unit,
    onDelete: (TaskEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    var title by remember { mutableStateOf(existing?.title ?: "") }
    var categoryId by remember { mutableStateOf(existing?.categoryId ?: defaultCatId) }
    var dueDate by remember { mutableStateOf(existing?.dueDateEpochDay) }
    var recurrence by remember { mutableStateOf(existing?.recurrence ?: RecurrenceRule.NONE) }
    var recurrenceInterval by remember { mutableStateOf((existing?.recurrenceInterval ?: 1).coerceAtLeast(1)) }
    var notes by remember { mutableStateOf(existing?.notes ?: "") }
    var showDatePicker by remember { mutableStateOf(false) }

    val selectedCat = categories.find { it.id == categoryId }
    val isShopping = selectedCat?.shoppingMode == true
    val today = remember { LocalDate.now().toEpochDay() }
    val presetEpochs = remember(today) { setOf<Long?>(null, today, today + 1, today + 7) }
    val isCustomDate = dueDate != null && !presetEpochs.contains(dueDate)
    val customDateLabel = remember(dueDate) {
        if (dueDate == null) "Pick Date…"
        else LocalDate.ofEpochDay(dueDate!!).format(DateTimeFormatter.ofPattern("MMM d, yyyy"))
    }

    if (showDatePicker) {
        val initialMillis = (dueDate ?: today).let {
            LocalDate.ofEpochDay(it).atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli()
        }
        val datePickerState = rememberDatePickerState(initialSelectedDateMillis = initialMillis)
        DatePickerDialog(
            onDismissRequest = { showDatePicker = false },
            confirmButton = {
                TextButton(onClick = {
                    datePickerState.selectedDateMillis?.let { millis ->
                        dueDate = Instant.ofEpochMilli(millis).atZone(ZoneOffset.UTC).toLocalDate().toEpochDay()
                    }
                    showDatePicker = false
                }) {
                    Text("Set Date", color = colors.accentTasks, fontWeight = FontWeight.Bold)
                }
            },
            dismissButton = {
                TextButton(onClick = { showDatePicker = false }) {
                    Text("Cancel", color = colors.textSecondary)
                }
            }
        ) {
            DatePicker(state = datePickerState)
        }
    }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text(
                text = if (existing != null) "Edit Task" else if (isShopping) "Add Grocery Item" else "New Task",
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold,
                color = colors.textPrimary
            )

            OutlinedTextField(
                value = title,
                onValueChange = { title = it },
                placeholder = { Text(if (isShopping) "e.g., Oat milk (Enter = rapid add)" else "What needs to get done?") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
                keyboardActions = KeyboardActions(onDone = {
                    if (title.isNotBlank()) {
                        val entity = (existing ?: TaskEntity(title = title, categoryId = categoryId)).copy(
                            title = title,
                            categoryId = categoryId,
                            dueDateEpochDay = if (isShopping) null else dueDate,
                            recurrence = if (isShopping) RecurrenceRule.NONE else recurrence,
                            recurrenceInterval = if (isShopping || recurrence == RecurrenceRule.NONE || recurrence == RecurrenceRule.WEEKDAYS) 1 else recurrenceInterval,
                            notes = notes
                        )
                        val rapid = isShopping && existing == null
                        onSave(entity, rapid)
                        if (rapid) title = ""
                    }
                }),
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )

            Text("Category", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = categoryId == cat.id,
                        accent = colors.accentTasks,
                        onClick = { categoryId = cat.id }
                    )
                }
            }

            if (!isShopping) {
                Text("Due Date", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    val options = listOf(
                        "No Date" to null,
                        "Today" to today,
                        "Tomorrow" to today + 1,
                        "Next Week" to today + 7
                    )
                    options.forEach { (label, epoch) ->
                        CategoryFilterChip(
                            label = label,
                            colorHex = null,
                            selected = dueDate == epoch,
                            accent = colors.accentTasks,
                            onClick = { dueDate = epoch }
                        )
                    }
                    Surface(
                        shape = CircleShape,
                        color = if (isCustomDate) colors.accentTasks.copy(alpha = 0.14f) else colors.bgSurface,
                        border = BorderStroke(1.dp, if (isCustomDate) colors.accentTasks else colors.border),
                        modifier = Modifier.clickable { showDatePicker = true }
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(5.dp)
                        ) {
                            Icon(
                                Icons.Rounded.CalendarMonth,
                                contentDescription = "Pick Date",
                                tint = if (isCustomDate) colors.accentTasks else colors.textSecondary,
                                modifier = Modifier.size(15.dp)
                            )
                            Text(
                                text = if (isCustomDate) customDateLabel else "Pick Date…",
                                fontSize = 12.5.sp,
                                fontWeight = if (isCustomDate) FontWeight.SemiBold else FontWeight.Medium,
                                color = if (isCustomDate) colors.accentTasks else colors.textSecondary
                            )
                        }
                    }
                }

                Text("Repeat", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    RecurrenceRule.entries.forEach { rule ->
                        CategoryFilterChip(
                            label = rule.label,
                            colorHex = null,
                            selected = recurrence == rule,
                            accent = colors.accentTasks,
                            onClick = {
                                recurrence = rule
                                if (rule == RecurrenceRule.NONE || rule == RecurrenceRule.WEEKDAYS) {
                                    recurrenceInterval = 1
                                }
                            }
                        )
                    }
                }

                if (recurrence != RecurrenceRule.NONE && recurrence != RecurrenceRule.WEEKDAYS) {
                    val unitLabel = when (recurrence) {
                        RecurrenceRule.DAILY -> if (recurrenceInterval == 1) "day" else "days"
                        RecurrenceRule.WEEKLY -> if (recurrenceInterval == 1) "week" else "weeks"
                        RecurrenceRule.MONTHLY -> if (recurrenceInterval == 1) "month" else "months"
                        RecurrenceRule.YEARLY -> if (recurrenceInterval == 1) "year" else "years"
                        else -> ""
                    }
                    Surface(
                        shape = RoundedCornerShape(12.dp),
                        color = colors.bgSurfaceAlt,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                text = "Repeats: ${formatRecurrenceLabel(recurrence, recurrenceInterval)}",
                                fontSize = 13.sp,
                                fontWeight = FontWeight.Medium,
                                color = colors.textPrimary
                            )
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                Surface(
                                    shape = CircleShape,
                                    color = colors.bgSurface,
                                    border = BorderStroke(1.dp, colors.border),
                                    modifier = Modifier.size(28.dp).clickable {
                                        if (recurrenceInterval > 1) recurrenceInterval--
                                    }
                                ) {
                                    Box(contentAlignment = Alignment.Center) {
                                        Text("−", fontWeight = FontWeight.Bold, color = colors.textPrimary)
                                    }
                                }
                                Text(
                                    text = "$recurrenceInterval $unitLabel",
                                    fontSize = 12.5.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = colors.accentTasks
                                )
                                Surface(
                                    shape = CircleShape,
                                    color = colors.bgSurface,
                                    border = BorderStroke(1.dp, colors.border),
                                    modifier = Modifier.size(28.dp).clickable {
                                        if (recurrenceInterval < 30) recurrenceInterval++
                                    }
                                ) {
                                    Box(contentAlignment = Alignment.Center) {
                                        Text("+", fontWeight = FontWeight.Bold, color = colors.textPrimary)
                                    }
                                }
                            }
                        }
                    }
                }

                OutlinedTextField(
                    value = notes,
                    onValueChange = { notes = it },
                    label = { Text("Notes (optional)") },
                    minLines = 2,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                )
            }

            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                if (existing != null) {
                    OutlinedButton(
                        onClick = { onDelete(existing) },
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text("Delete")
                    }
                }
                Button(
                    onClick = {
                        if (title.isNotBlank()) {
                            val entity = (existing ?: TaskEntity(title = title, categoryId = categoryId)).copy(
                                title = title,
                                categoryId = categoryId,
                                dueDateEpochDay = if (isShopping) null else dueDate,
                                recurrence = if (isShopping) RecurrenceRule.NONE else recurrence,
                                recurrenceInterval = if (isShopping || recurrence == RecurrenceRule.NONE || recurrence == RecurrenceRule.WEEKDAYS) 1 else recurrenceInterval,
                                notes = notes
                            )
                            onSave(entity, false)
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text(if (existing != null) "Save Changes" else "Save Task")
                }
            }
        }
    }
}

/* ============================================================================
   MODULE 2: IDEAS FEED, VOICE RECORDER, CAPTURE & DETAIL
   ============================================================================ */

@Composable
private fun IdeasFeed(
    ideas: List<IdeaEntity>,
    categories: List<CategoryEntity>,
    selectedCatId: Long?,
    showArchived: Boolean,
    playingIdeaId: Long?,
    onToggleShowArchived: () -> Unit,
    onTogglePlay: (IdeaEntity) -> Unit,
    onOpenIdea: (IdeaEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val catMap = remember(categories) { categories.associateBy { it.id } }
    val archivedCount = remember(ideas) { ideas.count { it.archived } }
    val filtered = remember(ideas, selectedCatId, showArchived) {
        ideas.filter { it.archived == showArchived && (selectedCatId == null || it.categoryId == selectedCatId) }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 120.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        if (archivedCount > 0 || showArchived) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        if (showArchived) "Archived Ideas" else "Active Ideas",
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = colors.textSecondary
                    )
                    Text(
                        if (showArchived) "Back to Active" else "Archived ($archivedCount)",
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = colors.accentIdeas,
                        modifier = Modifier.clickable(onClick = onToggleShowArchived)
                    )
                }
            }
        }

        if (filtered.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text(
                        if (showArchived) "No archived ideas." else "No ideas here yet. Tap the mic or pencil to capture one.",
                        color = colors.textMuted,
                        fontSize = 14.sp
                    )
                }
            }
        } else {
            items(filtered, key = { it.id }) { idea ->
                val cat = idea.categoryId?.let { catMap[it] }
                val isPlaying = playingIdeaId == idea.id
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = colors.bgSurface,
                    border = BorderStroke(
                        1.dp,
                        if (idea.transcriptionStatus == TranscriptionStatus.PENDING) colors.accentIdeas else colors.border
                    ),
                    modifier = Modifier.fillMaxWidth().clickable { onOpenIdea(idea) }
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        if (!idea.audioFilePath.isNullOrBlank()) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                Surface(
                                    shape = CircleShape,
                                    color = if (isPlaying) colors.accentIdeas else colors.accentIdeas.copy(alpha = 0.14f),
                                    modifier = Modifier.clickable { onTogglePlay(idea) }
                                ) {
                                    Row(
                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(5.dp)
                                    ) {
                                        Icon(
                                            if (isPlaying) Icons.Rounded.Pause else Icons.Rounded.PlayArrow,
                                            contentDescription = "Play voice memo",
                                            tint = if (isPlaying) Color.White else colors.accentIdeas,
                                            modifier = Modifier.size(16.dp)
                                        )
                                        Text(
                                            text = if (isPlaying) "Playing…" else formatSeconds(idea.audioDurationSec),
                                            fontSize = 12.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = if (isPlaying) Color.White else colors.accentIdeas
                                        )
                                    }
                                }
                                if (idea.transcriptionStatus == TranscriptionStatus.PENDING) {
                                    CircularProgressIndicator(
                                        modifier = Modifier.size(14.dp),
                                        strokeWidth = 2.dp,
                                        color = colors.accentIdeas
                                    )
                                    Text("Transcribing…", fontSize = 12.sp, fontWeight = FontWeight.Medium, color = colors.accentIdeas)
                                }
                            }
                        }
                        Text(
                            text = idea.text,
                            fontSize = (14.5 * scale).sp,
                            lineHeight = (21 * scale).sp,
                            color = colors.textPrimary,
                            maxLines = 4,
                            overflow = TextOverflow.Ellipsis
                        )
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                if (cat != null) {
                                    Box(modifier = Modifier.size(8.dp).clip(CircleShape).background(parseHexColor(cat.colorHex)))
                                    Text(cat.name, fontSize = 12.sp, fontWeight = FontWeight.Medium, color = colors.textSecondary)
                                }
                            }
                            Text(formatTimestamp(idea.createdAt), fontSize = 12.sp, color = colors.textMuted)
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun VoiceRecorderSheet(
    categories: List<CategoryEntity>,
    defaultCatId: Long?,
    whisperReady: Boolean,
    onDismiss: () -> Unit,
    onSave: (String, Int, Long?, String) -> Unit
) {
    val context = LocalContext.current
    val colors = LocalLocusColors.current
    val recorder = remember { WavAudioRecorder(context) }
    val amplitude by recorder.amplitude.collectAsStateWithLifecycle()

    var elapsedSec by remember { mutableStateOf(0) }
    var catId by remember { mutableStateOf(defaultCatId) }
    var quickNote by remember { mutableStateOf("") }
    var savedSuccessfully by remember { mutableStateOf(false) }
    val barHistory = remember { mutableStateListOf(0.15f, 0.2f, 0.15f, 0.25f, 0.18f, 0.2f, 0.15f, 0.22f, 0.16f, 0.2f, 0.15f) }

    DisposableEffect(Unit) {
        recorder.start()
        onDispose {
            if (!savedSuccessfully) recorder.cancel()
        }
    }

    LaunchedEffect(Unit) {
        while (true) {
            delay(1000)
            elapsedSec++
        }
    }

    LaunchedEffect(amplitude) {
        barHistory.removeAt(0)
        barHistory.add(amplitude.coerceIn(0.12f, 1f))
    }

    ModalBottomSheet(
        onDismissRequest = {
            recorder.cancel()
            onDismiss()
        },
        containerColor = colors.bgSurface,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(
                "RECORDING VOICE IDEA (16 kHz WAV)",
                fontSize = 11.sp,
                fontWeight = FontWeight.Bold,
                color = colors.accentIdeas
            )
            Text(
                formatSeconds(elapsedSec),
                fontSize = 34.sp,
                fontWeight = FontWeight.Bold,
                color = colors.textPrimary
            )

            Row(
                modifier = Modifier.height(44.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(5.dp)
            ) {
                barHistory.forEach { level ->
                    Box(
                        modifier = Modifier
                            .width(4.dp)
                            .height((8 + level * 34).dp)
                            .clip(CircleShape)
                            .background(colors.accentIdeas)
                    )
                }
            }

            Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("File to Category", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    categories.forEach { cat ->
                        CategoryFilterChip(
                            label = cat.name,
                            colorHex = cat.colorHex,
                            selected = catId == cat.id,
                            accent = colors.accentIdeas,
                            onClick = { catId = cat.id }
                        )
                    }
                }
            }

            OutlinedTextField(
                value = quickNote,
                onValueChange = { quickNote = it },
                placeholder = { Text("Optional quick title or note…") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )

            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                OutlinedButton(
                    onClick = {
                        recorder.cancel()
                        onDismiss()
                    },
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Cancel")
                }
                Button(
                    onClick = {
                        val saved = recorder.stopAndSave()
                        if (saved != null) {
                            savedSuccessfully = true
                            onSave(saved.first, saved.second, catId, quickNote)
                        } else {
                            onDismiss()
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1.4f)
                ) {
                    Text(if (whisperReady) "Save & Transcribe" else "Save Recording")
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun NewIdeaSheet(
    initialText: String = "",
    categories: List<CategoryEntity>,
    defaultCatId: Long?,
    onDismiss: () -> Unit,
    onSave: (String, Long?) -> Unit
) {
    val colors = LocalLocusColors.current
    var text by remember(initialText) { mutableStateOf(initialText) }
    var catId by remember { mutableStateOf(defaultCatId) }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text("Capture Idea", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = colors.textPrimary)
            OutlinedTextField(
                value = text,
                onValueChange = { text = it },
                placeholder = { Text("Jot down a thought…") },
                minLines = 4,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            Text("Category", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
            Row(
                modifier = Modifier.horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = catId == cat.id,
                        accent = colors.accentIdeas,
                        onClick = { catId = cat.id }
                    )
                }
            }
            Button(
                onClick = { if (text.isNotBlank()) onSave(text, catId) },
                colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                shape = RoundedCornerShape(12.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Save Idea")
            }
        }
    }
}

@Composable
private fun IdeaDetailScreen(
    idea: IdeaEntity,
    categories: List<CategoryEntity>,
    isPlaying: Boolean,
    whisperReady: Boolean,
    onTogglePlay: () -> Unit,
    onRewind10s: () -> Unit,
    onTranscribeNow: () -> Unit,
    onDeleteAudio: () -> Unit,
    onBack: () -> Unit,
    onSave: (IdeaEntity) -> Unit,
    onToggleArchive: () -> Unit,
    onPromoteToTask: () -> Unit,
    onDelete: () -> Unit
) {
    val colors = LocalLocusColors.current
    var text by remember(idea.id, idea.text) { mutableStateOf(idea.text) }
    var catId by remember(idea.id) { mutableStateOf(idea.categoryId) }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                Text("Idea", fontWeight = FontWeight.SemiBold, fontSize = 16.sp, color = colors.textPrimary)
                TextButton(onClick = { onSave(idea.copy(text = text, categoryId = catId)) }) {
                    Text("Save", color = colors.accentIdeas, fontWeight = FontWeight.Bold)
                }
            }
            HorizontalDivider(color = colors.border)

            Column(
                modifier = Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                if (!idea.audioFilePath.isNullOrBlank()) {
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                Surface(
                                    shape = CircleShape,
                                    color = if (isPlaying) colors.accentIdeas else colors.accentIdeas.copy(alpha = 0.14f),
                                    modifier = Modifier.clickable(onClick = onTogglePlay)
                                ) {
                                    Row(
                                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                                    ) {
                                        Icon(
                                            if (isPlaying) Icons.Rounded.Pause else Icons.Rounded.PlayArrow,
                                            contentDescription = "Play",
                                            tint = if (isPlaying) Color.White else colors.accentIdeas,
                                            modifier = Modifier.size(16.dp)
                                        )
                                        Text(
                                            if (isPlaying) "Pause" else formatSeconds(idea.audioDurationSec),
                                            fontSize = 12.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = if (isPlaying) Color.White else colors.accentIdeas
                                        )
                                    }
                                }
                                IconButton(onClick = onRewind10s, modifier = Modifier.size(32.dp)) {
                                    Icon(Icons.Rounded.Replay10, contentDescription = "Rewind 10s", tint = colors.textSecondary)
                                }
                            }
                            TextButton(onClick = onDeleteAudio) {
                                Text("Delete Audio", color = colors.danger, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                            }
                        }
                    }

                    if (whisperReady && idea.transcriptionStatus != TranscriptionStatus.PENDING) {
                        OutlinedButton(
                            onClick = onTranscribeNow,
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Icon(Icons.Rounded.GraphicEq, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(8.dp))
                            Text(
                                if (idea.transcriptionStatus == TranscriptionStatus.DONE) "Re-transcribe Offline (Whisper)"
                                else "Transcribe Offline with Whisper"
                            )
                        }
                    } else if (idea.transcriptionStatus == TranscriptionStatus.PENDING) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            CircularProgressIndicator(modifier = Modifier.size(16.dp), strokeWidth = 2.dp, color = colors.accentIdeas)
                            Text("Whisper small.en is transcribing offline…", fontSize = 13.sp, color = colors.accentIdeas)
                        }
                    }
                }

                OutlinedTextField(
                    value = text,
                    onValueChange = { text = it },
                    minLines = 7,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp)
                )

                Text("Category", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    categories.forEach { cat ->
                        CategoryFilterChip(
                            label = cat.name,
                            colorHex = cat.colorHex,
                            selected = catId == cat.id,
                            accent = colors.accentIdeas,
                            onClick = { catId = cat.id }
                        )
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                    OutlinedButton(
                        onClick = onToggleArchive,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(if (idea.archived) "Restore" else "Archive")
                    }
                    Button(
                        onClick = onPromoteToTask,
                        colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1.3f)
                    ) {
                        Text("Promote to Task")
                    }
                }

                TextButton(
                    onClick = onDelete,
                    colors = ButtonDefaults.textButtonColors(contentColor = colors.danger),
                    modifier = Modifier.align(Alignment.CenterHorizontally)
                ) {
                    Text("Delete Idea")
                }
            }
        }
    }
}

/* ============================================================================
   MODULE 3: COMMONPLACE FEED, OCR SELECTION, READER & EDITOR
   ============================================================================ */

@Composable
private fun OcrSelectionScreen(
    blocks: List<OcrBlock>,
    onCancel: () -> Unit,
    onRetake: () -> Unit,
    onExtract: (String, Boolean) -> Unit
) {
    val colors = LocalLocusColors.current
    var selectedIds by remember(blocks) { mutableStateOf(setOfNotNull(blocks.firstOrNull()?.id)) }
    var preserveLineBreaks by remember { mutableStateOf(false) }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onCancel) {
                    Icon(Icons.Rounded.Close, contentDescription = "Cancel", tint = colors.textPrimary)
                }
                Text("Tap Passages to Keep", fontWeight = FontWeight.Bold, fontSize = 15.sp, color = colors.textPrimary)
                TextButton(onClick = onRetake) {
                    Text("Retake", color = colors.accentCommonplace, fontWeight = FontWeight.SemiBold)
                }
            }
            HorizontalDivider(color = colors.border)

            LazyColumn(
                modifier = Modifier.weight(1f),
                contentPadding = PaddingValues(20.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                items(blocks, key = { it.id }) { block ->
                    val selected = selectedIds.contains(block.id)
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = if (selected) colors.accentCommonplace.copy(alpha = 0.13f) else colors.bgSurface,
                        border = BorderStroke(if (selected) 2.dp else 1.dp, if (selected) colors.accentCommonplace else colors.border),
                        modifier = Modifier.fillMaxWidth().clickable {
                            selectedIds = if (selected) selectedIds - block.id else selectedIds + block.id
                        }
                    ) {
                        Text(
                            text = if (preserveLineBreaks) block.linePreservedText else block.proseText,
                            fontFamily = FontFamily.Serif,
                            fontSize = 15.sp,
                            lineHeight = 23.sp,
                            color = colors.textPrimary,
                            modifier = Modifier.padding(14.dp)
                        )
                    }
                }
            }

            Surface(color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text("Preserve Line Breaks (Poems)", fontSize = 13.5.sp, fontWeight = FontWeight.Medium, color = colors.textPrimary)
                        LocusSwitch(
                            checked = preserveLineBreaks,
                            onCheckedChange = { preserveLineBreaks = it },
                            accent = colors.accentCommonplace
                        )
                    }
                    Button(
                        enabled = selectedIds.isNotEmpty(),
                        onClick = {
                            val chosen = blocks.filter { selectedIds.contains(it.id) }
                            val joined = chosen.joinToString("\n\n") {
                                if (preserveLineBreaks) it.linePreservedText else it.proseText
                            }
                            onExtract(joined, preserveLineBreaks)
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = colors.accentCommonplace),
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("Extract ${selectedIds.size} Block(s) to Editor")
                    }
                }
            }
        }
    }
}

@Composable
private fun CommonplaceFeed(
    entries: List<CommonplaceEntryWithTags>,
    selectedCatId: Long?,
    onOpenEntry: (CommonplaceEntryWithTags) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val filtered = remember(entries, selectedCatId) {
        entries.filter { item -> selectedCatId == null || item.tags.any { it.id == selectedCatId } }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 100.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        if (filtered.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text("No passages in this theme yet. Tap + to add or scan one.", color = colors.textMuted, fontSize = 14.sp)
                }
            }
        } else {
            items(filtered, key = { it.entry.id }) { item ->
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = colors.bgSurface,
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier.fillMaxWidth().clickable { onOpenEntry(item) }
                ) {
                    Row(modifier = Modifier.height(IntrinsicSize.Min)) {
                        Box(modifier = Modifier.width(3.5.dp).fillMaxHeight().background(colors.accentCommonplace))
                        Column(
                            modifier = Modifier.weight(1f).padding(16.dp),
                            verticalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Text(
                                text = item.entry.text,
                                fontFamily = FontFamily.Serif,
                                fontSize = (16 * scale).sp,
                                lineHeight = (25 * scale).sp,
                                color = colors.textPrimary,
                                maxLines = 5,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                text = buildString {
                                    append("— ${item.entry.author}")
                                    if (item.entry.source.isNotBlank()) append(", ${item.entry.source}")
                                },
                                fontFamily = FontFamily.Serif,
                                fontStyle = FontStyle.Italic,
                                fontSize = (13.5 * scale).sp,
                                color = colors.textSecondary
                            )
                            if (item.tags.isNotEmpty()) {
                                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    item.tags.forEach { tag ->
                                        Surface(shape = CircleShape, color = colors.bgSurfaceAlt) {
                                            Text(
                                                tag.name,
                                                fontSize = 11.sp,
                                                color = colors.textSecondary,
                                                modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.dp)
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
    }
}

@Composable
private fun CommonplaceReaderScreen(
    item: CommonplaceEntryWithTags,
    onBack: () -> Unit,
    onCycleFont: () -> Unit,
    onEdit: () -> Unit,
    onDelete: () -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = onCycleFont) {
                        Text("Aa", fontWeight = FontWeight.Bold, fontSize = 15.sp, color = colors.textPrimary)
                    }
                    IconButton(onClick = onEdit) {
                        Icon(Icons.Rounded.Edit, contentDescription = "Edit", tint = colors.textSecondary)
                    }
                    IconButton(onClick = onDelete) {
                        Icon(Icons.Rounded.DeleteOutline, contentDescription = "Delete", tint = colors.danger)
                    }
                }
            }
            HorizontalDivider(color = colors.border)

            Column(
                modifier = Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(24.dp),
                verticalArrangement = Arrangement.spacedBy(18.dp)
            ) {
                Text(
                    text = item.entry.text,
                    fontFamily = FontFamily.Serif,
                    fontSize = (19 * scale).sp,
                    lineHeight = (30 * scale).sp,
                    color = colors.textPrimary
                )
                Text(
                    text = buildString {
                        append("— ${item.entry.author}")
                        if (item.entry.source.isNotBlank()) append(", ${item.entry.source}")
                    },
                    fontFamily = FontFamily.Serif,
                    fontStyle = FontStyle.Italic,
                    fontSize = (15 * scale).sp,
                    color = colors.textSecondary
                )
                if (item.tags.isNotEmpty()) {
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        item.tags.forEach { tag ->
                            Surface(shape = CircleShape, color = colors.bgSurfaceAlt) {
                                Text(tag.name, fontSize = 12.sp, color = colors.textSecondary, modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp))
                            }
                        }
                    }
                }
                if (item.entry.marginalia.isNotBlank()) {
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text("WHY THIS MATTERED", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = colors.accentCommonplace)
                            Text(
                                item.entry.marginalia,
                                fontSize = (14 * scale).sp,
                                lineHeight = (21 * scale).sp,
                                color = colors.textSecondary
                            )
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun CommonplaceEditorSheet(
    existing: CommonplaceEntryWithTags?,
    initialText: String = "",
    initialIsPoem: Boolean = false,
    categories: List<CategoryEntity>,
    defaultTagId: Long?,
    onDismiss: () -> Unit,
    onSave: (CommonplaceEntryEntity, List<Long>) -> Unit
) {
    val colors = LocalLocusColors.current
    var text by remember(existing, initialText) { mutableStateOf(existing?.entry?.text ?: initialText) }
    var isPoem by remember(existing, initialIsPoem) { mutableStateOf(existing?.entry?.isPoem ?: initialIsPoem) }
    var author by remember(existing) { mutableStateOf(existing?.entry?.author ?: "") }
    var source by remember(existing) { mutableStateOf(existing?.entry?.source ?: "") }
    var marginalia by remember(existing) { mutableStateOf(existing?.entry?.marginalia ?: "") }
    var selectedTagIds by remember(existing, defaultTagId) {
        mutableStateOf(
            existing?.tags?.map { it.id }?.toSet()
                ?: setOfNotNull(defaultTagId)
        )
    }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(bottom = 28.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text(
                if (existing != null) "Edit Passage" else "Add Passage or Poem",
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold,
                color = colors.textPrimary
            )
            OutlinedTextField(
                value = text,
                onValueChange = { text = it },
                placeholder = { Text("Type or paste passage…") },
                minLines = 4,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text("Poem (preserve exact line breaks)", fontSize = 13.sp, color = colors.textPrimary)
                LocusSwitch(
                    checked = isPoem,
                    onCheckedChange = { isPoem = it },
                    accent = colors.accentCommonplace
                )
            }
            OutlinedTextField(
                value = author,
                onValueChange = { author = it },
                label = { Text("Author") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            OutlinedTextField(
                value = source,
                onValueChange = { source = it },
                label = { Text("Source / Page") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            OutlinedTextField(
                value = marginalia,
                onValueChange = { marginalia = it },
                label = { Text("Why This Mattered (Marginalia)") },
                minLines = 2,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            Text("Themes (multi-select)", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
            Row(
                modifier = Modifier.horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    val sel = selectedTagIds.contains(cat.id)
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = sel,
                        accent = colors.accentCommonplace,
                        onClick = {
                            selectedTagIds = if (sel) selectedTagIds - cat.id else selectedTagIds + cat.id
                        }
                    )
                }
            }
            Button(
                onClick = {
                    if (text.isNotBlank()) {
                        val entity = (existing?.entry ?: CommonplaceEntryEntity(text = text)).copy(
                            text = text,
                            isPoem = isPoem,
                            author = author,
                            source = source,
                            marginalia = marginalia
                        )
                        onSave(entity, selectedTagIds.toList())
                    }
                },
                colors = ButtonDefaults.buttonColors(containerColor = colors.accentCommonplace),
                shape = RoundedCornerShape(12.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Save to Commonplace")
            }
        }
    }
}

/* ============================================================================
   GLOBAL SEARCH & SETTINGS / CATEGORY MANAGER
   ============================================================================ */

@Composable
private fun GlobalSearchScreen(
    tasks: List<TaskEntity>,
    ideas: List<IdeaEntity>,
    commonplace: List<CommonplaceEntryWithTags>,
    onClose: () -> Unit,
    onSelectTask: (TaskEntity) -> Unit,
    onSelectIdea: (IdeaEntity) -> Unit,
    onSelectCommonplace: (CommonplaceEntryWithTags) -> Unit
) {
    val colors = LocalLocusColors.current
    var query by remember { mutableStateOf("") }
    val q = query.trim().lowercase()

    val matchedTasks = remember(tasks, q) {
        if (q.isEmpty()) emptyList() else tasks.filter { it.title.lowercase().contains(q) || it.notes.lowercase().contains(q) }
    }
    val matchedIdeas = remember(ideas, q) {
        if (q.isEmpty()) emptyList() else ideas.filter { it.text.lowercase().contains(q) }
    }
    val matchedCp = remember(commonplace, q) {
        if (q.isEmpty()) emptyList() else commonplace.filter {
            it.entry.text.lowercase().contains(q) ||
                it.entry.author.lowercase().contains(q) ||
                it.entry.source.lowercase().contains(q) ||
                it.entry.marginalia.lowercase().contains(q)
        }
    }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = onClose) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Close", tint = colors.textPrimary)
                }
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it },
                    placeholder = { Text("Search tasks, ideas, commonplace…") },
                    singleLine = true,
                    modifier = Modifier.weight(1f).padding(end = 8.dp),
                    shape = RoundedCornerShape(12.dp)
                )
            }
            HorizontalDivider(color = colors.border)

            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(20.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                if (q.isEmpty()) {
                    item { Text("Type to search across all three modules.", color = colors.textMuted, fontSize = 14.sp) }
                } else if (matchedTasks.isEmpty() && matchedIdeas.isEmpty() && matchedCp.isEmpty()) {
                    item { Text("No matches for \"$query\".", color = colors.textMuted, fontSize = 14.sp) }
                } else {
                    if (matchedTasks.isNotEmpty()) {
                        item { Text("TASKS (${matchedTasks.size})", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = colors.textMuted) }
                        items(matchedTasks) { t ->
                            Surface(
                                shape = RoundedCornerShape(12.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth().clickable { onSelectTask(t) }
                            ) {
                                Text(t.title, modifier = Modifier.padding(14.dp), color = colors.textPrimary)
                            }
                        }
                    }
                    if (matchedIdeas.isNotEmpty()) {
                        item { Text("IDEAS (${matchedIdeas.size})", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = colors.textMuted, modifier = Modifier.padding(top = 8.dp)) }
                        items(matchedIdeas) { i ->
                            Surface(
                                shape = RoundedCornerShape(12.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth().clickable { onSelectIdea(i) }
                            ) {
                                Text(i.text, maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(14.dp), color = colors.textPrimary)
                            }
                        }
                    }
                    if (matchedCp.isNotEmpty()) {
                        item { Text("COMMONPLACE (${matchedCp.size})", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = colors.textMuted, modifier = Modifier.padding(top = 8.dp)) }
                        items(matchedCp) { c ->
                            Surface(
                                shape = RoundedCornerShape(12.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth().clickable { onSelectCommonplace(c) }
                            ) {
                                Column(modifier = Modifier.padding(14.dp)) {
                                    Text(c.entry.text, fontFamily = FontFamily.Serif, maxLines = 2, overflow = TextOverflow.Ellipsis, color = colors.textPrimary)
                                    Text("— ${c.entry.author}", fontFamily = FontFamily.Serif, fontStyle = FontStyle.Italic, fontSize = 12.sp, color = colors.textSecondary)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SettingsScreen(
    userPrefs: UserPrefs,
    allCategories: List<CategoryEntity>,
    initialModule: AppModule,
    whisperReady: Boolean,
    whisperProgress: Float?,
    whisperStatus: String,
    onDownloadWhisper: () -> Unit,
    onDeleteWhisper: () -> Unit,
    onPickBackupFolder: (Uri?) -> Unit,
    onToggleWeeklyBackup: (Boolean) -> Unit,
    onBackupNow: () -> Unit,
    onExportJson: (Uri?) -> Unit,
    onExportMarkdown: (Uri?) -> Unit,
    onRestoreJson: (Uri?) -> Unit,
    onBack: () -> Unit,
    onToggleDark: (Boolean) -> Unit,
    onSetFontScale: (FontScaleOption) -> Unit,
    onAddCategory: (AppModule, String, String, Boolean) -> Unit,
    onUpdateCategory: (CategoryEntity) -> Unit,
    onMoveCategory: (CategoryEntity, Int) -> Unit,
    onDeleteCategory: (CategoryEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    var selectedMod by remember { mutableStateOf(initialModule) }
    var newCatName by remember { mutableStateOf("") }
    var newCatColor by remember { mutableStateOf(CuratedPalette.first().second) }
    var newCatShopping by remember { mutableStateOf(false) }

    val folderPickerLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocumentTree()
    ) { uri -> onPickBackupFolder(uri) }

    val exportJsonLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("application/json")
    ) { uri -> onExportJson(uri) }

    val exportMdLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("text/markdown")
    ) { uri -> onExportMarkdown(uri) }

    val restoreJsonLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocument()
    ) { uri -> onRestoreJson(uri) }

    val modCats = remember(allCategories, selectedMod) { allCategories.filter { it.module == selectedMod } }
    val lastBackupText = remember(userPrefs.lastBackupEpochMs) {
        val ms = userPrefs.lastBackupEpochMs
        if (ms == null) "Never backed up yet"
        else {
            val fmt = DateTimeFormatter.ofPattern("MMM d, h:mm a").withZone(ZoneId.systemDefault())
            "Last backup: ${fmt.format(Instant.ofEpochMilli(ms))}"
        }
    }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                Text("Settings & Categories", fontWeight = FontWeight.Bold, fontSize = 16.sp, color = colors.textPrimary)
            }
            HorizontalDivider(color = colors.border)

            Column(
                modifier = Modifier
                    .weight(1f)
                    .imePadding()
                    .verticalScroll(rememberScrollState())
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(20.dp)
            ) {
                // Appearance Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                        Text("Appearance", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("Dark Mode (Soft OLED)", fontSize = 14.sp, color = colors.textPrimary)
                            LocusSwitch(
                                checked = userPrefs.darkMode,
                                onCheckedChange = onToggleDark,
                                accent = colors.accentTasks
                            )
                        }

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("Text Size", fontSize = 14.sp, color = colors.textPrimary)
                            Text(userPrefs.fontScale.fullLabel, fontSize = 12.sp, color = colors.textMuted)
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            FontScaleOption.entries.forEach { opt ->
                                val selected = userPrefs.fontScale == opt
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = if (selected) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                    border = BorderStroke(1.dp, if (selected) colors.accentTasks else colors.border),
                                    modifier = Modifier.weight(1f).clickable { onSetFontScale(opt) }
                                ) {
                                    Box(modifier = Modifier.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                                        Text(
                                            opt.shortLabel,
                                            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                            color = if (selected) colors.accentTasks else colors.textSecondary
                                        )
                                    }
                                }
                            }
                        }
                    }
                }

                // Offline Voice Transcription (Whisper) Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text("Offline Voice Transcription (Whisper)", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)
                        Text(
                            text = when {
                                whisperStatus.isNotBlank() -> whisperStatus
                                whisperReady -> "Whisper small.en installed (100% offline)"
                                else -> "Download Whisper small.en (~375 MB) once to transcribe voice memos completely offline."
                            },
                            fontSize = 12.5.sp,
                            color = colors.textSecondary
                        )
                        if (whisperProgress != null) {
                            LinearProgressIndicator(
                                progress = { whisperProgress.coerceIn(0f, 1f) },
                                color = colors.accentIdeas,
                                trackColor = colors.bgSurfaceAlt,
                                modifier = Modifier.fillMaxWidth().clip(CircleShape)
                            )
                        } else if (whisperReady) {
                            OutlinedButton(
                                onClick = onDeleteWhisper,
                                colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Text("Remove Whisper Model")
                            }
                        } else {
                            Button(
                                onClick = onDownloadWhisper,
                                colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Text("Download Whisper small.en (~375 MB)")
                            }
                        }
                    }
                }

                // Backups & Restore Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("Backups & Restore", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)
                        Text(lastBackupText, fontSize = 12.sp, color = colors.textMuted)

                        OutlinedButton(
                            onClick = { folderPickerLauncher.launch(null) },
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text(if (userPrefs.backupFolderUri.isNullOrBlank()) "Choose Auto-Backup Folder" else "Change Auto-Backup Folder")
                        }

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("Weekly Auto-Backup", fontSize = 13.5.sp, color = colors.textPrimary)
                            LocusSwitch(
                                checked = userPrefs.weeklyAutoBackup,
                                onCheckedChange = onToggleWeeklyBackup,
                                accent = colors.accentTasks
                            )
                        }

                        if (!userPrefs.backupFolderUri.isNullOrBlank()) {
                            Button(
                                onClick = onBackupNow,
                                colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Text("Back Up to Folder Now (JSON + Markdown)")
                            }
                        }

                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            OutlinedButton(
                                onClick = { exportJsonLauncher.launch("locus-backup.json") },
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.weight(1f)
                            ) {
                                Text("Export JSON", fontSize = 12.5.sp)
                            }
                            OutlinedButton(
                                onClick = { exportMdLauncher.launch("locus-export.md") },
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.weight(1f)
                            ) {
                                Text("Export .md", fontSize = 12.5.sp)
                            }
                        }

                        OutlinedButton(
                            onClick = { restoreJsonLauncher.launch(arrayOf("application/json", "text/plain", "*/*")) },
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Restore from locus-backup.json")
                        }
                    }
                }

                // Customizable Categories Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("Customizable Categories", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)

                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                            AppModule.entries.forEach { mod ->
                                val selected = selectedMod == mod
                                val modAccent = colors.accentFor(mod)
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = if (selected) modAccent.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                    border = BorderStroke(1.dp, if (selected) modAccent else colors.border),
                                    modifier = Modifier.weight(1f).clickable { selectedMod = mod }
                                ) {
                                    Box(modifier = Modifier.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                                        Text(
                                            when (mod) {
                                                AppModule.TASKS -> "Tasks"
                                                AppModule.IDEAS -> "Ideas"
                                                AppModule.COMMONPLACE -> "Commonplace"
                                            },
                                            fontSize = 12.sp,
                                            fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                                            color = if (selected) modAccent else colors.textSecondary
                                        )
                                    }
                                }
                            }
                        }

                        modCats.forEachIndexed { idx, cat ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(12.dp))
                                    .background(colors.bgSurfaceAlt)
                                    .padding(horizontal = 10.dp, vertical = 8.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                Box(modifier = Modifier.size(11.dp).clip(CircleShape).background(parseHexColor(cat.colorHex)))
                                Text(
                                    cat.name,
                                    modifier = Modifier.weight(1f),
                                    fontWeight = FontWeight.Medium,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                    color = colors.textPrimary
                                )
                                if (selectedMod == AppModule.TASKS) {
                                    Surface(
                                        shape = CircleShape,
                                        color = if (cat.shoppingMode) colors.accentTasks.copy(alpha = 0.16f) else colors.bgSurface,
                                        modifier = Modifier.clickable { onUpdateCategory(cat.copy(shoppingMode = !cat.shoppingMode)) }
                                    ) {
                                        Text(
                                            if (cat.shoppingMode) "Shopping" else "Standard",
                                            fontSize = 11.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = if (cat.shoppingMode) colors.accentTasks else colors.textMuted,
                                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                                        )
                                    }
                                }
                                if (modCats.size > 1) {
                                    IconButton(
                                        enabled = idx > 0,
                                        onClick = { onMoveCategory(cat, -1) },
                                        modifier = Modifier.size(26.dp)
                                    ) {
                                        Icon(
                                            Icons.Rounded.KeyboardArrowUp,
                                            contentDescription = "Move Up",
                                            tint = if (idx > 0) colors.textSecondary else colors.border,
                                            modifier = Modifier.size(18.dp)
                                        )
                                    }
                                    IconButton(
                                        enabled = idx < modCats.lastIndex,
                                        onClick = { onMoveCategory(cat, 1) },
                                        modifier = Modifier.size(26.dp)
                                    ) {
                                        Icon(
                                            Icons.Rounded.KeyboardArrowDown,
                                            contentDescription = "Move Down",
                                            tint = if (idx < modCats.lastIndex) colors.textSecondary else colors.border,
                                            modifier = Modifier.size(18.dp)
                                        )
                                    }
                                    IconButton(onClick = { onDeleteCategory(cat) }, modifier = Modifier.size(26.dp)) {
                                        Icon(Icons.Rounded.Close, contentDescription = "Delete", tint = colors.danger, modifier = Modifier.size(16.dp))
                                    }
                                }
                            }
                        }

                        HorizontalDivider(color = colors.border)
                        Text("Add New Category", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                        OutlinedTextField(
                            value = newCatName,
                            onValueChange = { newCatName = it },
                            placeholder = { Text("Category name…") },
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(12.dp)
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            CuratedPalette.forEach { (_, hex) ->
                                val selected = newCatColor == hex
                                Box(
                                    modifier = Modifier
                                        .size(26.dp)
                                        .clip(CircleShape)
                                        .background(parseHexColor(hex))
                                        .border(
                                            width = if (selected) 2.5.dp else 0.dp,
                                            color = if (selected) colors.textPrimary else Color.Transparent,
                                            shape = CircleShape
                                        )
                                        .clickable { newCatColor = hex }
                                )
                            }
                        }
                        if (selectedMod == AppModule.TASKS) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text("Shopping List Mode", fontSize = 13.sp, color = colors.textPrimary)
                                LocusSwitch(
                                    checked = newCatShopping,
                                    onCheckedChange = { newCatShopping = it },
                                    accent = colors.accentTasks
                                )
                            }
                        }
                        Button(
                            onClick = {
                                if (newCatName.isNotBlank()) {
                                    onAddCategory(selectedMod, newCatName, newCatColor, newCatShopping)
                                    newCatName = ""
                                    newCatShopping = false
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = colors.accentFor(selectedMod)),
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Add Category")
                        }
                    }
                }
            }
        }
    }
}
