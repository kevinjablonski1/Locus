package com.locus.app.ocr

import android.content.Context
import android.net.Uri
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlin.coroutines.resume

data class OcrBlock(
    val id: Int,
    val proseText: String,
    val linePreservedText: String
)

object OcrHelper {
    suspend fun recognizeFromUri(context: Context, uri: Uri): List<OcrBlock> =
        suspendCancellableCoroutine { cont ->
            val image = runCatching { InputImage.fromFilePath(context, uri) }.getOrNull()
            if (image == null) {
                cont.resume(emptyList())
                return@suspendCancellableCoroutine
            }
            val recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
            recognizer.process(image)
                .addOnSuccessListener { visionText ->
                    val blocks = visionText.textBlocks.mapIndexedNotNull { idx, block ->
                        val lines = block.lines.map { it.text.trim() }.filter { it.isNotBlank() }
                        if (lines.isEmpty()) null
                        else OcrBlock(
                            id = idx,
                            proseText = lines.joinToString(" "),
                            linePreservedText = lines.joinToString("\n")
                        )
                    }
                    recognizer.close()
                    if (cont.isActive) cont.resume(blocks)
                }
                .addOnFailureListener {
                    recognizer.close()
                    if (cont.isActive) cont.resume(emptyList())
                }
        }
}
