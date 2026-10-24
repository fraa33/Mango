# Decisions
- Use Python/PySide6 with pywin32 Shell automation; Qt Windows platform supplies OLE IDropTarget for accepted URL drops. Always use CopyAction, never MoveAction.
- Shift tap is observed without suppressing keyboard events. Only Explorer/desktop contexts qualify; reject edit focus and chord/multiselect gestures. Shift+Enter available.
- Reference study: Tangerine official interaction and CristianO2601/tangerine-windows. Independent implementation; no reference source/assets copied.
- Selected paths are a preview only during drag; actual dropped URLs are authoritative.

- User requested auto-start enabled, background startup, adaptive sectors and mandatory sibling output. Use per-user Run key with --background, preserve ability to disable in settings, and ignore old custom-output preference in UI jobs. Codec imports deferred until conversion/target detection. No services or idle polling added.
