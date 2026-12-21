"""Markdown/TXT export and wheel geometry regressions."""
import pytest
from PIL import Image
import pymupdf
from mango.engine import convert,common_targets

@pytest.mark.parametrize('extension',['md','txt'])
def test_text_exports(tmp_path,extension):
    p=tmp_path/f'Màngo report.{extension}'
    p.write_text('# Mango\n\nHello **world**. Café.\n\n- one\n- two',encoding='utf-8')
    original=p.read_bytes()
    for target in common_targets([p]):
        output=convert([p],target)[0]
        if target=='pdf':
            with pymupdf.open(output) as doc: assert 'Mango' in ''.join(page.get_text() for page in doc)
        elif target in {'png','webp'}:
            with Image.open(output) as im: assert im.width>100
        else: assert 'Mango' in output.read_text(encoding='utf-8')
    assert original==p.read_bytes()

def test_pdf_new_targets(tmp_path):
    p=tmp_path/'file.pdf'
    with pymupdf.open() as doc:
        page=doc.new_page(); page.insert_text((72,72),'Mango test'); doc.save(p)
    assert 'Mango test' in convert([p],'md')[0].read_text(encoding='utf-8')
    with Image.open(convert([p],'webp')[0]) as im: assert im.format=='WEBP'

def test_text_wheel_geometry(tmp_path):
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication
    from mango.wheel import Wheel
    app=QApplication.instance() or QApplication([])
    p=tmp_path/'test.md'; p.write_text('# Mango',encoding='utf-8')
    w=Wheel(); w.reduced=True
    assert w.open([str(p)])
    assert w.options==['webp','pdf','txt','png']
    assert 'md' not in w.available and 'pdf' in w.available
    app.processEvents()
    assert w.width() == w.height() == 370
    assert not w.grab().isNull()
    assert w.sector(QPointF(185, 185)) == -1
    assert w.sector(QPointF(185, 105)) == 0
    assert w.sector(QPointF(185, 108)) == -1
    assert w.sector(QPointF(18, 185)) == 3
    assert w.sector(QPointF(16, 185)) == -1
    w.hide()
