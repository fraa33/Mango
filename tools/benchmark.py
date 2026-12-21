"""Conversion benchmark: timed runs of every target on generated fixtures.

Usage: .venv/Scripts/python.exe tools/benchmark.py [repeats]

Writes benchmark.json in the repository root. Media targets are recorded as
skipped when FFmpeg/FFprobe are absent. One run per target per repeat; no
statistical guarantee.
"""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mango.engine import common_targets, convert  # noqa: E402


def make_fixtures(folder):
    from PIL import Image
    folder.mkdir(parents=True, exist_ok=True)
    png = folder / 'bench.png'
    Image.new('RGB', (1200, 900), (240, 150, 60)).save(png)
    jpg = folder / 'bench.jpg'
    Image.new('RGB', (1200, 900), (60, 120, 240)).save(jpg, quality=95)
    md = folder / 'bench.md'
    md.write_text('# Mango\n\nBenchmark fixture with a table.\n\n| a | b |\n|---|---|\n| 1 | 2 |\n', encoding='utf-8')
    txt = folder / 'bench.txt'
    txt.write_text('Mango benchmark fixture.\n', encoding='utf-8')
    return [png, jpg, md, txt]


def bench(source, target, repeats):
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        convert([source], target)
        samples.append(time.perf_counter() - t0)
    return {
        'source': source.name,
        'target': target,
        'best_s': round(min(samples), 3),
        'mean_s': round(sum(samples) / len(samples), 3),
    }


def main():
    repeats = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    have_ffmpeg = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))
    with tempfile.TemporaryDirectory() as td:
        sources = make_fixtures(Path(td) / 'fx')
        results = []
        for source in sources:
            for target in common_targets([source]):
                if target in {'mp3', 'wav', 'mp4', 'gif'} and not have_ffmpeg:
                    results.append({'source': source.name, 'target': target, 'skipped': 'no ffmpeg'})
                    continue
                results.append(bench(source, target, repeats))
        (ROOT / 'benchmark.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
        print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()