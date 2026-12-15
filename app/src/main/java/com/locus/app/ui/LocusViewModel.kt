package com.locus.app.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.locus.app.data.local.*
import com.locus.app.data.preferences.FontScaleOption
import com.locus.app.data.preferences.LocusPreferences
import com.locus.app.data.preferences.UserPrefs
import com.locus.app.media.VoiceMemoPlayer
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import java.io.File
import java.time.LocalDate

class LocusViewModel(application: Application) : AndroidViewModel(application) {

    private val db = LocusDatabase.getInstance(application)
    private val prefs = LocusPreferences(application)
    private val player = VoiceMemoPlayer()

    val playingIdeaId: StateFlow<Long?> = player.playingIdeaId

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

    override fun onCleared() {
        player.stop()
        super.onCleared()
    }

    // --- Preferences ---
    fun setDarkMode(enabled: Boolean) = viewModelScope.launch { prefs.setDarkMode(enabled) }
    fun setFontScale(option: FontScaleOption) = viewModelScope.launch { prefs.setFontScale(option) }
    fun cycleFontScale() = viewModelScope.launch { prefs.setFontScale(userPrefs.value.fontScale.next()) }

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
    }

    fun deleteCategory(category: CategoryEntity) = viewModelScope.launch {
        val sameModuleCount = allCategories.value.count { it.module == category.module }
        if (sameModuleCount > 1) {
            db.categoryDao().delete(category)
        }
    }

    // --- Tasks ---
    fun saveTask(task: TaskEntity) = viewModelScope.launch {
        if (task.title.isBlank()) return@launch
        db.taskDao().upsert(task.copy(title = task.title.trim(), notes = task.notes.trim()))
    }

    fun toggleTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().toggleTaskCompletion(task)
    }

    fun deleteTask(task: TaskEntity) = viewModelScope.launch {
        db.taskDao().delete(task)
    }

    fun uncheckCompletedTasks(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().uncheckCompleted(categoryId)
    }

    fun clearCompletedTasks(categoryId: Long?) = viewModelScope.launch {
        db.taskDao().clearCompleted(categoryId)
    }

    // --- Ideas ---
    fun saveIdea(idea: IdeaEntity) = viewModelScope.launch {
        if (idea.text.isBlank() && idea.audioFilePath.isNullOrBlank()) return@launch
        db.ideaDao().upsert(idea.copy(text = idea.text.trim()))
    }

    fun saveVoiceIdea(filePath: String, durationSec: Int, categoryId: Long?, noteText: String = "") = viewModelScope.launch {
        val fallback = noteText.trim().ifEmpty { "Voice memo (${durationSec}s) — tap to add notes or transcribe in Phase 2B" }
        db.ideaDao().upsert(
            IdeaEntity(
                text = fallback,
                categoryId = categoryId,
                audioFilePath = filePath,
                audioDurationSec = durationSec,
                transcriptionStatus = TranscriptionStatus.NONE
            )
        )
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
    }

    fun deleteCommonplace(entry: CommonplaceEntryEntity) = viewModelScope.launch {
        db.commonplaceDao().deleteEntry(entry)
    }
}
