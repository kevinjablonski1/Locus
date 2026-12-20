#!/usr/bin/env python3
"""
Locus v0.4.1 Incremental Patcher
Applies:
  1. Locked Week View vs. Edit Mode:
     - Once a week is confirmed (or for past weeks with blocks), hides the top paintbrush pills/controls
       and expands the Mon–Sat 8–5 grid with taller rows and larger typography.
     - Adds a compact Edit / Done toggle in the Week header for mid-week adjustments.
  2. Simple Weekly Target Hours per Category:
     - Room DB migration v4 -> v5 adding weeklyTargetHours to categories (+ JSON backup/restore).
     - Set optional Weekly Target Hours in Category Settings; displays live (e.g. "12 / 20h") while
       setting your week and in the bottom summary pills.
  3. Week <-> Tasks Integration (Option A — Block Focus Sheet):
     - Tapping any scheduled block in Locked View opens a bottom sheet with that block's merged time range,
       focus note, and open Tasks in that category (check off tasks or quick-add a task right from the calendar).
  4. Full-Spectrum HSV Color Picker:
     - 2D Saturation/Brightness square + Rainbow Hue slider + live block contrast preview for both
       existing and new categories.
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


WEEK_SCREEN_KT = r"""package com.locus.app.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.CategoryEntity
import com.locus.app.data.local.RecurrenceRule
import com.locus.app.data.local.TaskEntity
import com.locus.app.data.local.WeeklyBlockEntity
import com.locus.app.data.local.formatRecurrenceLabel
import com.locus.app.ui.theme.CuratedPalette
import com.locus.app.ui.theme.LocalFontScale
import com.locus.app.ui.theme.LocalLocusColors
import com.locus.app.ui.theme.LocusSwitch
import com.locus.app.ui.theme.parseHexColor
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalTime
import java.time.format.DateTimeFormatter

fun targetWeekMonday(today: LocalDate = LocalDate.now()): LocalDate {
    return if (today.dayOfWeek == DayOfWeek.SUNDAY) {
        today.plusDays(1)
    } else {
        today.with(DayOfWeek.MONDAY)
    }
}

fun isSundayPlanningNeeded(
    plannedWeeks: Set<Long>,
    today: LocalDate = LocalDate.now()
): Boolean {
    if (today.dayOfWeek != DayOfWeek.SUNDAY) return false
    val upcomingMonday = today.plusDays(1).toEpochDay()
    return !plannedWeeks.contains(upcomingMonday)
}

fun formatHourShort(hour: Int): String = when {
    hour == 12 -> "12p"
    hour > 12 -> "${hour - 12}p"
    else -> "${hour}a"
}

fun formatHourClock(hour: Int): String = when {
    hour == 12 -> "12:00 PM"
    hour > 12 -> "${hour - 12}:00 PM"
    else -> "$hour:00 AM"
}

fun formatHourRangeEnd(hour: Int): String = formatHourClock(hour + 1)

private fun formatTaskDueBadge(epochDay: Long?): Pair<String, Boolean>? {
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

private data class SelectedBlockSpan(
    val primaryBlock: WeeklyBlockEntity,
    val category: CategoryEntity,
    val date: LocalDate,
    val startHour: Int,
    val endHourInclusive: Int,
    val combinedNote: String
)

@OptIn(ExperimentalLayoutApi::class, ExperimentalFoundationApi::class)
@Composable
fun WeekTabContent(
    taskCategories: List<CategoryEntity>,
    weeklyBlocks: List<WeeklyBlockEntity>,
    plannedWeeks: Set<Long>,
    tasks: List<TaskEntity>,
    onSetBlock: (weekStart: Long, dayOfWeek: Int, hour: Int, categoryId: Long) -> Unit,
    onClearBlock: (weekStart: Long, dayOfWeek: Int, hour: Int) -> Unit,
    onUpdateBlockNote: (WeeklyBlockEntity, String) -> Unit,
    onCopyPreviousWeek: (weekStart: Long) -> Unit,
    onClearWeek: (weekStart: Long) -> Unit,
    onConfirmWeek: (weekStart: Long) -> Unit,
    onToggleTask: (TaskEntity) -> Unit,
    onSaveTask: (TaskEntity) -> Unit,
    onEditTask: (TaskEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    val workCats = remember(taskCategories) { taskCategories.filter { !it.shoppingMode } }
    val catMap = remember(workCats) { workCats.associateBy { it.id } }

    val today = remember { LocalDate.now() }
    val nowTime = remember { LocalTime.now() }
    val defaultMonday = remember(today) { targetWeekMonday(today) }
    var displayedMonday by remember(defaultMonday) { mutableStateOf(defaultMonday) }

    val weekStartEpoch = displayedMonday.toEpochDay()
    val prevWeekEpoch = displayedMonday.minusWeeks(1).toEpochDay()
    val sundayGateActive = isSundayPlanningNeeded(plannedWeeks, today) &&
        displayedMonday.isEqual(defaultMonday)

    val weekBlocks = remember(weeklyBlocks, weekStartEpoch) {
        weeklyBlocks.filter { it.weekStartEpochDay == weekStartEpoch }
    }
    val blockMap = remember(weekBlocks) {
        weekBlocks.associateBy { it.dayOfWeek to it.hour }
    }
    val prevWeekHasBlocks = remember(weeklyBlocks, prevWeekEpoch) {
        weeklyBlocks.any { it.weekStartEpochDay == prevWeekEpoch }
    }

    val isPastWeekWithBlocks = displayedMonday.isBefore(defaultMonday) && weekBlocks.isNotEmpty()
    val isLockedSchedule = plannedWeeks.contains(weekStartEpoch) || isPastWeekWithBlocks
    var manualEditMode by remember(weekStartEpoch) { mutableStateOf(false) }
    val isEditMode = sundayGateActive || !isLockedSchedule || manualEditMode

    // Selected paintbrush: categoryId or null = Eraser
    var selectedBrushCatId by remember(workCats) { mutableStateOf(workCats.firstOrNull()?.id) }
    var editingNoteBlock by remember { mutableStateOf<WeeklyBlockEntity?>(null) }
    var focusedSpan by remember { mutableStateOf<SelectedBlockSpan?>(null) }
    var confirmClearDialog by remember { mutableStateOf(false) }

    val scheduledHoursByCatId = remember(weekBlocks) {
        weekBlocks.groupingBy { it.categoryId }.eachCount()
    }

    val dateRangeLabel = remember(displayedMonday) {
        val sat = displayedMonday.plusDays(5)
        val fmt = DateTimeFormatter.ofPattern("MMM d")
        "${displayedMonday.format(fmt)} – ${sat.format(fmt)}"
    }
    val weekSubtitle = remember(displayedMonday, defaultMonday, today, isEditMode) {
        val base = when {
            displayedMonday.isEqual(defaultMonday) && today.dayOfWeek == DayOfWeek.SUNDAY -> "Upcoming Week"
            displayedMonday.isEqual(defaultMonday) -> "This Week"
            displayedMonday.isEqual(defaultMonday.plusWeeks(1)) -> "Next Week"
            displayedMonday.isEqual(defaultMonday.minusWeeks(1)) -> "Last Week"
            else -> displayedMonday.year.toString()
        }
        if (isEditMode && !sundayGateActive) "$base · Editing" else base
    }

    fun buildSpanForCell(day: Int, hour: Int): SelectedBlockSpan? {
        val tapped = blockMap[day to hour] ?: return null
        val cat = catMap[tapped.categoryId] ?: return null
        var startH = hour
        while (startH > 8 && blockMap[day to (startH - 1)]?.categoryId == tapped.categoryId) {
            startH--
        }
        var endH = hour
        while (endH < 16 && blockMap[day to (endH + 1)]?.categoryId == tapped.categoryId) {
            endH++
        }
        val topBlock = blockMap[day to startH] ?: tapped
        val notesInSpan = (startH..endH)
            .mapNotNull { h -> blockMap[day to h]?.note?.takeIf { it.isNotBlank() } }
            .distinct()
            .joinToString(" · ")
        return SelectedBlockSpan(
            primaryBlock = topBlock,
            category = cat,
            date = displayedMonday.plusDays((day - 1).toLong()),
            startHour = startH,
            endHourInclusive = endH,
            combinedNote = notesInSpan
        )
    }

    if (focusedSpan != null) {
        val span = focusedSpan!!
        BlockFocusSheet(
            span = span,
            tasks = tasks,
            onDismiss = { focusedSpan = null },
            onSaveNote = { newNote ->
                // Save note on top block of the contiguous span so it displays cleanly on the grid
                for (h in (span.startHour + 1)..span.endHourInclusive) {
                    val inner = blockMap[span.primaryBlock.dayOfWeek to h]
                    if (inner != null && inner.note.isNotBlank()) {
                        onUpdateBlockNote(inner, "")
                    }
                }
                onUpdateBlockNote(span.primaryBlock, newNote)
                focusedSpan = span.copy(
                    primaryBlock = span.primaryBlock.copy(note = newNote.trim()),
                    combinedNote = newNote.trim()
                )
            },
            onToggleTask = onToggleTask,
            onQuickAddTask = { title ->
                onSaveTask(
                    TaskEntity(
                        title = title,
                        categoryId = span.category.id,
                        dueDateEpochDay = span.date.toEpochDay()
                    )
                )
            },
            onOpenTaskEditor = { task ->
                focusedSpan = null
                onEditTask(task)
            }
        )
    }

    if (editingNoteBlock != null) {
        val blk = editingNoteBlock!!
        val catName = catMap[blk.categoryId]?.name ?: "Block"
        var noteText by remember(blk) { mutableStateOf(blk.note) }
        AlertDialog(
            onDismissRequest = { editingNoteBlock = null },
            containerColor = colors.bgSurface,
            title = {
                Text(
                    "$catName · ${formatHourShort(blk.hour)}",
                    color = colors.textPrimary,
                    fontWeight = FontWeight.Bold,
                    fontSize = 16.sp
                )
            },
            text = {
                OutlinedTextField(
                    value = noteText,
                    onValueChange = { noteText = it },
                    placeholder = { Text("Optional focus note (e.g. Fence repair)…") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    onUpdateBlockNote(blk, noteText)
                    editingNoteBlock = null
                }) {
                    Text("Save", color = colors.accentWeek, fontWeight = FontWeight.Bold)
                }
            },
            dismissButton = {
                Row {
                    TextButton(onClick = {
                        onClearBlock(blk.weekStartEpochDay, blk.dayOfWeek, blk.hour)
                        editingNoteBlock = null
                    }) {
                        Text("Erase", color = colors.danger)
                    }
                    TextButton(onClick = { editingNoteBlock = null }) {
                        Text("Cancel", color = colors.textSecondary)
                    }
                }
            }
        )
    }

    if (confirmClearDialog) {
        AlertDialog(
            onDismissRequest = { confirmClearDialog = false },
            containerColor = colors.bgSurface,
            title = { Text("Clear Week?", color = colors.textPrimary, fontWeight = FontWeight.Bold) },
            text = { Text("Remove all painted blocks for $dateRangeLabel?", color = colors.textSecondary) },
            confirmButton = {
                TextButton(onClick = {
                    confirmClearDialog = false
                    onClearWeek(weekStartEpoch)
                }) {
                    Text("Clear", color = colors.danger, fontWeight = FontWeight.Bold)
                }
            },
            dismissButton = {
                TextButton(onClick = { confirmClearDialog = false }) {
                    Text("Cancel", color = colors.textSecondary)
                }
            }
        )
    }

    val rowHeight = if (isEditMode) 44.dp else 56.dp

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp)
            .padding(top = 4.dp, bottom = 32.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        // Sunday Planning Gate Card
        if (sundayGateActive) {
            Surface(
                shape = RoundedCornerShape(16.dp),
                color = colors.accentWeek.copy(alpha = 0.13f),
                border = BorderStroke(1.2.dp, colors.accentWeek.copy(alpha = 0.55f)),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(14.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Icon(
                            Icons.Rounded.EventNote,
                            contentDescription = null,
                            tint = colors.accentWeek,
                            modifier = Modifier.size(19.dp)
                        )
                        Text(
                            "Plan Your Upcoming Week (Mon–Sat)",
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Bold,
                            color = colors.textPrimary
                        )
                    }
                    Text(
                        "Pick a category below and tap hours to block your week, or copy last week's schedule and tweak it.",
                        fontSize = 12.5.sp,
                        lineHeight = 18.sp,
                        color = colors.textSecondary
                    )
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        if (prevWeekHasBlocks) {
                            OutlinedButton(
                                onClick = { onCopyPreviousWeek(weekStartEpoch) },
                                shape = RoundedCornerShape(10.dp),
                                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp),
                                modifier = Modifier.weight(1f)
                            ) {
                                Text("Copy Last Week", fontSize = 12.5.sp, color = colors.accentWeek)
                            }
                        }
                        Button(
                            onClick = {
                                manualEditMode = false
                                onConfirmWeek(weekStartEpoch)
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = colors.accentWeek),
                            shape = RoundedCornerShape(10.dp),
                            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 6.dp),
                            modifier = Modifier.weight(1f)
                        ) {
                            Text("Confirm Week", fontSize = 12.5.sp, fontWeight = FontWeight.SemiBold)
                        }
                    }
                }
            }
        }

        // Week Switcher & Mode Header
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                if (!sundayGateActive) {
                    IconButton(
                        onClick = { displayedMonday = displayedMonday.minusWeeks(1) },
                        modifier = Modifier.size(32.dp)
                    ) {
                        Icon(Icons.Rounded.ChevronLeft, contentDescription = "Previous Week", tint = colors.textSecondary)
                    }
                }
                Column {
                    Text(
                        text = dateRangeLabel,
                        fontSize = if (isEditMode) 15.sp else 16.5.sp,
                        fontWeight = FontWeight.Bold,
                        color = colors.textPrimary
                    )
                    Text(
                        text = weekSubtitle,
                        fontSize = 11.5.sp,
                        color = colors.textMuted
                    )
                }
                if (!sundayGateActive) {
                    IconButton(
                        onClick = { displayedMonday = displayedMonday.plusWeeks(1) },
                        modifier = Modifier.size(32.dp)
                    ) {
                        Icon(Icons.Rounded.ChevronRight, contentDescription = "Next Week", tint = colors.textSecondary)
                    }
                }
            }

            Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                if (isEditMode) {
                    if (!sundayGateActive && prevWeekHasBlocks) {
                        Surface(
                            shape = CircleShape,
                            color = colors.bgSurface,
                            border = BorderStroke(1.dp, colors.border),
                            modifier = Modifier.clickable { onCopyPreviousWeek(weekStartEpoch) }
                        ) {
                            Text(
                                "Copy Prev",
                                fontSize = 11.5.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.accentWeek,
                                modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp)
                            )
                        }
                    }
                    if (weekBlocks.isNotEmpty()) {
                        Surface(
                            shape = CircleShape,
                            color = colors.bgSurface,
                            border = BorderStroke(1.dp, colors.border),
                            modifier = Modifier.clickable { confirmClearDialog = true }
                        ) {
                            Text(
                                "Clear",
                                fontSize = 11.5.sp,
                                fontWeight = FontWeight.Medium,
                                color = colors.textMuted,
                                modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp)
                            )
                        }
                    }
                    if (!sundayGateActive && (isLockedSchedule || weekBlocks.isNotEmpty())) {
                        Surface(
                            shape = CircleShape,
                            color = colors.accentWeek,
                            modifier = Modifier.clickable {
                                manualEditMode = false
                                if (!plannedWeeks.contains(weekStartEpoch)) {
                                    onConfirmWeek(weekStartEpoch)
                                }
                            }
                        ) {
                            Text(
                                "Done",
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold,
                                color = Color.White,
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 5.dp)
                            )
                        }
                    }
                } else {
                    Surface(
                        shape = CircleShape,
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border),
                        modifier = Modifier.clickable { manualEditMode = true }
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 11.dp, vertical = 5.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(4.dp)
                        ) {
                            Icon(
                                Icons.Rounded.Edit,
                                contentDescription = "Edit Schedule",
                                tint = colors.textSecondary,
                                modifier = Modifier.size(13.dp)
                            )
                            Text(
                                "Edit",
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = colors.textSecondary
                            )
                        }
                    }
                }
            }
        }

        // Category Paintbrush Bar (Only shown while setting / editing the week)
        if (isEditMode) {
            if (workCats.isEmpty()) {
                Surface(
                    shape = RoundedCornerShape(12.dp),
                    color = colors.bgSurface,
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        "Add a non-shopping Task category in Settings to paint weekly blocks.",
                        fontSize = 13.sp,
                        color = colors.textMuted,
                        modifier = Modifier.padding(14.dp)
                    )
                }
            } else {
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(7.dp),
                    verticalArrangement = Arrangement.spacedBy(7.dp)
                ) {
                    workCats.forEach { cat ->
                        val catColor = parseHexColor(cat.colorHex)
                        val selected = selectedBrushCatId == cat.id
                        val hrs = scheduledHoursByCatId[cat.id] ?: 0
                        val chipLabel = if (cat.weeklyTargetHours > 0) {
                            "${cat.name} · $hrs/${cat.weeklyTargetHours}h"
                        } else {
                            cat.name
                        }
                        Surface(
                            shape = CircleShape,
                            color = if (selected) catColor else colors.bgSurface,
                            border = BorderStroke(1.2.dp, if (selected) catColor else colors.border),
                            modifier = Modifier.clickable { selectedBrushCatId = cat.id }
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
                                        .background(if (selected) Color.White else catColor)
                                )
                                Text(
                                    text = chipLabel,
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.SemiBold,
                                    color = if (selected) Color.White else colors.textPrimary
                                )
                            }
                        }
                    }
                    // Eraser chip
                    val eraserSelected = selectedBrushCatId == null
                    Surface(
                        shape = CircleShape,
                        color = if (eraserSelected) colors.textSecondary else colors.bgSurface,
                        border = BorderStroke(1.2.dp, if (eraserSelected) colors.textSecondary else colors.border),
                        modifier = Modifier.clickable { selectedBrushCatId = null }
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(4.dp)
                        ) {
                            Icon(
                                Icons.Rounded.Backspace,
                                contentDescription = "Eraser",
                                tint = if (eraserSelected) Color.White else colors.textSecondary,
                                modifier = Modifier.size(13.dp)
                            )
                            Text(
                                "Erase",
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Medium,
                                color = if (eraserSelected) Color.White else colors.textSecondary
                            )
                        }
                    }
                }
            }
        }

        // 6-Day (Mon–Sat) x 9-Hour (8 AM–5 PM) Calendar Grid
        Surface(
            shape = RoundedCornerShape(18.dp),
            color = colors.bgSurface,
            border = BorderStroke(1.dp, colors.border),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(
                    top = if (isEditMode) 10.dp else 12.dp,
                    bottom = if (isEditMode) 10.dp else 12.dp,
                    start = 6.dp,
                    end = 8.dp
                )
            ) {
                val dayLabels = listOf("Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
                Row(
                    modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Spacer(Modifier.width(34.dp))
                    dayLabels.forEachIndexed { idx, name ->
                        val colDate = displayedMonday.plusDays(idx.toLong())
                        val isTodayCol = colDate.isEqual(today)
                        Column(
                            modifier = Modifier.weight(1f),
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Text(
                                text = name,
                                fontSize = if (isEditMode) 11.sp else 12.sp,
                                fontWeight = if (isTodayCol) FontWeight.Bold else FontWeight.SemiBold,
                                color = if (isTodayCol) colors.accentWeek else colors.textSecondary
                            )
                            Text(
                                text = colDate.dayOfMonth.toString(),
                                fontSize = if (isEditMode) 10.5.sp else 11.sp,
                                fontWeight = if (isTodayCol) FontWeight.Bold else FontWeight.Normal,
                                color = if (isTodayCol) colors.accentWeek else colors.textMuted
                            )
                        }
                    }
                }

                // Hour rows: 8 AM .. 4 PM (ending at 5 PM)
                for (hour in 8..16) {
                    Row(
                        modifier = Modifier.fillMaxWidth().height(rowHeight),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = formatHourShort(hour),
                            fontSize = if (isEditMode) 10.5.sp else 11.sp,
                            color = colors.textMuted,
                            textAlign = TextAlign.End,
                            modifier = Modifier.width(34.dp).padding(end = 6.dp)
                        )
                        for (day in 1..6) {
                            val block = blockMap[day to hour]
                            val prevBlock = blockMap[day to (hour - 1)]
                            val nextBlock = blockMap[day to (hour + 1)]
                            val cat = block?.let { catMap[it.categoryId] }
                            val sameAbove = block != null && prevBlock?.categoryId == block.categoryId
                            val sameBelow = block != null && nextBlock?.categoryId == block.categoryId
                            val isNowCell = displayedMonday.plusDays((day - 1).toLong()).isEqual(today) &&
                                nowTime.hour == hour

                            val cornerRadius = if (isEditMode) 6.dp else 8.dp
                            val topCorner = if (sameAbove) 0.dp else cornerRadius
                            val bottomCorner = if (sameBelow) 0.dp else cornerRadius
                            val topPad = if (sameAbove) 0.dp else 1.5.dp
                            val bottomPad = if (sameBelow) 0.dp else 1.5.dp
                            val shape = RoundedCornerShape(
                                topStart = topCorner,
                                topEnd = topCorner,
                                bottomStart = bottomCorner,
                                bottomEnd = bottomCorner
                            )

                            val fillColor = when {
                                cat != null -> parseHexColor(cat.colorHex).copy(alpha = if (colors.isDark) 0.88f else 0.92f)
                                isNowCell -> colors.accentWeek.copy(alpha = 0.13f)
                                else -> colors.bgSurfaceAlt.copy(alpha = if (isEditMode) 0.55f else 0.35f)
                            }

                            Box(
                                modifier = Modifier
                                    .weight(1f)
                                    .fillMaxHeight()
                                    .padding(
                                        start = 1.5.dp,
                                        end = 1.5.dp,
                                        top = topPad,
                                        bottom = bottomPad
                                    )
                                    .clip(shape)
                                    .background(fillColor)
                                    .then(
                                        if (isNowCell) Modifier.border(1.8.dp, colors.textPrimary.copy(alpha = 0.78f), shape)
                                        else Modifier
                                    )
                                    .combinedClickable(
                                        onClick = {
                                            if (isEditMode) {
                                                val brush = selectedBrushCatId
                                                if (brush == null) {
                                                    if (block != null) onClearBlock(weekStartEpoch, day, hour)
                                                } else if (block?.categoryId == brush) {
                                                    onClearBlock(weekStartEpoch, day, hour)
                                                } else {
                                                    onSetBlock(weekStartEpoch, day, hour, brush)
                                                }
                                            } else if (block != null && cat != null) {
                                                focusedSpan = buildSpanForCell(day, hour)
                                            }
                                        },
                                        onLongClick = {
                                            if (isEditMode && block != null) {
                                                editingNoteBlock = block
                                            } else if (!isEditMode && block != null && cat != null) {
                                                focusedSpan = buildSpanForCell(day, hour)
                                            }
                                        }
                                    )
                                    .padding(
                                        horizontal = if (isEditMode) 3.dp else 4.dp,
                                        vertical = if (isEditMode) 2.dp else 3.dp
                                    ),
                                contentAlignment = Alignment.TopStart
                            ) {
                                if (block != null && cat != null && !sameAbove) {
                                    Column(verticalArrangement = Arrangement.spacedBy(1.dp)) {
                                        Text(
                                            text = cat.name,
                                            fontSize = if (isEditMode) 9.5.sp else 11.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = Color.White,
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                            lineHeight = if (isEditMode) 11.sp else 13.sp
                                        )
                                        if (block.note.isNotBlank()) {
                                            Text(
                                                text = block.note,
                                                fontSize = if (isEditMode) 8.5.sp else 9.5.sp,
                                                color = Color.White.copy(alpha = 0.90f),
                                                maxLines = if (isEditMode) 1 else 2,
                                                overflow = TextOverflow.Ellipsis,
                                                lineHeight = if (isEditMode) 10.sp else 11.5.sp
                                            )
                                        }
                                    }
                                } else if (block != null && block.note.isNotBlank() && sameAbove) {
                                    Text(
                                        text = block.note,
                                        fontSize = if (isEditMode) 8.5.sp else 9.5.sp,
                                        color = Color.White.copy(alpha = 0.90f),
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        lineHeight = if (isEditMode) 10.sp else 11.5.sp
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        // Weekly Hours & Target Summary
        val summaryItems = remember(workCats, scheduledHoursByCatId, isEditMode) {
            workCats.mapNotNull { cat ->
                val hrs = scheduledHoursByCatId[cat.id] ?: 0
                if (hrs > 0 || (cat.weeklyTargetHours > 0 && isEditMode) || cat.weeklyTargetHours > 0) {
                    cat to hrs
                } else null
            }.filter { (cat, hrs) ->
                hrs > 0 || cat.weeklyTargetHours > 0
            }
        }

        if (summaryItems.isNotEmpty()) {
            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(7.dp)
            ) {
                summaryItems.forEach { (cat, hrs) ->
                    val catColor = parseHexColor(cat.colorHex)
                    val target = cat.weeklyTargetHours
                    val targetMet = target > 0 && hrs >= target
                    val label = if (target > 0) {
                        "${cat.name} · $hrs / ${target}h"
                    } else {
                        "${cat.name} · ${hrs}h"
                    }
                    Surface(
                        shape = CircleShape,
                        color = if (targetMet) catColor.copy(alpha = 0.13f) else colors.bgSurface,
                        border = BorderStroke(1.dp, if (targetMet) catColor.copy(alpha = 0.55f) else colors.border)
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(8.dp)
                                    .clip(CircleShape)
                                    .background(catColor)
                            )
                            Text(
                                text = label,
                                fontSize = 12.sp,
                                fontWeight = if (targetMet) FontWeight.SemiBold else FontWeight.Medium,
                                color = if (targetMet) colors.textPrimary else colors.textSecondary
                            )
                            if (targetMet) {
                                Icon(
                                    Icons.Rounded.Check,
                                    contentDescription = "Target reached",
                                    tint = catColor,
                                    modifier = Modifier.size(13.dp)
                                )
                            }
                        }
                    }
                }
            }
        }

        if (isEditMode) {
            Text(
                text = "Tip: Tap cells to paint or erase · Long-press a block to add a note",
                fontSize = 11.5.sp,
                color = colors.textMuted,
                modifier = Modifier.padding(start = 4.dp)
            )
        }
    }
}

/* ============================================================================
   BLOCK FOCUS BOTTOM SHEET (WEEK <-> TASKS INTEGRATION A)
   ============================================================================ */

@OptIn(ExperimentalMaterial3Api::class)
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
    }

    ModalBottomSheet(
        onDismissRequest = {
            if (noteText.trim() != span.combinedNote.trim()) {
                onSaveNote(noteText)
            }
            onDismiss()
        },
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
            // Header
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Box(
                    modifier = Modifier
                        .size(14.dp)
                        .clip(CircleShape)
                        .background(catColor)
                )
                Column {
                    Text(
                        text = span.category.name,
                        fontSize = 19.sp,
                        fontWeight = FontWeight.Bold,
                        color = colors.textPrimary
                    )
                    Text(
                        text = "$dayFmt · $timeLabel",
                        fontSize = 12.5.sp,
                        color = colors.textSecondary
                    )
                }
            }

            // Focus Note field
            OutlinedTextField(
                value = noteText,
                onValueChange = { noteText = it },
                label = { Text("Block focus note") },
                placeholder = { Text("Optional focus for this block…") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
                keyboardActions = KeyboardActions(onDone = { onSaveNote(noteText) }),
                trailingIcon = {
                    if (noteText.trim() != span.combinedNote.trim()) {
                        TextButton(onClick = { onSaveNote(noteText) }) {
                            Text("Save", color = catColor, fontWeight = FontWeight.Bold, fontSize = 12.5.sp)
                        }
                    }
                },
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp)
            )

            HorizontalDivider(color = colors.border)

            // Open Tasks Header + Quick Add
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
                        openCategoryTasks.forEachIndexed { idx, task ->
                            val dueInfo = formatTaskDueBadge(task.dueDateEpochDay)
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clickable { onOpenTaskEditor(task) }
                                    .padding(horizontal = 14.dp, vertical = 12.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(11.dp)
                            ) {
                                Box(
                                    modifier = Modifier
                                        .size(22.dp)
                                        .clip(CircleShape)
                                        .border(1.8.dp, catColor, CircleShape)
                                        .clickable { onToggleTask(task) }
                                )
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(
                                        text = task.title,
                                        fontSize = (14 * scale).sp,
                                        fontWeight = FontWeight.Medium,
                                        color = colors.textPrimary,
                                        maxLines = 2,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    if (task.recurrence != RecurrenceRule.NONE) {
                                        Text(
                                            text = "↻ ${formatRecurrenceLabel(task.recurrence, task.recurrenceInterval)}",
                                            fontSize = (11 * scale).sp,
                                            color = colors.accentTasks
                                        )
                                    }
                                }
                                if (dueInfo != null) {
                                    Text(
                                        text = dueInfo.first,
                                        fontSize = (11.5 * scale).sp,
                                        fontWeight = if (dueInfo.second) FontWeight.SemiBold else FontWeight.Medium,
                                        color = if (dueInfo.second) colors.danger else colors.textMuted
                                    )
                                }
                            }
                            if (idx < openCategoryTasks.lastIndex) {
                                HorizontalDivider(color = colors.border)
                            }
                        }
                    }
                }
            }
        }
    }
}

/* ============================================================================
   FULL-SPECTRUM HSV COLOR PICKER & CATEGORY SETTINGS DIALOGS
   ============================================================================ */

private fun hexToHsv(hex: String): FloatArray {
    val hsv = FloatArray(3)
    val parsed = runCatching { android.graphics.Color.parseColor(hex) }
        .getOrDefault(android.graphics.Color.parseColor("#4F6D8A"))
    android.graphics.Color.colorToHSV(parsed, hsv)
    return hsv
}

private fun hsvToHex(h: Float, s: Float, v: Float): String {
    val c = android.graphics.Color.HSVToColor(
        floatArrayOf(h.coerceIn(0f, 360f), s.coerceIn(0f, 1f), v.coerceIn(0f, 1f))
    )
    return String.format("#%06X", 0xFFFFFF and c)
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun HsvColorPicker(
    colorHex: String,
    previewName: String,
    onColorChange: (String) -> Unit
) {
    val colors = LocalLocusColors.current
    val initialHsv = remember { hexToHsv(colorHex) }
    var hue by remember { mutableFloatStateOf(initialHsv[0]) }
    var sat by remember { mutableFloatStateOf(initialHsv[1]) }
    var bri by remember { mutableFloatStateOf(initialHsv[2]) }
    val latestOnColorChange by rememberUpdatedState(onColorChange)

    val activeColor = parseHexColor(colorHex)
    val pureHueColor = remember(hue) {
        Color(android.graphics.Color.HSVToColor(floatArrayOf(hue, 1f, 1f)))
    }
    val rainbowBrush = remember {
        Brush.horizontalGradient(
            listOf(
                Color(0xFFFF0000),
                Color(0xFFFFFF00),
                Color(0xFF00FF00),
                Color(0xFF00FFFF),
                Color(0xFF0000FF),
                Color(0xFFFF00FF),
                Color(0xFFFF0000)
            )
        )
    }

    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        // Live Block Contrast Preview
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Surface(
                shape = RoundedCornerShape(10.dp),
                color = activeColor,
                modifier = Modifier.weight(1f)
            ) {
                Text(
                    text = previewName.ifBlank { "Category Preview" },
                    color = Color.White,
                    fontWeight = FontWeight.Bold,
                    fontSize = 13.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp)
                )
            }
            Spacer(Modifier.width(10.dp))
            Text(
                text = colorHex.uppercase(),
                fontSize = 12.sp,
                fontWeight = FontWeight.SemiBold,
                color = colors.textMuted
            )
        }

        // 2D Saturation (X) x Brightness/Value (Y) Picker Square
        Canvas(
            modifier = Modifier
                .fillMaxWidth()
                .height(145.dp)
                .clip(RoundedCornerShape(12.dp))
                .border(1.dp, colors.border, RoundedCornerShape(12.dp))
                .pointerInput(Unit) {
                    detectTapGestures { offset ->
                        sat = (offset.x / size.width.toFloat()).coerceIn(0f, 1f)
                        bri = (1f - (offset.y / size.height.toFloat())).coerceIn(0f, 1f)
                        latestOnColorChange(hsvToHex(hue, sat, bri))
                    }
                }
                .pointerInput(Unit) {
                    detectDragGestures { change, _ ->
                        change.consume()
                        sat = (change.position.x / size.width.toFloat()).coerceIn(0f, 1f)
                        bri = (1f - (change.position.y / size.height.toFloat())).coerceIn(0f, 1f)
                        latestOnColorChange(hsvToHex(hue, sat, bri))
                    }
                }
        ) {
            drawRect(brush = Brush.horizontalGradient(listOf(Color.White, pureHueColor)))
            drawRect(brush = Brush.verticalGradient(listOf(Color.Transparent, Color.Black)))
            val cx = sat * size.width
            val cy = (1f - bri) * size.height
            drawCircle(
                color = Color.Black.copy(alpha = 0.5f),
                radius = 9.5.dp.toPx(),
                center = Offset(cx, cy),
                style = Stroke(width = 3.dp.toPx())
            )
            drawCircle(
                color = Color.White,
                radius = 8.dp.toPx(),
                center = Offset(cx, cy),
                style = Stroke(width = 2.5.dp.toPx())
            )
        }

        // Rainbow Hue Slider Bar
        Canvas(
            modifier = Modifier
                .fillMaxWidth()
                .height(26.dp)
                .clip(CircleShape)
                .border(1.dp, colors.border, CircleShape)
                .pointerInput(Unit) {
                    detectTapGestures { offset ->
                        hue = ((offset.x / size.width.toFloat()).coerceIn(0f, 1f)) * 360f
                        latestOnColorChange(hsvToHex(hue, sat, bri))
                    }
                }
                .pointerInput(Unit) {
                    detectDragGestures { change, _ ->
                        change.consume()
                        hue = ((change.position.x / size.width.toFloat()).coerceIn(0f, 1f)) * 360f
                        latestOnColorChange(hsvToHex(hue, sat, bri))
                    }
                }
        ) {
            drawRect(brush = rainbowBrush)
            val hx = (hue / 360f).coerceIn(0f, 1f) * size.width
            val hy = size.height / 2f
            drawCircle(
                color = Color.Black.copy(alpha = 0.45f),
                radius = 10.dp.toPx(),
                center = Offset(hx, hy),
                style = Stroke(width = 3.dp.toPx())
            )
            drawCircle(
                color = Color.White,
                radius = 8.5.dp.toPx(),
                center = Offset(hx, hy),
                style = Stroke(width = 2.5.dp.toPx())
            )
        }

        // Quick-start Swatches
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(7.dp),
            verticalArrangement = Arrangement.spacedBy(7.dp)
        ) {
            CuratedPalette.forEach { (_, presetHex) ->
                val picked = colorHex.equals(presetHex, ignoreCase = true)
                Box(
                    modifier = Modifier
                        .size(22.dp)
                        .clip(CircleShape)
                        .background(parseHexColor(presetHex))
                        .border(
                            width = if (picked) 2.dp else 0.dp,
                            color = if (picked) colors.textPrimary else Color.Transparent,
                            shape = CircleShape
                        )
                        .clickable {
                            val hsv = hexToHsv(presetHex)
                            hue = hsv[0]
                            sat = hsv[1]
                            bri = hsv[2]
                            latestOnColorChange(presetHex)
                        }
                )
            }
        }
    }
}

@Composable
fun ColorPickerDialog(
    initialHex: String,
    previewName: String,
    onDismiss: () -> Unit,
    onConfirm: (String) -> Unit
) {
    val colors = LocalLocusColors.current
    var tempHex by remember(initialHex) { mutableStateOf(initialHex) }

    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        title = { Text("Pick Category Color", fontWeight = FontWeight.Bold, color = colors.textPrimary) },
        text = {
            Column(modifier = Modifier.verticalScroll(rememberScrollState())) {
                HsvColorPicker(
                    colorHex = tempHex,
                    previewName = previewName,
                    onColorChange = { tempHex = it }
                )
            }
        },
        confirmButton = {
            TextButton(onClick = { onConfirm(tempHex) }) {
                Text("Select", color = colors.accentTasks, fontWeight = FontWeight.Bold)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text("Cancel", color = colors.textSecondary)
            }
        }
    )
}

@Composable
fun TargetHoursStepper(
    hours: Int,
    accent: Color,
    onHoursChange: (Int) -> Unit
) {
    val colors = LocalLocusColors.current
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
            Column {
                Text(
                    text = "Weekly Target Hours",
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Medium,
                    color = colors.textPrimary
                )
                Text(
                    text = if (hours == 0) "Optional (none set)" else "Shown while setting week",
                    fontSize = 11.sp,
                    color = colors.textMuted
                )
            }
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Surface(
                    shape = CircleShape,
                    color = colors.bgSurface,
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier
                        .size(30.dp)
                        .clickable { if (hours > 0) onHoursChange(hours - 1) }
                ) {
                    Box(contentAlignment = Alignment.Center) {
                        Text("−", fontWeight = FontWeight.Bold, fontSize = 15.sp, color = colors.textPrimary)
                    }
                }
                Text(
                    text = if (hours == 0) "Off" else "${hours}h",
                    fontSize = 13.5.sp,
                    fontWeight = FontWeight.Bold,
                    color = if (hours == 0) colors.textMuted else accent,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.widthIn(min = 34.dp)
                )
                Surface(
                    shape = CircleShape,
                    color = colors.bgSurface,
                    border = BorderStroke(1.dp, colors.border),
                    modifier = Modifier
                        .size(30.dp)
                        .clickable { if (hours < 54) onHoursChange(hours + 1) }
                ) {
                    Box(contentAlignment = Alignment.Center) {
                        Text("+", fontWeight = FontWeight.Bold, fontSize = 15.sp, color = colors.textPrimary)
                    }
                }
            }
        }
    }
}

@Composable
fun EditCategoryDialog(
    category: CategoryEntity,
    onDismiss: () -> Unit,
    onSave: (CategoryEntity) -> Unit
) {
    val colors = LocalLocusColors.current
    var name by remember(category) { mutableStateOf(category.name) }
    var colorHex by remember(category) { mutableStateOf(category.colorHex) }
    var shoppingMode by remember(category) { mutableStateOf(category.shoppingMode) }
    var targetHours by remember(category) { mutableIntStateOf(category.weeklyTargetHours) }
    val accent = colors.accentFor(category.module)

    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        title = { Text("Edit Category", fontWeight = FontWeight.Bold, color = colors.textPrimary) },
        text = {
            Column(
                modifier = Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                OutlinedTextField(
                    value = name,
                    onValueChange = { name = it },
                    label = { Text("Name") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                )

                Text("Color", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                HsvColorPicker(
                    colorHex = colorHex,
                    previewName = name.ifBlank { category.name },
                    onColorChange = { colorHex = it }
                )

                if (category.module == AppModule.TASKS) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Shopping List Mode", fontSize = 13.5.sp, color = colors.textPrimary)
                        LocusSwitch(
                            checked = shoppingMode,
                            onCheckedChange = { shoppingMode = it },
                            accent = colors.accentTasks
                        )
                    }
                    if (!shoppingMode) {
                        TargetHoursStepper(
                            hours = targetHours,
                            accent = colors.accentWeek,
                            onHoursChange = { targetHours = it }
                        )
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                if (name.isNotBlank()) {
                    val isShop = if (category.module == AppModule.TASKS) shoppingMode else false
                    onSave(
                        category.copy(
                            name = name.trim(),
                            colorHex = colorHex,
                            shoppingMode = isShop,
                            weeklyTargetHours = if (category.module == AppModule.TASKS && !isShop) targetHours else 0
                        )
                    )
                }
            }) {
                Text("Save", color = accent, fontWeight = FontWeight.Bold)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text("Cancel", color = colors.textSecondary)
            }
        }
    )
}
"""


def main() -> None:
    print("Applying Locus v0.4.1 updates...")

    # 1. Replace WeekScreen.kt with upgraded Locked View, Block Focus Sheet, Target Hours & HSV Color Picker
    week_path = ROOT / "app/src/main/java/com/locus/app/ui/WeekScreen.kt"
    week_path.parent.mkdir(parents=True, exist_ok=True)
    week_path.write_text(WEEK_SCREEN_KT, encoding="utf-8")
    print("  ✓ app/src/main/java/com/locus/app/ui/WeekScreen.kt")

    # 2. Bump version in app/build.gradle.kts
    replace_once(
        "app/build.gradle.kts",
        """        versionCode = 13
        versionName = "0.4.0\"""",
        """        versionCode = 14
        versionName = "0.4.1\""""
    )
    print("  ✓ app/build.gradle.kts (v0.4.1)")

    # 3. Update LocusDatabase.kt (CategoryEntity.weeklyTargetHours + MIGRATION_4_5 + version = 5)
    replace_once(
        "app/src/main/java/com/locus/app/data/local/LocusDatabase.kt",
        """@Entity(tableName = "categories")
data class CategoryEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val module: AppModule,
    val name: String,
    val colorHex: String,
    val shoppingMode: Boolean = false,
    val sortOrder: Int = 0
)""",
        """@Entity(tableName = "categories")
data class CategoryEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val module: AppModule,
    val name: String,
    val colorHex: String,
    val shoppingMode: Boolean = false,
    val sortOrder: Int = 0,
    val weeklyTargetHours: Int = 0
)"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/data/local/LocusDatabase.kt",
        """        WeeklyBlockEntity::class,
        PlannedWeekEntity::class
    ],
    version = 4,
    exportSchema = false""",
        """        WeeklyBlockEntity::class,
        PlannedWeekEntity::class
    ],
    version = 5,
    exportSchema = false"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/data/local/LocusDatabase.kt",
        """                db.execSQL(
                    "CREATE TABLE IF NOT EXISTS planned_weeks (" +
                        "weekStartEpochDay INTEGER NOT NULL PRIMARY KEY, " +
                        "confirmedAt INTEGER NOT NULL)"
                )
            }
        }

        fun getInstance(context: Context): LocusDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    LocusDatabase::class.java,
                    "locus.db"
                )
                    .addMigrations(MIGRATION_1_2, MIGRATION_2_3, MIGRATION_3_4)""",
        """                db.execSQL(
                    "CREATE TABLE IF NOT EXISTS planned_weeks (" +
                        "weekStartEpochDay INTEGER NOT NULL PRIMARY KEY, " +
                        "confirmedAt INTEGER NOT NULL)"
                )
            }
        }

        private val MIGRATION_4_5 = object : Migration(4, 5) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE categories ADD COLUMN weeklyTargetHours INTEGER NOT NULL DEFAULT 0")
            }
        }

        fun getInstance(context: Context): LocusDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    LocusDatabase::class.java,
                    "locus.db"
                )
                    .addMigrations(MIGRATION_1_2, MIGRATION_2_3, MIGRATION_3_4, MIGRATION_4_5)"""
    )
    print("  ✓ LocusDatabase.kt (v5 migration + weeklyTargetHours)")

    # 4. Update BackupManager.kt (persist weeklyTargetHours on categories & clean up any duplicate line)
    bm_path = ROOT / "app/src/main/java/com/locus/app/data/backup/BackupManager.kt"
    bm_text = bm_path.read_text(encoding="utf-8")
    bm_text = bm_text.replace(
        '                put("weeklyTargetHours", c.weeklyTargetHours)\n                put("weeklyTargetHours", c.weeklyTargetHours)',
        '                put("weeklyTargetHours", c.weeklyTargetHours)'
    )
    bm_text = bm_text.replace(
        '                        weeklyTargetHours = obj.optInt("weeklyTargetHours", 0),\n                        weeklyTargetHours = obj.optInt("weeklyTargetHours", 0)',
        '                        weeklyTargetHours = obj.optInt("weeklyTargetHours", 0)'
    )
    bm_path.write_text(bm_text, encoding="utf-8")

    replace_once(
        "app/src/main/java/com/locus/app/data/backup/BackupManager.kt",
        """                put("colorHex", c.colorHex)
                put("shoppingMode", c.shoppingMode)
                put("sortOrder", c.sortOrder)""",
        """                put("colorHex", c.colorHex)
                put("shoppingMode", c.shoppingMode)
                put("sortOrder", c.sortOrder)
                put("weeklyTargetHours", c.weeklyTargetHours)"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/data/backup/BackupManager.kt",
        """                        colorHex = obj.optString("colorHex", "#5A7D6C"),
                        shoppingMode = obj.optBoolean("shoppingMode", false),
                        sortOrder = obj.optInt("sortOrder", i)""",
        """                        colorHex = obj.optString("colorHex", "#5A7D6C"),
                        shoppingMode = obj.optBoolean("shoppingMode", false),
                        sortOrder = obj.optInt("sortOrder", i),
                        weeklyTargetHours = obj.optInt("weeklyTargetHours", 0)"""
    )
    print("  ✓ BackupManager.kt (weeklyTargetHours backup & restore)")

    # 5. Update LocusViewModel.kt (accept weeklyTargetHours in addCategory)
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusViewModel.kt",
        r"""    // ---- Categories ----
    fun addCategory(module: AppModule, name: String, colorHex: String, shoppingMode: Boolean) = viewModelScope.launch {
        val existing = allCategories.value.filter { it.module == module }
        val nextOrder = (existing.maxOfOrNull { it.sortOrder } ?: -1) + 1
        db.categoryDao().insert(
            CategoryEntity(
                module = module,
                name = name.trim(),
                colorHex = colorHex,
                shoppingMode = if (module == AppModule.TASKS) shoppingMode else false,
                sortOrder = nextOrder
            )
        )
        refreshWidgets()
        showToast("Added \"${name.trim()}\"")
    }""",
        r"""    // ---- Categories ----
    fun addCategory(
        module: AppModule,
        name: String,
        colorHex: String,
        shoppingMode: Boolean,
        weeklyTargetHours: Int = 0
    ) = viewModelScope.launch {
        val existing = allCategories.value.filter { it.module == module }
        val nextOrder = (existing.maxOfOrNull { it.sortOrder } ?: -1) + 1
        val isShopping = if (module == AppModule.TASKS) shoppingMode else false
        val targetHrs = if (module == AppModule.TASKS && !isShopping) weeklyTargetHours.coerceIn(0, 54) else 0
        db.categoryDao().insert(
            CategoryEntity(
                module = module,
                name = name.trim(),
                colorHex = colorHex,
                shoppingMode = isShopping,
                sortOrder = nextOrder,
                weeklyTargetHours = targetHrs
            )
        )
        refreshWidgets()
        showToast("Added \"${name.trim()}\"")
    }"""
    )
    print("  ✓ LocusViewModel.kt (category target hours)")

    # 6. Update LocusApp.kt (wire tasks into WeekTabContent + full HSV Color Picker & Target Hours in Settings)
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                        NavTab.WEEK -> WeekTabContent(
                            taskCategories = taskCats,
                            weeklyBlocks = weeklyBlocks,
                            plannedWeeks = plannedWeeks,
                            onSetBlock = viewModel::setWeeklyBlock,
                            onClearBlock = viewModel::clearWeeklyBlock,
                            onUpdateBlockNote = viewModel::updateWeeklyBlockNote,
                            onCopyPreviousWeek = viewModel::copyPreviousWeek,
                            onClearWeek = viewModel::clearWeekBlocks,
                            onConfirmWeek = viewModel::confirmWeekPlanned
                        )""",
        """                        NavTab.WEEK -> WeekTabContent(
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
                        )"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    onAddCategory: (AppModule, String, String, Boolean) -> Unit,""",
        """    onAddCategory: (AppModule, String, String, Boolean, Int) -> Unit,"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    var newCatName by remember { mutableStateOf("") }
    var newCatColor by remember { mutableStateOf(CuratedPalette.first().second) }
    var newCatShopping by remember { mutableStateOf(false) }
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
    }""",
        """    var newCatName by remember { mutableStateOf("") }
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
    }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                                Row(
                                    modifier = Modifier
                                        .weight(1f)
                                        .clickable { editingCategory = cat },
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                                ) {
                                    Box(modifier = Modifier.size(12.dp).clip(CircleShape).background(parseHexColor(cat.colorHex)))
                                    Text(cat.name, fontSize = 14.sp, color = colors.textPrimary)
                                    Icon(
                                        Icons.Rounded.Edit,
                                        contentDescription = "Edit Category",
                                        tint = colors.textMuted,
                                        modifier = Modifier.size(14.dp)
                                    )
                                }""",
        """                                Row(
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
                                }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                        FlowRow(
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                            verticalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            CuratedPalette.forEach { (_, hex) ->
                                val picked = newCatColor == hex
                                Box(
                                    modifier = Modifier
                                        .size(26.dp)
                                        .clip(CircleShape)
                                        .background(parseHexColor(hex))
                                        .border(
                                            width = if (picked) 2.5.dp else 0.dp,
                                            color = if (picked) colors.textPrimary else Color.Transparent,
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
                                Text("Shopping List Mode", fontSize = 13.5.sp, color = colors.textPrimary)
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
                            },""",
        """                        Surface(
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
                            },"""
    )
    print("  ✓ LocusApp.kt (Block Focus sheet wiring + full Color Picker & Target Hours in Settings)")
    print("\nAll v0.4.1 updates applied cleanly!")


if __name__ == "__main__":
    main()