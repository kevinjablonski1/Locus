package com.locus.app.ui

import android.app.Application
import android.content.Intent
import android.media.MediaPlayer
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.locus.app.audio.WhisperEngine
import com.locus.app.data.backup.BackupManager
import com.locus.app.data.local.*
import com.locus.app.data.preferences.FontScaleOption
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.widgets.refreshAllLocusWidgets
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.time.LocalDate

enum class UndoAction { NONE, TASK, IDEA_TRASH, COMMONPLACE_TRASH }

data class ToastEvent(
    val message: String,
    val undoAction: UndoAction = UndoAction.NONE,
    val id: Long = System.nanoTime()
)

class LocusViewModel(application: Application) : AndroidViewModel(application) {
    private val appContext = application.applicationContext
    private val db = LocusDatabase.getInstance(appContext)
    private val prefs = LocusPreferences(appContext)

    val userPrefs: StateFlow<UserPrefs> = prefs.userPrefs
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), UserPrefs())

    val allCategories: StateFlow<List<CategoryEntity>> = db.categoryDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val tasks: StateFlow<List<TaskEntity>> = db.taskDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val ideas: StateFlow<List<IdeaEntity>> = db.ideaDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val commonplace: StateFlow<List<CommonplaceEntryWithTags>> = db.commonplaceDao().observeAllWithTags()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val weeklyBlocks: StateFlow<List<WeeklyBlockEntity>> = db.weeklyBlockDao().observeAllBlocks()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val plannedWeeks: StateFlow<Set<Long>> = db.weeklyBlockDao().observePlannedWeeks()
        .map { list -> list.map { it.weekStartEpochDay }.toSet() }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptySet())

    private val _playingIdeaId = MutableStateFlow<Long?>(null)
    val playingIdeaId: StateFlow<Long?> = _playingIdeaId.asStateFlow()

    private val _whisperReady = MutableStateFlow(WhisperEngine.isModelReady(appContext))
    val whisperReady: StateFlow<Boolean> = _whisperReady.asStateFlow()

    private val _whisperProgress = MutableStateFlow<Float?>(null)
    val whisperProgress: StateFlow<Float?> = _whisperProgress.asStateFlow()

    private val _whisperStatus = MutableStateFlow("")
    val whisperStatus: StateFlow<String> = _whisperStatus.asStateFlow()

    private val _toastEvent = MutableStateFlow<ToastEvent?>(null)
    val toastEvent: StateFlow<ToastEvent?> = _toastEvent.asStateFlow()

    private val _isSyncing = MutableStateFlow(false)
    val isSyncing: StateFlow<Boolean> = _isSyncing.asStateFlow()

    private var lastToggledTaskSnapshot: TaskEntity? = null
    private var lastTrashedIdeaSnapshot: IdeaEntity? = null
    private var lastTrashedCommonplaceSnapshot: CommonplaceEntryEntity? = null
    private var mediaPlayer: MediaPlayer? = null

    fun clearToast() {
        _toastEvent.value = null
    }

    private fun showToast(msg: String, undoAction: UndoAction = UndoAction.NONE) {
        _toastEvent.value = ToastEvent(message = msg, undoAction = undoAction)
    }

    private fun refreshWidgets() {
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
    }

    // ---- Preferences ----
    fun setDarkMode(enabled: Boolean) = viewModelScope.launch {
        prefs.setDarkMode(enabled)
        refreshWidgets()
    }

    fun setFontScale(option: FontScaleOption) = viewModelScope.launch {
        prefs.setFontScale(option)
    }

    fun cycleFontScale() = viewModelScope.launch {
        val next = userPrefs.value.fontScale.next()
        prefs.setFontScale(next)
        showToast("Text size: ${next.fullLabel}")
    }

    // ---- Categories ----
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
    }

    fun updateCategory(cat: CategoryEntity) = viewModelScope.launch {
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
    }

    fun moveCategory(cat: CategoryEntity, delta: Int) = viewModelScope.launch {
        val list = allCategories.value.filter { it.module == cat.module }.toMutableList()
        val idx = list.indexOfFirst { it.id == cat.id }
        val targetIdx = idx + delta
        if (idx == -1 || targetIdx !in list.indices) return@launch
        val moved = list.removeAt(idx)
        list.add(targetIdx, moved)
        list.forEachIndexed { order, item ->
            db.categoryDao().update(item.copy(sortOrder = order))
        }
        refreshWidgets()
    }

    fun deleteCategory(cat: CategoryEntity) = viewModelScope.launch {
        db.categoryDao().delete(cat)
        refreshWidgets()
    }

    // ---- Tasks ----
    fun saveTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().upsert(task.copy(title = task.title.trim(), notes = task.notes.trim()))
        refreshWidgets()
    }

    fun toggleTask(task: TaskEntity) = viewModelScope.launch {
        val checkingOff = !task.completed
        if (checkingOff) {
            lastToggledTaskSnapshot = task
        } else {
            lastToggledTaskSnapshot = null
        }
        db.taskDao().toggleTaskCompletion(task)
        refreshWidgets()
        if (checkingOff) {
            val msg = if (task.recurrence != RecurrenceRule.NONE) {
                "Recurring task advanced"
            } else {
                "Task completed"
            }
            showToast(msg, undoAction = UndoAction.TASK)
        } else {
            showToast("Task restored")
        }
    }

    fun performUndo(action: UndoAction) = viewModelScope.launch {
        when (action) {
            UndoAction.TASK -> {
                val prev = lastToggledTaskSnapshot ?: return@launch
                lastToggledTaskSnapshot = null
                db.taskDao().upsert(prev)
                refreshWidgets()
                showToast("Task restored")
            }
            UndoAction.IDEA_TRASH -> {
                val prev = lastTrashedIdeaSnapshot ?: return@launch
                lastTrashedIdeaSnapshot = null
                db.ideaDao().upsert(prev.copy(deletedAt = null))
                showToast("Idea restored")
            }
            UndoAction.COMMONPLACE_TRASH -> {
                val prev = lastTrashedCommonplaceSnapshot ?: return@launch
                lastTrashedCommonplaceSnapshot = null
                db.commonplaceDao().upsertEntry(prev.copy(deletedAt = null))
                refreshWidgets()
                showToast("Passage restored")
            }
            UndoAction.NONE -> Unit
        }
    }

    fun clearPendingUndo(action: UndoAction) {
        when (action) {
            UndoAction.TASK -> lastToggledTaskSnapshot = null
            UndoAction.IDEA_TRASH -> lastTrashedIdeaSnapshot = null
            UndoAction.COMMONPLACE_TRASH -> lastTrashedCommonplaceSnapshot = null
            UndoAction.NONE -> Unit
        }
    }

    fun deleteTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().delete(task)
        refreshWidgets()
    }

    fun uncheckCompleted(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().uncheckCompleted(categoryId)
        refreshWidgets()
        showToast("Items unchecked for next trip")
    }

    fun clearCompleted(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().clearCompleted(categoryId)
        refreshWidgets()
        showToast("Completed items cleared")
    }

    // ---- Ideas & Voice Memos ----
    fun saveIdea(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().upsert(idea.copy(text = idea.text.trim()))
    }

    fun trashIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (_playingIdeaId.value == idea.id) stopAudio()
        lastTrashedIdeaSnapshot = idea
        db.ideaDao().upsert(idea.copy(deletedAt = System.currentTimeMillis()))
        showToast("Idea moved to Trash", undoAction = UndoAction.IDEA_TRASH)
    }

    fun restoreIdeaFromTrash(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().upsert(idea.copy(deletedAt = null))
        showToast("Idea restored")
    }

    fun permanentlyDeleteIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (_playingIdeaId.value == idea.id) stopAudio()
        idea.audioFilePath?.let { File(appContext.filesDir, it).delete() }
        db.ideaDao().delete(idea)
        showToast("Idea permanently deleted")
    }

    fun toggleArchiveIdea(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().upsert(idea.copy(archived = !idea.archived))
        showToast(if (!idea.archived) "Idea archived" else "Idea restored")
    }

    fun promoteIdeaToTask(idea: IdeaEntity) = viewModelScope.launch {
        val firstTaskCat = allCategories.value.firstOrNull { it.module == AppModule.TASKS }?.id
        val firstLine = idea.text.lines().firstOrNull()?.take(80)?.ifBlank { "New Task" } ?: "New Task"
        db.taskDao().upsert(
            TaskEntity(
                title = firstLine,
                categoryId = firstTaskCat,
                dueDateEpochDay = LocalDate.now().toEpochDay(),
                notes = idea.text
            )
        )
        refreshWidgets()
        showToast("Promoted to Tasks")
    }

    fun saveVoiceIdea(relativePath: String, durationSec: Int, categoryId: Long?, quickNote: String) = viewModelScope.launch {
        val ready = WhisperEngine.isModelReady(appContext)
        val initialText = when {
            quickNote.isNotBlank() -> quickNote.trim()
            ready -> "Transcribing voice memo offline…"
            else -> "Voice memo (${durationSec}s) — install Whisper in Settings to transcribe offline."
        }
        val status = if (ready) TranscriptionStatus.PENDING else TranscriptionStatus.NONE
        val id = db.ideaDao().upsert(
            IdeaEntity(
                text = initialText,
                categoryId = categoryId,
                audioFilePath = relativePath,
                audioDurationSec = durationSec,
                transcriptionStatus = status
            )
        )
        if (ready) {
            transcribeIdeaById(id, relativePath, quickNote.trim())
        } else {
            showToast("Voice memo saved")
        }
    }

    fun transcribeIdea(idea: IdeaEntity) = viewModelScope.launch {
        val path = idea.audioFilePath ?: return@launch
        db.ideaDao().upsert(idea.copy(transcriptionStatus = TranscriptionStatus.PENDING))
        transcribeIdeaById(idea.id, path, "")
    }

    private fun transcribeIdeaById(ideaId: Long, relativePath: String, prefixNote: String) = viewModelScope.launch {
        val result = WhisperEngine.transcribeWav(appContext, relativePath)
        val current = db.ideaDao().getAllSnapshot().find { it.id == ideaId } ?: return@launch
        result.onSuccess { transcript ->
            val combined = when {
                transcript.isBlank() -> current.text
                prefixNote.isNotBlank() -> "$prefixNote\n\n$transcript"
                else -> transcript
            }
            db.ideaDao().upsert(current.copy(text = combined, transcriptionStatus = TranscriptionStatus.DONE))
            showToast("Offline transcription complete")
        }.onFailure { err ->
            db.ideaDao().upsert(current.copy(transcriptionStatus = TranscriptionStatus.FAILED))
            showToast("Transcription failed: ${err.message ?: "unknown error"}")
        }
    }

    fun togglePlayIdeaAudio(idea: IdeaEntity) {
        val path = idea.audioFilePath ?: return
        if (_playingIdeaId.value == idea.id) {
            stopAudio()
            return
        }
        stopAudio()
        val file = File(appContext.filesDir, path)
        if (!file.exists()) {
            showToast("Audio file not found")
            return
        }
        runCatching {
            val mp = MediaPlayer().apply {
                setDataSource(file.absolutePath)
                prepare()
                setOnCompletionListener { stopAudio() }
                start()
            }
            mediaPlayer = mp
            _playingIdeaId.value = idea.id
        }.onFailure {
            showToast("Could not play audio")
        }
    }

    fun rewindPlaying10s() {
        mediaPlayer?.let { mp ->
            runCatching { mp.seekTo((mp.currentPosition - 10_000).coerceAtLeast(0)) }
        }
    }

    fun deleteIdeaAudio(idea: IdeaEntity) = viewModelScope.launch {
        if (_playingIdeaId.value == idea.id) stopAudio()
        idea.audioFilePath?.let { File(appContext.filesDir, it).delete() }
        db.ideaDao().upsert(idea.copy(audioFilePath = null, audioDurationSec = null, transcriptionStatus = TranscriptionStatus.NONE))
        showToast("Audio deleted, text kept")
    }

    private fun stopAudio() {
        runCatching {
            mediaPlayer?.stop()
            mediaPlayer?.release()
        }
        mediaPlayer = null
        _playingIdeaId.value = null
    }

    // ---- Whisper Model ----
    fun downloadWhisperModel() = viewModelScope.launch {
        if (_whisperProgress.value != null) return@launch
        _whisperProgress.value = 0.01f
        val res = WhisperEngine.downloadModel(appContext) { prog, status ->
            _whisperProgress.value = prog
            _whisperStatus.value = status
        }
        _whisperProgress.value = null
        _whisperReady.value = WhisperEngine.isModelReady(appContext)
        res.onSuccess {
            showToast("Whisper small.en installed")
        }.onFailure { err ->
            _whisperStatus.value = "Download failed: ${err.message}"
            showToast("Whisper download failed")
        }
    }

    fun deleteWhisperModel() = viewModelScope.launch {
        withContext(Dispatchers.IO) { WhisperEngine.deleteModel(appContext) }
        _whisperReady.value = false
        _whisperStatus.value = ""
        showToast("Whisper model removed")
    }

    // ---- Commonplace ----
    fun saveCommonplace(entry: CommonplaceEntryEntity, tagIds: List<Long>) = viewModelScope.launch {
        db.commonplaceDao().saveEntryWithTags(
            entry.copy(
                author = entry.author.trim().ifBlank { "Unknown" },
                source = entry.source.trim(),
                marginalia = entry.marginalia.trim()
            ),
            tagIds
        )
        refreshWidgets()
    }

    fun trashCommonplace(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        lastTrashedCommonplaceSnapshot = entry
        db.commonplaceDao().upsertEntry(entry.copy(deletedAt = System.currentTimeMillis()))
        refreshWidgets()
        showToast("Passage moved to Trash", undoAction = UndoAction.COMMONPLACE_TRASH)
    }

    fun restoreCommonplaceFromTrash(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        db.commonplaceDao().upsertEntry(entry.copy(deletedAt = null))
        refreshWidgets()
        showToast("Passage restored")
    }

    fun permanentlyDeleteCommonplace(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        db.commonplaceDao().deleteEntry(entry)
        refreshWidgets()
        showToast("Passage permanently deleted")
    }

    fun emptyTrash() = viewModelScope.launch {
        val trashedIdeas = ideas.value.filter { it.deletedAt != null }
        trashedIdeas.forEach { idea ->
            if (_playingIdeaId.value == idea.id) stopAudio()
            idea.audioFilePath?.let { File(appContext.filesDir, it).delete() }
            db.ideaDao().delete(idea)
        }
        val trashedCp = commonplace.value.filter { it.entry.deletedAt != null }
        trashedCp.forEach { db.commonplaceDao().deleteEntry(it.entry) }
        refreshWidgets()
        showToast("Trash emptied")
    }

    // ---- Backups & Restore ----
    fun setBackupFolder(uri: Uri?) = viewModelScope.launch {
        if (uri == null) return@launch
        runCatching {
            appContext.contentResolver.takePersistableUriPermission(
                uri,
                Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
            )
        }
        prefs.setBackupFolderUri(uri.toString())
        showToast("Auto-backup folder saved")
    }

    fun setWeeklyAutoBackup(enabled: Boolean) = viewModelScope.launch {
        prefs.setWeeklyAutoBackup(enabled)
        BackupManager.syncWeeklySchedule(appContext, enabled)
        showToast(if (enabled) "Weekly auto-backup enabled" else "Weekly auto-backup paused")
    }

    fun backupToFolderNow() = viewModelScope.launch {
        val uriStr = userPrefs.value.backupFolderUri ?: return@launch
        val ok = BackupManager.writeBackupToFolder(appContext, Uri.parse(uriStr), db)
        if (ok) {
            prefs.setLastBackupEpochMs(System.currentTimeMillis())
            showToast("Backed up JSON & Markdown")
        } else {
            showToast("Backup failed — re-select folder")
        }
    }

    fun exportJsonToUri(uri: Uri?) = viewModelScope.launch {
        if (uri == null) return@launch
        val json = BackupManager.buildJsonBackup(db)
        withContext(Dispatchers.IO) {
            appContext.contentResolver.openOutputStream(uri)?.use { it.write(json.toByteArray()) }
        }
        prefs.setLastBackupEpochMs(System.currentTimeMillis())
        showToast("Exported locus-backup.json")
    }

    fun exportMarkdownToUri(uri: Uri?) = viewModelScope.launch {
        if (uri == null) return@launch
        val md = BackupManager.buildMarkdownExport(db)
        withContext(Dispatchers.IO) {
            appContext.contentResolver.openOutputStream(uri)?.use { it.write(md.toByteArray()) }
        }
        prefs.setLastBackupEpochMs(System.currentTimeMillis())
        showToast("Exported locus-export.md")
    }

    fun restoreJsonFromUri(uri: Uri?) = viewModelScope.launch {
        if (uri == null) return@launch
        val res = runCatching {
            val text = withContext(Dispatchers.IO) {
                appContext.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() } ?: ""
            }
            BackupManager.restoreFromJson(db, text)
        }
        res.onSuccess { count ->
            refreshWidgets()
            showToast("Restored $count items")
        }.onFailure {
            showToast("Could not restore backup file")
        }
    }

    override fun onCleared() {
        super.onCleared()
        stopAudio()
    }
}
