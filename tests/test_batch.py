"""Batch compression, resize and PDF merge regressions."""
import pymupdf
from PIL import Image

from mango.engine import common_targets, convert


def test_compress_and_resize_images(tmp_path):
    sources = [tmp_path / 'wide.png', tmp_path / 'tall.png']
    for source, size in zip(sources, [(400, 200), (100, 200)]):
        Image.new('RGBA', size, (0, 100, 0, 128)).save(source, compress_level=0)
    originals = [source.read_bytes() for source in sources]
    compressed = convert(sources, 'compress')
    assert len(compressed) == 2
    assert all(out.stat().st_size < len(original) for out, original in zip(compressed, originals))
    resized = convert(sources, 'resize', max_edge=150)
    assert len(resized) == 2
    for out, size in zip(resized, [(150, 75), (75, 150)]):
        with Image.open(out) as image:
            assert image.size == size
            assert image.getpixel((0, 0))[3] == 128
    assert [source.read_bytes() for source in sources] == originals


def test_compress_pdf_and_merge_in_requested_order(tmp_path):
    files = []
    for label in ['First', 'Second']:
        source = tmp_path / f'{label}.pdf'
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((70, 70), label)
            stream, = page.get_contents()
            doc.update_stream(stream, doc.xref_stream(stream) + b'\n% ' + b'x' * 10000, compress=False)
            doc.save(source)
        files.append(source)
    assert {'compress', 'merge'} <= set(common_targets(files))
    compressed = convert(files, 'compress')
    assert len(compressed) == 2
    assert convert(compressed, 'compress') == []
    merged, = convert(files[::-1], 'merge')
    with pymupdf.open(merged) as doc:
        assert [page.get_text().splitlines()[0] for page in doc] == ['Second', 'First']
