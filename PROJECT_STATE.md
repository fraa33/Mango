# Project state
Mango initial functional build on Windows, 2026-10-24. Native PySide6 tray/radial utility, Win32 non-suppressing keyboard hook, Explorer Shell COM selected-file lookup, Qt OLE URL drops, background conversion workers, Qt persistent settings, safe sibling outputs. Images/PDF/audio/video implemented. Six automated tests pass; native hook install/release and wheel render verified. Source smoke passed; executable produced at dist/Mango/Mango.exe.

Active blocker: native desktop computer-control APIs unavailable, so genuine Explorer gesture acceptance remains IMPLEMENTED BUT NOT VERIFIED. Do not call this a completed 1.0 release. Desktop automation FindWindowSW especially needs validation. Full limitations and manual procedure in TEST_REPORT.md / README.md.

Next action: run Explorer acceptance matrix on this Windows machine, fix selected-file and drag edge cases before adding Office formats. Then explicit interaction state machine, cancellation/performance polish, animations, installer. Modified files: mango/*.py, main.py, requirements.txt, tests/*, project docs. No known failing automated tests.
