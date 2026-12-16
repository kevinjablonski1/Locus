package com.locus.app.data.local

import android.content.Context
import androidx.room.*
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.launch
import java.time.DayOfWeek
import java.time.LocalDate

enum class AppModule { TASKS, IDEAS, COMMONPLACE }

enum class RecurrenceRule(val label: String) {
    NONE("None"),
    DAILY("Daily"),
    WEEKDAYS("Weekdays"),
    WEEKLY("Weekly"),
    MONTHLY("Monthly"),
    YEARLY("Yearly")
}

fun formatRecurrenceLabel(rule: RecurrenceRule, interval: Int = 1): String {
    val n = interval.coerceAtLeast(1)
    return when (rule) {
        RecurrenceRule.NONE -> "None"
        RecurrenceRule.WEEKDAYS -> "Weekdays"
        RecurrenceRule.DAILY -> if (n == 1) "Daily" else "Every $n days"
        RecurrenceRule.WEEKLY -> when (n) {
            1 -> "Weekly"
            2 -> "Biweekly"
            else -> "Every $n weeks"
        }
        RecurrenceRule.MONTHLY -> when (n) {
            1 -> "Monthly"
            3 -> "Quarterly"
            else -> "Every $n months"
        }
        RecurrenceRule.YEARLY -> if (n == 1) "Yearly" else "Every $n years"
    }
}

enum class TranscriptionStatus { NONE, PENDING, DONE, FAILED }

class LocusTypeConverters {
    @TypeConverter fun fromModule(value: AppModule): String = value.name
    @TypeConverter fun toModule(value: String): AppModule = AppModule.valueOf(value)

    @TypeConverter fun fromRecurrence(value: RecurrenceRule): String = value.name
    @TypeConverter fun toRecurrence(value: String): RecurrenceRule =
        runCatching { RecurrenceRule.valueOf(value) }.getOrDefault(RecurrenceRule.NONE)

    @TypeConverter fun fromTranscription(value: TranscriptionStatus): String = value.name
    @TypeConverter fun toTranscription(value: String): TranscriptionStatus = TranscriptionStatus.valueOf(value)
}

@Entity(tableName = "categories")
data class CategoryEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val module: AppModule,
    val name: String,
    val colorHex: String,
    val shoppingMode: Boolean = false,
    val sortOrder: Int = 0
)

@Entity(
    tableName = "tasks",
    foreignKeys = [
        ForeignKey(
            entity = CategoryEntity::class,
            parentColumns = ["id"],
            childColumns = ["categoryId"],
            onDelete = ForeignKey.SET_NULL
        )
    ],
    indices = [Index("categoryId")]
)
data class TaskEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val title: String,
    val categoryId: Long?,
    val dueDateEpochDay: Long? = null,
    val recurrence: RecurrenceRule = RecurrenceRule.NONE,
    val recurrenceInterval: Int = 1,
    val completed: Boolean = false,
    val notes: String = "",
    val createdAt: Long = System.currentTimeMillis()
)

@Entity(
    tableName = "ideas",
    foreignKeys = [
        ForeignKey(
            entity = CategoryEntity::class,
            parentColumns = ["id"],
            childColumns = ["categoryId"],
            onDelete = ForeignKey.SET_NULL
        )
    ],
    indices = [Index("categoryId")]
)
data class IdeaEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val text: String,
    val categoryId: Long?,
    val audioFilePath: String? = null,
    val audioDurationSec: Int? = null,
    val transcriptionStatus: TranscriptionStatus = TranscriptionStatus.NONE,
    val archived: Boolean = false,
    val createdAt: Long = System.currentTimeMillis(),
    val deletedAt: Long? = null
)

@Entity(tableName = "commonplace_entries")
data class CommonplaceEntryEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val text: String,
    val isPoem: Boolean = false,
    val author: String = "Unknown",
    val source: String = "",
    val marginalia: String = "",
    val createdAt: Long = System.currentTimeMillis(),
    val deletedAt: Long? = null
)

@Entity(
    tableName = "commonplace_entry_tags",
    primaryKeys = ["entryId", "categoryId"],
    foreignKeys = [
        ForeignKey(
            entity = CommonplaceEntryEntity::class,
            parentColumns = ["id"],
            childColumns = ["entryId"],
            onDelete = ForeignKey.CASCADE
        ),
        ForeignKey(
            entity = CategoryEntity::class,
            parentColumns = ["id"],
            childColumns = ["categoryId"],
            onDelete = ForeignKey.CASCADE
        )
    ],
    indices = [Index("entryId"), Index("categoryId")]
)
data class CommonplaceEntryTagCrossRef(
    val entryId: Long,
    val categoryId: Long
)

data class CommonplaceEntryWithTags(
    @Embedded val entry: CommonplaceEntryEntity,
    @Relation(
        parentColumn = "id",
        entityColumn = "id",
        associateBy = Junction(
            value = CommonplaceEntryTagCrossRef::class,
            parentColumn = "entryId",
            entityColumn = "categoryId"
        )
    )
    val tags: List<CategoryEntity>
)

@Dao
interface CategoryDao {
    @Query("SELECT * FROM categories WHERE module = :module ORDER BY sortOrder ASC, id ASC")
    fun observeByModule(module: AppModule): Flow<List<CategoryEntity>>

    @Query("SELECT * FROM categories ORDER BY module ASC, sortOrder ASC, id ASC")
    fun observeAll(): Flow<List<CategoryEntity>>

    @Query("SELECT * FROM categories ORDER BY module ASC, sortOrder ASC, id ASC")
    suspend fun getAllSnapshot(): List<CategoryEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(category: CategoryEntity): Long

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAll(categories: List<CategoryEntity>)

    @Update
    suspend fun update(category: CategoryEntity)

    @Delete
    suspend fun delete(category: CategoryEntity)
}

@Dao
interface TaskDao {
    @Query("SELECT * FROM tasks ORDER BY completed ASC, CASE WHEN dueDateEpochDay IS NULL THEN 1 ELSE 0 END, dueDateEpochDay ASC, createdAt DESC")
    fun observeAll(): Flow<List<TaskEntity>>

    @Query("SELECT * FROM tasks ORDER BY createdAt ASC")
    suspend fun getAllSnapshot(): List<TaskEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(task: TaskEntity): Long

    @Delete
    suspend fun delete(task: TaskEntity)

    @Query("UPDATE tasks SET completed = 0 WHERE (:categoryId IS NULL OR categoryId = :categoryId) AND completed = 1")
    suspend fun uncheckCompleted(categoryId: Long?)

    @Query("DELETE FROM tasks WHERE (:categoryId IS NULL OR categoryId = :categoryId) AND completed = 1")
    suspend fun clearCompleted(categoryId: Long?)

    @Transaction
    suspend fun toggleTaskCompletion(task: TaskEntity) {
        if (!task.completed && task.recurrence != RecurrenceRule.NONE) {
            val baseDate = task.dueDateEpochDay?.let { LocalDate.ofEpochDay(it) } ?: LocalDate.now()
            val step = task.recurrenceInterval.coerceAtLeast(1).toLong()
            val nextDate = when (task.recurrence) {
                RecurrenceRule.DAILY -> baseDate.plusDays(step)
                RecurrenceRule.WEEKDAYS -> {
                    var d = baseDate.plusDays(1)
                    while (d.dayOfWeek == DayOfWeek.SATURDAY || d.dayOfWeek == DayOfWeek.SUNDAY) {
                        d = d.plusDays(1)
                    }
                    d
                }
                RecurrenceRule.WEEKLY -> baseDate.plusWeeks(step)
                RecurrenceRule.MONTHLY -> baseDate.plusMonths(step)
                RecurrenceRule.YEARLY -> baseDate.plusYears(step)
                RecurrenceRule.NONE -> baseDate
            }
            upsert(task.copy(dueDateEpochDay = nextDate.toEpochDay(), completed = false))
        } else {
            upsert(task.copy(completed = !task.completed))
        }
    }
}

@Dao
interface IdeaDao {
    @Query("SELECT * FROM ideas ORDER BY createdAt DESC")
    fun observeAll(): Flow<List<IdeaEntity>>

    @Query("SELECT * FROM ideas ORDER BY createdAt ASC")
    suspend fun getAllSnapshot(): List<IdeaEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(idea: IdeaEntity): Long

    @Delete
    suspend fun delete(idea: IdeaEntity)
}

@Dao
interface CommonplaceDao {
    @Transaction
    @Query("SELECT * FROM commonplace_entries ORDER BY createdAt DESC")
    fun observeAllWithTags(): Flow<List<CommonplaceEntryWithTags>>

    @Transaction
    @Query("SELECT * FROM commonplace_entries ORDER BY createdAt ASC")
    suspend fun getAllWithTagsSnapshot(): List<CommonplaceEntryWithTags>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertEntry(entry: CommonplaceEntryEntity): Long

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertTagRefs(refs: List<CommonplaceEntryTagCrossRef>)

    @Query("DELETE FROM commonplace_entry_tags WHERE entryId = :entryId")
    suspend fun clearTagsForEntry(entryId: Long)

    @Transaction
    suspend fun saveEntryWithTags(entry: CommonplaceEntryEntity, tagCategoryIds: List<Long>): Long {
        val entryId = if (entry.id == 0L) upsertEntry(entry) else {
            upsertEntry(entry)
            entry.id
        }
        clearTagsForEntry(entryId)
        if (tagCategoryIds.isNotEmpty()) {
            insertTagRefs(tagCategoryIds.map { CommonplaceEntryTagCrossRef(entryId, it) })
        }
        return entryId
    }

    @Delete
    suspend fun deleteEntry(entry: CommonplaceEntryEntity)
}

@Database(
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
    abstract fun commonplaceDao(): CommonplaceDao

    companion object {
        @Volatile
        private var INSTANCE: LocusDatabase? = null

        private val MIGRATION_1_2 = object : Migration(1, 2) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE tasks ADD COLUMN recurrenceInterval INTEGER NOT NULL DEFAULT 1")
            }
        }

        private val MIGRATION_2_3 = object : Migration(2, 3) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL("ALTER TABLE ideas ADD COLUMN deletedAt INTEGER DEFAULT NULL")
                db.execSQL("ALTER TABLE commonplace_entries ADD COLUMN deletedAt INTEGER DEFAULT NULL")
            }
        }

        fun getInstance(context: Context): LocusDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    LocusDatabase::class.java,
                    "locus.db"
                )
                    .addMigrations(MIGRATION_1_2, MIGRATION_2_3)
                    .addCallback(SeedCallback(context.applicationContext))
                    .build()
                    .also { INSTANCE = it }
            }
        }
    }

    private class SeedCallback(private val appContext: Context) : Callback() {
        override fun onCreate(db: SupportSQLiteDatabase) {
            super.onCreate(db)
            CoroutineScope(Dispatchers.IO).launch {
                val database = getInstance(appContext)
                val catDao = database.categoryDao()

                val personalId = catDao.insert(CategoryEntity(module = AppModule.TASKS, name = "Personal", colorHex = "#4A7C59", shoppingMode = false, sortOrder = 0))
                catDao.insert(CategoryEntity(module = AppModule.TASKS, name = "Work", colorHex = "#5A738E", shoppingMode = false, sortOrder = 1))
                val groceriesId = catDao.insert(CategoryEntity(module = AppModule.TASKS, name = "Groceries", colorHex = "#6E7F4F", shoppingMode = true, sortOrder = 2))

                val inboxId = catDao.insert(CategoryEntity(module = AppModule.IDEAS, name = "Inbox", colorHex = "#575550", sortOrder = 0))
                catDao.insert(CategoryEntity(module = AppModule.IDEAS, name = "Writing", colorHex = "#7C5873", sortOrder = 1))
                catDao.insert(CategoryEntity(module = AppModule.IDEAS, name = "Projects", colorHex = "#B87D2B", sortOrder = 2))

                val poemsId = catDao.insert(CategoryEntity(module = AppModule.COMMONPLACE, name = "Poems", colorHex = "#A85542", sortOrder = 0))
                val booksId = catDao.insert(CategoryEntity(module = AppModule.COMMONPLACE, name = "Books", colorHex = "#5A738E", sortOrder = 1))
                catDao.insert(CategoryEntity(module = AppModule.COMMONPLACE, name = "Magazines", colorHex = "#B87D2B", sortOrder = 2))

                // Starter examples so the first launch feels alive
                database.taskDao().upsert(
                    TaskEntity(
                        title = "Try checking off a weekly recurring task",
                        categoryId = personalId,
                        dueDateEpochDay = LocalDate.now().toEpochDay(),
                        recurrence = RecurrenceRule.WEEKLY,
                        notes = "Checking this off advances its due date by 1 week automatically."
                    )
                )
                database.taskDao().upsert(
                    TaskEntity(title = "Coffee beans", categoryId = groceriesId)
                )
                database.ideaDao().upsert(
                    IdeaEntity(
                        text = "Welcome to Locus. Tap any idea to edit, archive, or promote it into a Task.",
                        categoryId = inboxId
                    )
                )
                database.commonplaceDao().saveEntryWithTags(
                    CommonplaceEntryEntity(
                        text = "Simplicity is about subtracting the obvious and adding the meaningful.",
                        isPoem = false,
                        author = "John Maeda",
                        source = "The Laws of Simplicity",
                        marginalia = "A good north star for keeping Locus calm and uncluttered."
                    ),
                    listOf(booksId)
                )
                database.commonplaceDao().saveEntryWithTags(
                    CommonplaceEntryEntity(
                        text = "I don't know exactly what a prayer is.\nI do know how to pay attention, how to fall down\ninto the grass, how to kneel down in the grass,\nhow to be idle and blessed, how to stroll through the fields.",
                        isPoem = true,
                        author = "Mary Oliver",
                        source = "The Summer Day",
                        marginalia = "Poems preserve exact line breaks in the reader."
                    ),
                    listOf(poemsId)
                )
            }
        }
    }
}
