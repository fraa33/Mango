# Supported formats

## Images
- Input: JPEG, PNG, WebP, BMP, TIFF, AVIF, HEIC/HEIF
- Output: WEBP, PDF, PNG, JPG, ICO (PNG→ICO, seven sizes), compress, resize
- EXIF orientation is applied; ICC profiles are preserved; JPEG/BMP/PDF
  flatten alpha onto white; animated input exports its first frame.

## Documents
- Markdown/TXT → PDF, PNG, WEBP, MD, TXT
- PDF → WEBP, PNG, JPG, MD, TXT, split, extract, merge
- PDF-to-MD is plain extracted text (no heading/table reconstruction);
  no OCR; no DOCX.

## Audio
- Input: MP3, WAV, FLAC, OGG, M4A, AAC, Opus
- Output: MP3, WAV, FLAC, OGG, M4A, AAC, Opus, MP4 (black video + AAC)

## Video
- Input: MP4, MOV, MKV, WebM, AVI
- Output: MP4, WebM, MOV, MKV, GIF, MP3, WAV
- Requires FFmpeg/FFprobe on PATH. GIF: 12 fps / 640 px, no palette
  optimization, no hardware acceleration.