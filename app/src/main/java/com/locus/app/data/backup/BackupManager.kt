package com.locus.app.data.backup

import android.content.Context
import android.net.Uri
import androidx.documentfile.provider.DocumentFile
import androidx.work.Constraints
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import com.locus.app.data.local.*
import com.locus.app.data.preferences.LocusPreferences
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.concurrent.TimeUnit

class BackupManager(private val context: Context) {

    private val db = LocusDatabase.getInstance(context)
    private val prefs = LocusPreferences(context)

    suspend fun buildJsonBackup(): String = withContext(Dispatchers.IO) {
        val categories = db.categoryDao().getAllSnapshot()
        val tasks = db.taskDao().getAllSnapshot()
        val ideas = db.ideaDao().getAllSnapshot()
        val commonplace = db.commonplaceDao().getAllWithTagsSnapshot()

        val root = JSONObject().apply {
            put("app", "Locus")
            put("schemaVersion", 1)
            put("exportedAtEpochMs", System.currentTimeMillis())

            put("categories", JSONArray().apply {
                categories.forEach { c ->
                    put(JSONObject().apply {
                        put("id", c.id)
                        put("module", c.module.name)
                        put("name", c.name)
                        put("colorHex", c.colorHex)
                        put("shoppingMode", c.shoppingMode)
                        put("sortOrder", c.sortOrder)
                    })
                }
            })

            put("tasks", JSONArray().apply {
                tasks.forEach { t ->
                    put(JSONObject().apply {
                        put("id", t.id)
                        put("title", t.title)
                        put("categoryId", t.categoryId ?: JSONObject.NULL)
                        put("dueDateEpochDay", t.dueDateEpochDay ?: JSONObject.NULL)
                        put("recurrence", t.recurrence.name)
                        put("recurrenceInterval", t.recurrenceInterval)
                        put("completed", t.completed)
                        put("notes", t.notes)
                        put("createdAt", t.createdAt)
                    })
                }
            })

            put("ideas", JSONArray().apply {
                ideas.forEach { i ->
                    put(JSONObject().apply {
                        put("id", i.id)
                        put("text", i.text)
                        put("categoryId", i.categoryId ?: JSONObject.NULL)
                        put("audioFilePath", i.audioFilePath ?: JSONObject.NULL)
                        put("audioDurationSec", i.audioDurationSec ?: JSONObject.NULL)
                        put("transcriptionStatus", i.transcriptionStatus.name)
                        put("archived", i.archived)
                        put("createdAt", i.createdAt)
                    })
                }
            })

            put("commonplace", JSONArray().apply {
                commonplace.forEach { item ->
                    val e = item.entry
                    put(JSONObject().apply {
                        put("id", e.id)
                        put("text", e.text)
                        put("isPoem", e.isPoem)
                        put("author", e.author)
                        put("source", e.source)
                        put("marginalia", e.marginalia)
                        put("createdAt", e.createdAt)
                        put("tagCategoryNames", JSONArray(item.tags.map { it.name }))
                    })
                }
            })
        }
        root.toString(2)
    }

    suspend fun buildMarkdownExport(): String = withContext(Dispatchers.IO) {
        val categories = db.categoryDao().getAllSnapshot()
        val catById = categories.associateBy { it.id }
        val tasks = db.taskDao().getAllSnapshot()
        val ideas = db.ideaDao().getAllSnapshot().filter { !it.archived }
        val commonplace = db.commonplaceDao().getAllWithTagsSnapshot()

        val dateLabel = DateTimeFormatter.ofPattern("MMM d, yyyy")
            .withZone(ZoneId.systemDefault())
            .format(Instant.now())

        buildString {
            appendLine("# Locus Export")
            appendLine("_Exported $dateLabel _")
            appendLine()

            appendLine("## Tasks")
            if (tasks.isEmpty()) {
                appendLine("_No tasks_")
            } else {
                tasks.forEach { t ->
                    val mark = if (t.completed) "x" else " "
                    val catName = t.categoryId?.let { catById[it]?.name } ?: "Uncategorized"
                    appendLine("- [$mark] ${t.title} _($catName)_")
                    if (t.notes.isNotBlank()) {
                        appendLine("  - ${t.notes.replace("\n", " ")}")
                    }
                }
            }
            appendLine()

            appendLine("## Ideas")
            if (ideas.isEmpty()) {
                appendLine("_No active ideas_")
            } else {
                ideas.forEach { i ->
                    val catName = i.categoryId?.let { catById[it]?.name } ?: "Inbox"
                    appendLine("- **$catName:** ${i.text.replace("\n", " ")}")
                }
            }
            appendLine()

            appendLine("## Commonplace Book")
            if (commonplace.isEmpty()) {
                appendLine("_No passages yet_")
            } else {
                commonplace.forEach { item ->
                    val e = item.entry
                    e.text.lines().forEach { line -> appendLine("> $line") }
                    val sourcePart = if (e.source.isNotBlank()) ", ${e.source}" else ""
                    appendLine("> — *${e.author}$sourcePart*")
                    if (e.marginalia.isNotBlank()) {
                        appendLine()
                        appendLine("_Why this mattered:_ ${e.marginalia}")
                    }
                    if (item.tags.isNotEmpty()) {
                        appendLine()
                        appendLine("Tags: ${item.tags.joinToString(", ") { it.name }}")
                    }
                    appendLine()
                    appendLine("---")
                    appendLine()
                }
            }
        }
    }

    suspend fun writeStringToUri(uri: Uri, content: String) = withContext(Dispatchers.IO) {
        context.contentResolver.openOutputStream(uri, "wt")?.use { out ->
            out.write(content.toByteArray(Charsets.UTF_8))
            out.flush()
        } ?: throw IllegalStateException("Could not open destination file")
    }

    suspend fun readStringFromUri(uri: Uri): String = withContext(Dispatchers.IO) {
        context.contentResolver.openInputStream(uri)?.use { input ->
            input.readBytes().toString(Charsets.UTF_8)
        } ?: throw IllegalStateException("Could not read backup file")
    }

    /**
     * Merges/restores a previously exported locus-backup.json without crashing on missing fields.
     */
    suspend fun restoreFromJson(jsonText: String): Triple<Int, Int, Int> = withContext(Dispatchers.IO) {
        val root = JSONObject(jsonText)
        val catDao = db.categoryDao()
        val taskDao = db.taskDao()
        val ideaDao = db.ideaDao()
        val cpDao = db.commonplaceDao()

        val existingCats = catDao.getAllSnapshot()
        val catLookup = existingCats.associateBy { "${it.module.name}:${it.name.lowercase()}" }.toMutableMap()

        val catsArr = root.optJSONArray("categories") ?: JSONArray()
        for (i in 0 until catsArr.length()) {
            val obj = catsArr.optJSONObject(i) ?: continue
            val mod = runCatching { AppModule.valueOf(obj.optString("module")) }.getOrNull() ?: continue
            val name = obj.optString("name").trim()
            if (name.isEmpty()) continue
            val key = "${mod.name}:${name.lowercase()}"
            if (!catLookup.containsKey(key)) {
                val colorHex = obj.optString("colorHex", "#5A7D6C")
                val shopping = obj.optBoolean("shoppingMode", false)
                val order = obj.optInt("sortOrder", i)
                val insertedId = catDao.insert(
                    CategoryEntity(module = mod, name = name, colorHex = colorHex, shoppingMode = shopping, sortOrder = order)
                )
                catLookup[key] = CategoryEntity(id = insertedId, module = mod, name = name, colorHex = colorHex, shoppingMode = shopping, sortOrder = order)
            }
        }

        val defaultTaskCat = catLookup.values.firstOrNull { it.module == AppModule.TASKS }?.id
        val defaultIdeaCat = catLookup.values.firstOrNull { it.module == AppModule.IDEAS }?.id
        val defaultCpCat = catLookup.values.firstOrNull { it.module == AppModule.COMMONPLACE }?.id

        var restoredTasks = 0
        val tasksArr = root.optJSONArray("tasks") ?: JSONArray()
        val existingTaskTitles = taskDao.getAllSnapshot()
            .map { "${it.title.trim().lowercase()}::${it.notes.trim().lowercase()}" }
            .toMutableSet()
        for (i in 0 until tasksArr.length()) {
            val obj = tasksArr.optJSONObject(i) ?: continue
            val title = obj.optString("title").trim()
            if (title.isEmpty()) continue
            val notesVal = obj.optString("notes", "").trim()
            val taskDedupeKey = "${title.lowercase()}::${notesVal.lowercase()}"
            if (existingTaskTitles.contains(taskDedupeKey)) continue
            existingTaskTitles.add(taskDedupeKey)

            val rec = runCatching { RecurrenceRule.valueOf(obj.optString("recurrence")) }.getOrDefault(RecurrenceRule.NONE)
            val recInterval = obj.optInt("recurrenceInterval", 1).coerceAtLeast(1)
            val dueVal = if (obj.isNull("dueDateEpochDay")) null else obj.optLong("dueDateEpochDay")
            taskDao.upsert(
                TaskEntity(
                    title = title,
                    categoryId = defaultTaskCat,
                    dueDateEpochDay = dueVal,
                    recurrence = rec,
                    recurrenceInterval = recInterval,
                    completed = obj.optBoolean("completed", false),
                    notes = notesVal,
                    createdAt = obj.optLong("createdAt", System.currentTimeMillis())
                )
            )
            restoredTasks++
        }

        var restoredIdeas = 0
        val ideasArr = root.optJSONArray("ideas") ?: JSONArray()
        val existingIdeaTexts = ideaDao.getAllSnapshot()
            .map { it.text.trim() }
            .toMutableSet()
        for (i in 0 until ideasArr.length()) {
            val obj = ideasArr.optJSONObject(i) ?: continue
            val text = obj.optString("text").trim()
            if (text.isEmpty()) continue
            if (existingIdeaTexts.contains(text)) continue
            existingIdeaTexts.add(text)

            val status = runCatching { TranscriptionStatus.valueOf(obj.optString("transcriptionStatus")) }.getOrDefault(TranscriptionStatus.NONE)
            val durVal = if (obj.isNull("audioDurationSec")) null else obj.optInt("audioDurationSec")
            ideaDao.upsert(
                IdeaEntity(
                    text = text,
                    categoryId = defaultIdeaCat,
                    audioFilePath = null,
                    audioDurationSec = durVal,
                    transcriptionStatus = if (status == TranscriptionStatus.PENDING) TranscriptionStatus.NONE else status,
                    archived = obj.optBoolean("archived", false),
                    createdAt = obj.optLong("createdAt", System.currentTimeMillis())
                )
            )
            restoredIdeas++
        }

        var restoredCp = 0
        val cpArr = root.optJSONArray("commonplace") ?: JSONArray()
        val existingCpKeys = cpDao.getAllWithTagsSnapshot()
            .map { "${it.entry.author.trim().lowercase()}::${it.entry.text.trim()}" }
            .toMutableSet()
        for (i in 0 until cpArr.length()) {
            val obj = cpArr.optJSONObject(i) ?: continue
            val text = obj.optString("text")
            if (text.isBlank()) continue
            val authorVal = obj.optString("author", "Unknown").trim().ifEmpty { "Unknown" }
            val dedupeKey = "${authorVal.lowercase()}::${text.trim()}"
            if (existingCpKeys.contains(dedupeKey)) continue
            existingCpKeys.add(dedupeKey)

            val tagIds = mutableListOf<Long>()
            val tagsArr = obj.optJSONArray("tagCategoryNames") ?: JSONArray()
            for (t in 0 until tagsArr.length()) {
                val tagName = tagsArr.optString(t).trim().lowercase()
                catLookup["${AppModule.COMMONPLACE.name}:$tagName"]?.let { tagIds.add(it.id) }
            }
            if (tagIds.isEmpty() && defaultCpCat != null) tagIds.add(defaultCpCat)

            cpDao.saveEntryWithTags(
                CommonplaceEntryEntity(
                    text = text,
                    isPoem = obj.optBoolean("isPoem", false),
                    author = authorVal,
                    source = obj.optString("source", ""),
                    marginalia = obj.optString("marginalia", ""),
                    createdAt = obj.optLong("createdAt", System.currentTimeMillis())
                ),
                tagIds
            )
            restoredCp++
        }

        Triple(restoredTasks, restoredIdeas, restoredCp)
    }

    /**
     * Writes both locus-backup.json and locus-export.md into the user-selected SAF folder.
     */
    suspend fun runFolderBackupNow(folderUri: Uri): Boolean = withContext(Dispatchers.IO) {
        val tree = DocumentFile.fromTreeUri(context, folderUri) ?: return@withContext false
        if (!tree.canWrite()) return@withContext false

        val jsonText = buildJsonBackup()
        val mdText = buildMarkdownExport()

        val jsonFile = tree.findFile("locus-backup.json")
            ?: tree.createFile("application/json", "locus-backup.json")
            ?: return@withContext false
        writeStringToUri(jsonFile.uri, jsonText)

        val mdFile = tree.findFile("locus-export.md")
            ?: tree.createFile("text/markdown", "locus-export.md")
            ?: return@withContext false
        writeStringToUri(mdFile.uri, mdText)

        prefs.setLastBackupEpochMs(System.currentTimeMillis())
        true
    }

    fun syncWeeklyAutoBackupSchedule(enabled: Boolean, folderUriString: String?) {
        val wm = WorkManager.getInstance(context)
        val workName = "locus_weekly_auto_backup"
        if (!enabled || folderUriString.isNullOrBlank()) {
            wm.cancelUniqueWork(workName)
            return
        }
        val constraints = Constraints.Builder()
            .setRequiresBatteryNotLow(true)
            .build()
        val request = PeriodicWorkRequestBuilder<WeeklyBackupWorker>(7, TimeUnit.DAYS)
            .setConstraints(constraints)
            .build()
        wm.enqueueUniquePeriodicWork(workName, ExistingPeriodicWorkPolicy.UPDATE, request)
    }
}

class WeeklyBackupWorker(
    appContext: Context,
    params: WorkerParameters
) : Worker(appContext, params) {
    override fun doWork(): Result {
        return runBlocking {
            val prefs = LocusPreferences(applicationContext).userPrefs.first()
            val uriStr = prefs.backupFolderUri
            if (!prefs.weeklyAutoBackup || uriStr.isNullOrBlank()) {
                return@runBlocking Result.success()
            }
            val ok = runCatching {
                BackupManager(applicationContext).runFolderBackupNow(Uri.parse(uriStr))
            }.getOrDefault(false)
            if (ok) Result.success() else Result.retry()
        }
    }
}
