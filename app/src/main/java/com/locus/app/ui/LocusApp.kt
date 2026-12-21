package com.locus.app.ui

import android.Manifest
import android.content.pm.PackageManager
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.animation.core.*
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.locus.app.audio.WavAudioRecorder
import com.locus.app.data.local.*
import com.locus.app.data.preferences.FontScaleOption
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.ocr.OcrBlock
import com.locus.app.ocr.OcrHelper
import com.locus.app.ui.theme.*
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.io.File
import java.time.Instant
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalTime
import java.time.temporal.TemporalAdjusters
import java.time.ZoneId
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter

private enum class NavTab { TASKS, WEEK, IDEAS, COMMONPLACE }

data class WidgetLaunchAction(
    val type: String,
    val categoryId: Long = -1L,
    val commonplaceId: Long = -1L,
    val nonce: Long = 0L
)

private fun formatSeconds(sec: Int?): String {
    val s = (sec ?: 0).coerceAtLeast(0)
    return "%d:%02d".format(s / 60, s % 60)
}

private fun formatTimestamp(epochMs: Long): String {
    val date = Instant.ofEpochMilli(epochMs).atZone(ZoneId.systemDefault()).toLocalDate()
    val today = LocalDate.now()
    return when {
        date.isEqual(today) -> DateTimeFormatter.ofPattern("h:mm a").withZone(ZoneId.systemDefault())
            .format(Instant.ofEpochMilli(epochMs))
        date.isEqual(today.minusDays(1)) -> "Yesterday"
        else -> date.format(DateTimeFormatter.ofPattern("MMM d"))
    }
}

private fun formatDueDate(epochDay: Long?): Pair<String, Boolean>? {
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

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun LocusApp(
    viewModel: LocusViewModel,
    sharedText: String? = null,
    onConsumeSharedText: () -> Unit = {},
    widgetAction: WidgetLaunchAction? = null,
    onConsumeWidgetAction: () -> Unit = {}
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    val userPrefs by viewModel.userPrefs.collectAsStateWithLifecycle()
    val allCategories by viewModel.allCategories.collectAsStateWithLifecycle()
    val tasks by viewModel.tasks.collectAsStateWithLifecycle()
    val ideas by viewModel.ideas.collectAsStateWithLifecycle()
    val commonplace by viewModel.commonplace.collectAsStateWithLifecycle()
    val weeklyBlocks by viewModel.weeklyBlocks.collectAsStateWithLifecycle()
    val plannedWeeks by viewModel.plannedWeeks.collectAsStateWithLifecycle()
    val playingIdeaId by viewModel.playingIdeaId.collectAsStateWithLifecycle()
    val whisperReady by viewModel.whisperReady.collectAsStateWithLifecycle()
    val whisperProgress by viewModel.whisperProgress.collectAsStateWithLifecycle()
    val whisperStatus by viewModel.whisperStatus.collectAsStateWithLifecycle()
    val toastEvent by viewModel.toastEvent.collectAsStateWithLifecycle()
    val isSyncing by viewModel.isSyncing.collectAsStateWithLifecycle()

    var currentTab by remember { mutableStateOf(NavTab.TASKS) }
    var selectedTaskCat by remember { mutableStateOf<Long?>(null) }
    var selectedIdeaCat by remember { mutableStateOf<Long?>(null) }
    var selectedCpCat by remember { mutableStateOf<Long?>(null) }
    var showArchivedIdeas by remember { mutableStateOf(false) }

    // Overlays & Sheets
    var showSearch by remember { mutableStateOf(false) }
    var showSettings by remember { mutableStateOf(false) }
    var showTrash by remember { mutableStateOf(false) }
    var editingTask by remember { mutableStateOf<TaskEntity?>(null) }
    var showNewTaskSheet by remember { mutableStateOf(false) }
    var showVoiceRecorder by remember { mutableStateOf(false) }
    var showNewIdeaSheet by remember { mutableStateOf(false) }
    var prefillIdeaText by remember { mutableStateOf("") }
    var activeIdeaId by remember { mutableStateOf<Long?>(null) }
    var activeCpId by remember { mutableStateOf<Long?>(null) }
    var editingCp by remember { mutableStateOf<CommonplaceEntryWithTags?>(null) }
    var showNewCpSheet by remember { mutableStateOf(false) }
    var prefillCpText by remember { mutableStateOf("") }
    var prefillCpPoem by remember { mutableStateOf(false) }
    var cpFabMenuOpen by remember { mutableStateOf(false) }
    var ocrBlocks by remember { mutableStateOf<List<OcrBlock>?>(null) }
    var pendingShareText by remember { mutableStateOf<String?>(null) }
    var pendingOcrPhotoUri by remember { mutableStateOf<Uri?>(null) }

    val snackbarHostState = remember { SnackbarHostState() }

    LaunchedEffect(toastEvent?.id) {
        val ev = toastEvent ?: return@LaunchedEffect
        val hasUndo = ev.undoAction != UndoAction.NONE
        val result = snackbarHostState.showSnackbar(
            message = ev.message,
            actionLabel = if (hasUndo) "Undo" else null,
            duration = SnackbarDuration.Short
        )
        if (result == SnackbarResult.ActionPerformed && hasUndo) {
            viewModel.performUndo(ev.undoAction)
        } else if (hasUndo) {
            viewModel.clearPendingUndo(ev.undoAction)
        }
        if (toastEvent?.id == ev.id) {
            viewModel.clearToast()
        }
    }

    LaunchedEffect(sharedText) {
        if (!sharedText.isNullOrBlank()) {
            pendingShareText = sharedText
            onConsumeSharedText()
        }
    }

    val micPermLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) showVoiceRecorder = true
    }

    fun launchVoiceRecorder() {
        val hasPerm = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) ==
            PackageManager.PERMISSION_GRANTED
        if (hasPerm) showVoiceRecorder = true
        else micPermLauncher.launch(Manifest.permission.RECORD_AUDIO)
    }

    val ocrCameraLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.TakePicture()
    ) { success ->
        val uri = pendingOcrPhotoUri
        if (success && uri != null) {
            scope.launch {
                val blocks = OcrHelper.recognizeFromUri(context, uri)
                if (blocks.isNotEmpty()) {
                    ocrBlocks = blocks
                } else {
                    snackbarHostState.showSnackbar("No text detected in photo")
                }
            }
        }
    }

    fun launchOcrCamera() {
        val dir = File(context.cacheDir, "ocr").apply { mkdirs() }
        val file = File(dir, "scan_${System.currentTimeMillis()}.jpg")
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
        pendingOcrPhotoUri = uri
        ocrCameraLauncher.launch(uri)
    }

    LaunchedEffect(widgetAction) {
        val action = widgetAction ?: return@LaunchedEffect
        when (action.type) {
            "VOICE" -> {
                currentTab = NavTab.IDEAS
                launchVoiceRecorder()
            }
            "TASKS" -> {
                currentTab = NavTab.TASKS
                selectedTaskCat = if (action.categoryId > 0L) action.categoryId else null
            }
            "NEW_TASK" -> {
                currentTab = NavTab.TASKS
                selectedTaskCat = if (action.categoryId > 0L) action.categoryId else null
                showNewTaskSheet = true
            }
            "COMMONPLACE" -> {
                currentTab = NavTab.COMMONPLACE
                if (action.commonplaceId > 0L) activeCpId = action.commonplaceId
            }
        }
        onConsumeWidgetAction()
    }

    LocusTheme(darkTheme = userPrefs.darkMode, fontScale = userPrefs.fontScale.multiplier) {
        val colors = LocalLocusColors.current
        val activeAccent = when (currentTab) {
            NavTab.TASKS -> colors.accentTasks
            NavTab.WEEK -> colors.accentWeek
            NavTab.IDEAS -> colors.accentIdeas
            NavTab.COMMONPLACE -> colors.accentCommonplace
        }
        val sundayNeedsPlan = remember(plannedWeeks) { isSundayPlanningNeeded(plannedWeeks) }

        val taskCats = remember(allCategories) { allCategories.filter { it.module == AppModule.TASKS } }
        val ideaCats = remember(allCategories) { allCategories.filter { it.module == AppModule.IDEAS } }
        val cpCats = remember(allCategories) { allCategories.filter { it.module == AppModule.COMMONPLACE } }

        val activeCats = when (currentTab) {
            NavTab.TASKS -> taskCats
            NavTab.WEEK -> emptyList()
            NavTab.IDEAS -> ideaCats
            NavTab.COMMONPLACE -> cpCats
        }
        val activeCatId = when (currentTab) {
            NavTab.TASKS -> selectedTaskCat
            NavTab.WEEK -> null
            NavTab.IDEAS -> selectedIdeaCat
            NavTab.COMMONPLACE -> selectedCpCat
        }
        val activeCommonplace = remember(commonplace) { commonplace.filter { it.entry.deletedAt == null } }
        val trashedIdeas = remember(ideas) { ideas.filter { it.deletedAt != null } }
        val trashedCommonplace = remember(commonplace) { commonplace.filter { it.entry.deletedAt != null } }
        val totalTrashedCount = trashedIdeas.size + trashedCommonplace.size

        Box(modifier = Modifier.fillMaxSize().background(colors.bgApp)) {
            Scaffold(
                containerColor = colors.bgApp,
                snackbarHost = { SnackbarHost(snackbarHostState) },
                topBar = {
                    Column(modifier = Modifier.statusBarsPadding()) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(start = 20.dp, end = 12.dp, top = 10.dp, bottom = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Column {
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    Box(
                                        modifier = Modifier
                                            .size(6.dp)
                                            .clip(CircleShape)
                                            .background(activeAccent)
                                    )
                                    Text(
                                        text = "LOCUS",
                                        fontFamily = FontFamily.Serif,
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.Bold,
                                        letterSpacing = 2.2.sp,
                                        color = colors.textMuted
                                    )
                                }
                                Text(
                                    text = when (currentTab) {
                                        NavTab.TASKS -> "Tasks"
                                        NavTab.WEEK -> "Week"
                                        NavTab.IDEAS -> "Ideas"
                                        NavTab.COMMONPLACE -> "Commonplace"
                                    },
                                    fontSize = 25.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = colors.textPrimary
                                )
                            }
                            Row(verticalAlignment = Alignment.CenterVertically) {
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
                            }
                        }

                        // Sunday In-App Reminder Banner (when on other tabs)
                        if (sundayNeedsPlan && currentTab != NavTab.WEEK) {
                            Surface(
                                shape = RoundedCornerShape(12.dp),
                                color = colors.accentWeek.copy(alpha = 0.14f),
                                border = BorderStroke(1.dp, colors.accentWeek.copy(alpha = 0.45f)),
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(horizontal = 20.dp, vertical = 4.dp)
                                    .clickable { currentTab = NavTab.WEEK }
                            ) {
                                Row(
                                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.SpaceBetween
                                ) {
                                    Text(
                                        "Sunday Planning · Set your Mon–Sat schedule",
                                        fontSize = 12.5.sp,
                                        fontWeight = FontWeight.SemiBold,
                                        color = colors.accentWeek
                                    )
                                    Text("Open →", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = colors.accentWeek)
                                }
                            }
                        }

                        // Multi-row wrapped Category Filter Pills (hidden on Week tab)
                        if (currentTab != NavTab.WEEK) {
                            FlowRow(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(horizontal = 20.dp, vertical = 6.dp),
                                horizontalArrangement = Arrangement.spacedBy(7.dp),
                                verticalArrangement = Arrangement.spacedBy(7.dp)
                            ) {
                                CategoryFilterChip(
                                    label = "All",
                                    colorHex = null,
                                    selected = activeCatId == null,
                                    accent = activeAccent,
                                    onClick = {
                                        when (currentTab) {
                                            NavTab.TASKS -> selectedTaskCat = null
                                            NavTab.IDEAS -> selectedIdeaCat = null
                                            NavTab.COMMONPLACE -> selectedCpCat = null
                                            NavTab.WEEK -> Unit
                                        }
                                    }
                                )
                                activeCats.forEach { cat ->
                                    CategoryFilterChip(
                                        label = cat.name,
                                        colorHex = cat.colorHex,
                                        selected = activeCatId == cat.id,
                                        accent = activeAccent,
                                        onClick = {
                                            when (currentTab) {
                                                NavTab.TASKS -> selectedTaskCat = cat.id
                                                NavTab.IDEAS -> selectedIdeaCat = cat.id
                                                NavTab.COMMONPLACE -> selectedCpCat = cat.id
                                                NavTab.WEEK -> Unit
                                            }
                                        }
                                    )
                                }
                            }
                        }
                    }
                },
                floatingActionButton = {
                    when (currentTab) {
                        NavTab.WEEK -> Unit
                        NavTab.TASKS -> {
                            FloatingActionButton(
                                onClick = { showNewTaskSheet = true },
                                containerColor = colors.accentTasks,
                                contentColor = Color.White,
                                shape = RoundedCornerShape(18.dp)
                            ) {
                                Icon(Icons.Rounded.Add, contentDescription = "New Task")
                            }
                        }
                        NavTab.IDEAS -> {
                            Column(
                                horizontalAlignment = Alignment.End,
                                verticalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                SmallFloatingActionButton(
                                    onClick = {
                                        prefillIdeaText = ""
                                        showNewIdeaSheet = true
                                    },
                                    containerColor = colors.bgSurface,
                                    contentColor = colors.textPrimary,
                                    shape = RoundedCornerShape(14.dp)
                                ) {
                                    Icon(Icons.Rounded.Edit, contentDescription = "Type Idea", modifier = Modifier.size(19.dp))
                                }
                                FloatingActionButton(
                                    onClick = { launchVoiceRecorder() },
                                    containerColor = colors.accentIdeas,
                                    contentColor = Color.White,
                                    shape = RoundedCornerShape(18.dp)
                                ) {
                                    Icon(Icons.Rounded.Mic, contentDescription = "Record Voice Idea")
                                }
                            }
                        }
                        NavTab.COMMONPLACE -> {
                            Column(
                                horizontalAlignment = Alignment.End,
                                verticalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                if (cpFabMenuOpen) {
                                    Surface(
                                        shape = CircleShape,
                                        color = colors.bgSurface,
                                        border = BorderStroke(1.dp, colors.border),
                                        shadowElevation = 4.dp,
                                        modifier = Modifier.clickable {
                                            cpFabMenuOpen = false
                                            launchOcrCamera()
                                        }
                                    ) {
                                        Row(
                                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                                        ) {
                                            Icon(Icons.Rounded.DocumentScanner, contentDescription = null, tint = colors.accentCommonplace, modifier = Modifier.size(18.dp))
                                            Text("Scan Page (OCR)", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                                        }
                                    }
                                    Surface(
                                        shape = CircleShape,
                                        color = colors.bgSurface,
                                        border = BorderStroke(1.dp, colors.border),
                                        shadowElevation = 4.dp,
                                        modifier = Modifier.clickable {
                                            cpFabMenuOpen = false
                                            prefillCpText = ""
                                            prefillCpPoem = false
                                            showNewCpSheet = true
                                        }
                                    ) {
                                        Row(
                                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                                        ) {
                                            Icon(Icons.Rounded.Edit, contentDescription = null, tint = colors.accentCommonplace, modifier = Modifier.size(18.dp))
                                            Text("Type Passage", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                                        }
                                    }
                                    Surface(
                                        shape = CircleShape,
                                        color = colors.bgSurface,
                                        border = BorderStroke(1.dp, colors.border),
                                        shadowElevation = 4.dp,
                                        modifier = Modifier.clickable {
                                            cpFabMenuOpen = false
                                            prefillCpText = ""
                                            prefillCpPoem = true
                                            showNewCpSheet = true
                                        }
                                    ) {
                                        Row(
                                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                                        ) {
                                            Icon(Icons.Rounded.FormatQuote, contentDescription = null, tint = colors.accentCommonplace, modifier = Modifier.size(18.dp))
                                            Text("Add Poem", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = colors.textPrimary)
                                        }
                                    }
                                }
                                FloatingActionButton(
                                    onClick = { cpFabMenuOpen = !cpFabMenuOpen },
                                    containerColor = colors.accentCommonplace,
                                    contentColor = Color.White,
                                    shape = RoundedCornerShape(18.dp)
                                ) {
                                    Icon(
                                        if (cpFabMenuOpen) Icons.Rounded.Close else Icons.Rounded.Add,
                                        contentDescription = "Add Commonplace"
                                    )
                                }
                            }
                        }
                    }
                },
                bottomBar = {
                    NavigationBar(containerColor = colors.bgSurface, tonalElevation = 0.dp) {
                        val tabs = listOf(
                            Triple(NavTab.TASKS, "Tasks", Icons.Rounded.CheckCircleOutline),
                            Triple(NavTab.WEEK, "Week", Icons.Rounded.DateRange),
                            Triple(NavTab.IDEAS, "Ideas", Icons.Rounded.Lightbulb),
                            Triple(NavTab.COMMONPLACE, "Common.", Icons.Rounded.MenuBook)
                        )
                        tabs.forEach { (tab, label, icon) ->
                            val selected = currentTab == tab
                            val tabAccent = when (tab) {
                                NavTab.TASKS -> colors.accentTasks
                                NavTab.WEEK -> colors.accentWeek
                                NavTab.IDEAS -> colors.accentIdeas
                                NavTab.COMMONPLACE -> colors.accentCommonplace
                            }
                            NavigationBarItem(
                                selected = selected,
                                onClick = {
                                    currentTab = tab
                                    cpFabMenuOpen = false
                                },
                                icon = {
                                    Box {
                                        Icon(icon, contentDescription = label)
                                        if (tab == NavTab.WEEK && sundayNeedsPlan) {
                                            Box(
                                                modifier = Modifier
                                                    .size(8.dp)
                                                    .align(Alignment.TopEnd)
                                                    .clip(CircleShape)
                                                    .background(colors.danger)
                                            )
                                        }
                                    }
                                },
                                label = { Text(label, fontSize = 11.sp, fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium) },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = tabAccent,
                                    selectedTextColor = tabAccent,
                                    indicatorColor = tabAccent.copy(alpha = 0.14f),
                                    unselectedIconColor = colors.textSecondary,
                                    unselectedTextColor = colors.textSecondary
                                )
                            )
                        }
                    }
                }
            ) { innerPadding ->
                Box(modifier = Modifier.fillMaxSize().padding(innerPadding)) {
                    val currentFocusBlock = remember(weeklyBlocks) {
                        val today = LocalDate.now()
                        val hour = LocalTime.now().hour
                        if (today.dayOfWeek != DayOfWeek.SUNDAY && hour in 8..16) {
                            val mon = today.with(DayOfWeek.MONDAY).toEpochDay()
                            val dayIdx = today.dayOfWeek.value
                            weeklyBlocks.find { it.weekStartEpochDay == mon && it.dayOfWeek == dayIdx && it.hour == hour }
                        } else null
                    }
                    when (currentTab) {
                        NavTab.TASKS -> TasksFeed(
                            tasks = tasks,
                            categories = taskCats,
                            selectedCatId = selectedTaskCat,
                            currentFocusBlock = currentFocusBlock,
                            onSelectCategory = { selectedTaskCat = it },
                            onToggleTask = viewModel::toggleTask,
                            onEditTask = { editingTask = it },
                            onUncheckCompleted = { viewModel.uncheckCompleted(selectedTaskCat) },
                            onClearCompleted = { viewModel.clearCompleted(selectedTaskCat) }
                        )
                        NavTab.WEEK -> WeekTabContent(
                            taskCategories = taskCats,
                            weeklyBlocks = weeklyBlocks,
                            plannedWeeks = plannedWeeks,
                            tasks = tasks,
                            onSetBlock = viewModel::setWeeklyBlock,
                            onClearBlock = viewModel::clearWeeklyBlock,
                            onUpdateBlockNote = viewModel::updateWeeklyBlockNote,
                            onCopyPreviousWeek = viewModel::copyPreviousWeek,
                            onClearWeek = viewModel::clearWeekBlocks,
                            onConfirmWeek = viewModel::confirmWeekPlanned,
                            onToggleTask = viewModel::toggleTask,
                            onSaveTask = viewModel::saveTask,
                            onEditTask = { editingTask = it }
                        )
                        NavTab.IDEAS -> IdeasFeed(
                            ideas = ideas,
                            categories = ideaCats,
                            selectedCatId = selectedIdeaCat,
                            showArchived = showArchivedIdeas,
                            playingIdeaId = playingIdeaId,
                            onToggleShowArchived = { showArchivedIdeas = !showArchivedIdeas },
                            onOpenTrash = { showTrash = true },
                            onTogglePlay = viewModel::togglePlayIdeaAudio,
                            onOpenIdea = { activeIdeaId = it.id }
                        )
                        NavTab.COMMONPLACE -> CommonplaceFeed(
                            entries = commonplace,
                            selectedCatId = selectedCpCat,
                            onOpenTrash = { showTrash = true },
                            onOpenEntry = { activeCpId = it.entry.id }
                        )
                    }
                }
            }

            // ---- Bottom Sheets ----
            if (showNewTaskSheet || editingTask != null) {
                TaskEditorSheet(
                    existing = editingTask,
                    categories = taskCats,
                    defaultCatId = selectedTaskCat ?: taskCats.firstOrNull()?.id,
                    onDismiss = {
                        showNewTaskSheet = false
                        editingTask = null
                    },
                    onSave = { entity, keepOpen ->
                        viewModel.saveTask(entity)
                        if (!keepOpen) {
                            showNewTaskSheet = false
                            editingTask = null
                        }
                    },
                    onDelete = { entity ->
                        viewModel.deleteTask(entity)
                        showNewTaskSheet = false
                        editingTask = null
                    }
                )
            }

            if (showVoiceRecorder) {
                VoiceRecorderSheet(
                    categories = ideaCats,
                    defaultCatId = selectedIdeaCat ?: ideaCats.firstOrNull()?.id,
                    whisperReady = whisperReady,
                    onDismiss = { showVoiceRecorder = false },
                    onSave = { relPath, durSec, catId, quickNote ->
                        viewModel.saveVoiceIdea(relPath, durSec, catId, quickNote)
                        showVoiceRecorder = false
                    }
                )
            }

            if (showNewIdeaSheet) {
                IdeaCaptureSheet(
                    initialText = prefillIdeaText,
                    categories = ideaCats,
                    defaultCatId = selectedIdeaCat ?: ideaCats.firstOrNull()?.id,
                    onDismiss = {
                        showNewIdeaSheet = false
                        prefillIdeaText = ""
                    },
                    onSave = { text, catId ->
                        viewModel.saveIdea(IdeaEntity(text = text, categoryId = catId))
                        showNewIdeaSheet = false
                        prefillIdeaText = ""
                    }
                )
            }

            if (showNewCpSheet || editingCp != null) {
                CommonplaceEditorSheet(
                    existing = editingCp,
                    initialText = prefillCpText,
                    initialIsPoem = prefillCpPoem,
                    categories = cpCats,
                    defaultTagId = selectedCpCat,
                    onDismiss = {
                        showNewCpSheet = false
                        editingCp = null
                        prefillCpText = ""
                        prefillCpPoem = false
                    },
                    onSave = { entry, tagIds ->
                        viewModel.saveCommonplace(entry, tagIds)
                        showNewCpSheet = false
                        editingCp = null
                        prefillCpText = ""
                        prefillCpPoem = false
                    }
                )
            }

            if (pendingShareText != null) {
                ShareChooserDialog(
                    sharedText = pendingShareText!!,
                    onDismiss = { pendingShareText = null },
                    onSaveToIdeas = { txt ->
                        pendingShareText = null
                        currentTab = NavTab.IDEAS
                        prefillIdeaText = txt
                        showNewIdeaSheet = true
                    },
                    onSaveToCommonplace = { txt ->
                        pendingShareText = null
                        currentTab = NavTab.COMMONPLACE
                        prefillCpText = txt
                        prefillCpPoem = false
                        showNewCpSheet = true
                    }
                )
            }

            // ---- Full-Screen Overlays ----
            val activeIdea = activeIdeaId?.let { id -> ideas.find { it.id == id } }
            if (activeIdea != null) {
                IdeaDetailScreen(
                    idea = activeIdea,
                    categories = ideaCats,
                    isPlaying = playingIdeaId == activeIdea.id,
                    whisperReady = whisperReady,
                    onBack = { activeIdeaId = null },
                    onTogglePlay = { viewModel.togglePlayIdeaAudio(activeIdea) },
                    onRewind10s = viewModel::rewindPlaying10s,
                    onDeleteAudio = { viewModel.deleteIdeaAudio(activeIdea) },
                    onTranscribe = { viewModel.transcribeIdea(activeIdea) },
                    onSave = { updated ->
                        viewModel.saveIdea(updated)
                        activeIdeaId = null
                    },
                    onToggleArchive = {
                        viewModel.toggleArchiveIdea(activeIdea)
                        activeIdeaId = null
                    },
                    onPromoteToTask = {
                        viewModel.promoteIdeaToTask(activeIdea)
                        activeIdeaId = null
                    },
                    onDelete = {
                        viewModel.trashIdea(activeIdea)
                        activeIdeaId = null
                    }
                )
            }

            val activeCp = activeCpId?.let { id -> commonplace.find { it.entry.id == id } }
            if (activeCp != null) {
                CommonplaceReaderScreen(
                    item = activeCp,
                    onBack = { activeCpId = null },
                    onCycleFont = viewModel::cycleFontScale,
                    onEdit = {
                        editingCp = activeCp
                        activeCpId = null
                    },
                    onDelete = {
                        viewModel.trashCommonplace(activeCp.entry)
                        activeCpId = null
                    }
                )
            }

            if (ocrBlocks != null) {
                OcrSelectionScreen(
                    blocks = ocrBlocks!!,
                    onCancel = { ocrBlocks = null },
                    onRetake = {
                        ocrBlocks = null
                        launchOcrCamera()
                    },
                    onExtract = { extracted, isPoem ->
                        ocrBlocks = null
                        prefillCpText = extracted
                        prefillCpPoem = isPoem
                        showNewCpSheet = true
                    }
                )
            }

            if (showSearch) {
                GlobalSearchScreen(
                    tasks = tasks,
                    ideas = ideas.filter { it.deletedAt == null },
                    commonplace = activeCommonplace,
                    onClose = { showSearch = false },
                    onSelectTask = { t ->
                        showSearch = false
                        currentTab = NavTab.TASKS
                        editingTask = t
                    },
                    onSelectIdea = { i ->
                        showSearch = false
                        currentTab = NavTab.IDEAS
                        activeIdeaId = i.id
                    },
                    onSelectCommonplace = { c ->
                        showSearch = false
                        currentTab = NavTab.COMMONPLACE
                        activeCpId = c.entry.id
                    }
                )
            }

            if (showSettings) {
                SettingsScreen(
                    userPrefs = userPrefs,
                    allCategories = allCategories,
                    initialModule = when (currentTab) {
                        NavTab.IDEAS -> AppModule.IDEAS
                        NavTab.COMMONPLACE -> AppModule.COMMONPLACE
                        else -> AppModule.TASKS
                    },
                    trashedCount = totalTrashedCount,
                    whisperReady = whisperReady,
                    whisperProgress = whisperProgress,
                    whisperStatus = whisperStatus,
                    onDownloadWhisper = viewModel::downloadWhisperModel,
                    onDeleteWhisper = viewModel::deleteWhisperModel,
                    onOpenTrash = {
                        showSettings = false
                        showTrash = true
                    },
                    onPickBackupFolder = viewModel::setBackupFolder,
                    onToggleWeeklyBackup = viewModel::setWeeklyAutoBackup,
                    onBackupNow = viewModel::backupToFolderNow,
                    onExportJson = viewModel::exportJsonToUri,
                    onExportMarkdown = viewModel::exportMarkdownToUri,
                    onRestoreJson = viewModel::restoreJsonFromUri,
                    onBack = { showSettings = false },
                    onToggleDark = viewModel::setDarkMode,
                    onSetFontScale = viewModel::setFontScale,
                    onAddCategory = viewModel::addCategory,
                    onUpdateCategory = viewModel::updateCategory,
                    onMoveCategory = viewModel::moveCategory,
                    onDeleteCategory = viewModel::deleteCategory
                )
            }

            if (showTrash) {
                TrashScreen(
                    trashedIdeas = trashedIdeas,
                    trashedCommonplace = trashedCommonplace,
                    onBack = { showTrash = false },
                    onRestoreIdea = viewModel::restoreIdeaFromTrash,
                    onDeleteIdeaForever = viewModel::permanentlyDeleteIdea,
                    onRestoreCommonplace = viewModel::restoreCommonplaceFromTrash,
                    onDeleteCommonplaceForever = viewModel::permanentlyDeleteCommonplace,
                    onEmptyTrash = viewModel::emptyTrash
                )
            }
        }
    }
}

@Composable
private fun CategoryFilterChip(
    label: String,
    colorHex: String?,
    selected: Boolean,
    accent: Color,
    onClick: () -> Unit
) {
    val colors = LocalLocusColors.current
    Surface(
        shape = CircleShape,
        color = if (selected) accent.copy(alpha = 0.14f) else colors.bgSurface,
        border = BorderStroke(1.dp, if (selected) accent else colors.border),
        modifier = Modifier.clickable(onClick = onClick)
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            if (!colorHex.isNullOrBlank()) {
                Box(modifier = Modifier.size(8.dp).clip(CircleShape).background(parseHexColor(colorHex)))
            }
            Text(
                text = label,
                fontSize = 12.5.sp,
                fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium,
                color = if (selected) accent else colors.textSecondary
            )
        }
    }
}

/* ============================================================================
   MODULE 1: TASKS FEED & EDITOR
   ============================================================================ */

@Composable
private fun TasksFeed(
    tasks: List<TaskEntity>,
    categories: List<CategoryEntity>,
    selectedCatId: Long?,
    currentFocusBlock: WeeklyBlockEntity? = null,
    onSelectCategory: (Long?) -> Unit = {},
    onToggleTask: (TaskEntity) -> Unit,
    onEditTask: (TaskEntity) -> Unit,
    onUncheckCompleted: () -> Unit,
    onClearCompleted: () -> Unit
) {
    val colors = LocalLocusColors.current
    val catMap = remember(categories) { categories.associateBy { it.id } }
    val activeCat = selectedCatId?.let { catMap[it] }
    val isShopping = activeCat?.shoppingMode == true

    val filtered = remember(tasks, selectedCatId) {
        tasks.filter { selectedCatId == null || it.categoryId == selectedCatId }
    }
    val pending = remember(filtered) { filtered.filter { !it.completed } }
    val completed = remember(filtered) { filtered.filter { it.completed } }
    val todayEpoch = remember { LocalDate.now().toEpochDay() }
    val dueToday = remember(pending, todayEpoch) {
        pending.filter { it.dueDateEpochDay != null && it.dueDateEpochDay <= todayEpoch }
    }
    val dueThisWeek = remember(pending, todayEpoch) {
        pending.filter { it.dueDateEpochDay != null && it.dueDateEpochDay > todayEpoch && it.dueDateEpochDay <= todayEpoch + 7 }
    }
    val dueLater = remember(pending, todayEpoch) {
        pending.filter { it.dueDateEpochDay == null || it.dueDateEpochDay > todayEpoch + 7 }
    }
    var completedExpanded by remember { mutableStateOf(true) }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 100.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        val focusCat = currentFocusBlock?.let { catMap[it.categoryId] }
        if (focusCat != null && currentFocusBlock != null && !isShopping) {
            item {
                val focusColor = parseHexColor(focusCat.colorHex)
                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = focusColor.copy(alpha = 0.14f),
                    border = BorderStroke(1.dp, focusColor.copy(alpha = 0.4f)),
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { onSelectCategory(if (selectedCatId == focusCat.id) null else focusCat.id) }
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(7.dp)
                        ) {
                            Box(modifier = Modifier.size(8.dp).clip(CircleShape).background(focusColor))
                            Text(
                                text = "Now: ${focusCat.name} · until ${formatHourRangeEnd(currentFocusBlock.hour)}",
                                fontSize = 12.5.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.textPrimary
                            )
                        }
                        Text(
                            text = if (selectedCatId == focusCat.id) "Show All" else "Filter",
                            fontSize = 11.5.sp,
                            fontWeight = FontWeight.Bold,
                            color = focusColor
                        )
                    }
                }
            }
        }

        if (isShopping) {
            item {
                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = colors.accentTasks.copy(alpha = 0.13f),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 9.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Shopping List Mode · Due dates hidden", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.accentTasks)
                        Text("Rapid add", fontSize = 11.5.sp, color = colors.accentTasks)
                    }
                }
            }
        }

        if (pending.isEmpty() && completed.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text("No tasks here yet. Tap + to add one.", color = colors.textMuted, fontSize = 14.sp)
                }
            }
        } else {
            if (pending.isNotEmpty()) {
                if (isShopping) {
                    item {
                        Surface(
                            shape = RoundedCornerShape(16.dp),
                            color = colors.bgSurface,
                            border = BorderStroke(1.dp, colors.border)
                        ) {
                            Column {
                                pending.forEachIndexed { idx, task ->
                                    val taskCat = task.categoryId?.let { catMap[it] }
                                    TaskRowItem(
                                        task = task,
                                        category = taskCat,
                                        hideDue = true,
                                        onToggle = { onToggleTask(task) },
                                        onClick = { onEditTask(task) }
                                    )
                                    if (idx < pending.lastIndex) HorizontalDivider(color = colors.border)
                                }
                            }
                        }
                    }
                } else {
                    val sections = listOf(
                        "Due today" to dueToday,
                        "Due this week" to dueThisWeek,
                        "Due later" to dueLater
                    ).filter { it.second.isNotEmpty() }

                    sections.forEach { (sectionTitle, sectionTasks) ->
                        item(key = "section_$sectionTitle") {
                            Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                                Text(
                                    text = sectionTitle.uppercase(),
                                    fontSize = 11.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    letterSpacing = 0.6.sp,
                                    color = if (sectionTitle == "Due today") colors.accentTasks else colors.textMuted,
                                    modifier = Modifier.padding(start = 6.dp)
                                )
                                Surface(
                                    shape = RoundedCornerShape(16.dp),
                                    color = colors.bgSurface,
                                    border = BorderStroke(1.dp, colors.border)
                                ) {
                                    Column {
                                        sectionTasks.forEachIndexed { idx, task ->
                                            val taskCat = task.categoryId?.let { catMap[it] }
                                            TaskRowItem(
                                                task = task,
                                                category = taskCat,
                                                hideDue = taskCat?.shoppingMode == true,
                                                onToggle = { onToggleTask(task) },
                                                onClick = { onEditTask(task) }
                                            )
                                            if (idx < sectionTasks.lastIndex) HorizontalDivider(color = colors.border)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            } else {
                item {
                    Box(modifier = Modifier.fillMaxWidth().padding(vertical = 24.dp), contentAlignment = Alignment.Center) {
                        Text("All items checked off!", color = colors.textMuted, fontSize = 14.sp)
                    }
                }
            }

            if (completed.isNotEmpty()) {
                item {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = "${if (completedExpanded) "▾" else "▸"} Completed (${completed.size})",
                            fontSize = 13.sp,
                            fontWeight = FontWeight.SemiBold,
                            color = colors.textSecondary,
                            modifier = Modifier.clickable { completedExpanded = !completedExpanded }
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            if (isShopping) {
                                Text(
                                    "Uncheck All",
                                    fontSize = 12.5.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = colors.accentTasks,
                                    modifier = Modifier.clickable(onClick = onUncheckCompleted)
                                )
                            }
                            Text(
                                "Clear",
                                fontSize = 12.5.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.danger,
                                modifier = Modifier.clickable(onClick = onClearCompleted)
                            )
                        }
                    }
                }

                if (completedExpanded) {
                    item {
                        Surface(
                            shape = RoundedCornerShape(16.dp),
                            color = colors.bgSurface,
                            border = BorderStroke(1.dp, colors.border)
                        ) {
                            Column {
                                completed.forEachIndexed { idx, task ->
                                    val taskCat = task.categoryId?.let { catMap[it] }
                                    TaskRowItem(
                                        task = task,
                                        category = taskCat,
                                        hideDue = isShopping || taskCat?.shoppingMode == true,
                                        onToggle = { onToggleTask(task) },
                                        onClick = { onEditTask(task) }
                                    )
                                    if (idx < completed.lastIndex) HorizontalDivider(color = colors.border)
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
private fun TaskRowItem(
    task: TaskEntity,
    category: CategoryEntity?,
    hideDue: Boolean,
    onToggle: () -> Unit,
    onClick: () -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val dueInfo = if (!hideDue) formatDueDate(task.dueDateEpochDay) else null

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 13.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(11.dp)
    ) {
        Box(
            modifier = Modifier
                .size(23.dp)
                .clip(CircleShape)
                .background(if (task.completed) colors.accentTasks else Color.Transparent)
                .border(1.8.dp, if (task.completed) colors.accentTasks else colors.textMuted, CircleShape)
                .clickable(onClick = onToggle),
            contentAlignment = Alignment.Center
        ) {
            if (task.completed) {
                Icon(Icons.Rounded.Check, contentDescription = "Completed", tint = Color.White, modifier = Modifier.size(14.dp))
            }
        }

        if (category != null) {
            Box(modifier = Modifier.size(8.dp).clip(CircleShape).background(parseHexColor(category.colorHex)))
        }

        Column(modifier = Modifier.weight(1f)) {
            Text(
                text = task.title,
                fontSize = (14.5 * scale).sp,
                fontWeight = FontWeight.Medium,
                color = if (task.completed) colors.textMuted else colors.textPrimary,
                textDecoration = if (task.completed) TextDecoration.LineThrough else TextDecoration.None,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
            if (!hideDue && task.recurrence != RecurrenceRule.NONE) {
                Text(
                    text = "↻ ${formatRecurrenceLabel(task.recurrence, task.recurrenceInterval)}",
                    fontSize = (11.5 * scale).sp,
                    color = colors.accentTasks,
                    fontWeight = FontWeight.Medium
                )
            }
        }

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
                text = if (existing != null) "Edit Task" else if (isShopping) "Add Item" else "New Task",
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold,
                color = colors.textPrimary
            )

            OutlinedTextField(
                value = title,
                onValueChange = { title = it },
                placeholder = { Text(if (isShopping) "Item name (Enter = rapid add)" else "What needs to get done?") },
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

            if (existing != null) {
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
    onOpenTrash: () -> Unit,
    onTogglePlay: (IdeaEntity) -> Unit,
    onOpenIdea: (IdeaEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val catMap = remember(categories) { categories.associateBy { it.id } }
    val activeIdeas = remember(ideas) { ideas.filter { it.deletedAt == null } }
    val trashedCount = remember(ideas) { ideas.count { it.deletedAt != null } }
    val archivedCount = remember(activeIdeas) { activeIdeas.count { it.archived } }
    val filtered = remember(activeIdeas, selectedCatId, showArchived) {
        activeIdeas.filter { it.archived == showArchived && (selectedCatId == null || it.categoryId == selectedCatId) }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 120.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        if (archivedCount > 0 || showArchived || trashedCount > 0) {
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
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                        if (archivedCount > 0 || showArchived) {
                            Text(
                                if (showArchived) "Back to Active" else "Archived ($archivedCount)",
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.accentIdeas,
                                modifier = Modifier.clickable(onClick = onToggleShowArchived)
                            )
                        }
                        if (trashedCount > 0) {
                            Text(
                                "Trash ($trashedCount)",
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.textMuted,
                                modifier = Modifier.clickable(onClick = onOpenTrash)
                            )
                        }
                    }
                }
            }
        }

        if (filtered.isEmpty()) {
            item {
                Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                    Text(
                        if (showArchived) "No archived ideas." else "No ideas yet. Tap the mic or pencil to capture one.",
                        color = colors.textMuted,
                        fontSize = 14.sp
                    )
                }
            }
        } else {
            items(filtered, key = { it.id }) { idea ->
                val cat = idea.categoryId?.let { catMap[it] }
                val playing = playingIdeaId == idea.id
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
                        if (idea.audioFilePath != null) {
                            Surface(
                                shape = CircleShape,
                                color = if (playing) colors.accentIdeas else colors.accentIdeas.copy(alpha = 0.14f),
                                modifier = Modifier.clickable { onTogglePlay(idea) }
                            ) {
                                Text(
                                    text = when {
                                        idea.transcriptionStatus == TranscriptionStatus.PENDING -> "🎙 Transcribing…"
                                        playing -> "❚❚ Playing (${formatSeconds(idea.audioDurationSec)})"
                                        else -> "▶ ${formatSeconds(idea.audioDurationSec)}"
                                    },
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = if (playing) Color.White else colors.accentIdeas,
                                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                                )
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
                            Text(formatTimestamp(idea.createdAt), fontSize = 11.5.sp, color = colors.textMuted)
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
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
    var selectedCatId by remember { mutableStateOf(defaultCatId) }
    var quickNote by remember { mutableStateOf("") }
    var started by remember { mutableStateOf(false) }
    var savedSuccessfully by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        started = recorder.start()
        while (started) {
            delay(1000)
            elapsedSec++
        }
    }

    DisposableEffect(Unit) {
        onDispose {
            if (!savedSuccessfully) recorder.cancel()
        }
    }

    ModalBottomSheet(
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
        ) {
            Text(
                text = if (started) "RECORDING VOICE IDEA" else "MICROPHONE UNAVAILABLE",
                fontSize = 11.5.sp,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.sp,
                color = colors.accentIdeas
            )
            Text(
                text = formatSeconds(elapsedSec),
                fontSize = 34.sp,
                fontWeight = FontWeight.Bold,
                color = colors.textPrimary
            )

            // Live amplitude bars
            Row(
                modifier = Modifier.height(42.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(5.dp)
            ) {
                val weights = listOf(0.45f, 0.7f, 0.95f, 0.6f, 1.0f, 0.8f, 0.9f, 0.55f, 0.75f, 0.45f)
                weights.forEach { w ->
                    val barH = (8 + (32 * amplitude * w)).dp
                    Box(
                        modifier = Modifier
                            .width(4.dp)
                            .height(barH)
                            .clip(CircleShape)
                            .background(colors.accentIdeas)
                    )
                }
            }

            Text(
                text = if (whisperReady) "Will transcribe offline with Whisper small.en"
                else "Saves audio locally · Download Whisper in Settings for offline transcription",
                fontSize = 12.sp,
                color = colors.textMuted
            )

            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                categories.forEach { cat ->
                    CategoryFilterChip(
                        label = cat.name,
                        colorHex = cat.colorHex,
                        selected = selectedCatId == cat.id,
                        accent = colors.accentIdeas,
                        onClick = { selectedCatId = cat.id }
                    )
                }
            }

            OutlinedTextField(
                value = quickNote,
                onValueChange = { quickNote = it },
                placeholder = { Text("Optional label or note…") },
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
                            onSave(saved.first, saved.second, selectedCatId, quickNote)
                        } else {
                            onDismiss()
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1.5f)
                ) {
                    Text(if (whisperReady) "Save & Transcribe" else "Save Voice Note")
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun IdeaCaptureSheet(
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
            Text("Capture Idea", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = colors.textPrimary)
            OutlinedTextField(
                value = text,
                onValueChange = { text = it },
                placeholder = { Text("Jot down a thought…") },
                minLines = 4,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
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
            Row(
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
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun IdeaDetailScreen(
    idea: IdeaEntity,
    categories: List<CategoryEntity>,
    isPlaying: Boolean,
    whisperReady: Boolean,
    onBack: () -> Unit,
    onTogglePlay: () -> Unit,
    onRewind10s: () -> Unit,
    onDeleteAudio: () -> Unit,
    onTranscribe: () -> Unit,
    onSave: (IdeaEntity) -> Unit,
    onToggleArchive: () -> Unit,
    onPromoteToTask: () -> Unit,
    onDelete: () -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    var text by remember(idea.id, idea.text) { mutableStateOf(idea.text) }
    var catId by remember(idea.id, idea.categoryId) { mutableStateOf(idea.categoryId) }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(colors.bgSurface)
                    .padding(horizontal = 8.dp, vertical = 8.dp),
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
                modifier = Modifier
                    .weight(1f)
                    .imePadding()
                    .verticalScroll(rememberScrollState())
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                if (idea.audioFilePath != null) {
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Button(
                                        onClick = onTogglePlay,
                                        colors = ButtonDefaults.buttonColors(containerColor = colors.accentIdeas),
                                        shape = CircleShape,
                                        contentPadding = PaddingValues(horizontal = 14.dp, vertical = 6.dp)
                                    ) {
                                        Text(if (isPlaying) "❚❚ Pause" else "▶ ${formatSeconds(idea.audioDurationSec)}", fontSize = 12.5.sp)
                                    }
                                    if (isPlaying) {
                                        OutlinedButton(
                                            onClick = onRewind10s,
                                            shape = CircleShape,
                                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 6.dp)
                                        ) {
                                            Text("↺ 10s", fontSize = 12.sp)
                                        }
                                    }
                                }
                                TextButton(onClick = onDeleteAudio) {
                                    Text("Delete Audio", color = colors.danger, fontSize = 12.sp)
                                }
                            }
                            if (whisperReady && idea.transcriptionStatus != TranscriptionStatus.PENDING) {
                                OutlinedButton(
                                    onClick = onTranscribe,
                                    shape = RoundedCornerShape(10.dp),
                                    modifier = Modifier.fillMaxWidth()
                                ) {
                                    Text(
                                        if (idea.transcriptionStatus == TranscriptionStatus.DONE) "Re-transcribe Offline (Whisper)"
                                        else "Transcribe Offline (Whisper)",
                                        fontSize = 12.5.sp
                                    )
                                }
                            }
                        }
                    }
                }

                OutlinedTextField(
                    value = text,
                    onValueChange = { text = it },
                    textStyle = LocalTextStyle.current.copy(fontSize = (15.5 * scale).sp, lineHeight = (23 * scale).sp),
                    minLines = 7,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp)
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
                            selected = catId == cat.id,
                            accent = colors.accentIdeas,
                            onClick = { catId = cat.id }
                        )
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                    OutlinedButton(onClick = onToggleArchive, shape = RoundedCornerShape(12.dp), modifier = Modifier.weight(1f)) {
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
                    Text("Move to Trash")
                }
            }
        }
    }
}

/* ============================================================================
   MODULE 3: COMMONPLACE FEED, READER, EDITOR, OCR & SHARE CHOOSER
   ============================================================================ */

@Composable
private fun CommonplaceFeed(
    entries: List<CommonplaceEntryWithTags>,
    selectedCatId: Long?,
    onOpenTrash: () -> Unit,
    onOpenEntry: (CommonplaceEntryWithTags) -> Unit
) {
    val colors = LocalLocusColors.current
    val scale = LocalFontScale.current
    val activeEntries = remember(entries) { entries.filter { it.entry.deletedAt == null } }
    val trashedCount = remember(entries) { entries.count { it.entry.deletedAt != null } }
    val filtered = remember(activeEntries, selectedCatId) {
        activeEntries.filter { item -> selectedCatId == null || item.tags.any { it.id == selectedCatId } }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 20.dp, end = 20.dp, top = 4.dp, bottom = 100.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        if (trashedCount > 0) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.End,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        "Trash ($trashedCount)",
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = colors.textMuted,
                        modifier = Modifier.clickable(onClick = onOpenTrash)
                    )
                }
            }
        }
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
                        Box(modifier = Modifier.width(4.dp).fillMaxHeight().background(colors.accentCommonplace))
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text(
                                text = item.entry.text,
                                fontFamily = FontFamily.Serif,
                                fontSize = (16 * scale).sp,
                                lineHeight = (24 * scale).sp,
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
                modifier = Modifier
                    .fillMaxWidth()
                    .background(colors.bgSurface)
                    .padding(horizontal = 8.dp, vertical = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = onCycleFont) {
                        Text("Aa", fontWeight = FontWeight.Bold, color = colors.textPrimary)
                    }
                    IconButton(onClick = onEdit) {
                        Icon(Icons.Rounded.Edit, contentDescription = "Edit", tint = colors.textSecondary)
                    }
                    IconButton(onClick = onDelete) {
                        Icon(Icons.Rounded.DeleteOutline, contentDescription = "Move to Trash", tint = colors.danger)
                    }
                }
            }
            HorizontalDivider(color = colors.border)

            Column(
                modifier = Modifier
                    .weight(1f)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 24.dp, vertical = 28.dp),
                verticalArrangement = Arrangement.spacedBy(18.dp)
            ) {
                Text(
                    text = item.entry.text,
                    fontFamily = FontFamily.Serif,
                    fontSize = (19.5 * scale).sp,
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
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        item.tags.forEach { tag ->
                            Surface(shape = CircleShape, color = colors.bgSurfaceAlt) {
                                Text(
                                    tag.name,
                                    fontSize = 12.sp,
                                    color = colors.textSecondary,
                                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                                )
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
                            Text(
                                "WHY THIS MATTERED",
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                letterSpacing = 0.8.sp,
                                color = colors.accentCommonplace
                            )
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

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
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
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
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
            Row(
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
            }
        }
    }
}

@Composable
private fun OcrSelectionScreen(
    blocks: List<OcrBlock>,
    onCancel: () -> Unit,
    onRetake: () -> Unit,
    onExtract: (String, Boolean) -> Unit
) {
    val colors = LocalLocusColors.current
    var selectedIds by remember(blocks) { mutableStateOf(blocks.firstOrNull()?.let { setOf(it.id) } ?: emptySet()) }
    var preserveLineBreaks by remember { mutableStateOf(false) }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onCancel) {
                    Icon(Icons.Rounded.Close, contentDescription = "Close", tint = colors.textPrimary)
                }
                Text("Tap Passages to Extract", fontWeight = FontWeight.Bold, fontSize = 15.sp, color = colors.textPrimary)
                TextButton(onClick = onRetake) {
                    Text("Retake", color = colors.accentCommonplace)
                }
            }
            HorizontalDivider(color = colors.border)

            LazyColumn(
                modifier = Modifier.weight(1f),
                contentPadding = PaddingValues(20.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                items(blocks, key = { it.id }) { block ->
                    val sel = selectedIds.contains(block.id)
                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = if (sel) colors.accentCommonplace.copy(alpha = 0.14f) else colors.bgSurface,
                        border = BorderStroke(if (sel) 2.dp else 1.dp, if (sel) colors.accentCommonplace else colors.border),
                        modifier = Modifier.fillMaxWidth().clickable {
                            selectedIds = if (sel) selectedIds - block.id else selectedIds + block.id
                        }
                    ) {
                        Text(
                            text = if (preserveLineBreaks) block.linePreservedText else block.proseText,
                            fontFamily = FontFamily.Serif,
                            fontSize = 15.sp,
                            color = colors.textPrimary,
                            modifier = Modifier.padding(14.dp)
                        )
                    }
                }
            }

            Surface(color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                Column(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Preserve Line Breaks (Poems)", fontSize = 13.5.sp, color = colors.textPrimary)
                        LocusSwitch(
                            checked = preserveLineBreaks,
                            onCheckedChange = { preserveLineBreaks = it },
                            accent = colors.accentCommonplace
                        )
                    }
                    Button(
                        onClick = {
                            val chosen = blocks.filter { selectedIds.contains(it.id) }
                            val joined = chosen.joinToString("\n\n") {
                                if (preserveLineBreaks) it.linePreservedText else it.proseText
                            }
                            if (joined.isNotBlank()) onExtract(joined, preserveLineBreaks)
                        },
                        enabled = selectedIds.isNotEmpty(),
                        colors = ButtonDefaults.buttonColors(containerColor = colors.accentCommonplace),
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("Extract to Commonplace Editor")
                    }
                }
            }
        }
    }
}

@Composable
private fun ShareChooserDialog(
    sharedText: String,
    onDismiss: () -> Unit,
    onSaveToIdeas: (String) -> Unit,
    onSaveToCommonplace: (String) -> Unit
) {
    val colors = LocalLocusColors.current
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        title = { Text("Save to Locus", color = colors.textPrimary, fontWeight = FontWeight.Bold) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(
                    sharedText.take(180) + if (sharedText.length > 180) "…" else "",
                    fontFamily = FontFamily.Serif,
                    fontSize = 14.sp,
                    color = colors.textSecondary
                )
                Button(
                    onClick = { onSaveToCommonplace(sharedText) },
                    colors = ButtonDefaults.buttonColors(containerColor = colors.accentCommonplace),
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Save to Commonplace")
                }
                OutlinedButton(
                    onClick = { onSaveToIdeas(sharedText) },
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Save to Ideas", color = colors.accentIdeas)
                }
            }
        },
        confirmButton = {},
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Cancel", color = colors.textMuted) }
        }
    )
}

/* ============================================================================
   GLOBAL SEARCH, SETTINGS & TRASH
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
        if (q.isEmpty()) emptyList()
        else tasks.filter { it.title.lowercase().contains(q) || it.notes.lowercase().contains(q) }
    }
    val matchedIdeas = remember(ideas, q) {
        if (q.isEmpty()) emptyList()
        else ideas.filter { it.text.lowercase().contains(q) }
    }
    val matchedCp = remember(commonplace, q) {
        if (q.isEmpty()) emptyList()
        else commonplace.filter {
            it.entry.text.lowercase().contains(q) ||
                it.entry.author.lowercase().contains(q) ||
                it.entry.source.lowercase().contains(q) ||
                it.entry.marginalia.lowercase().contains(q)
        }
    }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(colors.bgSurface)
                    .padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = onClose) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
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

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SettingsScreen(
    userPrefs: UserPrefs,
    allCategories: List<CategoryEntity>,
    initialModule: AppModule,
    trashedCount: Int,
    whisperReady: Boolean,
    whisperProgress: Float?,
    whisperStatus: String,
    onDownloadWhisper: () -> Unit,
    onDeleteWhisper: () -> Unit,
    onOpenTrash: () -> Unit,
    onPickBackupFolder: (Uri?) -> Unit,
    onToggleWeeklyBackup: (Boolean) -> Unit,
    onBackupNow: () -> Unit,
    onExportJson: (Uri?) -> Unit,
    onExportMarkdown: (Uri?) -> Unit,
    onRestoreJson: (Uri?) -> Unit,
    onBack: () -> Unit,
    onToggleDark: (Boolean) -> Unit,
    onSetFontScale: (FontScaleOption) -> Unit,
    onAddCategory: (AppModule, String, String, Boolean, Int) -> Unit,
    onUpdateCategory: (CategoryEntity) -> Unit,
    onMoveCategory: (CategoryEntity, Int) -> Unit,
    onDeleteCategory: (CategoryEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    var selectedMod by remember { mutableStateOf(initialModule) }
    var newCatName by remember { mutableStateOf("") }
    var newCatColor by remember { mutableStateOf(CuratedPalette.first().second) }
    var newCatShopping by remember { mutableStateOf(false) }
    var newCatTargetHours by remember { mutableIntStateOf(0) }
    var showNewColorPicker by remember { mutableStateOf(false) }
    var editingCategory by remember { mutableStateOf<CategoryEntity?>(null) }

    if (editingCategory != null) {
        EditCategoryDialog(
            category = editingCategory!!,
            onDismiss = { editingCategory = null },
            onSave = { updated ->
                onUpdateCategory(updated)
                editingCategory = null
            }
        )
    }

    if (showNewColorPicker) {
        ColorPickerDialog(
            initialHex = newCatColor,
            previewName = newCatName.ifBlank { "New Category" },
            onDismiss = { showNewColorPicker = false },
            onConfirm = { pickedHex ->
                newCatColor = pickedHex
                showNewColorPicker = false
            }
        )
    }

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

                        HorizontalDivider(color = colors.border)

                        OutlinedButton(
                            onClick = onOpenTrash,
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Icon(Icons.Rounded.DeleteOutline, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(8.dp))
                            Text(if (trashedCount > 0) "Trash ($trashedCount deleted items)" else "Trash (Empty)")
                        }
                    }
                }

                // Category Manager Card
                Surface(shape = RoundedCornerShape(16.dp), color = colors.bgSurface, border = BorderStroke(1.dp, colors.border)) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("Customizable Categories", fontWeight = FontWeight.Bold, fontSize = 14.sp, color = colors.textPrimary)

                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                            AppModule.entries.forEach { mod ->
                                val sel = selectedMod == mod
                                val modAccent = colors.accentFor(mod)
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = if (sel) modAccent.copy(alpha = 0.16f) else colors.bgSurfaceAlt,
                                    border = BorderStroke(1.dp, if (sel) modAccent else colors.border),
                                    modifier = Modifier.weight(1f).clickable { selectedMod = mod }
                                ) {
                                    Box(modifier = Modifier.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                                        Text(
                                            when (mod) {
                                                AppModule.TASKS -> "Tasks"
                                                AppModule.IDEAS -> "Ideas"
                                                AppModule.COMMONPLACE -> "Common."
                                            },
                                            fontSize = 12.sp,
                                            fontWeight = if (sel) FontWeight.Bold else FontWeight.Medium,
                                            color = if (sel) modAccent else colors.textSecondary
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
                                    .padding(horizontal = 12.dp, vertical = 10.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                Row(
                                    modifier = Modifier
                                        .weight(1f)
                                        .clickable { editingCategory = cat },
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                                ) {
                                    Box(
                                        modifier = Modifier
                                            .size(20.dp)
                                            .clip(CircleShape)
                                            .background(parseHexColor(cat.colorHex))
                                            .border(1.dp, colors.border, CircleShape)
                                    )
                                    Text(cat.name, fontSize = 14.sp, color = colors.textPrimary)
                                    if (cat.module == AppModule.TASKS && !cat.shoppingMode && cat.weeklyTargetHours > 0) {
                                        Text(
                                            text = "${cat.weeklyTargetHours}h",
                                            fontSize = 11.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = colors.accentWeek,
                                            modifier = Modifier
                                                .clip(CircleShape)
                                                .background(colors.accentWeek.copy(alpha = 0.14f))
                                                .padding(horizontal = 7.dp, vertical = 2.dp)
                                        )
                                    }
                                    Icon(
                                        Icons.Rounded.Edit,
                                        contentDescription = "Edit Category",
                                        tint = colors.textMuted,
                                        modifier = Modifier.size(14.dp)
                                    )
                                }
                                if (selectedMod == AppModule.TASKS) {
                                    Text(
                                        text = if (cat.shoppingMode) "Shopping" else "Standard",
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.SemiBold,
                                        color = if (cat.shoppingMode) colors.accentTasks else colors.textMuted,
                                        modifier = Modifier
                                            .clip(CircleShape)
                                            .background(if (cat.shoppingMode) colors.accentTasks.copy(alpha = 0.14f) else colors.bgSurface)
                                            .clickable { onUpdateCategory(cat.copy(shoppingMode = !cat.shoppingMode)) }
                                            .padding(horizontal = 8.dp, vertical = 4.dp)
                                    )
                                }
                                if (idx > 0) {
                                    Icon(
                                        Icons.Rounded.KeyboardArrowUp,
                                        contentDescription = "Move Up",
                                        tint = colors.textSecondary,
                                        modifier = Modifier.size(20.dp).clickable { onMoveCategory(cat, -1) }
                                    )
                                }
                                if (idx < modCats.lastIndex) {
                                    Icon(
                                        Icons.Rounded.KeyboardArrowDown,
                                        contentDescription = "Move Down",
                                        tint = colors.textSecondary,
                                        modifier = Modifier.size(20.dp).clickable { onMoveCategory(cat, 1) }
                                    )
                                }
                                if (modCats.size > 1) {
                                    Icon(
                                        Icons.Rounded.Close,
                                        contentDescription = "Delete Category",
                                        tint = colors.danger,
                                        modifier = Modifier.size(18.dp).clickable { onDeleteCategory(cat) }
                                    )
                                }
                            }
                        }

                        HorizontalDivider(color = colors.border)

                        OutlinedTextField(
                            value = newCatName,
                            onValueChange = { newCatName = it },
                            placeholder = { Text("New category name…") },
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(12.dp)
                        )

                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = colors.bgSurfaceAlt,
                            border = BorderStroke(1.dp, colors.border),
                            modifier = Modifier
                                .fillMaxWidth()
                                .clickable { showNewColorPicker = true }
                        ) {
                            Row(
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                                ) {
                                    Box(
                                        modifier = Modifier
                                            .size(22.dp)
                                            .clip(CircleShape)
                                            .background(parseHexColor(newCatColor))
                                            .border(1.dp, colors.border, CircleShape)
                                    )
                                    Text(
                                        text = "Category Color (${newCatColor.uppercase()})",
                                        fontSize = 13.5.sp,
                                        color = colors.textPrimary
                                    )
                                }
                                Text(
                                    text = "Pick Color…",
                                    fontSize = 12.5.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = colors.accentFor(selectedMod)
                                )
                            }
                        }

                        if (selectedMod == AppModule.TASKS) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text("Shopping List Mode", fontSize = 13.5.sp, color = colors.textPrimary)
                                LocusSwitch(
                                    checked = newCatShopping,
                                    onCheckedChange = { newCatShopping = it },
                                    accent = colors.accentTasks
                                )
                            }
                            if (!newCatShopping) {
                                TargetHoursStepper(
                                    hours = newCatTargetHours,
                                    accent = colors.accentWeek,
                                    onHoursChange = { newCatTargetHours = it }
                                )
                            }
                        }

                        Button(
                            onClick = {
                                if (newCatName.isNotBlank()) {
                                    onAddCategory(selectedMod, newCatName, newCatColor, newCatShopping, newCatTargetHours)
                                    newCatName = ""
                                    newCatShopping = false
                                    newCatTargetHours = 0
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

@Composable
private fun TrashScreen(
    trashedIdeas: List<IdeaEntity>,
    trashedCommonplace: List<CommonplaceEntryWithTags>,
    onBack: () -> Unit,
    onRestoreIdea: (IdeaEntity) -> Unit,
    onDeleteIdeaForever: (IdeaEntity) -> Unit,
    onRestoreCommonplace: (CommonplaceEntryEntity) -> Unit,
    onDeleteCommonplaceForever: (CommonplaceEntryEntity) -> Unit,
    onEmptyTrash: () -> Unit
) {
    val colors = LocalLocusColors.current
    val isEmpty = trashedIdeas.isEmpty() && trashedCommonplace.isEmpty()
    var confirmEmpty by remember { mutableStateOf(false) }

    if (confirmEmpty) {
        AlertDialog(
            onDismissRequest = { confirmEmpty = false },
            containerColor = colors.bgSurface,
            title = { Text("Empty Trash?", color = colors.textPrimary, fontWeight = FontWeight.Bold) },
            text = {
                Text(
                    "This will permanently delete all trashed ideas, voice recordings, and commonplace passages.",
                    color = colors.textSecondary
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    confirmEmpty = false
                    onEmptyTrash()
                }) {
                    Text("Empty Trash", color = colors.danger, fontWeight = FontWeight.Bold)
                }
            },
            dismissButton = {
                TextButton(onClick = { confirmEmpty = false }) {
                    Text("Cancel", color = colors.textSecondary)
                }
            }
        )
    }

    Surface(modifier = Modifier.fillMaxSize(), color = colors.bgApp) {
        Column(modifier = Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
            Row(
                modifier = Modifier.fillMaxWidth().background(colors.bgSurface).padding(horizontal = 8.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Back", tint = colors.textPrimary)
                    }
                    Text("Trash", fontWeight = FontWeight.Bold, fontSize = 16.sp, color = colors.textPrimary)
                }
                if (!isEmpty) {
                    TextButton(onClick = { confirmEmpty = true }) {
                        Text("Empty", color = colors.danger, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
            HorizontalDivider(color = colors.border)

            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                if (isEmpty) {
                    item {
                        Box(modifier = Modifier.fillMaxWidth().padding(vertical = 48.dp), contentAlignment = Alignment.Center) {
                            Text("Trash is empty.", color = colors.textMuted, fontSize = 14.sp)
                        }
                    }
                } else {
                    if (trashedIdeas.isNotEmpty()) {
                        item {
                            Text(
                                "IDEAS (${trashedIdeas.size})",
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                color = colors.textMuted
                            )
                        }
                        items(trashedIdeas, key = { "trash_idea_${it.id}" }) { idea ->
                            Surface(
                                shape = RoundedCornerShape(14.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Text(
                                        text = idea.text,
                                        color = colors.textPrimary,
                                        fontSize = 14.sp,
                                        maxLines = 3,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        OutlinedButton(
                                            onClick = { onRestoreIdea(idea) },
                                            shape = RoundedCornerShape(10.dp),
                                            modifier = Modifier.weight(1f)
                                        ) {
                                            Text("Restore", fontSize = 12.5.sp, color = colors.accentIdeas)
                                        }
                                        OutlinedButton(
                                            onClick = { onDeleteIdeaForever(idea) },
                                            colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                                            shape = RoundedCornerShape(10.dp),
                                            modifier = Modifier.weight(1f)
                                        ) {
                                            Text("Delete Forever", fontSize = 12.5.sp)
                                        }
                                    }
                                }
                            }
                        }
                    }

                    if (trashedCommonplace.isNotEmpty()) {
                        item {
                            Text(
                                "COMMONPLACE (${trashedCommonplace.size})",
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                color = colors.textMuted,
                                modifier = Modifier.padding(top = if (trashedIdeas.isNotEmpty()) 6.dp else 0.dp)
                            )
                        }
                        items(trashedCommonplace, key = { "trash_cp_${it.entry.id}" }) { item ->
                            Surface(
                                shape = RoundedCornerShape(14.dp),
                                color = colors.bgSurface,
                                border = BorderStroke(1.dp, colors.border),
                                modifier = Modifier.fillMaxWidth()
                            ) {
                                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Text(
                                        text = item.entry.text,
                                        fontFamily = FontFamily.Serif,
                                        color = colors.textPrimary,
                                        fontSize = 15.sp,
                                        maxLines = 3,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    Text(
                                        text = "— ${item.entry.author}",
                                        fontFamily = FontFamily.Serif,
                                        fontStyle = FontStyle.Italic,
                                        color = colors.textSecondary,
                                        fontSize = 12.5.sp
                                    )
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        OutlinedButton(
                                            onClick = { onRestoreCommonplace(item.entry) },
                                            shape = RoundedCornerShape(10.dp),
                                            modifier = Modifier.weight(1f)
                                        ) {
                                            Text("Restore", fontSize = 12.5.sp, color = colors.accentCommonplace)
                                        }
                                        OutlinedButton(
                                            onClick = { onDeleteCommonplaceForever(item.entry) },
                                            colors = ButtonDefaults.outlinedButtonColors(contentColor = colors.danger),
                                            shape = RoundedCornerShape(10.dp),
                                            modifier = Modifier.weight(1f)
                                        ) {
                                            Text("Delete Forever", fontSize = 12.5.sp)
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
