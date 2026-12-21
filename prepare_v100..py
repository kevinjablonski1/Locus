#!/usr/bin/env python3
"""
Locus v1.0.0 Release & Repository Cleanup Script
  1. Bumps app/build.gradle.kts to versionCode = 100, versionName = "1.0.0".
  2. Upgrades .github/workflows/build-apk.yml to automatically publish a permanent
     GitHub Release with Locus-v1.0.0.apk attached whenever a v* tag is pushed.
  3. Writes a complete README.md in the repository root.
  4. Deletes all temporary scaffolding/patch scripts and design notes (including itself).
"""

from pathlib import Path
import re
import shutil
import sys

ROOT = Path.cwd()

WORKFLOW_YML = r"""name: Build Locus APK

on:
  push:
    branches: [ main ]
    tags: [ 'v*' ]
  workflow_dispatch:

permissions:
  contents: write

jobs:
  build:
    runs-on: ubuntu-latest
    env:
      LOCUS_KEYSTORE_BASE64: ${{ secrets.LOCUS_KEYSTORE_BASE64 }}
      LOCUS_KEYSTORE_PASSWORD: ${{ secrets.LOCUS_KEYSTORE_PASSWORD }}
      LOCUS_KEY_ALIAS: ${{ secrets.LOCUS_KEY_ALIAS }}
      LOCUS_KEY_PASSWORD: ${{ secrets.LOCUS_KEY_PASSWORD }}

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          java-version: '17'
          distribution: 'temurin'

      - name: Setup Gradle
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.9'

      - name: Download Sherpa-ONNX Android AAR
        run: |
          mkdir -p app/libs
          curl -fSL -o app/libs/sherpa-onnx.aar https://github.com/k2-fsa/sherpa-onnx/releases/download/v2.0.3/sherpa-onnx-2.0.3.aar

      - name: Build Signed Release APK
        run: |
          if [ -z "$LOCUS_KEYSTORE_BASE64" ] || [ -z "$LOCUS_KEYSTORE_PASSWORD" ] || [ -z "$LOCUS_KEY_ALIAS" ] || [ -z "$LOCUS_KEY_PASSWORD" ]; then
            echo "Error: Release signing secrets are missing in GitHub Actions Secrets." >&2
            exit 1
          fi
          echo "$LOCUS_KEYSTORE_BASE64" | base64 -d > app/locus-release.jks
          gradle assembleRelease
          rm -f app/locus-release.jks

      - name: Upload Signed Release APK Artifact
        uses: actions/upload-artifact@v4
        with:
          name: locus-release-apk
          path: app/build/outputs/apk/release/app-release.apk
          retention-days: 30

      - name: Prepare Named Release APK
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          cp app/build/outputs/apk/release/app-release.apk "Locus-${GITHUB_REF_NAME}.apk"

      - name: Publish GitHub Release
        if: startsWith(github.ref, 'refs/tags/v')
        uses: softprops/action-gh-release@v2
        with:
          name: "Locus ${{ github.ref_name }}"
          files: Locus-${{ github.ref_name }}.apk
          generate_release_notes: true
"""

README_MD = r"""# Locus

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
"""


def main() -> None:
    print("Preparing Locus v1.0.0 release & cleaning repository...")

    # 1. Bump versionCode = 100 and versionName = "1.0.0"
    gradle_path = ROOT / "app/build.gradle.kts"
    if not gradle_path.exists():
        sys.exit("ERROR: app/build.gradle.kts not found. Run this from the repository root.")
    gradle_text = gradle_path.read_text(encoding="utf-8")
    gradle_text, n1 = re.subn(r"versionCode\s*=\s*\d+", "versionCode = 100", gradle_text, count=1)
    gradle_text, n2 = re.subn(r'versionName\s*=\s*"[^"]+"', 'versionName = "1.0.0"', gradle_text, count=1)
    if n1 == 0 or n2 == 0:
        sys.exit("ERROR: Could not locate versionCode/versionName in app/build.gradle.kts")
    gradle_path.write_text(gradle_text, encoding="utf-8")
    print("  ✓ app/build.gradle.kts (versionCode = 100, versionName = \"1.0.0\")")

    # 2. Update GitHub Actions workflow to publish Releases on v* tags
    wf_path = ROOT / ".github/workflows/build-apk.yml"
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_path.write_text(WORKFLOW_YML, encoding="utf-8")
    print("  ✓ .github/workflows/build-apk.yml (GitHub Releases enabled for v* tags)")

    # 3. Write README.md
    readme_path = ROOT / "README.md"
    readme_path.write_text(README_MD, encoding="utf-8")
    print("  ✓ README.md")

    # 4. Remove stray scaffolding/patch scripts, design notes, and helper directories
    stray_files = [
        "setup_locus.py",
        "apply_v040.py",
        "apply_v041.py",
        "apply_v042.py",
        "apply_v043.py",
        "apply_v044.py",
        "locus_signing_guide.md",
        "weekly_blocks_design.md",
        "week_v041_design.md",
    ]
    for name in stray_files:
        p = ROOT / name
        if p.exists():
            p.unlink()
            print(f"  ✗ removed {name}")

    for extra_py in ROOT.glob("apply_v*.py"):
        extra_py.unlink()
        print(f"  ✗ removed {extra_py.name}")

    scripts_dir = ROOT / "scripts"
    if scripts_dir.exists() and scripts_dir.is_dir():
        shutil.rmtree(scripts_dir)
        print("  ✗ removed scripts/")

    # Self-delete prepare_v100.py so the repository root stays completely clean
    self_path = Path(__file__).resolve()
    if self_path.exists() and self_path.parent == ROOT.resolve():
        self_path.unlink()
        print(f"  ✗ removed {self_path.name}")

    print("\nLocus v1.0.0 is ready! Commit, tag, and push to publish your GitHub Release.")


if __name__ == "__main__":
    main()