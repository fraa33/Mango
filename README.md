# Mango
Mango is a native Windows tray utility for local, source-preserving file conversion. This is an initial functional build, not a fully verified 1.0 release.

## Run
If `Mango-Windows-x64.zip` is available on the [Releases page](https://github.com/fraa33/Mango/releases), download it, extract the complete folder and launch `Mango\Mango.exe`. If no packaged release is available, follow the development instructions below to build locally. For a local build, launch `dist\Mango\Mango.exe`. A visible Mango launch screen opens; choose a file to open the adaptive wheel with available targets from WEBP / PDF / MD / TXT / PNG / JPG / MP3 / MP4 / ICO. Unsupported targets and the source format are omitted. The tray icon also opens this screen. Keep the complete Mango folder, including `_internal`. No Python installation is needed for the packaged build. Right-click the orange **m** tray icon.

Select a file in Explorer and tap Alt, then click a radial format. During an Explorer drag, press Alt and drop onto a format. Escape dismisses the wheel. **Explorer interaction modes are implemented but not interactively verified.** Use **Convert files…** in the tray for explicit file selection.

Outputs always go beside their respective originals, including batches spanning multiple folders. Existing names receive `(2)`, `(3)`, etc. Originals are never modified. Failed temporary outputs are removed. A cancelled batch retains already completed outputs.

## Formats
- Images: JPEG, PNG, WebP, BMP, TIFF, AVIF, HEIC/HEIF input through Pillow/HEIF. Outputs are codec-dependent and listed dynamically. JPEG/BMP/PDF flatten alpha onto white. EXIF orientation is applied; ICC profiles are passed to image encoders. Animated/multipage image input currently exports its first frame.
- Choose PNG for JPG or JPEG input, or JPG for PNG input. Mango saves the converted image beside the original.
- PNG to ICO creates a transparent square icon with 16/24/32/48/64/128/256px sizes, preserving aspect ratio.
- Multiple images to one PDF. PDF to PNG/JPEG (all pages, 144 dpi), text extraction, split into single pages, extract selected pages into individual PDFs, merge selected PDFs. No OCR or editable PDF-to-DOCX.
- Audio: MP3, WAV, FLAC, OGG, M4A, AAC, Opus. MP3 to MP4 creates a black 640x360 video with AAC audio.
- Video: MP4, MOV, MKV, WebM, AVI input; MP4, WebM, MOV, MKV, GIF, MP3/WAV extraction. Requires **FFmpeg and FFprobe on PATH**. The tested machine has these installed. They are not redistributed. GIF uses a simple 12 fps / 640px conversion; no palette optimization. No hardware acceleration.
- Unsupported or incompatible mixed selections have no targets. Markdown and UTF-8 TXT inputs export PDF, PNG, WEBP and text. Markdown-to-TXT strips markup; TXT-to-MD escapes literal syntax. PDF-to-MD currently extracts plain text without reconstructing headings/tables. No OCR; image-to-MD/TXT are unavailable. Text documents render all pages into separate images. Embedded images/resources and raw HTML styling are omitted; all conversion stays local. Office formats remain unsupported.

## Settings
Tray settings control Alt-only activation, appearance, reduced motion and per-user Windows startup. Drag + Alt remains available. Settings use the current-user Windows registry through Qt QSettings. Startup is enabled by default and can be disabled in settings. Windows startup uses --background: no home window or startup balloon. Codec libraries load only on demand. Hidden wheels stop their timers and animations; completion animations run only while visible. No idle polling is used. No uploads, telemetry or runtime network operations.

## Development
Python 3.10+ on Windows. The commands below require Git and `uv` for environment creation and package installation. Start by cloning the repository:

```powershell
git clone https://github.com/fraa33/Mango.git
cd Mango
```

Then create the environment, run the app and build the package:

```powershell
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt pytest pyinstaller
.venv/Scripts/python.exe main.py
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m PyInstaller --noconfirm Mango.spec
```
See [TEST_REPORT.md](TEST_REPORT.md) for evidence and outstanding validation, [DECISIONS.md](DECISIONS.md) for architecture, [CHANGELOG.md](CHANGELOG.md) for change history, and [THIRD_PARTY.md](THIRD_PARTY.md) for licensing. This application is unsigned.

## Docs
- [FAQ](docs/faq.md) — common questions
- [Shortcuts](docs/shortcuts.md) — activation keys
- [Formats](docs/formats.md) — supported conversions
- [Troubleshooting](docs/troubleshooting.md) — common problems

## Limitations
Desktop Shell selection requires further validation. Shell automation may fail for virtual folders or unsupported Explorer tab configurations. Selected paths are only a preview during dragging; actual dropped URLs determine conversion. Qt supplies the Windows OLE drop target. A drop outside Mango cancels Mango conversion; Explorer retains its own normal move/copy semantics. Mango does not intercept or cancel an unrelated Explorer drop. Escape during a real drag also follows Explorer behavior.

Alt is observed, never swallowed. Editable focus and other applications are excluded, but multiselection, renaming, address bars and keyboard behavior require hands-on regression testing. Native selection lookup currently runs on the UI thread; slow Shell/network providers may delay activation. Progress reports files, not FFmpeg timeline percentage. Pillow operations cannot be interrupted mid-codec; cancellation takes effect before publication. Simultaneous successful earlier batch outputs are not rolled back on later errors.

Optional per-user installation: run Install-Mango.ps1 in PowerShell. It copies the built folder into LocalAppData Programs and creates a Start menu shortcut. The installation script is provided but has not been executed during validation.

Conversion feedback now uses an animated file card and a completion check only after output validation/publication. Reduced motion disables animation. Output location is always the original folder; the former custom output setting is ignored by the UI.

Measured packaged background idle on this machine: ~0.16% of one CPU core over a single 10s sample, 64.25 MiB working set (31.62 MiB private memory). These are observed values, not guarantees; see TEST_REPORT.md. The current Windows account has automatic Mango startup enabled. A real sign-in/reboot test remains pending.

## Manual conversion verification

Use disposable copies of representative files for this check; do not test against the only copy of important documents.

1. Convert a PNG to JPG and check that the source remains unchanged and that transparency is flattened onto white.
2. Repeat the conversion and confirm that the first output is not overwritten; a numbered filename should be created.
3. Try a batch with inputs in separate folders and check that each output appears beside its own source.
4. Cancel a batch and confirm that completed outputs remain, while unfinished temporary outputs are not published.
5. For audio or video, verify that FFmpeg and FFprobe are available on PATH and play the resulting file before relying on it.

These are manual checks to run, not newly verified test results.

## Activation troubleshooting
Alt is enabled in the current installation. Tap and release Alt with files selected in the foreground Explorer window; holding it longer or moving the pointer no longer invalidates the tap. Settings also allow F8 or Ctrl+Space. Mango's home/settings show keyboard-listener health and the last activation stage, including selected-file count. These status fields contain no keystroke history or filenames.
Fn is not a standard keyboard shortcut on every keyboard. A real Windows OEM Fn-event test on this machine registered successfully but received zero Fn events when the user pressed Fn. The user selected Alt instead. To repeat the optional test, install requirements-diagnostics.txt and run tools/diagnose_fn.py; the WinRT modules are not part of the normal app startup path.
