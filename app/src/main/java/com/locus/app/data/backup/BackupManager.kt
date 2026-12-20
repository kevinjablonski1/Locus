package com.locus.app.data.backup

import android.content.Context
import android.net.Uri
import androidx.documentfile.provider.DocumentFile
import androidx.room.withTransaction
import androidx.work.*
import com.locus.app.data.local.*
import com.locus.app.data.preferences.LocusPreferences
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.concurrent.TimeUnit

object BackupManager {
    private const val WORK_NAME = "locus_weekly_auto_backup"

    suspend fun buildJsonBackup(db: LocusDatabase): String = withContext(Dispatchers.IO) {
        val categories = db.categoryDao().getAllSnapshot()
        val tasks = db.taskDao().getAllSnapshot()
        val ideas = db.ideaDao().getAllSnapshot()
        val commonplace = db.commonplaceDao().getAllWithTagsSnapshot()
        val weeklyBlocks = db.weeklyBlockDao().getAllBlocksSnapshot()
        val plannedWeeks = db.weeklyBlockDao().getPlannedWeeksSnapshot()

        val root = JSONObject()
        root.put("app", "Locus")
        root.put("schemaVersion", 2)
        root.put("exportedAt", Instant.now().toString())

        val catArr = JSONArray()
        categories.forEach { c ->
            catArr.put(JSONObject().apply {
                put("id", c.id)
                put("module", c.module.name)
                put("name", c.name)
                put("colorHex", c.colorHex)
                put("shoppingMode", c.shoppingMode)
                put("sortOrder", c.sortOrder)
                put("weeklyTargetHours", c.weeklyTargetHours)
                put("weeklyTargetHours", c.weeklyTargetHours)
            })
        }
        root.put("categories", catArr)

        val taskArr = JSONArray()
        tasks.forEach { t ->
            taskArr.put(JSONObject().apply {
                put("title", t.title)
                if (t.categoryId != null) put("categoryId", t.categoryId)
                if (t.dueDateEpochDay != null) put("dueDateEpochDay", t.dueDateEpochDay)
                put("recurrence", t.recurrence.name)
                put("recurrenceInterval", t.recurrenceInterval)
                put("completed", t.completed)
                put("notes", t.notes)
                put("createdAt", t.createdAt)
            })
        }
        root.put("tasks", taskArr)

        val ideaArr = JSONArray()
        ideas.forEach { i ->
            ideaArr.put(JSONObject().apply {
                put("text", i.text)
                if (i.categoryId != null) put("categoryId", i.categoryId)
                if (i.audioFilePath != null) put("audioFilePath", i.audioFilePath)
                if (i.audioDurationSec != null) put("audioDurationSec", i.audioDurationSec)
                put("transcriptionStatus", i.transcriptionStatus.name)
                put("archived", i.archived)
                put("createdAt", i.createdAt)
                if (i.deletedAt != null) put("deletedAt", i.deletedAt)
            })
        }
        root.put("ideas", ideaArr)

        val cpArr = JSONArray()
        commonplace.forEach { item ->
            val tagIds = JSONArray()
            item.tags.forEach { tagIds.put(it.id) }
            cpArr.put(JSONObject().apply {
                put("text", item.entry.text)
                put("isPoem", item.entry.isPoem)
                put("author", item.entry.author)
                put("source", item.entry.source)
                put("marginalia", item.entry.marginalia)
                put("createdAt", item.entry.createdAt)
                if (item.entry.deletedAt != null) put("deletedAt", item.entry.deletedAt)
                put("tagIds", tagIds)
            })
        }
        root.put("commonplace", cpArr)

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

        root.toString(2)
    }

    suspend fun buildMarkdownExport(db: LocusDatabase): String = withContext(Dispatchers.IO) {
        val categories = db.categoryDao().getAllSnapshot().associateBy { it.id }
        val tasks = db.taskDao().getAllSnapshot()
        val ideas = db.ideaDao().getAllSnapshot()
        val commonplace = db.commonplaceDao().getAllWithTagsSnapshot()
        val dateStr = LocalDate.now().format(DateTimeFormatter.ISO_LOCAL_DATE)

        buildString {
            appendLine("# Locus Export")
            appendLine("_Exported ${dateStr}_")
            appendLine()
            appendLine("## Tasks")
            tasks.forEach { t ->
                val catName = t.categoryId?.let { categories[it]?.name } ?: "General"
                val box = if (t.completed) "x" else " "
                val due = t.dueDateEpochDay?.let { " · ${LocalDate.ofEpochDay(it)}" } ?: ""
                val rec = if (t.recurrence != RecurrenceRule.NONE) " · ${formatRecurrenceLabel(t.recurrence, t.recurrenceInterval)}" else ""
                appendLine("- [$box] ${t.title} _(${catName}${due}${rec})_")
                if (t.notes.isNotBlank()) appendLine("  - ${t.notes.replace("\n", " ")}")
            }
            appendLine()
            appendLine("## Ideas")
            ideas.filter { !it.archived && it.deletedAt == null }.forEach { i ->
                val catName = i.categoryId?.let { categories[it]?.name } ?: "Inbox"
                val ts = DateTimeFormatter.ofPattern("MMM d, yyyy").withZone(ZoneId.systemDefault())
                    .format(Instant.ofEpochMilli(i.createdAt))
                appendLine("- **$catName** ($ts): ${i.text.replace("\n", " ")}")
            }
            appendLine()
            appendLine("## Commonplace Book")
            commonplace.filter { it.entry.deletedAt == null }.forEach { item ->
                item.entry.text.lines().forEach { line -> appendLine("> $line") }
                val src = if (item.entry.source.isNotBlank()) ", ${item.entry.source}" else ""
                appendLine("> — *${item.entry.author}$src*")
                if (item.tags.isNotEmpty()) {
                    appendLine("\n_Themes:_ ${item.tags.joinToString(", ") { it.name }}")
                }
                if (item.entry.marginalia.isNotBlank()) {
                    appendLine("\n_Why this mattered:_ ${item.entry.marginalia}")
                }
                appendLine("\n---\n")
            }
        }
    }

    suspend fun writeBackupToFolder(context: Context, folderUri: Uri, db: LocusDatabase): Boolean = withContext(Dispatchers.IO) {
        val tree = DocumentFile.fromTreeUri(context, folderUri) ?: return@withContext false
        if (!tree.canWrite()) return@withContext false

        val json = buildJsonBackup(db)
        val md = buildMarkdownExport(db)

        writeFileInTree(context, tree, "locus-backup.json", "application/json", json) &&
            writeFileInTree(context, tree, "locus-export.md", "text/markdown", md)
    }

    private fun writeFileInTree(
        context: Context,
        tree: DocumentFile,
        fileName: String,
        mime: String,
        content: String
    ): Boolean {
        val existing = tree.findFile(fileName)
        val target = existing ?: tree.createFile(mime, fileName) ?: return false
        context.contentResolver.openOutputStream(target.uri, "wt")?.use { out ->
            out.write(content.toByteArray(Charsets.UTF_8))
        } ?: return false
        return true
    }

    suspend fun restoreFromJson(db: LocusDatabase, jsonText: String): Int = withContext(Dispatchers.IO) {
        val root = JSONObject(jsonText)
        var restoredCount = 0

        db.withTransaction {
            val catIdMap = mutableMapOf<Long, Long>()
            val existingCats = db.categoryDao().getAllSnapshot()

            val catArr = root.optJSONArray("categories") ?: JSONArray()
            for (i in 0 until catArr.length()) {
                val obj = catArr.getJSONObject(i)
                val oldId = obj.optLong("id", -1L)
                val module = runCatching { AppModule.valueOf(obj.getString("module")) }.getOrDefault(AppModule.TASKS)
                val name = obj.getString("name")
                val match = existingCats.find { it.module == module && it.name.equals(name, ignoreCase = true) }
                val newId = match?.id ?: db.categoryDao().insert(
                    CategoryEntity(
                        module = module,
                        name = name,
                        colorHex = obj.optString("colorHex", "#5A7D6C"),
                        shoppingMode = obj.optBoolean("shoppingMode", false),
                        sortOrder = obj.optInt("sortOrder", i),
                        weeklyTargetHours = obj.optInt("weeklyTargetHours", 0),
                        weeklyTargetHours = obj.optInt("weeklyTargetHours", 0)
                    )
                )
                if (oldId != -1L) catIdMap[oldId] = newId
            }

            val taskArr = root.optJSONArray("tasks") ?: JSONArray()
            for (i in 0 until taskArr.length()) {
                val obj = taskArr.getJSONObject(i)
                val oldCat = if (obj.has("categoryId") && !obj.isNull("categoryId")) obj.getLong("categoryId") else null
                val due = if (obj.has("dueDateEpochDay") && !obj.isNull("dueDateEpochDay")) obj.getLong("dueDateEpochDay") else null
                val rec = runCatching { RecurrenceRule.valueOf(obj.optString("recurrence", "NONE")) }
                    .getOrDefault(RecurrenceRule.NONE)
                val recInterval = obj.optInt("recurrenceInterval", 1).coerceAtLeast(1)
                db.taskDao().upsert(
                    TaskEntity(
                        title = obj.getString("title"),
                        categoryId = oldCat?.let { catIdMap[it] },
                        dueDateEpochDay = due,
                        recurrence = rec,
                        recurrenceInterval = recInterval,
                        completed = obj.optBoolean("completed", false),
                        notes = obj.optString("notes", ""),
                        createdAt = obj.optLong("createdAt", System.currentTimeMillis())
                    )
                )
                restoredCount++
            }

            val ideaArr = root.optJSONArray("ideas") ?: JSONArray()
            for (i in 0 until ideaArr.length()) {
                val obj = ideaArr.getJSONObject(i)
                val oldCat = if (obj.has("categoryId") && !obj.isNull("categoryId")) obj.getLong("categoryId") else null
                db.ideaDao().upsert(
                    IdeaEntity(
                        text = obj.getString("text"),
                        categoryId = oldCat?.let { catIdMap[it] },
                        audioFilePath = if (obj.has("audioFilePath") && !obj.isNull("audioFilePath")) obj.getString("audioFilePath") else null,
                        audioDurationSec = if (obj.has("audioDurationSec") && !obj.isNull("audioDurationSec")) obj.getInt("audioDurationSec") else null,
                        transcriptionStatus = runCatching {
                            TranscriptionStatus.valueOf(obj.optString("transcriptionStatus", "NONE"))
                        }.getOrDefault(TranscriptionStatus.NONE),
                        archived = obj.optBoolean("archived", false),
                        createdAt = obj.optLong("createdAt", System.currentTimeMillis()),
                        deletedAt = if (obj.has("deletedAt") && !obj.isNull("deletedAt")) obj.getLong("deletedAt") else null
                    )
                )
                restoredCount++
            }

            val cpArr = root.optJSONArray("commonplace") ?: JSONArray()
            for (i in 0 until cpArr.length()) {
                val obj = cpArr.getJSONObject(i)
                val tagIdsJson = obj.optJSONArray("tagIds") ?: JSONArray()
                val mappedTags = mutableListOf<Long>()
                for (j in 0 until tagIdsJson.length()) {
                    catIdMap[tagIdsJson.getLong(j)]?.let { mappedTags.add(it) }
                }
                db.commonplaceDao().saveEntryWithTags(
                    CommonplaceEntryEntity(
                        text = obj.getString("text"),
                        isPoem = obj.optBoolean("isPoem", false),
                        author = obj.optString("author", "Unknown"),
                        source = obj.optString("source", ""),
                        marginalia = obj.optString("marginalia", ""),
                        createdAt = obj.optLong("createdAt", System.currentTimeMillis()),
                        deletedAt = if (obj.has("deletedAt") && !obj.isNull("deletedAt")) obj.getLong("deletedAt") else null
                    ),
                    mappedTags
                )
                restoredCount++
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
        restoredCount
    }

    fun syncWeeklySchedule(context: Context, enabled: Boolean) {
        val wm = WorkManager.getInstance(context)
        if (enabled) {
            val req = PeriodicWorkRequestBuilder<WeeklyBackupWorker>(7, TimeUnit.DAYS).build()
            wm.enqueueUniquePeriodicWork(WORK_NAME, ExistingPeriodicWorkPolicy.UPDATE, req)
        } else {
            wm.cancelUniqueWork(WORK_NAME)
        }
    }
}

class WeeklyBackupWorker(
    appContext: Context,
    params: WorkerParameters
) : CoroutineWorker(appContext, params) {
    override suspend fun doWork(): Result {
        val prefs = LocusPreferences(applicationContext)
        val userPrefs = prefs.userPrefs.first()
        val uriStr = userPrefs.backupFolderUri ?: return Result.success()
        val db = LocusDatabase.getInstance(applicationContext)
        val ok = BackupManager.writeBackupToFolder(applicationContext, Uri.parse(uriStr), db)
        if (ok) {
            prefs.setLastBackupEpochMs(System.currentTimeMillis())
            return Result.success()
        }
        return Result.retry()
    }
}
