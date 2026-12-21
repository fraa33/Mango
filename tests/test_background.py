"""Background startup, lazy imports, wheel targets and animation lifecycle tests."""
import sys
from pathlib import Path
from PIL import Image
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QAbstractAnimation
from PySide6.QtTest import QTest
from mango.engine import convert
from mango.app import Job
from mango.wheel import Wheel
from mango.feedback import ConversionCard
from mango.startup import startup_command

def app(): return QApplication.instance() or QApplication([])

def test_pdf_hides_source_format(tmp_path):
    import pymupdf
    p=tmp_path/'report.pdf'
    with pymupdf.open() as doc:doc.new_page();doc.save(p)
    qt=app();w=Wheel();w.reduced=True
    assert w.open([str(p)])
    assert w.options==['webp','md','txt','png','jpg','compress']
    w.hide();assert not w.watch.isActive() and not w.timeout.isActive()

def test_requested_wheel_targets(tmp_path,monkeypatch):
    import mango.engine as engine
    monkeypatch.setattr(engine.shutil,'which',lambda name:name)
    qt=app();w=Wheel();w.reduced=True
    for extension,target in [('mp4','mp3'),('mp3','mp4'),('png','ico'),('png','jpg'),('jpg','png'),('jpeg','png')]:
        source=tmp_path/('input.'+extension);source.write_bytes(b'fixture')
        assert w.open([str(source)])
        assert target in w.options
        assert ('jpg' if extension == 'jpeg' else extension) not in w.options
        w.hide()

def test_job_always_saves_beside_source(tmp_path):
    qt=app();dirs=[tmp_path/'one',tmp_path/'two'];sources=[]
    override=tmp_path/'override';override.mkdir()
    for folder in dirs:
        folder.mkdir();p=folder/'photo.jpg';Image.new('RGB',(8,8),'red').save(p);sources.append(p)
    job=Job(sources,'png',str(override),None);messages=[];job.result.connect(messages.append)
    job.run()
    assert messages[0].startswith('Created 2')
    assert all((folder/'photo.png').is_file() for folder in dirs)
    assert not list(override.iterdir())

def test_animation_lifecycle():
    qt=app();card=ConversionCard('png');card.show();QTest.qWait(50)
    assert card.art.motion.state()==QAbstractAnimation.Running
    card.result('Created 1 file',True);QTest.qWait(500)
    assert card.art.complete and card.art.phase==1
    assert card.art.motion.state()==QAbstractAnimation.Stopped
    card.close();qt.processEvents()
    reduced=ConversionCard('pdf',True);reduced.show();qt.processEvents()
    assert reduced.art.motion.state()==QAbstractAnimation.Stopped
    reduced.close()

def test_background_startup_command():
    assert startup_command(r'C:\Mango Folder\Mango.exe',True)=='"C:\\Mango Folder\\Mango.exe" --background'
    assert '--background' in startup_command(frozen=False)

def test_idle_imports_are_lazy():
    import subprocess
    result=subprocess.run([sys.executable,'-c',"import mango.app,sys;assert 'PIL.Image' not in sys.modules;assert 'pymupdf' not in sys.modules;assert 'pillow_heif' not in sys.modules"],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
