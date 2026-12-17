package com.locus.app.audio

import android.annotation.SuppressLint
import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.io.File
import java.io.FileOutputStream
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.abs

/**
 * Records 16 kHz, 16-bit mono PCM WAV directly so Whisper can transcribe it
 * with zero format conversion.
 */
class WavAudioRecorder(private val context: Context) {
    private val sampleRate = 16000
    private var audioRecord: AudioRecord? = null
    private var recordingThread: Thread? = null
    @Volatile private var isRecording = false
    private var outputFile: File? = null
    private var startTimeMs: Long = 0L

    private val _amplitude = MutableStateFlow(0.15f)
    val amplitude: StateFlow<Float> = _amplitude

    @SuppressLint("MissingPermission")
    fun start(): Boolean {
        val dir = File(context.filesDir, "voice_memos").apply { mkdirs() }
        val file = File(dir, "idea_${System.currentTimeMillis()}.wav")
        outputFile = file

        val minBuf = AudioRecord.getMinBufferSize(
            sampleRate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT
        ).coerceAtLeast(4096)

        val recorder = AudioRecord(
            MediaRecorder.AudioSource.MIC,
            sampleRate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            minBuf * 2
        )
        if (recorder.state != AudioRecord.STATE_INITIALIZED) {
            recorder.release()
            return false
        }

        audioRecord = recorder
        isRecording = true
        startTimeMs = System.currentTimeMillis()
        recorder.startRecording()

        recordingThread = Thread {
            FileOutputStream(file).use { fos ->
                fos.write(ByteArray(44)) // placeholder WAV header
                val pcmBuffer = ShortArray(minBuf / 2)
                val byteBuffer = ByteArray(pcmBuffer.size * 2)
                var totalBytes = 0L

                while (isRecording) {
                    val read = recorder.read(pcmBuffer, 0, pcmBuffer.size)
                    if (read > 0) {
                        var peak = 0
                        for (i in 0 until read) {
                            val s = pcmBuffer[i]
                            val a = abs(s.toInt())
                            if (a > peak) peak = a
                            byteBuffer[i * 2] = (s.toInt() and 0xFF).toByte()
                            byteBuffer[i * 2 + 1] = ((s.toInt() shr 8) and 0xFF).toByte()
                        }
                        _amplitude.value = (peak / 18000f).coerceIn(0.12f, 1.0f)
                        fos.write(byteBuffer, 0, read * 2)
                        totalBytes += read * 2
                    }
                }
                fos.flush()
                writeWavHeader(file, totalBytes, sampleRate)
            }
        }.apply { start() }

        return true
    }

    fun stopAndSave(): Pair<String, Int>? {
        if (!isRecording) return null
        isRecording = false
        runCatching {
            audioRecord?.stop()
            recordingThread?.join(1500)
            audioRecord?.release()
        }
        audioRecord = null
        recordingThread = null

        val file = outputFile ?: return null
        outputFile = null
        val durationSec = ((System.currentTimeMillis() - startTimeMs) / 1000L).toInt().coerceAtLeast(1)
        return "voice_memos/${file.name}" to durationSec
    }

    fun cancel() {
        isRecording = false
        runCatching {
            audioRecord?.stop()
            recordingThread?.join(1000)
            audioRecord?.release()
        }
        audioRecord = null
        recordingThread = null
        outputFile?.delete()
        outputFile = null
    }

    private fun writeWavHeader(file: File, totalAudioLen: Long, sampleRate: Int) {
        val totalDataLen = totalAudioLen + 36
        val byteRate = sampleRate * 2L
        val header = ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN).apply {
            put("RIFF".toByteArray(Charsets.US_ASCII))
            putInt(totalDataLen.toInt())
            put("WAVE".toByteArray(Charsets.US_ASCII))
            put("fmt ".toByteArray(Charsets.US_ASCII))
            putInt(16)
            putShort(1)
            putShort(1)
            putInt(sampleRate)
            putInt(byteRate.toInt())
            putShort(2)
            putShort(16)
            put("data".toByteArray(Charsets.US_ASCII))
            putInt(totalAudioLen.toInt())
        }.array()

        RandomAccessFile(file, "rw").use { raf ->
            raf.seek(0)
            raf.write(header)
        }
    }
}
