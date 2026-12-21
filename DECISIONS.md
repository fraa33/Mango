# Decisions
- Use Python/PySide6 with pywin32 Shell automation; Qt Windows platform supplies OLE IDropTarget for accepted URL drops. Always use CopyAction, never MoveAction.
- Shift tap is observed without suppressing keyboard events. Only Explorer/desktop contexts qualify; reject edit focus and chord/multiselect gestures. Shift+Enter available.
- Reference study: Tangerine official interaction and CristianO2601/tangerine-windows. Independent implementation; no reference source/assets copied.
- Selected paths are a preview only during drag; actual dropped URLs are authoritative.

- User requested auto-start enabled, background startup, adaptive sectors and mandatory sibling output. Use per-user Run key with --background, preserve ability to disable in settings, and ignore old custom-output preference in UI jobs. Codec imports deferred until conversion/target detection. No services or idle polling added.

- 2026-10-30 user requests Alt instead of Shift. Alt tap / drag+Alt replace Shift activation. No Alt+Enter shortcut, to preserve native Explorer properties behavior. Observe without swallowing events; Windows Alt-menu behavior still needs hands-on testing.

- Fn investigated via documented Windows.UI.Input.SystemButtonEventController, not guessed virtual-key codes. This keyboard produced no native Fn events during user test. User chose Alt again. Keep Fn code only as an optional diagnostic utility (requirements-diagnostics.txt); no WinRT dependency loaded by Mango during normal use.
- Keep only constant-time key/state observation in the low-level hook; GUI context and Shell automation run in an explicit queued main-thread QObject slot. Expose last activation status instead of silently dropping all errors. Native input is not suppressed.

- 2026-11-17: MP3-to-MP4 uses black 640x360 video plus AAC audio. PNG-to-ICO uses seven Windows icon sizes through 256px, with transparent padding to preserve aspect ratio. Keep existing wheel targets and add MP3, MP4, ICO in both open and drag paths.
- 2026-12-21: Added CHANGELOG.md, linked from README. Maintenance passes (docs/docstrings only) get a changelog entry and a PROJECT_STATE update.
