package com.locus.app.ui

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
