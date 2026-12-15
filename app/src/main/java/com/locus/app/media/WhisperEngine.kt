package com.locus.app.media

import android.content.Context
import com.k2fsa.sherpa.onnx.FeatureConfig
import com.k2fsa.sherpa.onnx.OfflineModelConfig
import com.k2fsa.sherpa.onnx.OfflineRecognizer
import com.k2fsa.sherpa.onnx.OfflineRecognizerConfig
import com.k2fsa.sherpa.onnx.OfflineWhisperModelConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Manages the on-device Whisper small.en (int8) model and offline transcription
 * via Sherpa-ONNX. Once downloaded in Settings, transcription is 100% offline.
 */
class WhisperEngine(private val context: Context) {

    private val modelDir = File(context.filesDir, "models/whisper-small-en")
    private val encoderFile = File(modelDir, "small.en-encoder.int8.onnx")
    private val decoderFile = File(modelDir, "small.en-decoder.int8.onnx")
    private val tokensFile = File(modelDir, "small.en-tokens.txt")

    private val downloadSpecs = listOf(
        Triple(
            "Tokens",
            tokensFile,
            "https://huggingface.co/csukuangfj/sherpa-onnx-whisper-small.en/resolve/main/small.en-tokens.txt"
        ),
        Triple(
            "Encoder (~112 MB)",
            encoderFile,
            "https://huggingface.co/csukuangfj/sherpa-onnx-whisper-small.en/resolve/main/small.en-encoder.int8.onnx"
        ),
        Triple(
            "Decoder (~262 MB)",
            decoderFile,
            "https://huggingface.co/csukuangfj/sherpa-onnx-whisper-small.en/resolve/main/small.en-decoder.int8.onnx"
        )
    )

    @Volatile
    private var recognizer: OfflineRecognizer? = null

    fun isModelReady(): Boolean =
        encoderFile.exists() && encoderFile.length() > 1_000_000L &&
            decoderFile.exists() && decoderFile.length() > 1_000_000L &&
            tokensFile.exists() && tokensFile.length() > 1_000L

    suspend fun downloadModel(onProgress: (Float, String) -> Unit) = withContext(Dispatchers.IO) {
        modelDir.mkdirs()
        val totalFiles = downloadSpecs.size

        downloadSpecs.forEachIndexed { index, (label, target, urlStr) ->
            if (target.exists() && target.length() > 1_000L) {
                onProgress((index + 1f) / totalFiles, "$label ready")
                return@forEachIndexed
            }

            onProgress(index.toFloat() / totalFiles, "Downloading $label…")
            val partFile = File(modelDir, "${target.name}.part")
            val conn = (URL(urlStr).openConnection() as HttpURLConnection).apply {
                instanceFollowRedirects = true
                connectTimeout = 20_000
                readTimeout = 60_000
                setRequestProperty("User-Agent", "LocusAndroid/0.2.5")
            }

            try {
                conn.connect()
                if (conn.responseCode !in 200..299) {
                    throw IllegalStateException("HTTP ${conn.responseCode} while downloading $label")
                }
                val contentLen = conn.contentLengthLong
                var downloaded = 0L
                val buf = ByteArray(32 * 1024)

                conn.inputStream.use { input ->
                    FileOutputStream(partFile).use { output ->
                        while (true) {
                            val read = input.read(buf)
                            if (read <= 0) break
                            output.write(buf, 0, read)
                            downloaded += read
                            if (contentLen > 0) {
                                val fileFrac = (downloaded.toFloat() / contentLen.toFloat()).coerceIn(0f, 1f)
                                val overall = (index + fileFrac) / totalFiles
                                val mbDone = downloaded / (1024 * 1024)
                                val mbTotal = contentLen / (1024 * 1024)
                                onProgress(overall, "Downloading $label (${mbDone}/${mbTotal} MB)")
                            }
                        }
                    }
                }
                if (!partFile.renameTo(target)) {
                    partFile.copyTo(target, overwrite = true)
                    partFile.delete()
                }
            } catch (e: Exception) {
                partFile.delete()
                throw e
            } finally {
                conn.disconnect()
            }
        }
        onProgress(1f, "Whisper small.en ready")
    }

    fun deleteModel() {
        release()
        modelDir.deleteRecursively()
    }

    @Synchronized
    private fun getOrCreateRecognizer(): OfflineRecognizer {
        recognizer?.let { return it }
        require(isModelReady()) { "Whisper model is not downloaded yet." }
        val config = OfflineRecognizerConfig(
            featConfig = FeatureConfig(sampleRate = 16000, featureDim = 80),
            modelConfig = OfflineModelConfig(
                whisper = OfflineWhisperModelConfig(
                    encoder = encoderFile.absolutePath,
                    decoder = decoderFile.absolutePath,
                    language = "en",
                    task = "transcribe"
                ),
                tokens = tokensFile.absolutePath,
                numThreads = 4,
                provider = "cpu"
            )
        )
        return OfflineRecognizer(assetManager = null, config = config).also { recognizer = it }
    }

    /**
     * Transcribes a 16 kHz mono 16-bit PCM WAV file completely offline.
     * Automatically chunks recordings longer than 28 seconds so Whisper never truncates.
     */
    suspend fun transcribeWav(wavPath: String): String = withContext(Dispatchers.Default) {
        val samples = readWavToFloatSamples(File(wavPath))
        if (samples.isEmpty()) return@withContext ""

        val rec = getOrCreateRecognizer()
        val chunkSize = 28 * 16000 // 28 seconds per Whisper window
        val parts = mutableListOf<String>()

        var offset = 0
        while (offset < samples.size) {
            val end = minOf(offset + chunkSize, samples.size)
            val chunk = samples.copyOfRange(offset, end)
            val stream = rec.createStream()
            try {
                stream.acceptWaveform(chunk, 16000)
                rec.decode(stream)
                val piece = rec.getResult(stream).text.trim()
                if (piece.isNotEmpty()) parts.add(piece)
            } finally {
                stream.release()
            }
            offset = end
        }
        parts.joinToString(" ").trim()
    }

    private fun readWavToFloatSamples(file: File): FloatArray {
        val bytes = file.readBytes()
        if (bytes.size <= 44) return FloatArray(0)
        val pcmLen = bytes.size - 44
        val sampleCount = pcmLen / 2
        val bb = ByteBuffer.wrap(bytes, 44, sampleCount * 2).order(ByteOrder.LITTLE_ENDIAN)
        val out = FloatArray(sampleCount)
        for (i in 0 until sampleCount) {
            out[i] = bb.short / 32768.0f
        }
        return out
    }

    fun release() {
        try {
            recognizer?.release()
        } catch (_: Exception) {
        }
        recognizer = null
    }
}
