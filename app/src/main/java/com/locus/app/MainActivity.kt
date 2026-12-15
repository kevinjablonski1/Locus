package com.locus.app

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.viewmodel.compose.viewModel
import com.locus.app.ui.LocusApp
import com.locus.app.ui.LocusViewModel
import com.locus.app.ui.WidgetLaunchAction

class MainActivity : ComponentActivity() {

    companion object {
        const val ACTION_OPEN_VOICE_RECORDER = "com.locus.app.action.OPEN_VOICE_RECORDER"
        const val ACTION_OPEN_TASKS = "com.locus.app.action.OPEN_TASKS"
        const val ACTION_OPEN_NEW_TASK = "com.locus.app.action.OPEN_NEW_TASK"
        const val ACTION_OPEN_COMMONPLACE = "com.locus.app.action.OPEN_COMMONPLACE"
        const val EXTRA_CATEGORY_ID = "extra_category_id"
        const val EXTRA_COMMONPLACE_ID = "extra_commonplace_id"
    }

    private var incomingSharedText by mutableStateOf<String?>(null)
    private var incomingWidgetAction by mutableStateOf<WidgetLaunchAction?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        handleIntent(intent)
        enableEdgeToEdge()
        setContent {
            val vm: LocusViewModel = viewModel()
            LocusApp(
                viewModel = vm,
                sharedText = incomingSharedText,
                onConsumeSharedText = { incomingSharedText = null },
                widgetAction = incomingWidgetAction,
                onConsumeWidgetAction = { incomingWidgetAction = null }
            )
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: Intent?) {
        when (intent?.action) {
            Intent.ACTION_SEND -> {
                if (intent.type == "text/plain") {
                    val text = intent.getStringExtra(Intent.EXTRA_TEXT)?.trim()
                    if (!text.isNullOrBlank()) {
                        incomingSharedText = text
                    }
                }
            }
            ACTION_OPEN_VOICE_RECORDER -> {
                incomingWidgetAction = WidgetLaunchAction(
                    type = "VOICE",
                    nonce = System.nanoTime()
                )
            }
            ACTION_OPEN_TASKS -> {
                val catId = intent.getLongExtra(EXTRA_CATEGORY_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction(
                    type = "TASKS",
                    categoryId = catId,
                    nonce = System.nanoTime()
                )
            }
            ACTION_OPEN_NEW_TASK -> {
                val catId = intent.getLongExtra(EXTRA_CATEGORY_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction(
                    type = "NEW_TASK",
                    categoryId = catId,
                    nonce = System.nanoTime()
                )
            }
            ACTION_OPEN_COMMONPLACE -> {
                val cpId = intent.getLongExtra(EXTRA_COMMONPLACE_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction(
                    type = "COMMONPLACE",
                    commonplaceId = cpId,
                    nonce = System.nanoTime()
                )
            }
        }
    }
}
