package com.locus.app.ocr

import android.content.Context
import android.net.Uri
import androidx.core.content.FileProvider
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import java.io.File

data class OcrBlock(
    val id: Int,
    val proseText: String,
    val linePreservedText: String
)

object OcrProcessor {
    fun createTempCaptureUri(context: Context): Uri {
        val dir = File(context.cacheDir, "ocr").apply { mkdirs() }
        val file = File(dir, "page_${System.currentTimeMillis()}.jpg")
        return FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
    }

    fun recognizeUri(
        context: Context,
        uri: Uri,
        onResult: (List<OcrBlock>) -> Unit,
        onError: (String) -> Unit
    ) {
        try {
            val image = InputImage.fromFilePath(context, uri)
            val recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
            recognizer.process(image)
                .addOnSuccessListener { visionText ->
                    val blocks = visionText.textBlocks.mapIndexedNotNull { idx, block ->
                        val lines = block.lines.map { it.text.trim() }.filter { it.isNotEmpty() }
                        if (lines.isEmpty()) null
                        else OcrBlock(
                            id = idx,
                            proseText = lines.joinToString(" "),
                            linePreservedText = lines.joinToString("\n")
                        )
                    }
                    onResult(blocks)
                }
                .addOnFailureListener { e ->
                    onError(e.localizedMessage ?: "OCR failed")
                }
        } catch (e: Exception) {
            onError(e.localizedMessage ?: "Could not open image")
        }
    }
}
