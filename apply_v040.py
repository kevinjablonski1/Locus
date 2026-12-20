#!/usr/bin/env python3
"""
Locus v0.4.0 Incremental Patcher
Applies:
  1. New Week tab (Mon–Sat, 8 AM–5 PM, 1-hour tap-to-paint blocks, Copy Last Week, optional block notes)
  2. Sunday in-app reminder banner + Week tab Sunday planning gate
  3. Room DB migration v3 -> v4 (weekly_blocks + planned_weeks) & JSON backup/restore support
  4. Expanded 16-color high-distinction earthy palette + in-place category editing (no task data loss)
  5. Live "Now: [Category]" focus pill on Tasks during scheduled Mon–Sat 8–5 blocks
"""

from pathlib import Path
import sys

ROOT = Path.cwd()


def replace_once(rel_path: str, old: str, new: str) -> None:
    p = ROOT / rel_path
    if not p.exists():
        sys.exit(f"ERROR: Missing expected file: {rel_path}")
    text = p.read_text(encoding="utf-8")
    if old not in text:
        if new in text:
            print(f"  · already patched in {rel_path}")
            return
        sys.exit(f"ERROR: Could not find expected block in {rel_path}:\n{old[:180]}...")
    p.write_text(text.replace(old, new, 1), encoding="utf-8")


WEEK_SCREEN_KT = r"""package com.locus.app.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.CategoryEntity
import com.locus.app.data.local.WeeklyBlockEntity
import com.locus.app.ui.theme.CuratedPalette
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

fun formatHourRangeEnd(hour: Int): String {
    val end = hour + 1
    return when {
        end == 12 -> "12:00 PM"
        end > 12 -> "${end - 12}:00 PM"
        else -> "$end:00 AM"
    }
}

@OptIn(ExperimentalLayoutApi::class, ExperimentalFoundationApi::class)
@Composable
fun WeekTabContent(
    taskCategories: List<CategoryEntity>,
    weeklyBlocks: List<WeeklyBlockEntity>,
    plannedWeeks: Set<Long>,
    onSetBlock: (weekStart: Long, dayOfWeek: Int, hour: Int, categoryId: Long) -> Unit,
    onClearBlock: (weekStart: Long, dayOfWeek: Int, hour: Int) -> Unit,
    onUpdateBlockNote: (WeeklyBlockEntity, String) -> Unit,
    onCopyPreviousWeek: (weekStart: Long) -> Unit,
    onClearWeek: (weekStart: Long) -> Unit,
    onConfirmWeek: (weekStart: Long) -> Unit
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

    // Selected paintbrush: categoryId or null = Eraser
    var selectedBrushCatId by remember(workCats) { mutableStateOf(workCats.firstOrNull()?.id) }
    var editingNoteBlock by remember { mutableStateOf<WeeklyBlockEntity?>(null) }
    var confirmClearDialog by remember { mutableStateOf(false) }

    val weekBlocks = remember(weeklyBlocks, weekStartEpoch) {
        weeklyBlocks.filter { it.weekStartEpochDay == weekStartEpoch }
    }
    val blockMap = remember(weekBlocks) {
        weekBlocks.associateBy { it.dayOfWeek to it.hour }
    }
    val prevWeekHasBlocks = remember(weeklyBlocks, prevWeekEpoch) {
        weeklyBlocks.any { it.weekStartEpochDay == prevWeekEpoch }
    }

    val dateRangeLabel = remember(displayedMonday) {
        val sat = displayedMonday.plusDays(5)
        val fmt = DateTimeFormatter.ofPattern("MMM d")
        "${displayedMonday.format(fmt)} – ${sat.format(fmt)}"
    }
    val weekSubtitle = remember(displayedMonday, defaultMonday, today) {
        when {
            displayedMonday.isEqual(defaultMonday) && today.dayOfWeek == DayOfWeek.SUNDAY -> "Upcoming Week"
            displayedMonday.isEqual(defaultMonday) -> "This Week"
            displayedMonday.isEqual(defaultMonday.plusWeeks(1)) -> "Next Week"
            displayedMonday.isEqual(defaultMonday.minusWeeks(1)) -> "Last Week"
            else -> displayedMonday.year.toString()
        }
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
                        "Pick a category below and tap hours to block your week, or start from last week's schedule and tweak it.",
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
                            onClick = { onConfirmWeek(weekStartEpoch) },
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

        // Week Switcher Header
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
                        fontSize = 15.sp,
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
            }
        }

        // Category Paintbrush Bar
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
                                text = cat.name,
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

        // 6-Day (Mon–Sat) x 9-Hour (8 AM–5 PM) Calendar Grid
        Surface(
            shape = RoundedCornerShape(16.dp),
            color = colors.bgSurface,
            border = BorderStroke(1.dp, colors.border),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(modifier = Modifier.padding(top = 10.dp, bottom = 10.dp, start = 6.dp, end = 8.dp)) {
                // Day headers
                val dayLabels = listOf("Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
                Row(
                    modifier = Modifier.fillMaxWidth().padding(bottom = 6.dp),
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
                                fontSize = 11.sp,
                                fontWeight = if (isTodayCol) FontWeight.Bold else FontWeight.SemiBold,
                                color = if (isTodayCol) colors.accentWeek else colors.textSecondary
                            )
                            Text(
                                text = colDate.dayOfMonth.toString(),
                                fontSize = 10.5.sp,
                                fontWeight = if (isTodayCol) FontWeight.Bold else FontWeight.Normal,
                                color = if (isTodayCol) colors.accentWeek else colors.textMuted
                            )
                        }
                    }
                }

                // Hour rows: 8 AM .. 4 PM (ending at 5 PM)
                for (hour in 8..16) {
                    Row(
                        modifier = Modifier.fillMaxWidth().height(42.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = formatHourShort(hour),
                            fontSize = 10.5.sp,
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

                            val topCorner = if (sameAbove) 0.dp else 6.dp
                            val bottomCorner = if (sameBelow) 0.dp else 6.dp
                            val topPad = if (sameAbove) 0.dp else 1.5.dp
                            val bottomPad = if (sameBelow) 0.dp else 1.5.dp
                            val shape = RoundedCornerShape(
                                topStart = topCorner,
                                topEnd = topCorner,
                                bottomStart = bottomCorner,
                                bottomEnd = bottomCorner
                            )

                            val fillColor = when {
                                cat != null -> parseHexColor(cat.colorHex).copy(alpha = if (colors.isDark) 0.85f else 0.90f)
                                isNowCell -> colors.accentWeek.copy(alpha = 0.12f)
                                else -> colors.bgSurfaceAlt.copy(alpha = 0.55f)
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
                                        if (isNowCell) Modifier.border(1.5.dp, colors.textPrimary.copy(alpha = 0.7f), shape)
                                        else Modifier
                                    )
                                    .combinedClickable(
                                        onClick = {
                                            val brush = selectedBrushCatId
                                            if (brush == null) {
                                                if (block != null) onClearBlock(weekStartEpoch, day, hour)
                                            } else if (block?.categoryId == brush) {
                                                onClearBlock(weekStartEpoch, day, hour)
                                            } else {
                                                onSetBlock(weekStartEpoch, day, hour, brush)
                                            }
                                        },
                                        onLongClick = {
                                            if (block != null) {
                                                editingNoteBlock = block
                                            }
                                        }
                                    )
                                    .padding(horizontal = 3.dp, vertical = 2.dp),
                                contentAlignment = Alignment.TopStart
                            ) {
                                if (block != null && cat != null && !sameAbove) {
                                    Column {
                                        Text(
                                            text = cat.name,
                                            fontSize = 9.5.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = Color.White,
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                            lineHeight = 11.sp
                                        )
                                        if (block.note.isNotBlank()) {
                                            Text(
                                                text = block.note,
                                                fontSize = 8.5.sp,
                                                color = Color.White.copy(alpha = 0.88f),
                                                maxLines = 1,
                                                overflow = TextOverflow.Ellipsis,
                                                lineHeight = 10.sp
                                            )
                                        }
                                    }
                                } else if (block != null && block.note.isNotBlank() && sameAbove) {
                                    Text(
                                        text = block.note,
                                        fontSize = 8.5.sp,
                                        color = Color.White.copy(alpha = 0.88f),
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        lineHeight = 10.sp
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        // Weekly Hours Summary
        val hoursByCat = remember(weekBlocks, catMap) {
            weekBlocks.groupingBy { it.categoryId }.eachCount()
                .entries
                .mapNotNull { (catId, hrs) -> catMap[catId]?.let { it to hrs } }
                .sortedByDescending { it.second }
        }
        if (hoursByCat.isNotEmpty()) {
            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                hoursByCat.forEach { (cat, hrs) ->
                    Surface(
                        shape = CircleShape,
                        color = colors.bgSurface,
                        border = BorderStroke(1.dp, colors.border)
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(5.dp)
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(7.dp)
                                    .clip(CircleShape)
                                    .background(parseHexColor(cat.colorHex))
                            )
                            Text(
                                "${cat.name} · ${hrs}h",
                                fontSize = 11.5.sp,
                                fontWeight = FontWeight.Medium,
                                color = colors.textSecondary
                            )
                        }
                    }
                }
            }
        }

        Text(
            text = "Tip: Tap cells to paint or erase · Long-press a block to add a note",
            fontSize = 11.5.sp,
            color = colors.textMuted,
            modifier = Modifier.padding(start = 4.dp)
        )
    }
}

@OptIn(ExperimentalLayoutApi::class)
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

    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = colors.bgSurface,
        title = { Text("Edit Category", fontWeight = FontWeight.Bold, color = colors.textPrimary) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                OutlinedTextField(
                    value = name,
                    onValueChange = { name = it },
                    label = { Text("Name") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                )
                Text("Color", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = colors.textSecondary)
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    CuratedPalette.forEach { (_, hex) ->
                        val picked = colorHex.equals(hex, ignoreCase = true)
                        Box(
                            modifier = Modifier
                                .size(28.dp)
                                .clip(CircleShape)
                                .background(parseHexColor(hex))
                                .border(
                                    width = if (picked) 2.5.dp else 0.dp,
                                    color = if (picked) colors.textPrimary else Color.Transparent,
                                    shape = CircleShape
                                )
                                .clickable { colorHex = hex }
                        )
                    }
                }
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
                }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                if (name.isNotBlank()) {
                    onSave(
                        category.copy(
                            name = name.trim(),
                            colorHex = colorHex,
                            shoppingMode = if (category.module == AppModule.TASKS) shoppingMode else false
                        )
                    )
                }
            }) {
                Text("Save", color = colors.accentFor(category.module), fontWeight = FontWeight.Bold)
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
    print("Applying Locus v0.4.0 updates...")

    # 1. Write new WeekScreen.kt
    week_path = ROOT / "app/src/main/java/com/locus/app/ui/WeekScreen.kt"
    week_path.parent.mkdir(parents=True, exist_ok=True)
    week_path.write_text(WEEK_SCREEN_KT, encoding="utf-8")
    print("  ✓ app/src/main/java/com/locus/app/ui/WeekScreen.kt")

    # 2. Bump version in app/build.gradle.kts
    replace_once(
        "app/build.gradle.kts",
        """        versionCode = 12
        versionName = "0.3.8\"""",
        """        versionCode = 13
        versionName = "0.4.0\""""
    )
    print("  ✓ app/build.gradle.kts (v0.4.0)")

    # 3. Update LocusDatabase.kt (Entities, WeeklyBlockDao, Migration 3->4, version = 4)
    replace_once(
        "app/src/main/java/com/locus/app/data/local/LocusDatabase.kt",
        """@Dao
interface CategoryDao {""",
        """@Entity(
    tableName = "weekly_blocks",
    primaryKeys = ["weekStartEpochDay", "dayOfWeek", "hour"],
    foreignKeys = [
        ForeignKey(
            entity = CategoryEntity::class,
            parentColumns = ["id"],
            childColumns = ["categoryId"],
            onDelete = ForeignKey.CASCADE
        )
    ],
    indices = [Index("categoryId"), Index("weekStartEpochDay")]
)
data class WeeklyBlockEntity(
    val weekStartEpochDay: Long,
    val dayOfWeek: Int,
    val hour: Int,
    val categoryId: Long,
    val note: String = ""
)

@Entity(tableName = "planned_weeks")
data class PlannedWeekEntity(
    @PrimaryKey val weekStartEpochDay: Long,
    val confirmedAt: Long = System.currentTimeMillis()
)

@Dao
interface WeeklyBlockDao {
    @Query("SELECT * FROM weekly_blocks ORDER BY weekStartEpochDay ASC, dayOfWeek ASC, hour ASC")
    fun observeAllBlocks(): Flow<List<WeeklyBlockEntity>>

    @Query("SELECT * FROM weekly_blocks ORDER BY weekStartEpochDay ASC, dayOfWeek ASC, hour ASC")
    suspend fun getAllBlocksSnapshot(): List<WeeklyBlockEntity>

    @Query("SELECT * FROM weekly_blocks WHERE weekStartEpochDay = :weekStartEpochDay")
    suspend fun getBlocksForWeek(weekStartEpochDay: Long): List<WeeklyBlockEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertBlock(block: WeeklyBlockEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertBlocks(blocks: List<WeeklyBlockEntity>)

    @Query("DELETE FROM weekly_blocks WHERE weekStartEpochDay = :weekStartEpochDay AND dayOfWeek = :dayOfWeek AND hour = :hour")
    suspend fun deleteBlock(weekStartEpochDay: Long, dayOfWeek: Int, hour: Int)

    @Query("DELETE FROM weekly_blocks WHERE weekStartEpochDay = :weekStartEpochDay")
    suspend fun clearWeek(weekStartEpochDay: Long)

    @Query("SELECT * FROM planned_weeks")
    fun observePlannedWeeks(): Flow<List<PlannedWeekEntity>>

    @Query("SELECT * FROM planned_weeks")
    suspend fun getPlannedWeeksSnapshot(): List<PlannedWeekEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun markWeekPlanned(planned: PlannedWeekEntity)
}

@Dao
interface CategoryDao {"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/data/local/LocusDatabase.kt",
        """@Database(
    entities = [
        CategoryEntity::class,
        TaskEntity::class,
        IdeaEntity::class,
        CommonplaceEntryEntity::class,
        CommonplaceEntryTagCrossRef::class
    ],
    version = 3,
    exportSchema = false
)
@TypeConverters(LocusTypeConverters::class)
abstract class LocusDatabase : RoomDatabase() {
    abstract fun categoryDao(): CategoryDao
    abstract fun taskDao(): TaskDao
    abstract fun ideaDao(): IdeaDao
    abstract fun commonplaceDao(): CommonplaceDao""",
        """@Database(
    entities = [
        CategoryEntity::class,
        TaskEntity::class,
        IdeaEntity::class,
        CommonplaceEntryEntity::class,
        CommonplaceEntryTagCrossRef::class,
        WeeklyBlockEntity::class,
        PlannedWeekEntity::class
    ],
    version = 4,
    exportSchema = false
)
@TypeConverters(LocusTypeConverters::class)
abstract class LocusDatabase : RoomDatabase() {
    abstract fun categoryDao(): CategoryDao
    abstract fun taskDao(): TaskDao
    abstract fun ideaDao(): IdeaDao
    abstract fun commonplaceDao(): CommonplaceDao
    abstract fun weeklyBlockDao(): WeeklyBlockDao"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/data/local/LocusDatabase.kt",
        """        private val MIGRATION_2_3 = object : Migration(2, 3) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE ideas ADD COLUMN deletedAt INTEGER")
                db.execSQL("ALTER TABLE commonplace_entries ADD COLUMN deletedAt INTEGER")
            }
        }

        fun getInstance(context: Context): LocusDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    LocusDatabase::class.java,
                    "locus.db"
                )
                    .addMigrations(MIGRATION_1_2, MIGRATION_2_3)""",
        """        private val MIGRATION_2_3 = object : Migration(2, 3) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE ideas ADD COLUMN deletedAt INTEGER")
                db.execSQL("ALTER TABLE commonplace_entries ADD COLUMN deletedAt INTEGER")
            }
        }

        private val MIGRATION_3_4 = object : Migration(3, 4) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL(
                    "CREATE TABLE IF NOT EXISTS weekly_blocks (" +
                        "weekStartEpochDay INTEGER NOT NULL, " +
                        "dayOfWeek INTEGER NOT NULL, " +
                        "hour INTEGER NOT NULL, " +
                        "categoryId INTEGER NOT NULL, " +
                        "note TEXT NOT NULL, " +
                        "PRIMARY KEY(weekStartEpochDay, dayOfWeek, hour), " +
                        "FOREIGN KEY(categoryId) REFERENCES categories(id) ON DELETE CASCADE)"
                )
                db.execSQL("CREATE INDEX IF NOT EXISTS index_weekly_blocks_categoryId ON weekly_blocks(categoryId)")
                db.execSQL("CREATE INDEX IF NOT EXISTS index_weekly_blocks_weekStartEpochDay ON weekly_blocks(weekStartEpochDay)")
                db.execSQL(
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
                    .addMigrations(MIGRATION_1_2, MIGRATION_2_3, MIGRATION_3_4)"""
    )
    print("  ✓ LocusDatabase.kt (v4 migration + WeeklyBlockDao)")

    # 4. Update BackupManager.kt (include weeklyBlocks & plannedWeeks in JSON backup/restore)
    replace_once(
        "app/src/main/java/com/locus/app/data/backup/BackupManager.kt",
        """        val commonplace = db.commonplaceDao().getAllWithTagsSnapshot()

        val root = JSONObject()""",
        """        val commonplace = db.commonplaceDao().getAllWithTagsSnapshot()
        val weeklyBlocks = db.weeklyBlockDao().getAllBlocksSnapshot()
        val plannedWeeks = db.weeklyBlockDao().getPlannedWeeksSnapshot()

        val root = JSONObject()"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/data/backup/BackupManager.kt",
        """        root.put("commonplace", cpArr)

        root.toString(2)""",
        """        root.put("commonplace", cpArr)

        val wbArr = JSONArray()
        weeklyBlocks.forEach { b ->
            wbArr.put(JSONObject().apply {
                put("weekStartEpochDay", b.weekStartEpochDay)
                put("dayOfWeek", b.dayOfWeek)
                put("hour", b.hour)
                put("categoryId", b.categoryId)
                put("note", b.note)
            })
        }
        root.put("weeklyBlocks", wbArr)

        val pwArr = JSONArray()
        plannedWeeks.forEach { pw ->
            pwArr.put(JSONObject().apply {
                put("weekStartEpochDay", pw.weekStartEpochDay)
                put("confirmedAt", pw.confirmedAt)
            })
        }
        root.put("plannedWeeks", pwArr)

        root.toString(2)"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/data/backup/BackupManager.kt",
        """                restoredCount++
            }
        }
        restoredCount""",
        """                restoredCount++
            }

            val wbArr = root.optJSONArray("weeklyBlocks") ?: JSONArray()
            for (i in 0 until wbArr.length()) {
                val obj = wbArr.getJSONObject(i)
                val mappedCat = catIdMap[obj.getLong("categoryId")] ?: continue
                db.weeklyBlockDao().upsertBlock(
                    WeeklyBlockEntity(
                        weekStartEpochDay = obj.getLong("weekStartEpochDay"),
                        dayOfWeek = obj.getInt("dayOfWeek"),
                        hour = obj.getInt("hour"),
                        categoryId = mappedCat,
                        note = obj.optString("note", "")
                    )
                )
                restoredCount++
            }

            val pwArr = root.optJSONArray("plannedWeeks") ?: JSONArray()
            for (i in 0 until pwArr.length()) {
                val obj = pwArr.getJSONObject(i)
                db.weeklyBlockDao().markWeekPlanned(
                    PlannedWeekEntity(
                        weekStartEpochDay = obj.getLong("weekStartEpochDay"),
                        confirmedAt = obj.optLong("confirmedAt", System.currentTimeMillis())
                    )
                )
            }
        }
        restoredCount"""
    )
    print("  ✓ BackupManager.kt (weekly blocks backup & restore)")

    # 5. Update LocusTheme.kt (accentWeek + 16-color high-distinction earthy palette)
    replace_once(
        "app/src/main/java/com/locus/app/ui/theme/LocusTheme.kt",
        """    val accentTasks: Color,
    val accentIdeas: Color,
    val accentCommonplace: Color,""",
        """    val accentTasks: Color,
    val accentWeek: Color,
    val accentIdeas: Color,
    val accentCommonplace: Color,"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/theme/LocusTheme.kt",
        """    accentTasks = Color(0xFF5A7D6C),
    accentIdeas = Color(0xFFC88A36),""",
        """    accentTasks = Color(0xFF5A7D6C),
    accentWeek = Color(0xFF4F6D8A),
    accentIdeas = Color(0xFFC88A36),"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/theme/LocusTheme.kt",
        """    accentTasks = Color(0xFF6EA37D),
    accentIdeas = Color(0xFFD9A04C),""",
        """    accentTasks = Color(0xFF6EA37D),
    accentWeek = Color(0xFF7B9EC2),
    accentIdeas = Color(0xFFD9A04C),"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/theme/LocusTheme.kt",
        """val CuratedPalette = listOf(
    "Sage" to "#4A7C59",
    "Slate" to "#5A738E",
    "Ochre" to "#B87D2B",
    "Terracotta" to "#A85542",
    "Plum" to "#7C5873",
    "Olive" to "#6E7F4F",
    "Clay" to "#9E7462",
    "Charcoal" to "#575550"
)""",
        """val CuratedPalette = listOf(
    "Forest" to "#2E5E4E",
    "Sage" to "#5A8F69",
    "Olive" to "#7A8B3B",
    "Moss" to "#3D6B35",
    "Deep Teal" to "#2E7D82",
    "Slate" to "#527196",
    "Cobalt" to "#3B62A8",
    "Steel" to "#6D8A9E",
    "Plum" to "#7A5278",
    "Berry" to "#9E4768",
    "Crimson" to "#B84343",
    "Terracotta" to "#C46345",
    "Burnt Orange" to "#CC7A29",
    "Ochre" to "#C99A2E",
    "Warm Clay" to "#9C7158",
    "Charcoal" to "#575550"
)"""
    )
    print("  ✓ LocusTheme.kt (accentWeek + 16-color palette)")

    # 6. Update LocusViewModel.kt (weeklyBlocks & plannedWeeks state + actions)
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusViewModel.kt",
        """    val commonplace: StateFlow<List<CommonplaceEntryWithTags>> = db.commonplaceDao().observeAllWithTags()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())""",
        """    val commonplace: StateFlow<List<CommonplaceEntryWithTags>> = db.commonplaceDao().observeAllWithTags()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val weeklyBlocks: StateFlow<List<WeeklyBlockEntity>> = db.weeklyBlockDao().observeAllBlocks()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val plannedWeeks: StateFlow<Set<Long>> = db.weeklyBlockDao().observePlannedWeeks()
        .map { list -> list.map { it.weekStartEpochDay }.toSet() }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptySet())"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusViewModel.kt",
        """    fun updateCategory(cat: CategoryEntity) = viewModelScope.launch {
        db.categoryDao().update(cat)
        refreshWidgets()
    }""",
        """    fun updateCategory(cat: CategoryEntity) = viewModelScope.launch {
        db.categoryDao().update(cat)
        refreshWidgets()
    }

    // ---- Weekly Time Blocks ----
    fun setWeeklyBlock(weekStartEpochDay: Long, dayOfWeek: Int, hour: Int, categoryId: Long) = viewModelScope.launch {
        db.weeklyBlockDao().upsertBlock(
            WeeklyBlockEntity(
                weekStartEpochDay = weekStartEpochDay,
                dayOfWeek = dayOfWeek,
                hour = hour,
                categoryId = categoryId
            )
        )
    }

    fun clearWeeklyBlock(weekStartEpochDay: Long, dayOfWeek: Int, hour: Int) = viewModelScope.launch {
        db.weeklyBlockDao().deleteBlock(weekStartEpochDay, dayOfWeek, hour)
    }

    fun updateWeeklyBlockNote(block: WeeklyBlockEntity, note: String) = viewModelScope.launch {
        db.weeklyBlockDao().upsertBlock(block.copy(note = note.trim()))
    }

    fun copyPreviousWeek(targetWeekStartEpochDay: Long) = viewModelScope.launch {
        val prevBlocks = db.weeklyBlockDao().getBlocksForWeek(targetWeekStartEpochDay - 7L)
        if (prevBlocks.isEmpty()) {
            showToast("No blocks in previous week to copy")
            return@launch
        }
        db.weeklyBlockDao().clearWeek(targetWeekStartEpochDay)
        db.weeklyBlockDao().upsertBlocks(
            prevBlocks.map { it.copy(weekStartEpochDay = targetWeekStartEpochDay) }
        )
        showToast("Copied previous week's schedule")
    }

    fun clearWeekBlocks(weekStartEpochDay: Long) = viewModelScope.launch {
        db.weeklyBlockDao().clearWeek(weekStartEpochDay)
        showToast("Week cleared")
    }

    fun confirmWeekPlanned(weekStartEpochDay: Long) = viewModelScope.launch {
        db.weeklyBlockDao().markWeekPlanned(PlannedWeekEntity(weekStartEpochDay = weekStartEpochDay))
        showToast("Week schedule confirmed")
    }"""
    )
    print("  ✓ LocusViewModel.kt (weekly blocks & Sunday planning)")

    # 7. Update LocusApp.kt (4th Week tab, Sunday in-app reminder, Now Focus Pill, 16-color & in-place category edit)
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """import java.time.LocalDate""",
        """import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalTime"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """data class WidgetLaunchAction(""",
        """private enum class NavTab { TASKS, WEEK, IDEAS, COMMONPLACE }

data class WidgetLaunchAction("""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    val commonplace by viewModel.commonplace.collectAsStateWithLifecycle()""",
        """    val commonplace by viewModel.commonplace.collectAsStateWithLifecycle()
    val weeklyBlocks by viewModel.weeklyBlocks.collectAsStateWithLifecycle()
    val plannedWeeks by viewModel.plannedWeeks.collectAsStateWithLifecycle()"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    var currentTab by remember { mutableStateOf(AppModule.TASKS) }""",
        """    var currentTab by remember { mutableStateOf(NavTab.TASKS) }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """        when (action.type) {
            "VOICE" -> {
                currentTab = AppModule.IDEAS
                launchVoiceRecorder()
            }
            "TASKS" -> {
                currentTab = AppModule.TASKS
                selectedTaskCat = if (action.categoryId > 0L) action.categoryId else null
            }
            "NEW_TASK" -> {
                currentTab = AppModule.TASKS
                selectedTaskCat = if (action.categoryId > 0L) action.categoryId else null
                showNewTaskSheet = true
            }
            "COMMONPLACE" -> {
                currentTab = AppModule.COMMONPLACE
                if (action.commonplaceId > 0L) activeCpId = action.commonplaceId
            }
        }""",
        """        when (action.type) {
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
        }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """        val colors = LocalLocusColors.current
        val activeAccent = colors.accentFor(currentTab)

        val taskCats = remember(allCategories) { allCategories.filter { it.module == AppModule.TASKS } }
        val ideaCats = remember(allCategories) { allCategories.filter { it.module == AppModule.IDEAS } }
        val cpCats = remember(allCategories) { allCategories.filter { it.module == AppModule.COMMONPLACE } }

        val activeCats = when (currentTab) {
            AppModule.TASKS -> taskCats
            AppModule.IDEAS -> ideaCats
            AppModule.COMMONPLACE -> cpCats
        }
        val activeCatId = when (currentTab) {
            AppModule.TASKS -> selectedTaskCat
            AppModule.IDEAS -> selectedIdeaCat
            AppModule.COMMONPLACE -> selectedCpCat
        }""",
        """        val colors = LocalLocusColors.current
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
        }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                                Text(
                                    text = when (currentTab) {
                                        AppModule.TASKS -> "Tasks"
                                        AppModule.IDEAS -> "Ideas"
                                        AppModule.COMMONPLACE -> "Commonplace"
                                    },
                                    fontSize = 25.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = colors.textPrimary
                                )
                            }
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                if (currentTab == AppModule.COMMONPLACE && activeCommonplace.isNotEmpty()) {""",
        """                                Text(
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
                                if (currentTab == NavTab.COMMONPLACE && activeCommonplace.isNotEmpty()) {"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                        // Multi-row wrapped Category Filter Pills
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
                                        AppModule.TASKS -> selectedTaskCat = null
                                        AppModule.IDEAS -> selectedIdeaCat = null
                                        AppModule.COMMONPLACE -> selectedCpCat = null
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
                                            AppModule.TASKS -> selectedTaskCat = cat.id
                                            AppModule.IDEAS -> selectedIdeaCat = cat.id
                                            AppModule.COMMONPLACE -> selectedCpCat = cat.id
                                        }
                                    }
                                )
                            }
                        }""",
        """                        // Sunday In-App Reminder Banner (when on other tabs)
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
                        }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                floatingActionButton = {
                    when (currentTab) {
                        AppModule.TASKS -> {""",
        """                floatingActionButton = {
                    when (currentTab) {
                        NavTab.WEEK -> Unit
                        NavTab.TASKS -> {"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                        AppModule.IDEAS -> {""",
        """                        NavTab.IDEAS -> {"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                        AppModule.COMMONPLACE -> {""",
        """                        NavTab.COMMONPLACE -> {"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                bottomBar = {
                    NavigationBar(containerColor = colors.bgSurface, tonalElevation = 0.dp) {
                        val tabs = listOf(
                            Triple(AppModule.TASKS, "Tasks", Icons.Rounded.CheckCircleOutline),
                            Triple(AppModule.IDEAS, "Ideas", Icons.Rounded.Lightbulb),
                            Triple(AppModule.COMMONPLACE, "Commonplace", Icons.Rounded.MenuBook)
                        )
                        tabs.forEach { (mod, label, icon) ->
                            val selected = currentTab == mod
                            val modAccent = colors.accentFor(mod)
                            NavigationBarItem(
                                selected = selected,
                                onClick = {
                                    currentTab = mod
                                    cpFabMenuOpen = false
                                },
                                icon = { Icon(icon, contentDescription = label) },
                                label = { Text(label, fontSize = 11.5.sp, fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium) },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = modAccent,
                                    selectedTextColor = modAccent,
                                    indicatorColor = modAccent.copy(alpha = 0.14f),
                                    unselectedIconColor = colors.textSecondary,
                                    unselectedTextColor = colors.textSecondary
                                )
                            )
                        }
                    }
                }""",
        """                bottomBar = {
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
                }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                    when (currentTab) {
                        AppModule.TASKS -> TasksFeed(
                            tasks = tasks,
                            categories = taskCats,
                            selectedCatId = selectedTaskCat,
                            onToggleTask = viewModel::toggleTask,
                            onEditTask = { editingTask = it },
                            onUncheckCompleted = { viewModel.uncheckCompleted(selectedTaskCat) },
                            onClearCompleted = { viewModel.clearCompleted(selectedTaskCat) }
                        )
                        AppModule.IDEAS -> IdeasFeed(""",
        """                    val currentFocusBlock = remember(weeklyBlocks) {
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
                            onSetBlock = viewModel::setWeeklyBlock,
                            onClearBlock = viewModel::clearWeeklyBlock,
                            onUpdateBlockNote = viewModel::updateWeeklyBlockNote,
                            onCopyPreviousWeek = viewModel::copyPreviousWeek,
                            onClearWeek = viewModel::clearWeekBlocks,
                            onConfirmWeek = viewModel::confirmWeekPlanned
                        )
                        NavTab.IDEAS -> IdeasFeed("""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                        AppModule.COMMONPLACE -> CommonplaceFeed(""",
        """                        NavTab.COMMONPLACE -> CommonplaceFeed("""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                    onSaveToIdeas = { txt ->
                        pendingShareText = null
                        currentTab = AppModule.IDEAS
                        prefillIdeaText = txt
                        showNewIdeaSheet = true
                    },
                    onSaveToCommonplace = { txt ->
                        pendingShareText = null
                        currentTab = AppModule.COMMONPLACE
                        prefillCpText = txt
                        prefillCpPoem = false
                        showNewCpSheet = true
                    }""",
        """                    onSaveToIdeas = { txt ->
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
                    }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                    onSelectTask = { t ->
                        showSearch = false
                        currentTab = AppModule.TASKS
                        editingTask = t
                    },
                    onSelectIdea = { i ->
                        showSearch = false
                        currentTab = AppModule.IDEAS
                        activeIdeaId = i.id
                    },
                    onSelectCommonplace = { c ->
                        showSearch = false
                        currentTab = AppModule.COMMONPLACE
                        activeCpId = c.entry.id
                    }""",
        """                    onSelectTask = { t ->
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
                    }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                SettingsScreen(
                    userPrefs = userPrefs,
                    allCategories = allCategories,
                    initialModule = currentTab,""",
        """                SettingsScreen(
                    userPrefs = userPrefs,
                    allCategories = allCategories,
                    initialModule = when (currentTab) {
                        NavTab.IDEAS -> AppModule.IDEAS
                        NavTab.COMMONPLACE -> AppModule.COMMONPLACE
                        else -> AppModule.TASKS
                    },"""
    )

    # Add currentFocusBlock pill to TasksFeed
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """@Composable
private fun TasksFeed(
    tasks: List<TaskEntity>,
    categories: List<CategoryEntity>,
    selectedCatId: Long?,
    onToggleTask: (TaskEntity) -> Unit,
    onEditTask: (TaskEntity) -> Unit,
    onUncheckCompleted: () -> Unit,
    onClearCompleted: () -> Unit
) {""",
        """@Composable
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
) {"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """        if (isShopping) {""",
        """        val focusCat = currentFocusBlock?.let { catMap[it.categoryId] }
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

        if (isShopping) {"""
    )

    # Upgrade SettingsScreen: in-place category editor + wrapped 16-color palette
    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """@Composable
private fun SettingsScreen(""",
        """@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SettingsScreen("""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """    var newCatShopping by remember { mutableStateOf(false) }""",
        """    var newCatShopping by remember { mutableStateOf(false) }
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
    }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                                Box(modifier = Modifier.size(10.dp).clip(CircleShape).background(parseHexColor(cat.colorHex)))
                                Text(cat.name, modifier = Modifier.weight(1f), fontSize = 14.sp, color = colors.textPrimary)""",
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
                                }"""
    )

    replace_once(
        "app/src/main/java/com/locus/app/ui/LocusApp.kt",
        """                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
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
                        }""",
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
                        }"""
    )
    print("  ✓ LocusApp.kt (Week tab, Sunday reminder, Now focus pill & in-place category editing)")
    print("\nAll v0.4.0 updates applied cleanly!")


if __name__ == "__main__":
    main()