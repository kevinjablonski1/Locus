package com.locus.app.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.locus.app.data.local.*
import com.locus.app.data.preferences.FontScaleOption
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.media.VoiceMemoPlayer
import com.locus.app.media.WhisperEngine
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import java.io.File
import java.time.LocalDate

class LocusViewModel(application: Application) : AndroidViewModel(application) {

    private val db = LocusDatabase.getInstance(application)
    private val prefs = LocusPreferences(application)
    private val backupManager = com.locus.app.data.backup.BackupManager(application)
    private val player = VoiceMemoPlayer()
    private val whisper = WhisperEngine(application)

    val playingIdeaId: StateFlow<Long?> = player.playingIdeaId

    private val _whisperModelReady = MutableStateFlow(whisper.isModelReady())
    val whisperModelReady: StateFlow<Boolean> = _whisperModelReady.asStateFlow()

    private val _whisperDownloadProgress = MutableStateFlow<Float?>(null)
    val whisperDownloadProgress: StateFlow<Float?> = _whisperDownloadProgress.asStateFlow()

    private val _whisperDownloadStatus = MutableStateFlow("")
    val whisperDownloadStatus: StateFlow<String> = _whisperDownloadStatus.asStateFlow()

    val userPrefs: StateFlow<UserPrefs> = prefs.userPrefs
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), UserPrefs())

    val allCategories: StateFlow<List<CategoryEntity>> = db.categoryDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val tasks: StateFlow<List<TaskEntity>> = db.taskDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val ideas: StateFlow<List<IdeaEntity>> = db.ideaDao().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    val commonplaceEntries: StateFlow<List<CommonplaceEntryWithTags>> = db.commonplaceDao().observeAllWithTags()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    // --- Audio Playback ---
    fun toggleAudioPlayback(idea: IdeaEntity) {
        val path = idea.audioFilePath ?: return
        player.togglePlay(idea.id, path)
    }

    fun rewindAudio10s() = player.rewind10s()

    // --- On-Device Whisper Model Management ---
    fun downloadWhisperModel() {
        if (_whisperDownloadProgress.value != null) return
        viewModelScope.launch {
            _whisperDownloadProgress.value = 0f
            _whisperDownloadStatus.value = "Starting download…"
            try {
                whisper.downloadModel { progress, label ->
                    _whisperDownloadProgress.value = progress
                    _whisperDownloadStatus.value = label
                }
                _whisperModelReady.value = whisper.isModelReady()
                _whisperDownloadStatus.value = "Whisper small.en ready (100% offline)"
            } catch (e: Exception) {
                _whisperDownloadStatus.value = "Download failed: ${e.localizedMessage ?: "Check connection"}"
            } finally {
                _whisperDownloadProgress.value = null
            }
        }
    }

    fun deleteWhisperModel() {
        whisper.deleteModel()
        _whisperModelReady.value = false
        _whisperDownloadStatus.value = "Model removed"
    }

    override fun onCleared() {
        player.stop()
        whisper.release()
        super.onCleared()
    }

    // --- Preferences ---
    fun setDarkMode(enabled: Boolean) = viewModelScope.launch {
        prefs.setDarkMode(enabled)
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }
    fun setFontScale(option: FontScaleOption) = viewModelScope.launch { prefs.setFontScale(option) }
    fun cycleFontScale() = viewModelScope.launch { prefs.setFontScale(userPrefs.value.fontScale.next()) }

    fun setBackupFolder(uriString: String?) = viewModelScope.launch {
        prefs.setBackupFolderUri(uriString)
        backupManager.syncWeeklyAutoBackupSchedule(userPrefs.value.weeklyAutoBackup, uriString)
    }

    fun setWeeklyAutoBackup(enabled: Boolean) = viewModelScope.launch {
        prefs.setWeeklyAutoBackup(enabled)
        backupManager.syncWeeklyAutoBackupSchedule(enabled, userPrefs.value.backupFolderUri)
    }

    fun exportJsonToUri(uri: android.net.Uri, onDone: (String) -> Unit) = viewModelScope.launch {
        try {
            val json = backupManager.buildJsonBackup()
            backupManager.writeStringToUri(uri, json)
            prefs.setLastBackupEpochMs(System.currentTimeMillis())
            onDone("Exported locus-backup.json")
        } catch (e: Exception) {
            onDone("Export failed: ${e.localizedMessage ?: "error"}")
        }
    }

    fun exportMarkdownToUri(uri: android.net.Uri, onDone: (String) -> Unit) = viewModelScope.launch {
        try {
            val md = backupManager.buildMarkdownExport()
            backupManager.writeStringToUri(uri, md)
            prefs.setLastBackupEpochMs(System.currentTimeMillis())
            onDone("Exported locus-export.md")
        } catch (e: Exception) {
            onDone("Export failed: ${e.localizedMessage ?: "error"}")
        }
    }

    fun restoreJsonFromUri(uri: android.net.Uri, onDone: (String) -> Unit) = viewModelScope.launch {
        try {
            val text = backupManager.readStringFromUri(uri)
            val (tCount, iCount, cCount) = backupManager.restoreFromJson(text)
            onDone("Restored $tCount tasks, $iCount ideas, $cCount passages")
        } catch (e: Exception) {
            onDone("Restore failed: ${e.localizedMessage ?: "invalid JSON"}")
        }
    }

    fun runBackupNowToConfiguredFolder(onDone: (String) -> Unit) = viewModelScope.launch {
        val uriStr = userPrefs.value.backupFolderUri
        if (uriStr.isNullOrBlank()) {
            onDone("Choose a backup folder first")
            return@launch
        }
        try {
            val ok = backupManager.runFolderBackupNow(android.net.Uri.parse(uriStr))
            onDone(if (ok) "Saved JSON & Markdown backup" else "Folder not writable")
        } catch (e: Exception) {
            onDone("Backup failed: ${e.localizedMessage ?: "error"}")
        }
    }

    // --- Categories ---
    fun addCategory(module: AppModule, name: String, colorHex: String, shoppingMode: Boolean) = viewModelScope.launch {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) return@launch
        val count = allCategories.value.count { it.module == module }
        db.categoryDao().insert(
            CategoryEntity(
                module = module,
                name = trimmed,
                colorHex = colorHex,
                shoppingMode = if (module == AppModule.TASKS) shoppingMode else false,
                sortOrder = count
            )
        )
    }

    fun updateCategory(category: CategoryEntity) = viewModelScope.launch {
        db.categoryDao().update(category)
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }

    fun moveCategory(category: CategoryEntity, direction: Int) = viewModelScope.launch {
        val list = allCategories.value
            .filter { it.module == category.module }
            .toMutableList()
        val idx = list.indexOfFirst { it.id == category.id }
        val targetIdx = idx + direction
        if (idx == -1 || targetIdx !in list.indices) return@launch
        val moved = list.removeAt(idx)
        list.add(targetIdx, moved)
        list.forEachIndexed { index, item ->
            db.categoryDao().update(item.copy(sortOrder = index))
        }
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }

    fun deleteCategory(category: CategoryEntity) = viewModelScope.launch {
        val sameModuleCount = allCategories.value.count { it.module == category.module }
        if (sameModuleCount > 1) {
            db.categoryDao().delete(category)
            com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
        }
    }

    // --- Tasks ---
    fun saveTask(task: TaskEntity) = viewModelScope.launch {
        if (task.title.isBlank()) return@launch
        db.taskDao().upsert(task.copy(title = task.title.trim(), notes = task.notes.trim()))
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }

    fun toggleTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().toggleTaskCompletion(task)
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }

    fun deleteTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().delete(task)
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }

    fun uncheckCompletedTasks(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().uncheckCompleted(categoryId)
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }

    fun clearCompletedTasks(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().clearCompleted(categoryId)
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }

    // --- Ideas ---
    fun saveIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (idea.text.isBlank() && idea.audioFilePath.isNullOrBlank()) return@launch
        db.ideaDao().upsert(idea.copy(text = idea.text.trim()))
    }

    fun saveVoiceIdea(filePath: String, durationSec: Int, categoryId: Long?, noteText: String = "") = viewModelScope.launch {
        val manualNote = noteText.trim()
        val canTranscribe = whisper.isModelReady()
        val initialText = when {
            manualNote.isNotEmpty() -> manualNote
            canTranscribe -> "Transcribing voice memo…"
            else -> "Voice memo (${durationSec}s) — download Whisper in Settings to transcribe offline"
        }
        val initialStatus = if (canTranscribe) TranscriptionStatus.PENDING else TranscriptionStatus.NONE

        val insertedId = db.ideaDao().upsert(
            IdeaEntity(
                text = initialText,
                categoryId = categoryId,
                audioFilePath = filePath,
                audioDurationSec = durationSec,
                transcriptionStatus = initialStatus
            )
        )

        if (canTranscribe) {
            runWhisperForIdea(
                idea = IdeaEntity(
                    id = insertedId,
                    text = initialText,
                    categoryId = categoryId,
                    audioFilePath = filePath,
                    audioDurationSec = durationSec,
                    transcriptionStatus = TranscriptionStatus.PENDING
                ),
                prefixNote = manualNote
            )
        }
    }

    fun transcribeExistingIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (idea.audioFilePath.isNullOrBlank() || !whisper.isModelReady()) return@launch
        val pending = idea.copy(transcriptionStatus = TranscriptionStatus.PENDING)
        db.ideaDao().upsert(pending)
        runWhisperForIdea(pending, prefixNote = "")
    }

    private suspend fun runWhisperForIdea(idea: IdeaEntity, prefixNote: String) {
        val path = idea.audioFilePath ?: return
        try {
            val transcript = whisper.transcribeWav(path)
            val finalText = when {
                transcript.isBlank() && prefixNote.isNotBlank() -> prefixNote
                transcript.isBlank() -> "(No speech detected in recording)"
                prefixNote.isNotBlank() -> "$prefixNote\n\n$transcript"
                else -> transcript
            }
            db.ideaDao().upsert(
                idea.copy(
                    text = finalText,
                    transcriptionStatus = TranscriptionStatus.DONE
                )
            )
        } catch (e: Exception) {
            db.ideaDao().upsert(
                idea.copy(
                    text = if (prefixNote.isNotBlank()) prefixNote else "Transcription failed: ${e.localizedMessage ?: "error"}",
                    transcriptionStatus = TranscriptionStatus.FAILED
                )
            )
        }
    }

    fun deleteIdeaAudio(idea: IdeaEntity) = viewModelScope.launch {
        if (playingIdeaId.value == idea.id) player.stop()
        idea.audioFilePath?.let { runCatching { File(it).delete() } }
        db.ideaDao().upsert(idea.copy(audioFilePath = null, audioDurationSec = null))
    }

    fun toggleArchiveIdea(idea: IdeaEntity) = viewModelScope.launch {
        db.ideaDao().upsert(idea.copy(archived = !idea.archived))
    }

    fun deleteIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (playingIdeaId.value == idea.id) player.stop()
        idea.audioFilePath?.let { runCatching { File(it).delete() } }
        db.ideaDao().delete(idea)
    }

    fun promoteIdeaToTask(idea: IdeaEntity) = viewModelScope.launch {
        val defaultTaskCat = allCategories.value.firstOrNull { it.module == AppModule.TASKS }?.id
        val firstLine = idea.text.lines().firstOrNull()?.take(80)?.trim().orEmpty()
        if (firstLine.isNotEmpty()) {
            db.taskDao().upsert(
                TaskEntity(
                    title = firstLine,
                    categoryId = defaultTaskCat,
                    dueDateEpochDay = LocalDate.now().toEpochDay(),
                    notes = idea.text
                )
            )
        }
    }

    // --- Commonplace ---
    fun saveCommonplace(entry: CommonplaceEntryEntity, tagIds: List<Long>) = viewModelScope.launch {
        if (entry.text.isBlank()) return@launch
        val cleaned = entry.copy(
            text = if (entry.isPoem) entry.text else entry.text.trim(),
            author = entry.author.trim().ifEmpty { "Unknown" },
            source = entry.source.trim(),
            marginalia = entry.marginalia.trim()
        )
        db.commonplaceDao().saveEntryWithTags(cleaned, tagIds)
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }

    fun deleteCommonplace(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        db.commonplaceDao().deleteEntry(entry)
        com.locus.app.widgets.refreshAllLocusWidgets(getApplication())
    }
}
