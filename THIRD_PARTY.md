# Third-party software and references
No source or assets copied from Tangerine or tangerine-windows. Concept references reviewed:
- https://www.tangerineformac.com/
- https://github.com/CristianO2601/tangerine-windows
- https://learn.microsoft.com/en-us/windows/win32/api/oleidl/nn-oleidl-idroptarget

Dependencies: PySide6/Qt (LGPLv3/GPLv3/commercial), Pillow (HPND), pillow-heif (BSD-3-Clause; bundled codec licenses also apply), pywin32 (PSF), pypdf (BSD-3-Clause), PyMuPDF/MuPDF (AGPLv3 or commercial). PyInstaller has its bootloader distribution exception. Preserve bundled dependency notices. This build uses the AGPL option for PyMuPDF; Mango source is provided under AGPL-3.0-or-later. Closed-source redistribution requires reviewing/replacing that dependency or obtaining the appropriate license.
FFmpeg/FFprobe are external tools; their build-specific LGPL/GPL and codec terms apply. Not bundled.
The dependency licenses distributed inside dist/Mango/_internal must accompany redistribution. Review full upstream terms before a public release; no formal legal audit has been performed.

Python-Markdown 3.10.3 (BSD-3-Clause) renders Markdown text for local exports.
pytest (MIT) is a dev-only test dependency and is not bundled.
