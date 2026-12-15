package com.locus.app.media

import android.annotation.SuppressLint
import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaPlayer
import android.media.MediaRecorder
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.io.File
import java.io.FileOutputStream
import java.io.RandomAccessFile
import kotlin.concurrent.thread
import kotlin.math.sqrt

/**
 * Records 16 kHz, 16-bit, mono PCM WAV files directly into filesDir/voice_memos/.
 * This is the exact audio format required by on-device Whisper (Phase 2B).
 */
class WavAudioRecorder(private val context: Context) {
    private val sampleRate = 16000
    private val channelConfig = AudioFormat.CHANNEL_IN_MONO
    private val audioFormat = AudioFormat.ENCODING_PCM_16BIT

    @Volatile private var isRecording = false
    private var audioRecord: AudioRecord? = null
    private var recordThread: Thread? = null
    private var outputFile: File? = null
    private var startTimeMs: Long = 0L

    private val _amplitude = MutableStateFlow(0f)
    val amplitude: StateFlow<Float> = _amplitude.asStateFlow()

    @SuppressLint("MissingPermission")
    fun start(): Boolean {
        if (isRecording) return false
        val minBuf = AudioRecord.getMinBufferSize(sampleRate, channelConfig, audioFormat)
        if (minBuf <= 0) return false
        val bufferSize = maxOf(minBuf * 2, 4096)

        val dir = File(context.filesDir, "voice_memos").apply { mkdirs() }
        val file = File(dir, "memo_${System.currentTimeMillis()}.wav")
        outputFile = file

        val recorder = AudioRecord(
            MediaRecorder.AudioSource.MIC,
            sampleRate,
            channelConfig,
            audioFormat,
            bufferSize
        )
        if (recorder.state != AudioRecord.STATE_INITIALIZED) {
            recorder.release()
            return false
        }

        audioRecord = recorder
        isRecording = true
        startTimeMs = System.currentTimeMillis()
        recorder.startRecording()

        recordThread = thread(start = true, name = "LocusWavRecorder") {
            val shortBuf = ShortArray(bufferSize / 2)
            val byteBuf = ByteArray(bufferSize)
            var totalAudioBytes = 0L

            try {
                FileOutputStream(file).use { fos ->
                    // Reserve 44 bytes for the WAV header
                    fos.write(ByteArray(44))
                    while (isRecording) {
                        val read = recorder.read(shortBuf, 0, shortBuf.size)
                        if (read > 0) {
                            var sumSq = 0.0
                            for (i in 0 until read) {
                                val s = shortBuf[i].toInt()
                                sumSq += s * s
                                byteBuf[i * 2] = (s and 0xFF).toByte()
                                byteBuf[i * 2 + 1] = ((s shr 8) and 0xFF).toByte()
                            }
                            fos.write(byteBuf, 0, read * 2)
                            totalAudioBytes += (read * 2)
                            val rms = sqrt(sumSq / read).toFloat()
                            _amplitude.value = (rms / 12000f).coerceIn(0f, 1f)
                        }
                    }
                }
                writeWavHeader(file, totalAudioBytes)
            } catch (_: Exception) {
                file.delete()
            } finally {
                _amplitude.value = 0f
            }
        }
        return true
    }

    fun stopAndSave(): Pair<String, Int>? {
        if (!isRecording) return null
        isRecording = false
        try {
            audioRecord?.stop()
        } catch (_: Exception) {
        }
        audioRecord?.release()
        audioRecord = null
        recordThread?.join(1500)
        recordThread = null

        val durationSec = maxOf(1, ((System.currentTimeMillis() - startTimeMs) / 1000L).toInt())
        val file = outputFile
        outputFile = null
        return if (file != null && file.exists() && file.length() > 44) {
            file.absolutePath to durationSec
        } else {
            file?.delete()
            null
        }
    }

    fun cancel() {
        isRecording = false
        try {
            audioRecord?.stop()
        } catch (_: Exception) {
        }
        audioRecord?.release()
        audioRecord = null
        recordThread?.join(1000)
        recordThread = null
        outputFile?.delete()
        outputFile = null
    }

    private fun writeWavHeader(file: File, totalAudioLen: Long) {
        val totalDataLen = totalAudioLen + 36
        val byteRate = sampleRate * 1 * 16 / 8
        val header = ByteArray(44)

        header[0] = 'R'.code.toByte(); header[1] = 'I'.code.toByte()
        header[2] = 'F'.code.toByte(); header[3] = 'F'.code.toByte()
        header[4] = (totalDataLen and 0xff).toByte()
        header[5] = ((totalDataLen shr 8) and 0xff).toByte()
        header[6] = ((totalDataLen shr 16) and 0xff).toByte()
        header[7] = ((totalDataLen shr 24) and 0xff).toByte()
        header[8] = 'W'.code.toByte(); header[9] = 'A'.code.toByte()
        header[10] = 'V'.code.toByte(); header[11] = 'E'.code.toByte()
        header[12] = 'f'.code.toByte(); header[13] = 'm'.code.toByte()
        header[14] = 't'.code.toByte(); header[15] = ' '.code.toByte()
        header[16] = 16; header[17] = 0; header[18] = 0; header[19] = 0
        header[20] = 1; header[21] = 0 // PCM
        header[22] = 1; header[23] = 0 // Mono
        header[24] = (sampleRate and 0xff).toByte()
        header[25] = ((sampleRate shr 8) and 0xff).toByte()
        header[26] = ((sampleRate shr 16) and 0xff).toByte()
        header[27] = ((sampleRate shr 24) and 0xff).toByte()
        header[28] = (byteRate and 0xff).toByte()
        header[29] = ((byteRate shr 8) and 0xff).toByte()
        header[30] = ((byteRate shr 16) and 0xff).toByte()
        header[31] = ((byteRate shr 24) and 0xff).toByte()
        header[32] = 2; header[33] = 0 // block align
        header[34] = 16; header[35] = 0 // bits per sample
        header[36] = 'd'.code.toByte(); header[37] = 'a'.code.toByte()
        header[38] = 't'.code.toByte(); header[39] = 'a'.code.toByte()
        header[40] = (totalAudioLen and 0xff).toByte()
        header[41] = ((totalAudioLen shr 8) and 0xff).toByte()
        header[42] = ((totalAudioLen shr 16) and 0xff).toByte()
        header[43] = ((totalAudioLen shr 24) and 0xff).toByte()

        RandomAccessFile(file, "rw").use { raf ->
            raf.seek(0)
            raf.write(header)
        }
    }
}

class VoiceMemoPlayer {
    private var mediaPlayer: MediaPlayer? = null

    private val _playingIdeaId = MutableStateFlow<Long?>(null)
    val playingIdeaId: StateFlow<Long?> = _playingIdeaId.asStateFlow()

    fun togglePlay(ideaId: Long, filePath: String) {
        if (_playingIdeaId.value == ideaId) {
            stop()
            return
        }
        stop()
        val file = File(filePath)
        if (!file.exists()) return
        try {
            val mp = MediaPlayer().apply {
                setDataSource(filePath)
                setOnCompletionListener {
                    stop()
                }
                prepare()
                start()
            }
            mediaPlayer = mp
            _playingIdeaId.value = ideaId
        } catch (_: Exception) {
            stop()
        }
    }

    fun rewind10s() {
        val mp = mediaPlayer ?: return
        try {
            val target = (mp.currentPosition - 10_000).coerceAtLeast(0)
            mp.seekTo(target)
        } catch (_: Exception) {
        }
    }

    fun stop() {
        try {
            mediaPlayer?.stop()
        } catch (_: Exception) {
        }
        mediaPlayer?.release()
        mediaPlayer = null
        _playingIdeaId.value = null
    }
}

fun formatSeconds(sec: Int?): String {
    val total = (sec ?: 0).coerceAtLeast(0)
    val m = total / 60
    val s = total % 60
    return "$m:${s.toString().padStart(2, '0')}"
}
