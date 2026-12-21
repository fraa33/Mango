"""Core engine regressions: images, PDF, cancel/collision and compression savings."""
import threading
from pathlib import Path
import pytest
from PIL import Image
from mango.engine import convert,common_targets,Cancelled

def test_images_unicode_collision(tmp_path):
    source=tmp_path/'màngo photo.jpg'; Image.new('RGB',(32,24),'orange').save(source)
    original=source.read_bytes()
    result=convert([source],'png')[0]; second=convert([source],'png')[0]
    assert result.name=='màngo photo.png' and second.name=='màngo photo (2).png'
    assert source.read_bytes()==original
    with Image.open(result) as im: assert im.size==(32,24)

def test_transparency(tmp_path):
    source=tmp_path/'clear.png'; Image.new('RGBA',(8,8),(0,0,0,0)).save(source)
    result=convert([source],'jpg')[0]
    with Image.open(result) as im: assert min(im.getpixel((0,0)))>245

def test_cmyk_jpeg_to_png(tmp_path):
    source=tmp_path/'print.JPEG'
    Image.new('CMYK',(8,8),(0,255,255,0)).save(source)
    result=convert([source],'png')[0]
    with Image.open(result) as im:
        assert im.format=='PNG' and im.mode=='RGB'
        assert im.getpixel((0,0))==(255,0,0)

def test_png_ico(tmp_path):
    source=tmp_path/'icon.png'
    Image.new('RGBA',(400,200),(255,128,0,180)).save(source)
    original=source.read_bytes()
    result=convert([source],'ico')[0]
    with Image.open(result) as im:
        assert im.format=='ICO'
        assert im.ico.sizes()=={(n,n) for n in (16,24,32,48,64,128,256)}
        assert im.convert('RGBA').getpixel((0,0))[3]==0
        assert im.convert('RGBA').getpixel((128,128))[3]==180
    assert source.read_bytes()==original

def test_batch_pdf(tmp_path):
    import pymupdf
    paths=[]
    for n in range(3):
        p=tmp_path/f'{n}.png'; Image.new('RGB',(12,12),'blue').save(p); paths.append(p)
    pdf=convert(paths,'pdf')[0]
    with pymupdf.open(pdf) as doc: assert len(doc)==3
    assert len(convert([pdf],'split'))==3
    assert len(convert([pdf],'png'))==3
    assert len(convert([pdf],'extract',pages=[1]))==1
    merged=convert([pdf,pdf],'merge')[0]
    with pymupdf.open(merged) as doc: assert len(doc)==6

def test_cancel_and_invalid(tmp_path):
    source=tmp_path/'test.jpg'; Image.new('RGB',(12,12)).save(source)
    cancel=threading.Event(); cancel.set()
    with pytest.raises(Cancelled):convert([source],'png',cancel)
    assert not list(tmp_path.glob('.mango-*'))
    unknown=tmp_path/'unknown.exe'; unknown.write_bytes(b'123')
    assert common_targets([source,unknown])==[]
    source.write_bytes(b'broken')
    with pytest.raises(Exception):convert([source],'png')
    assert not list(tmp_path.glob('.mango-*'))

def test_image_targets(tmp_path):
    source=tmp_path/'test.png'; Image.new('RGB',(12,12),'red').save(source)
    for target in common_targets([source]):
        if target == 'compress':
            continue  # Compression may legitimately produce no output if there are no savings.
        result=convert([source],target)[0]
        assert result.stat().st_size>0


def test_compression_without_savings_preserves_source(tmp_path, monkeypatch):
    from mango import engine
    source=tmp_path/'already-small.png'
    Image.new('RGB',(12,12),'red').save(source)
    original=source.read_bytes()
    def no_savings(source, out, max_edge):
        out.write_bytes(source.read_bytes())
        raise engine.NoSavings
    monkeypatch.setattr(engine, 'optimize_file', no_savings)
    assert convert([source],'compress')==[]
    assert source.read_bytes()==original
    assert list(tmp_path.iterdir())==[source]


def test_batch_resize_preserves_aspect_ratio_and_sources(tmp_path):
    paths=[tmp_path/'wide.png',tmp_path/'tall.png']
    Image.new('RGB',(120,60),'red').save(paths[0])
    Image.new('RGBA',(60,120),(10,20,30,128)).save(paths[1])
    originals=[p.read_bytes() for p in paths]
    assert 'resize' in common_targets(paths)
    with pytest.raises(ValueError,match='positive maximum size'):
        convert(paths,'resize',max_edge=0)
    results=convert(paths,'resize',max_edge=30)
    assert [p.name for p in results]==['wide - resized.png','tall - resized.png']
    for result,size in zip(results,[(30,15),(15,30)]):
        with Image.open(result) as image:
            assert image.size==size
    with Image.open(results[1]) as image:
        assert image.mode=='RGBA' and image.getpixel((0,0))[3]==128
    assert [p.read_bytes() for p in paths]==originals
