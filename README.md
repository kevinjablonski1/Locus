# Locus

**Locus** is a calm, local-first personal workspace for Android that brings together **Tasks**, **Weekly Time-Blocking**, **Ideas & Offline Voice Memos**, and a **Commonplace Book** in one cohesive, distraction-free app.

Built for speed, privacy, and longevity, Locus runs **100% offline** with zero accounts, zero telemetry, and full data ownership via open JSON and Markdown exports.

---

## Core Modules

### 1. Tasks
- **Three-Horizon Focus:** Automatically organizes open tasks into **Due today** (including overdue items), **Due this week**, and **Due later**, with quick-pick presets (*Today*, *Tomorrow*, *This Week*, *This Month*, or a custom calendar date).
- **Shopping List Mode:** Any Task category can be toggled to *Shopping List Mode*, hiding due dates and enabling rapid-entry (`Enter` to keep adding items) plus one-tap **Uncheck All** for your next trip.
- **Flexible Recurring Tasks:** Supports *Daily*, *Weekdays (Mon–Fri)*, *Weekly*, *Monthly*, and *Yearly* schedules with custom intervals (e.g., *Every 3 days*, *Every 2 weeks*).
- **Live Focus Banner:** During scheduled work hours (Mon–Sat, 8 AM – 5 PM), displays a `Now: [Category]` pill at the top of Tasks—tap it to filter directly to that category.

### 2. Week (Time-Blocking)
- **Mon–Sat (8 AM – 5 PM) Schedule:** A 6-day × 9-hour grid linked directly to your non-shopping Task categories.
- **Tap-to-Paint Planning:** Select a category pill and tap hour slots to block your week; adjacent hours in the same category merge visually into clean vertical blocks.
- **Weekly Target Hours:** Optionally set a weekly hour target per category (e.g., `20h`) and track live allotment progress (`12 / 20h`) while building your schedule.
- **Sunday Planning Gate:** Prompts you on Sundays to set the upcoming Mon–Sat schedule, complete with one-tap **Copy Last Week**.
- **Locked View & Block Focus Sheet:** Once confirmed, the Week tab switches into an expanded, clean read view. Tap any block to edit its focus note and view or check off tasks in that category due this week.

### 3. Ideas & Offline Voice Memos
- **Instant Capture:** Jot typed thoughts or record 16 kHz mono WAV voice memos with a live amplitude visualizer.
- **100% Offline Whisper Transcription:** Download the quantized **Whisper `small.en`** model (~375 MB via Sherpa-ONNX) once in Settings to transcribe voice memos completely on-device with no internet connection.
- **Hands-Free Capture Everywhere:** Record voice ideas from the in-app mic button, the **Android Quick Settings Tile**, or **Android Auto** while driving.
- **Lifecycle Tools:** Play/pause with 10-second rewind, delete audio while keeping the transcript, archive older ideas, or **Promote to Task** in one tap.

### 4. Commonplace Book
- **Serif Reader:** A quiet reading space for quotes, book passages, magazine excerpts, and poetry, with quick text-size cycling (`Aa`).
- **Poem Mode:** Preserves exact stanza and line breaks across capture, OCR scanning, and reading views.
- **Offline Page Scanner (OCR):** Snap a page with your camera and tap detected text blocks to extract passages offline using on-device ML Kit Text Recognition.
- **Marginalia & Themes:** Record *Why This Mattered* alongside author, source/page, multi-select theme tags, and a top-bar **Random Passage** shuffle button.
- **Android Share Sheet Target:** Share highlighted text from any browser or reading app straight into Commonplace or Ideas.

---

## Android & Pixel Integrations

- **Home Screen Widgets (Jetpack Glance):**
  - **Locus Tasks Widget:** Interactive checklist showing overdue & due-today tasks with colored category labels, or switchable to any Shopping List right from the widget header.
  - **Locus Commonplace Widget:** Displays a passage from your Commonplace book with one-tap shuffle.
- **Quick Settings Tile:** Pull down the Android notification shade and tap **Record Idea** to jump straight into voice recording.
- **Android Auto Support:** Exposes a lightweight `MediaBrowserService` (`LocusCarMediaService`) so you can start and stop voice idea recordings from your car screen or steering wheel media controls (requires *Unknown sources* enabled in Android Auto Developer Settings for sideloaded installs).

---

## Design, Privacy & Data Ownership

- **Warm Minimalist Theme:** Paper-inspired Light Mode and Soft OLED Dark Mode, paired with 4-level font scaling (`S`, `M`, `L`, `XL`).
- **Full-Spectrum Category Colors:** Customize categories in place (with zero data loss) using a 2D HSV Saturation/Brightness picker, rainbow Hue slider, and live contrast preview.
- **Persistent Input Sheets:** Editor and voice-recording sheets lock against accidental swipe-down dismissal with explicit **Cancel** and **Save** actions.
- **Local Sync & Backups:**
  - Top-bar **Sync** button flushes SQLite's Write-Ahead Log (`wal_checkpoint(FULL)`), refreshes Home Screen widgets, and updates your configured backup folder.
  - Full **JSON Backup & Restore** (`locus-backup.json`) and human-readable **Markdown Export** (`locus-export.md`).
  - Optional **Weekly Auto-Backup** via `WorkManager` to any Storage Access Framework folder, plus a **Trash** view with Undo & Restore.

---

## Tech Stack & Project Structure

- **Language & UI:** Kotlin 2.0, Jetpack Compose, Material 3, Jetpack Glance
- **Storage:** Room (SQLite, schema v5 with migrations), Preferences DataStore, Storage Access Framework
- **On-Device ML & Audio:** Sherpa-ONNX (`whisper-small.en` int8), Google ML Kit Text Recognition (Latin, bundled/offline), Android `AudioRecord` (16 kHz PCM WAV), AndroidX Media (`MediaBrowserServiceCompat`)
- **Minimum SDK:** Android 10 (`API 29`) · **Target SDK:** Android 15 (`API 35`)

```text
app/src/main/java/com/locus/app/
├── MainActivity.kt                  # Entry point, Share Sheet & widget/tile intents
├── audio/
│   ├── WavAudioRecorder.kt          # Direct 16 kHz 16-bit mono WAV recorder
│   └── WhisperEngine.kt             # Offline Whisper small.en downloader & recognizer
├── car/
│   └── LocusCarMediaService.kt      # Hands-free Android Auto voice memo recorder
├── data/
│   ├── backup/BackupManager.kt      # JSON backup/restore, Markdown export & WorkManager
│   ├── local/LocusDatabase.kt       # Room entities, DAOs & schema migrations (v1–v5)
│   └── preferences/LocusPreferences.kt
├── ocr/
│   └── OcrHelper.kt                 # Offline ML Kit page scanner
├── tiles/
│   └── RecordIdeaTileService.kt     # Quick Settings "Record Idea" tile
├── ui/
│   ├── LocusApp.kt                  # Navigation, Tasks, Ideas, Commonplace, Search & Settings
│   ├── LocusViewModel.kt            # StateFlows, audio player, sync & backup actions
│   ├── WeekScreen.kt                # Weekly time-blocking grid, Block Focus sheet & HSV picker
│   └── theme/LocusTheme.kt          # Warm Minimalist color tokens & typography scaling
└── widgets/
    ├── LocusWidgets.kt              # Tasks & Commonplace Jetpack Glance widgets
    └── TaskWidgetConfigActivity.kt  # Per-widget list configuration dialog
```

---

## Building & Releasing

Locus builds automatically in the cloud via **GitHub Actions** (`.github/workflows/build-apk.yml`) using JDK 17 and Gradle 8.9.

### Required Repository Secrets (Release Signing)
Configure these four encrypted secrets under **Settings → Secrets and variables → Actions**:
- `LOCUS_KEYSTORE_BASE64` — Base64-encoded `.jks` release keystore
- `LOCUS_KEYSTORE_PASSWORD` — Keystore password
- `LOCUS_KEY_ALIAS` — Key alias
- `LOCUS_KEY_PASSWORD` — Key password

### Publishing a GitHub Release
Pushing any version tag matching `v*` builds a signed release APK and attaches `Locus-<tag>.apk` directly to **GitHub Releases**:

```bash
git tag v1.0.0
git push origin main --tags
```
