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
