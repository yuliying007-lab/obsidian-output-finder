#!/usr/bin/env python3
"""Create OCR/transcript sidecar text files for indexing.

Optional dependencies:
- Images: pillow + pytesseract + installed Tesseract binary
- PDFs: pypdf
- Audio/video: faster-whisper

The script degrades gracefully and reports missing dependencies.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
PDF_EXTENSIONS = {".pdf"}
MEDIA_EXTENSIONS = {".mp4", ".mov", ".m4a", ".mp3", ".wav"}


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def extract_image(path: Path) -> str:
    try:
        from PIL import Image
        import pytesseract
    except ImportError as exc:
        raise RuntimeError("Image OCR requires pillow and pytesseract.") from exc
    return pytesseract.image_to_string(Image.open(path))


def extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("PDF text extraction requires pypdf.") from exc
    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_media(path: Path, model_size: str) -> str:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Media transcription requires faster-whisper.") from exc
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(path), vad_filter=True)
    lines = [f"language={info.language} probability={info.language_probability:.2f}"]
    for segment in segments:
        lines.append(f"[{segment.start:.2f} --> {segment.end:.2f}] {segment.text.strip()}")
    return "\n".join(lines)


def output_path_for(path: Path) -> Path:
    suffix = path.suffix.lower()
    if suffix in IMAGE_EXTENSIONS:
        return path.with_suffix(".ocr.txt")
    if suffix in MEDIA_EXTENSIONS:
        return path.with_suffix(".transcript.txt")
    return path.with_suffix(".txt")


def main() -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Generate OCR/transcript sidecar text for Obsidian Output Finder.")
    parser.add_argument("files", nargs="+", help="Image, PDF, audio, or video files.")
    parser.add_argument("--model-size", default="base", help="faster-whisper model size for media.")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    failures = 0
    for raw in args.files:
        path = Path(raw).expanduser()
        if not path.exists():
            print(f"Missing: {path}")
            failures += 1
            continue
        out = output_path_for(path)
        if out.exists() and not args.overwrite:
            print(f"Exists, skipped: {out}")
            continue
        try:
            suffix = path.suffix.lower()
            if suffix in IMAGE_EXTENSIONS:
                text = extract_image(path)
            elif suffix in PDF_EXTENSIONS:
                text = extract_pdf(path)
            elif suffix in MEDIA_EXTENSIONS:
                text = extract_media(path, args.model_size)
            else:
                print(f"Unsupported type: {path}")
                failures += 1
                continue
            out.write_text(text, encoding="utf-8")
            print(f"Wrote: {out}")
        except Exception as exc:  # noqa: BLE001 - user-facing utility
            print(f"Failed: {path}: {exc}")
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
