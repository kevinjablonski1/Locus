package com.locus.app.car

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import androidx.car.app.CarAppService
import androidx.car.app.CarContext
import androidx.car.app.CarToast
import androidx.car.app.Screen
import androidx.car.app.Session
import androidx.car.app.model.Action
import androidx.car.app.model.CarColor
import androidx.car.app.model.CarIcon
import androidx.car.app.model.MessageTemplate
import androidx.car.app.model.Template
import androidx.car.app.validation.HostValidator
import androidx.core.content.ContextCompat
import androidx.core.graphics.drawable.IconCompat
import androidx.lifecycle.DefaultLifecycleObserver
import androidx.lifecycle.LifecycleOwner
import com.locus.app.R
import com.locus.app.audio.WavAudioRecorder
import com.locus.app.audio.WhisperEngine
import com.locus.app.data.local.AppModule
import com.locus.app.data.local.IdeaEntity
import com.locus.app.data.local.LocusDatabase
import com.locus.app.data.local.TranscriptionStatus
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

/**
 * Minimal Android Auto CarAppService exposing a single-tap "Record Idea" screen.
 * Saves 16 kHz WAV memos straight to Room and transcribes offline with Whisper small.en.
 */
class LocusCarAppService : CarAppService() {

    override fun createHostValidator(): HostValidator {
        // Allows sideloaded personal APK when Unknown Sources is enabled in Android Auto
        return HostValidator.ALLOW_ALL_HOSTS_VALIDATOR
    }

    override fun onCreateSession(): Session {
        return object : Session() {
            override fun onCreateScreen(intent: Intent): Screen {
                return LocusCarRecordScreen(carContext)
            }
        }
    }
}

private class LocusCarRecordScreen(carContext: CarContext) : Screen(carContext) {

    private val uiScope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val backgroundScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private var recorder: WavAudioRecorder? = null
    private var timerJob: Job? = null
    private var isRecording: Boolean = false
    private var elapsedSec: Int = 0
    private var statusMessage: String = "Tap below to record a voice idea hands-free."

    init {
        lifecycle.addObserver(object : DefaultLifecycleObserver {
            override fun onDestroy(owner: LifecycleOwner) {
                timerJob?.cancel()
                if (isRecording) {
                    recorder?.cancel()
                    isRecording = false
                }
                uiScope.cancel()
            }
        })
    }

    override fun onGetTemplate(): Template {
        val micIcon = CarIcon.Builder(
            IconCompat.createWithResource(carContext, R.drawable.ic_qs_mic)
        ).setTint(if (isRecording) CarColor.RED else CarColor.PRIMARY).build()

        return if (isRecording) {
            val stopAction = Action.Builder()
                .setTitle("Stop & Save")
                .setBackgroundColor(CarColor.RED)
                .setOnClickListener { stopAndSaveRecording() }
                .build()

            val cancelAction = Action.Builder()
                .setTitle("Cancel")
                .setOnClickListener { cancelRecording() }
                .build()

            MessageTemplate.Builder("Listening · ${formatCarSeconds(elapsedSec)}\nTap Stop & Save when finished.")
                .setTitle("Recording Idea")
                .setHeaderAction(Action.APP_ICON)
                .setIcon(micIcon)
                .addAction(stopAction)
                .addAction(cancelAction)
                .build()
        } else {
            val recordAction = Action.Builder()
                .setTitle("Record Idea")
                .setBackgroundColor(CarColor.PRIMARY)
                .setOnClickListener { startRecording() }
                .build()

            MessageTemplate.Builder(statusMessage)
                .setTitle("Locus")
                .setHeaderAction(Action.APP_ICON)
                .setIcon(micIcon)
                .addAction(recordAction)
                .build()
        }
    }

    private fun startRecording() {
        val hasPerm = ContextCompat.checkSelfPermission(
            carContext,
            Manifest.permission.RECORD_AUDIO
        ) == PackageManager.PERMISSION_GRANTED

        if (!hasPerm) {
            statusMessage = "Open Locus on your phone once and allow microphone access."
            CarToast.makeText(carContext, "Microphone permission needed on phone", CarToast.LENGTH_LONG).show()
            invalidate()
            return
        }

        val rec = WavAudioRecorder(carContext)
        if (!rec.start()) {
            statusMessage = "Could not access microphone. Try again."
            invalidate()
            return
        }

        recorder = rec
        isRecording = true
        elapsedSec = 0
        timerJob?.cancel()
        timerJob = uiScope.launch {
            while (isActive && isRecording) {
                delay(1000)
                elapsedSec++
                invalidate()
            }
        }
        invalidate()
    }

    private fun cancelRecording() {
        timerJob?.cancel()
        recorder?.cancel()
        recorder = null
        isRecording = false
        statusMessage = "Recording cancelled. Tap below to record an idea."
        invalidate()
    }

    private fun stopAndSaveRecording() {
        timerJob?.cancel()
        val saved = recorder?.stopAndSave()
        recorder = null
        isRecording = false

        if (saved == null) {
            statusMessage = "Could not save recording. Tap to try again."
            invalidate()
            return
        }

        val (relativePath, durationSec) = saved
        val appCtx = carContext.applicationContext
        val whisperReady = WhisperEngine.isModelReady(appCtx)

        statusMessage = if (whisperReady) {
            "Saved (${formatCarSeconds(durationSec)}). Transcribing offline…"
        } else {
            "Voice memo saved (${formatCarSeconds(durationSec)}) to Ideas."
        }
        CarToast.makeText(carContext, "Idea saved", CarToast.LENGTH_SHORT).show()
        invalidate()

        backgroundScope.launch {
            val db = LocusDatabase.getInstance(appCtx)
            val ideaCats = db.categoryDao().getAllSnapshot().filter { it.module == AppModule.IDEAS }
            val inboxCatId = ideaCats.find { it.name.equals("Inbox", ignoreCase = true) }?.id
                ?: ideaCats.firstOrNull()?.id

            val initialText = if (whisperReady) {
                "Transcribing car voice memo offline…"
            } else {
                "Car voice memo (${durationSec}s)"
            }
            val ideaId = db.ideaDao().upsert(
                IdeaEntity(
                    text = initialText,
                    categoryId = inboxCatId,
                    audioFilePath = relativePath,
                    audioDurationSec = durationSec,
                    transcriptionStatus = if (whisperReady) TranscriptionStatus.PENDING else TranscriptionStatus.NONE
                )
            )

            if (whisperReady) {
                val res = WhisperEngine.transcribeWav(appCtx, relativePath)
                val current = db.ideaDao().getAllSnapshot().find { it.id == ideaId }
                if (current != null) {
                    res.onSuccess { transcript ->
                        val finalText = transcript.ifBlank { current.text }
                        db.ideaDao().upsert(
                            current.copy(text = finalText, transcriptionStatus = TranscriptionStatus.DONE)
                        )
                        uiScope.launch {
                            if (!isRecording) {
                                statusMessage = "Transcribed & saved to Ideas.\nTap below to record another."
                                invalidate()
                            }
                        }
                    }.onFailure {
                        db.ideaDao().upsert(current.copy(transcriptionStatus = TranscriptionStatus.FAILED))
                    }
                }
            }
        }
    }

    private fun formatCarSeconds(sec: Int): String {
        val s = sec.coerceAtLeast(0)
        return "%d:%02d".format(s / 60, s % 60)
    }
}
