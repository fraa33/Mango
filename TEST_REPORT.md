# Mango verification report
Date: 2026-10-24

## IMPLEMENTED AND VERIFIED
- Six pytest tests pass: real image exports to all displayed image targets; JPEG transparency policy; Unicode/spaces; source preservation; filename conflicts; batch PDF creation, split, extract, render and merge; cancellation and failure temporary cleanup; FFmpeg exports across audio/video targets using generated fixtures.
- Native WH_KEYBOARD_LL hook installation and release verified in the live Windows process.
- Qt application startup/shutdown smoke passed from source.
- Wheel rendering and center/sector hit testing passed; wheel-preview.png visually inspected.
- PyInstaller produced dist/Mango/Mango.exe. Packaged startup/shutdown verified separately below.

## IMPLEMENTED BUT NOT VERIFIED
Actual Explorer selection + Shift, Shift+Enter, drag + Shift, persistent wheel after Shift release, genuine OLE file drops, source preservation during real Shell drag, Escape interaction with Explorer, desktop selections, edit-focus exclusions, settings/autostart, inaccessible/network paths, two monitors, high DPI, tray clicks and repeated interactive conversions. Automation tests do not establish these behaviors.

## PARTIALLY IMPLEMENTED
Animations (opening fade only), progress (per-file), document support (PDF only), format detection (extension-based until decoder validation), cancellation (between codec operations), state management (wheel visibility and drag flags rather than full explicit state machine), compatibility gating (FFmpeg availability rather than runtime encoder inventory).

## NOT IMPLEMENTED
Office/TXT/Markdown/HTML/CSV/XLSX/PPTX conversions, PDF-to-DOCX/OCR, compression/resizing/metadata tools, configurable arbitrary shortcuts, hover/closing/success animations, signed installer, performance benchmarks.

## Manual acceptance procedure
1. Launch Mango, select a JPG in Explorer, tap/release Shift. Confirm PNG appears. Click PNG; inspect output and source hashes.
2. Repeat using Shift+Enter, then actual drag + Shift. Release Shift before dropping on PNG; verify a copy conversion and unchanged original.
3. Escape; drop onto center; release outside the wheel. Verify Mango does not convert. Outside Mango, Explorer retains its normal drop behavior.
4. Test Ctrl/Shift multiselection, rename edit, search/address bars, ordinary keyboard shortcuts, text editors and games; no inappropriate wheel should appear.
5. Repeat for multiple images, incompatible mixed files, video without audio, corrupt input, Unicode/spaces, existing outputs, large files, read-only folders and disconnected network locations.
6. Test desktop and Explorer tabs, two monitors with different scaling, screen edges, Explorer restart and 20 repeated conversions.
7. Cancel a large conversion, exit while busy, relaunch; verify no remaining Mango process/hook or temporary outputs. Test optional startup then disable it.

No interactive Windows Explorer acceptance steps were performed: the available computer-control surface has native computer APIs disabled. No failed automated tests remain; unexecuted tests are not counted as passed.

Packaged Mango.exe smoke test: subprocess launched with --smoke-test and exited with code 0. No interactive Explorer tests were performed. Install-Mango.ps1 is IMPLEMENTED BUT NOT VERIFIED.

## Five-format update
Ten automated tests now pass, adding MD/TXT conversion to PDF/PNG/WEBP and textual targets, PDF to WEBP/MD, and five-sector wheel behavior. Source documents are preserved. Home screen and wheel screenshots inspected. Image-to-text needs OCR and remains disabled; PDF MD is plain extracted text. Markdown rendering omits embedded resources and raw HTML attributes. Explorer enumeration returned zero windows in this execution environment; the user screenshot is not evidence of a successful runtime gesture test.
Updated packaged executable: smoke test performed real Markdown-to-PDF/PNG/WEBP/TXT conversions and GUI startup/shutdown; exit code 0.

## Background startup and feedback update
- 15 automated tests PASS. Added source-format omission for PDF, conversion-card animation completion/stop and reduced motion, mandatory sibling output across two different source folders despite a supplied legacy override, quoted background startup command, and lazy imports in a fresh interpreter.
- Updated packaged smoke PASS: real Markdown exports to PDF/PNG/WEBP/TXT plus GUI startup and shutdown (exit 0).
- Current-user Run key Mango enabled and read back with the current packaged executable and --background. QSettings startup preference enabled. Actual Windows sign-in/reboot not performed.
- Packaged Mango launched with --background; MainWindowHandle=0 and no main window title. Current process remains in the tray.
- Completion-card render visually inspected (conversion-preview.png). Completion transition runs for 420ms after verified output publication. Animation stops on hiding/completion; card auto-closes after 3.5s. No idle animation or polling timer remains active.
- Idle measurement (one 10-second sample, after two seconds settling; no benchmark guarantee):
{
  "ProcessId": 24252,
  "IntervalSeconds": 10.006,
  "CpuSeconds": 0.015625,
  "CpuPercentOneCore": 0.1562,
  "WorkingSetMiB": 64.25,
  "PrivateMemoryMiB": 31.62
}

## Alt activation update (2026-10-30)
22 tests PASS. Seven hook-callback regression cases cover left/right Alt, Shift ignored, drag+Alt, Alt+Tab suppression of Mango activation, Ctrl+Alt/AltGr exclusion, and Alt+Enter excluded. No injected physical keys or real Explorer gestures were tested. Native keyboard events remain unsuppressed, including Windows Alt menu handling.

## Physical Fn diagnostic and Alt repair
30 automated tests PASS; packaged conversion/startup/shutdown smoke PASS. Windows Fn API registration verified; physical user test confirmed zero Fn events (fn-diagnostic.json). User explicitly chose Alt again. Current packaged native hook reports Ready: alt. Added main-thread queued activation, context/COM outside low-level hook, surfaced errors, VK_MENU compatibility and removal of duration/movement rejection. Optional F8/Ctrl+Space tested at callback level. No full physical Explorer conversion acceptance claim: awaiting user's current Alt test. Computer Use could not connect its native pipe after retries/reset.

User acceptance update (2026-10-30): user physically selected a supported file in Explorer and pressed/released Alt, then explicitly confirmed "Si, compare" (wheel appears). Physical Alt-to-wheel activation is now VERIFIED for that tested Explorer context. This does not establish physical drag/drop, desktop selection, all keyboard contexts, or a complete interactive conversion acceptance matrix.

2026-11-17: pytest: 33 passed. MP3->MP4 output contains video+audio, MP4->MP3 contains audio only; original preserved and collision renamed. PNG->ICO checks seven sizes and alpha/padding. Wheel target availability tested synthetically. PyInstaller build complete; existing packaged smoke exit 0. Packaged background process restarted. Physical Explorer interactions for new conversions NOT VERIFIED.

## Documentation pass (2026-12-21)
Docstrings, comments, .gitignore entries and CHANGELOG.md only; no code paths changed. pytest re-run in a fresh uv venv (CPython 3.11.16, pinned requirements): 38 passed. Interactive Explorer acceptance matrix unchanged.
