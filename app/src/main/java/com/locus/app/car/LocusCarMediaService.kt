package com.locus.app.car

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.os.Build
import android.os.Bundle
import android.support.v4.media.MediaBrowserCompat
import android.support.v4.media.MediaDescriptionCompat
import android.support.v4.media.MediaMetadataCompat
import android.support.v4.media.session.MediaSessionCompat
import android.support.v4.media.session.PlaybackStateCompat
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import androidx.media.MediaBrowserServiceCompat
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
 * Android Auto MediaBrowserService that exposes a one-tap "Record Idea" action.
 * Because Android Auto allows sideloaded Media apps in real vehicles (when Unknown Sources
 * is enabled in Android Auto Developer Settings), this lets you record voice ideas
 * hands-free from your car screen or steering wheel play/pause button.
 */
class LocusCarMediaService : MediaBrowserServiceCompat() {

    companion object {
        private const val ROOT_ID = "locus_car_root"
        private const val MEDIA_ID_RECORD = "locus_record_idea"
        private const val MEDIA_ID_CANCEL = "locus_cancel_recording"
        private const val CHANNEL_ID = "locus_car_recording"
        private const val NOTIF_ID = 4201
    }

    private lateinit var mediaSession: MediaSessionCompat
    private lateinit var audioManager: AudioManager
    private var focusRequest: AudioFocusRequest? = null

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val ioScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private var recorder: WavAudioRecorder? = null
    private var timerJob: Job? = null
    private var isRecording = false
    private var elapsedSec = 0
    private var statusSubtitle = "Tap to record a voice idea offline"

    override fun onCreate() {
        super.onCreate()
        audioManager = getSystemService(Context.AUDIO_SERVICE) as AudioManager
        createNotificationChannel()

        mediaSession = MediaSessionCompat(this, "LocusCarMediaService").apply {
            setCallback(sessionCallback)
            isActive = true
        }
        sessionToken = mediaSession.sessionToken
        updateSessionIdle()
    }

    override fun onDestroy() {
        timerJob?.cancel()
        if (isRecording) {
            recorder?.cancel()
            isRecording = false
            abandonCarAudioFocus()
        }
        mediaSession.isActive = false
        mediaSession.release()
        serviceScope.cancel()
        super.onDestroy()
    }

    override fun onGetRoot(
        clientPackageName: String,
        clientUid: Int,
        rootHints: Bundle?
    ): BrowserRoot {
        val extras = Bundle().apply {
            putInt("android.media.browse.CONTENT_STYLE_BROWSABLE_HINT", 1)
            putInt("android.media.browse.CONTENT_STYLE_PLAYABLE_HINT", 1)
        }
        return BrowserRoot(ROOT_ID, extras)
    }

    override fun onLoadChildren(
        parentId: String,
        result: Result<MutableList<MediaBrowserCompat.MediaItem>>
    ) {
        if (parentId != ROOT_ID) {
            result.sendResult(mutableListOf())
            return
        }

        val items = mutableListOf<MediaBrowserCompat.MediaItem>()

        val primaryTitle = if (isRecording) {
            "Stop & Save Idea (${formatSec(elapsedSec)})"
        } else {
            "Record Idea"
        }
        val primarySubtitle = if (isRecording) {
            "Listening… Tap to save & transcribe"
        } else {
            statusSubtitle
        }

        val recordDesc = MediaDescriptionCompat.Builder()
            .setMediaId(MEDIA_ID_RECORD)
            .setTitle(primaryTitle)
            .setSubtitle(primarySubtitle)
            .build()
        items.add(MediaBrowserCompat.MediaItem(recordDesc, MediaBrowserCompat.MediaItem.FLAG_PLAYABLE))

        if (isRecording) {
            val cancelDesc = MediaDescriptionCompat.Builder()
                .setMediaId(MEDIA_ID_CANCEL)
                .setTitle("Cancel Recording")
                .setSubtitle("Discard current voice memo")
                .build()
            items.add(MediaBrowserCompat.MediaItem(cancelDesc, MediaBrowserCompat.MediaItem.FLAG_PLAYABLE))
        }

        result.sendResult(items)
    }

    private val sessionCallback = object : MediaSessionCompat.Callback() {
        override fun onPlay() {
            if (!isRecording) startRecording()
        }

        override fun onPause() {
            if (isRecording) stopAndSaveRecording()
        }

        override fun onStop() {
            if (isRecording) stopAndSaveRecording()
        }

        override fun onPlayFromMediaId(mediaId: String?, extras: Bundle?) {
            when (mediaId) {
                MEDIA_ID_RECORD -> {
                    if (isRecording) stopAndSaveRecording() else startRecording()
                }
                MEDIA_ID_CANCEL -> {
                    if (isRecording) cancelRecording()
                }
                else -> {
                    if (!isRecording) startRecording()
                }
            }
        }
    }

    private fun startRecording() {
        val hasPerm = ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.RECORD_AUDIO
        ) == PackageManager.PERMISSION_GRANTED

        if (!hasPerm) {
            statusSubtitle = "Open Locus on phone & allow microphone"
            updateSessionError("Open Locus on phone once to allow microphone access")
            notifyChildrenChanged(ROOT_ID)
            return
        }

        requestCarAudioFocus()
        startForegroundMic()

        val rec = WavAudioRecorder(this)
        if (!rec.start()) {
            stopForeground(STOP_FOREGROUND_REMOVE)
            abandonCarAudioFocus()
            statusSubtitle = "Microphone busy — tap to retry"
            updateSessionError("Could not start microphone")
            notifyChildrenChanged(ROOT_ID)
            return
        }

        recorder = rec
        isRecording = true
        elapsedSec = 0
        statusSubtitle = "Recording…"
        updateSessionRecording()
        notifyChildrenChanged(ROOT_ID)

        timerJob?.cancel()
        timerJob = serviceScope.launch {
            while (isActive && isRecording) {
                delay(1000)
                elapsedSec++
                updateSessionRecording()
                notifyChildrenChanged(ROOT_ID)
            }
        }
    }

    private fun cancelRecording() {
        timerJob?.cancel()
        recorder?.cancel()
        recorder = null
        isRecording = false
        stopForeground(STOP_FOREGROUND_REMOVE)
        abandonCarAudioFocus()
        statusSubtitle = "Recording cancelled · Tap to record"
        updateSessionIdle()
        notifyChildrenChanged(ROOT_ID)
    }

    private fun stopAndSaveRecording() {
        timerJob?.cancel()
        val saved = recorder?.stopAndSave()
        recorder = null
        isRecording = false
        stopForeground(STOP_FOREGROUND_REMOVE)
        abandonCarAudioFocus()

        if (saved == null) {
            statusSubtitle = "Could not save · Tap to try again"
            updateSessionIdle()
            notifyChildrenChanged(ROOT_ID)
            return
        }

        val (relativePath, durationSec) = saved
        val appCtx = applicationContext
        val whisperReady = WhisperEngine.isModelReady(appCtx)

        statusSubtitle = if (whisperReady) {
            "Saved (${formatSec(durationSec)}) · Transcribing offline…"
        } else {
            "Voice memo saved (${formatSec(durationSec)}) to Ideas"
        }
        updateSessionIdle()
        notifyChildrenChanged(ROOT_ID)

        ioScope.launch {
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
                        serviceScope.launch {
                            if (!isRecording) {
                                statusSubtitle = "Transcribed & saved to Ideas"
                                updateSessionIdle()
                                notifyChildrenChanged(ROOT_ID)
                            }
                        }
                    }.onFailure {
                        db.ideaDao().upsert(current.copy(transcriptionStatus = TranscriptionStatus.FAILED))
                    }
                }
            }
        }
    }

    private fun updateSessionRecording() {
        val state = PlaybackStateCompat.Builder()
            .setActions(
                PlaybackStateCompat.ACTION_PAUSE or
                    PlaybackStateCompat.ACTION_STOP or
                    PlaybackStateCompat.ACTION_PLAY_PAUSE or
                    PlaybackStateCompat.ACTION_PLAY_FROM_MEDIA_ID
            )
            .setState(PlaybackStateCompat.STATE_PLAYING, elapsedSec * 1000L, 1.0f)
            .build()
        mediaSession.setPlaybackState(state)

        val meta = MediaMetadataCompat.Builder()
            .putString(MediaMetadataCompat.METADATA_KEY_MEDIA_ID, MEDIA_ID_RECORD)
            .putString(MediaMetadataCompat.METADATA_KEY_TITLE, "Recording Idea · ${formatSec(elapsedSec)}")
            .putString(MediaMetadataCompat.METADATA_KEY_ARTIST, "Tap Pause / Stop to save to Locus")
            .build()
        mediaSession.setMetadata(meta)
    }

    private fun updateSessionIdle() {
        val state = PlaybackStateCompat.Builder()
            .setActions(
                PlaybackStateCompat.ACTION_PLAY or
                    PlaybackStateCompat.ACTION_PLAY_PAUSE or
                    PlaybackStateCompat.ACTION_PLAY_FROM_MEDIA_ID
            )
            .setState(PlaybackStateCompat.STATE_PAUSED, 0L, 0f)
            .build()
        mediaSession.setPlaybackState(state)

        val meta = MediaMetadataCompat.Builder()
            .putString(MediaMetadataCompat.METADATA_KEY_MEDIA_ID, MEDIA_ID_RECORD)
            .putString(MediaMetadataCompat.METADATA_KEY_TITLE, "Record Idea")
            .putString(MediaMetadataCompat.METADATA_KEY_ARTIST, statusSubtitle)
            .build()
        mediaSession.setMetadata(meta)
    }

    private fun updateSessionError(message: String) {
        val state = PlaybackStateCompat.Builder()
            .setActions(PlaybackStateCompat.ACTION_PLAY or PlaybackStateCompat.ACTION_PLAY_FROM_MEDIA_ID)
            .setState(PlaybackStateCompat.STATE_ERROR, 0L, 0f)
            .setErrorMessage(PlaybackStateCompat.ERROR_CODE_APP_ERROR, message)
            .build()
        mediaSession.setPlaybackState(state)
    }

    private fun requestCarAudioFocus() {
        val attrs = AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE)
            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
            .build()
        val req = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_EXCLUSIVE)
            .setAudioAttributes(attrs)
            .build()
        focusRequest = req
        audioManager.requestAudioFocus(req)
    }

    private fun abandonCarAudioFocus() {
        focusRequest?.let { audioManager.abandonAudioFocusRequest(it) }
        focusRequest = null
    }

    private fun createNotificationChannel() {
        val mgr = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val channel = NotificationChannel(
            CHANNEL_ID,
            "Car Voice Recording",
            NotificationManager.IMPORTANCE_LOW
        )
        mgr.createNotificationChannel(channel)
    }

    private fun startForegroundMic() {
        val notification: Notification = NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_qs_mic)
            .setContentTitle("Locus")
            .setContentText("Recording voice idea from car…")
            .setOngoing(true)
            .build()

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            startForeground(NOTIF_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        } else {
            startForeground(NOTIF_ID, notification)
        }
    }

    private fun formatSec(sec: Int): String {
        val s = sec.coerceAtLeast(0)
        return "%d:%02d".format(s / 60, s % 60)
    }
}
