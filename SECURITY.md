# Security policy

## Supported versions
Only the latest `master` build and the most recent release asset are supported.

## Reporting
Open a GitHub issue with:
- Mango build (exe date or commit)
- Windows version
- Steps and observed behaviour

## Notes
Mango is fully local: no runtime network operations, no telemetry. The main
attack surface is parsing untrusted local files (images, PDFs, text) and the
external FFmpeg/FFprobe execution.