package com.locus.app

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.locus.app.ui.LocusApp
import com.locus.app.ui.LocusViewModel
import com.locus.app.ui.WidgetLaunchAction

/**
 * Main entry point for Locus.
 * Handles incoming Share Sheet text, Home Screen widget / Quick Settings tile actions,
 * and keeps Android system bar icon contrast synced with Locus's Light/Dark theme.
 */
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
            val userPrefs by vm.userPrefs.collectAsStateWithLifecycle()
            val darkTheme = userPrefs.darkMode

            // Keep status bar & navigation bar icons readable in both Light and Dark Mode,
            // independent of the phone's system-wide dark theme setting.
            DisposableEffect(darkTheme) {
                val barStyle = if (darkTheme) {
                    SystemBarStyle.dark(Color.TRANSPARENT)
                } else {
                    SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT)
                }
                enableEdgeToEdge(
                    statusBarStyle = barStyle,
                    navigationBarStyle = barStyle
                )
                onDispose {}
            }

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
                incomingWidgetAction = WidgetLaunchAction("VOICE", nonce = System.nanoTime())
            }
            ACTION_OPEN_TASKS -> {
                val catId = intent.getLongExtra(EXTRA_CATEGORY_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction("TASKS", categoryId = catId, nonce = System.nanoTime())
            }
            ACTION_OPEN_NEW_TASK -> {
                val catId = intent.getLongExtra(EXTRA_CATEGORY_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction("NEW_TASK", categoryId = catId, nonce = System.nanoTime())
            }
            ACTION_OPEN_COMMONPLACE -> {
                val cpId = intent.getLongExtra(EXTRA_COMMONPLACE_ID, -1L)
                incomingWidgetAction = WidgetLaunchAction("COMMONPLACE", commonplaceId = cpId, nonce = System.nanoTime())
            }
        }
    }
}
