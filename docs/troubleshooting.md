# Troubleshooting

## The wheel does not appear
- Confirm files are selected in a foreground Explorer window.
- Tray → Settings shows keyboard health and the last activation stage.
- Fn is hardware-dependent; F8 and Ctrl+Space are reliable alternatives.

## Video/audio targets are missing
FFmpeg and FFprobe must be on PATH. Mango checks per selection at runtime.

## The wheel shows no sectors
The selection has no supported target (e.g. mixed incompatible formats).

## Mango does not start at sign-in
Run key: `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, value `Mango`.
Re-enable it in settings; packaged builds launch with `--background`.

## CPU / memory questions
Idle reference: ~0.16% of one core, ~64 MiB working set (single sample, see
TEST_REPORT.md). Measure again with `tools/diagnose_idle.py`.

## Conversion cancelled mid-batch
Completed outputs are retained; only the unfinished temporary output is
removed. Cancellation takes effect before publication, not mid-codec.