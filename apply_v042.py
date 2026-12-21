#!/usr/bin/env python3
"""
Locus v0.4.2 Incremental Patcher
Applies:
  1. Task Due Date Quick Picks:
     - Replaces "Next Week" with "This Week" (set to upcoming Saturday so it lands in Due this week)
       and adds "This Month" (set to the last day of the current month).
  2. Streamlined Week Block Focus Sheet:
     - Removes the add-task input from the Week block popup; keeps the Block Focus Note and lists
       open tasks in that category that are due this week.
  3. Top-Bar Sync Button:
     - Adds a Sync button next to Search & Settings that flushes the local SQLite WAL checkpoint to disk,
       refreshes Home Screen widgets, updates your Auto-Backup folder (if configured), and confirms sync.
  4. Category Labels on Tasks Widget:
     - Displays a compact colored category pill on each task in the Home Screen Tasks widget
       (automatically omitted when viewing a Shopping List).
  5. Persistent Editor & Recorder Sheets:
     - Disables swipe-down / outside-tap dismissal on Commonplace, Capture Idea, New/Edit Task,
       and Voice Recorder sheets, with explicit Cancel and Save buttons so input is never lost.
"""

from pathlib import Path
import sys

ROOT = Path.cwd()


def replace_once(rel_path: str, old: str, new: str) -> None:
    p = ROOT / rel_path
    if not p.exists():
        sys.exit(f"ERROR: Missing expected file: {rel_path}")
    text = p.read_text(encoding="utf-8")
    if new in text:
        print(f"  · already patched in {rel_path}")
        return
    if old not in text:
        sys.exit(f"ERROR: Could not find expected block in {rel_path}:\n{old[:180]}...")
    p.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    print("Applying Locus v0.4.4 updates...")

    # 1. Bump version in app/build.gradle.kts (handles upgrading from 0.4.1, 0.4.2, or 0.4.3)
    gradle_text = (ROOT / "app/build.gradle.kts").read_text(encoding="utf-8")
    if 'versionName = "0.4.1"' in gradle_text:
        replace_once(
            "app/build.gradle.kts",
            """        versionCode = 14
        versionName = "0.4.1\"""",
            """        versionCode = 17
        versionName = "0.4.4\""""
        )
    elif 'versionName = "0.4.2"' in gradle_text:
        replace_once(
            "app/build.gradle.kts",
            """        versionCode = 15
        versionName = "0.4.2\"""",
            """        versionCode = 17
        versionName = "0.4.4\""""
        )
    else:
        replace_once(
            "app/build.gradle.kts",
            """        versionCode = 16
        versionName = "0.4.3\"""",
            """        versionCode = 17
        versionName = "0.4.4\""""
        )
    print("  ✓ app/build.gradle.kts (v0.4.4)")

    # 2. Update WeekScreen.kt: remove quick-add task input & list only tasks due this week in that category
    replace_once(
        "app/src/main/java/com/locus/app/ui/WeekScreen.kt",
        """            onToggleTask = onToggleTask,
            onQuickAddTask = { title ->
                onSaveTask(
                    TaskEntity(
                        title = title,
                        categoryId = span.category.id,
                        dueDateEpochDay = span.date.toEpochDay()
                    )
                )
            },
            onOpenTaskEditor = { task ->""",
        """            onToggleTask = onToggleTask,
            onOpenTaskEditor = { task ->"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/WeekScreen.kt",
        """@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun BlockFocusSheet(
    span: SelectedBlockSpan,
    tasks: List<TaskEntity>,
    onDismiss: () -> Unit,
    onSaveNote: (String) -> Unit,
    onToggleTask: (TaskEntity) -> Unit,
    onQuickAddTask: (String) -> Unit,
    onOpenTaskEditor: (TaskEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val catColor = parseHexColor(span.category.colorHex)
    val durationHrs = (span.endHourInclusive - span.startHour + 1).coerceAtLeast(1)
    val dayFmt = remember(span.date) { span.date.format(DateTimeFormatter.ofPattern("EEE, MMM d")) }
    val timeLabel = "${formatHourClock(span.startHour)} – ${formatHourRangeEnd(span.endHourInclusive)} (${durationHrs}h)"

    var noteText by remember(span.primaryBlock, span.combinedNote) { mutableStateOf(span.combinedNote) }
    var newTaskTitle by remember { mutableStateOf("") }

    val openCategoryTasks = remember(tasks, span.category.id) {
        tasks.filter { !it.completed && it.categoryId == span.category.id }
    }""",
        """@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun BlockFocusSheet(
    span: SelectedBlockSpan,
    tasks: List<TaskEntity>,
    onDismiss: () -> Unit,
    onSaveNote: (String) -> Unit,
    onToggleTask: (TaskEntity) -> Unit,
    onOpenTaskEditor: (TaskEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val catColor = parseHexColor(span.category.colorHex)
    val durationHrs = (span.endHourInclusive - span.startHour + 1).coerceAtLeast(1)
    val dayFmt = remember(span.date) { span.date.format(DateTimeFormatter.ofPattern("EEE, MMM d")) }
    val timeLabel = "${formatHourClock(span.startHour)} – ${formatHourRangeEnd(span.endHourInclusive)} (${durationHrs}h)"

    var noteText by remember(span.primaryBlock, span.combinedNote) { mutableStateOf(span.combinedNote) }

    val weekMonday = remember(span.date) { span.date.with(DayOfWeek.MONDAY) }
    val weekStartEpoch = remember(weekMonday) { weekMonday.toEpochDay() }
    val weekEndEpoch = remember(weekMonday) { weekMonday.plusDays(6).toEpochDay() }
    val currentTargetMon = remember { targetWeekMonday(LocalDate.now()).toEpochDay() }

    val dueThisWeekTasks = remember(tasks, span.category.id, weekStartEpoch, weekEndEpoch, currentTargetMon) {
        tasks.filter { task ->
            !task.completed &&
                task.categoryId == span.category.id &&
                task.dueDateEpochDay != null &&
                if (weekStartEpoch == currentTargetMon) {
                    task.dueDateEpochDay <= weekEndEpoch
                } else {
                    task.dueDateEpochDay in weekStartEpoch..weekEndEpoch
                }
        }
    }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/WeekScreen.kt",
        """            // Open Tasks Header + Quick Add
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "OPEN TASKS (${openCategoryTasks.size})",
                    fontSize = 11.5.sp,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 0.6.sp,
                    color = colors.textMuted
                )
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                OutlinedTextField(
                    value = newTaskTitle,
                    onValueChange = { newTaskTitle = it },
                    placeholder = { Text("Add task to ${span.category.name}…") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
                    keyboardActions = KeyboardActions(onDone = {
                        if (newTaskTitle.isNotBlank()) {
                            onQuickAddTask(newTaskTitle.trim())
                            newTaskTitle = ""
                        }
                    }),
                    modifier = Modifier.weight(1f),
                    shape = RoundedCornerShape(12.dp)
                )
                FilledIconButton(
                    onClick = {
                        if (newTaskTitle.isNotBlank()) {
                            onQuickAddTask(newTaskTitle.trim())
                            newTaskTitle = ""
                        }
                    },
                    colors = IconButtonDefaults.filledIconButtonColors(containerColor = catColor),
                    modifier = Modifier.size(44.dp)
                ) {
                    Icon(Icons.Rounded.Add, contentDescription = "Add Task", tint = Color.White)
                }
            }

            if (openCategoryTasks.isEmpty()) {
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = colors.bgSurfaceAlt,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        text = "No open tasks in ${span.category.name}.",
                        fontSize = 13.5.sp,
                        color = colors.textMuted,
                        modifier = Modifier.padding(16.dp)
                    )
                }
            } else {
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = colors.bgSurfaceAlt.copy(alpha = 0.55f),
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column {
                        openCategoryTasks.forEachIndexed { idx, task ->""",
        """            // Tasks Due This Week Header & List
            Text(
                text = "DUE THIS WEEK (${dueThisWeekTasks.size})",
                fontSize = 11.5.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 0.6.sp,
                color = colors.textMuted
            )

            if (dueThisWeekTasks.isEmpty()) {
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = colors.bgSurfaceAlt,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        text = "No tasks due this week in ${span.category.name}.",
                        fontSize = 13.5.sp,
                        color = colors.textMuted,
                        modifier = Modifier.padding(16.dp)
                    )
                }
            } else {
                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = colors.bgSurfaceAlt.copy(alpha = 0.55f),
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column {
                        dueThisWeekTasks.forEachIndexed { idx, task ->"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/WeekScreen.kt",
        """                            if (idx < openCategoryTasks.lastIndex) {""",
        """                            if (idx < dueThisWeekTasks.lastIndex) {"""
    )
    print("  ✓ WeekScreen.kt (focus note + tasks due this week)")

    # 3. Update LocusViewModel.kt: add isSyncing state & syncNow()
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusViewModel.kt",
        """    private val _toastEvent = MutableStateFlow<ToastEvent?>(null)
    val toastEvent: StateFlow<ToastEvent?> = _toastEvent.asStateFlow()""",
        """    private val _toastEvent = MutableStateFlow<ToastEvent?>(null)
    val toastEvent: StateFlow<ToastEvent?> = _toastEvent.asStateFlow()

    private val _isSyncing = MutableStateFlow(false)
    val isSyncing: StateFlow<Boolean> = _isSyncing.asStateFlow()"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusViewModel.kt",
        """    private fun refreshWidgets() {
        viewModelScope.launch {
            runCatching { refreshAllLocusWidgets(appContext) }
        }
    }""",
        """    private fun refreshWidgets() {
        viewModelScope.launch {
            runCatching { refreshAllLocusWidgets(appContext) }
        }
    }

    fun syncNow() = viewModelScope.launch {
        if (_isSyncing.value) return@launch
        _isSyncing.value = true
        val startMs = System.currentTimeMillis()
        val folderBackedUp = withContext(Dispatchers.IO) {
            runCatching {
                db.openHelper.writableDatabase.query("PRAGMA wal_checkpoint(FULL)").close()
            }
            val uriStr = userPrefs.value.backupFolderUri
            if (!uriStr.isNullOrBlank()) {
                val ok = runCatching {
                    BackupManager.writeBackupToFolder(appContext, Uri.parse(uriStr), db)
                }.getOrDefault(false)
                if (ok) prefs.setLastBackupEpochMs(System.currentTimeMillis())
                ok
            } else {
                false
            }
        }
        runCatching { refreshAllLocusWidgets(appContext) }
        val elapsed = System.currentTimeMillis() - startMs
        if (elapsed < 500L) kotlinx.coroutines.delay(500L - elapsed)
        _isSyncing.value = false
        showToast(
            if (folderBackedUp) "Synced · Local DB, widgets & backup updated"
            else "Synced · All changes saved locally"
        )
    }"""
    )
    print("  ✓ LocusViewModel.kt (syncNow checkpoint, widget refresh & folder backup)")

    # 4. Update LocusApp.kt: top-bar Sync button + This Week (Saturday) & This Month due-date presets
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """import androidx.compose.ui.draw.clip""",
        """import androidx.compose.animation.core.*
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalTime""",
        """import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalTime
import java.time.temporal.TemporalAdjusters"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    val toastEvent by viewModel.toastEvent.collectAsStateWithLifecycle()""",
        """    val toastEvent by viewModel.toastEvent.collectAsStateWithLifecycle()
    val isSyncing by viewModel.isSyncing.collectAsStateWithLifecycle()"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                            Row(verticalAlignment = Alignment.CenterVertically) {
                                if (currentTab == NavTab.COMMONPLACE && activeCommonplace.isNotEmpty()) {
                                    IconButton(onClick = { activeCpId = activeCommonplace.random().entry.id }) {
                                        Icon(Icons.Rounded.Shuffle, contentDescription = "Random Passage", tint = colors.textSecondary)
                                    }
                                }
                                IconButton(onClick = { showSearch = true }) {
                                    Icon(Icons.Rounded.Search, contentDescription = "Search", tint = colors.textSecondary)
                                }
                                IconButton(onClick = { showSettings = true }) {
                                    Icon(Icons.Rounded.Settings, contentDescription = "Settings", tint = colors.textSecondary)
                                }
                            }""",
        """                            Row(verticalAlignment = Alignment.CenterVertically) {
                                if (currentTab == NavTab.COMMONPLACE && activeCommonplace.isNotEmpty()) {
                                    IconButton(onClick = { activeCpId = activeCommonplace.random().entry.id }) {
                                        Icon(Icons.Rounded.Shuffle, contentDescription = "Random Passage", tint = colors.textSecondary)
                                    }
                                }
                                val syncRotation = if (isSyncing) {
                                    val transition = rememberInfiniteTransition(label = "sync_spin")
                                    val angle by transition.animateFloat(
                                        initialValue = 0f,
                                        targetValue = -360f,
                                        animationSpec = infiniteRepeatable(
                                            animation = tween(durationMillis = 750, easing = LinearEasing)
                                        ),
                                        label = "sync_angle"
                                    )
                                    angle
                                } else 0f
                                IconButton(onClick = { viewModel.syncNow() }) {
                                    Icon(
                                        Icons.Rounded.Sync,
                                        contentDescription = "Sync",
                                        tint = if (isSyncing) activeAccent else colors.textSecondary,
                                        modifier = Modifier.rotate(syncRotation)
                                    )
                                }
                                IconButton(onClick = { showSearch = true }) {
                                    Icon(Icons.Rounded.Search, contentDescription = "Search", tint = colors.textSecondary)
                                }
                                IconButton(onClick = { showSettings = true }) {
                                    Icon(Icons.Rounded.Settings, contentDescription = "Settings", tint = colors.textSecondary)
                                }
                            }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    val selectedCat = categories.find { it.id == categoryId }
    val isShopping = selectedCat?.shoppingMode == true
    val today = remember { LocalDate.now().toEpochDay() }
    val presetEpochs = remember(today) { setOf<Long?>(null, today, today + 1, today + 7) }
    val isCustomDate = dueDate != null && !presetEpochs.contains(dueDate)""",
        """    val selectedCat = categories.find { it.id == categoryId }
    val isShopping = selectedCat?.shoppingMode == true
    val todayDate = remember { LocalDate.now() }
    val today = remember(todayDate) { todayDate.toEpochDay() }
    val upcomingSaturday = remember(todayDate) {
        todayDate.with(TemporalAdjusters.next(DayOfWeek.SATURDAY)).toEpochDay()
    }
    val endOfMonth = remember(todayDate) {
        todayDate.with(TemporalAdjusters.lastDayOfMonth()).toEpochDay()
    }
    var selectedPresetLabel by remember { mutableStateOf<String?>(null) }
    val presetEpochs = remember(today, upcomingSaturday, endOfMonth) {
        setOf<Long?>(null, today, today + 1, upcomingSaturday, endOfMonth)
    }
    val isCustomDate = dueDate != null && !presetEpochs.contains(dueDate)"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                    val options = listOf(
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
                    }""",
        """                    val options = listOf(
                        "No Date" to null,
                        "Today" to today,
                        "Tomorrow" to today + 1,
                        "This Week" to upcomingSaturday,
                        "This Month" to endOfMonth
                    )
                    val activePresetLabel = selectedPresetLabel?.takeIf { lbl ->
                        options.any { it.first == lbl && it.second == dueDate }
                    } ?: options.firstOrNull { it.second == dueDate }?.first
                    options.forEach { (label, epoch) ->
                        CategoryFilterChip(
                            label = label,
                            colorHex = null,
                            selected = !isCustomDate && activePresetLabel == label,
                            accent = colors.accentTasks,
                            onClick = {
                                selectedPresetLabel = label
                                dueDate = epoch
                            }
                        )
                    }"""
    )

    # Lock TaskEditorSheet (New/Edit Task) with explicit Cancel & Save buttons
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    ModalBottomSheet(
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
                text = if (existing != null) "Edit Task" else if (isShopping) "Add Item" else "New Task",""",
        """    ModalBottomSheet(
        onDismissRequest = {},
        containerColor = colors.bgSurface,
        dragHandle = null,
        sheetState = rememberModalBottomSheetState(
            skipPartiallyExpanded = true,
            confirmValueChange = { it != SheetValue.Hidden }
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(top = 20.dp, bottom = 28.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text(
                text = if (existing != null) "Edit Task" else if (isShopping) "Add Item" else "New Task","""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                if (existing != null) {
                    OutlinedButton(
                        onClick = { onDelete(existing) },
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Text("Delete")
                    }
                    if (existing.completed) {
                        OutlinedButton(
                            onClick = {
                                onSave(existing.copy(completed = false), false)
                            },
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.accentTasks),
                            shape = RoundedCornerShape(12.dp)
                        ) {
                            Text("Restore")
                        }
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
            }""",
        """            if (existing != null) {
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                    OutlinedButton(
                        onClick = { onDelete(existing) },
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        Text("Delete")
                    }
                    if (existing.completed) {
                        OutlinedButton(
                            onClick = {
                                onSave(existing.copy(completed = false), false)
                            },
                            colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.accentTasks),
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.weight(1f)
                        ) {
                            Text("Restore")
                        }
                    }
                }
            }

            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                OutlinedButton(
                    onClick = onDismiss,
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Cancel", color = colors.textSecondary)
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
                    enabled = title.isNotBlank(),
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentTasks),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1.5f)
                ) {
                    Text("Save")
                }
            }"""
    )

    # Lock VoiceRecorderSheet (already has Cancel & Save buttons at bottom)
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    ModalBottomSheet(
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
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {""",
        """    ModalBottomSheet(
        onDismissRequest = {},
        containerColor = colors.bgSurface,
        dragHandle = null,
        sheetState = rememberModalBottomSheetState(
            skipPartiallyExpanded = true,
            confirmValueChange = { it != SheetValue.Hidden }
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(top = 20.dp, bottom = 28.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {"""
    )

    # Lock IdeaCaptureSheet (Capture Idea) with explicit Cancel & Save buttons
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    ModalBottomSheet(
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
            Text("Capture Idea", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = colors.textPrimary)""",
        """    ModalBottomSheet(
        onDismissRequest = {},
        containerColor = colors.bgSurface,
        dragHandle = null,
        sheetState = rememberModalBottomSheetState(
            skipPartiallyExpanded = true,
            confirmValueChange = { it != SheetValue.Hidden }
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(top = 20.dp, bottom = 28.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text("Capture Idea", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = colors.textPrimary)"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """            Button(
                onClick = { if (text.isNotBlank()) onSave(text, catId) },
                colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                shape = RoundedCornerShape(12.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Save Idea")
            }""",
        """            Row(
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                OutlinedButton(
                    onClick = onDismiss,
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Cancel", color = colors.textSecondary)
                }
                Button(
                    onClick = { if (text.isNotBlank()) onSave(text, catId) },
                    enabled = text.isNotBlank(),
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1.5f)
                ) {
                    Text("Save")
                }
            }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    ModalBottomSheet(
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
                if (existing != null) "Edit Passage" else "Add Passage or Poem",""",
        """    ModalBottomSheet(
        onDismissRequest = {},
        containerColor = colors.bgSurface,
        dragHandle = null,
        sheetState = rememberModalBottomSheetState(
            skipPartiallyExpanded = true,
            confirmValueChange = { it != SheetValue.Hidden }
        )
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp)
                .padding(top = 20.dp, bottom = 28.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text(
                if (existing != null) "Edit Passage" else "Add Passage or Poem","""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """            Button(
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
            }""",
        """            Row(
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                OutlinedButton(
                    onClick = onDismiss,
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Cancel", color = colors.textSecondary)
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
                    enabled = text.isNotBlank(),
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentCommonplace),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1.5f)
                ) {
                    Text("Save")
                }
            }"""
    )
    print("  ✓ LocusApp.kt (Sync button, due date quick picks & persistent sheets)")

    # 5. Update LocusWidgets.kt: show small category pill for tasks in non-shopping mode
    replace_once(
        "app/src/main/java/com/locus/app/widgets/LocusWidgets.kt",
        """import androidx.compose.ui.graphics.Color""",
        """import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/widgets/LocusWidgets.kt",
        """import com.locus.app.data.preferences.LocusPreferences""",
        """import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.ui.theme.parseHexColor"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/widgets/LocusWidgets.kt",
        """        val categories = db.categoryDao().getAllSnapshot().filter { it.module == AppModule.TASKS }
        val shoppingCats = categories.filter { it.shoppingMode }""",
        """        val categories = db.categoryDao().getAllSnapshot().filter { it.module == AppModule.TASKS }
        val catMap = categories.associateBy { it.id }
        val shoppingCats = categories.filter { it.shoppingMode }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/widgets/LocusWidgets.kt",
        """                    LazyColumn(modifier = GlanceModifier.fillMaxSize()) {
                        items(displayTasks, itemId = { it.id }) { task ->
                            val overdueLabel = if (activeShoppingCat == null && task.dueDateEpochDay != null && task.dueDateEpochDay < todayEpoch) {
                                LocalDate.ofEpochDay(task.dueDateEpochDay).format(DateTimeFormatter.ofPattern("MMM d"))
                            } else null

                            Row(
                                modifier = GlanceModifier
                                    .fillMaxWidth()
                                    .padding(vertical = 6.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text(
                                    text = "○",
                                    style = TextStyle(color = accent, fontSize = 16.sp, fontWeight = FontWeight.Bold),
                                    modifier = GlanceModifier
                                        .clickable(
                                            actionRunCallback<ToggleTaskWidgetAction>(
                                                actionParametersOf(PARAM_TASK_ID to task.id)
                                            )
                                        )
                                        .padding(end = 10.dp)
                                )
                                Text(
                                    text = task.title,
                                    maxLines = 1,
                                    style = TextStyle(color = textPrimary, fontSize = 13.5.sp),
                                    modifier = GlanceModifier
                                        .defaultWeight()
                                        .clickable(actionStartActivity(openAppIntent))
                                )
                                if (overdueLabel != null) {
                                    Text(
                                        text = overdueLabel,
                                        style = TextStyle(color = danger, fontSize = 11.sp, fontWeight = FontWeight.Bold),
                                        modifier = GlanceModifier.padding(start = 6.dp)
                                    )
                                }
                            }
                        }
                    }""",
        """                    LazyColumn(modifier = GlanceModifier.fillMaxSize()) {
                        items(displayTasks, itemId = { it.id }) { task ->
                            val overdueLabel = if (activeShoppingCat == null && task.dueDateEpochDay != null && task.dueDateEpochDay < todayEpoch) {
                                LocalDate.ofEpochDay(task.dueDateEpochDay).format(DateTimeFormatter.ofPattern("MMM d"))
                            } else null
                            val taskCat = if (activeShoppingCat == null) task.categoryId?.let { catMap[it] } else null

                            Row(
                                modifier = GlanceModifier
                                    .fillMaxWidth()
                                    .padding(vertical = 6.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text(
                                    text = "○",
                                    style = TextStyle(color = accent, fontSize = 16.sp, fontWeight = FontWeight.Bold),
                                    modifier = GlanceModifier
                                        .clickable(
                                            actionRunCallback<ToggleTaskWidgetAction>(
                                                actionParametersOf(PARAM_TASK_ID to task.id)
                                            )
                                        )
                                        .padding(end = 10.dp)
                                )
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
                                    val catTextColor = if (catColor.luminance() > 0.62f) Color(0xFF1F1E1C) else Color.White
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
                    }"""
    )
    print("  ✓ LocusWidgets.kt (category pill label on Tasks widget)")
    print("\nAll v0.4.4 updates applied cleanly!")


if __name__ == "__main__":
    main()