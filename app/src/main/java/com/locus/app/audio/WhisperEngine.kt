package com.locus.app.audio

import android.content.Context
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

object WhisperEngine {
    private const val BASE_URL = "https://huggingface.co/csukuangfj/sherpa-onnx-whisper-small.en/resolve/main"
    private val MODEL_FILES = listOf(
        "small.en-encoder.int8.onnx",
        "small.en-decoder.int8.onnx",
        "small.en-tokens.txt"
    )

    private fun modelDir(context: Context): File = File(context.filesDir, "whisper_small_en")

    fun isModelReady(context: Context): Boolean {
        val dir = modelDir(context)
        return MODEL_FILES.all { File(dir, it).let { f -> f.exists() && f.length() > 100 } }
    }

    fun deleteModel(context: Context) {
        modelDir(context).deleteRecursively()
    }

    suspend fun downloadModel(
        context: Context,
        onProgress: (Float, String) -> Unit
    ): Result<Unit> = withContext(Dispatchers.IO) {
        runCatching {
            val dir = modelDir(context).apply { mkdirs() }
            MODEL_FILES.forEachIndexed { idx, fileName ->
                val target = File(dir, fileName)
                val tmp = File(dir, "$fileName.part")
                val conn = (URL("$BASE_URL/$fileName").openConnection() as HttpURLConnection).apply {
                    instanceFollowRedirects = true
                    connectTimeout = 20_000
                    readTimeout = 60_000
                }
                val total = conn.contentLengthLong.coerceAtLeast(1L)
                var downloaded = 0L
                conn.inputStream.use { input ->
                    FileOutputStream(tmp).use { output ->
                        val buf = ByteArray(16 * 1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n <= 0) break
                            output.write(buf, 0, n)
                            downloaded += n
                            val fileFrac = (downloaded.toFloat() / total.toFloat()).coerceIn(0f, 1f)
                            val overall = ((idx + fileFrac) / MODEL_FILES.size.toFloat()).coerceIn(0f, 1f)
                            onProgress(overall, "Downloading $fileName (${(fileFrac * 100).toInt()}%)…")
                        }
                    }
                }
                conn.disconnect()
                if (target.exists()) target.delete()
                tmp.renameTo(target)
            }
            onProgress(1f, "Whisper small.en ready (100% offline)")
        }
    }

    suspend fun transcribeWav(context: Context, relativeWavPath: String): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            require(isModelReady(context)) { "Whisper model not installed" }
            val wavFile = File(context.filesDir, relativeWavPath)
            require(wavFile.exists()) { "Audio file missing" }

            val samples = readWav16kMono(wavFile)
            val dir = modelDir(context)
            val config = OfflineRecognizerConfig(
                modelConfig = OfflineModelConfig(
                    whisper = OfflineWhisperModelConfig(
                        encoder = File(dir, "small.en-encoder.int8.onnx").absolutePath,
                        decoder = File(dir, "small.en-decoder.int8.onnx").absolutePath,
                        language = "en",
                        task = "transcribe"
                    ),
                    tokens = File(dir, "small.en-tokens.txt").absolutePath,
                    numThreads = 2,
                    provider = "cpu"
                )
            )
            val recognizer = OfflineRecognizer(assetManager = null, config = config)
            try {
                val stream = recognizer.createStream()
                try {
                    stream.acceptWaveform(samples, sampleRate = 16000)
                    recognizer.decode(stream)
                    recognizer.getResult(stream).text.trim()
                } finally {
                    stream.release()
                }
            } finally {
                recognizer.release()
            }
        }
    }

    private fun readWav16kMono(file: File): FloatArray {
        val bytes = file.readBytes()
        if (bytes.size <= 44) return FloatArray(0)
        val count = (bytes.size - 44) / 2
        val bb = ByteBuffer.wrap(bytes, 44, count * 2).order(ByteOrder.LITTLE_ENDIAN)
        return FloatArray(count) { bb.short / 32768.0f }
    }
}
