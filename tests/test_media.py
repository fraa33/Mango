"""FFmpeg-backed media conversions; skipped when ffmpeg/ffprobe are absent."""
import shutil,subprocess
import pytest
from mango.engine import convert

def streams(path):
    import json
    result=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)],capture_output=True,text=True,check=True)
    return json.loads(result.stdout)

@pytest.mark.skipif(not (shutil.which('ffmpeg') and shutil.which('ffprobe')),reason='FFmpeg/FFprobe absent')
def test_mp3_mp4_roundtrip(tmp_path):
    source=tmp_path/'tone.mp3'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=1',str(source)],check=True)
    original=source.read_bytes()
    video=convert([source],'mp4')[0]
    info=streams(video)
    assert {s['codec_type'] for s in info['streams']}=={'video','audio'}
    assert 0.9 <= float(info['format']['duration']) <= 3
    audio=convert([video],'mp3')[0]
    assert audio.name=='tone (2).mp3'
    assert [s['codec_type'] for s in streams(audio)['streams']]==['audio']
    assert source.read_bytes()==original

@pytest.mark.skipif(not (shutil.which('ffmpeg') and shutil.which('ffprobe')),reason='FFmpeg/FFprobe absent')
def test_media(tmp_path):
    audio=tmp_path/'tone.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=0.2',str(audio)],check=True)
    for target in ['mp3','flac','ogg','m4a','aac','opus']:
        assert convert([audio],target)[0].stat().st_size>0
    video=tmp_path/'clip.avi'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=orange:s=64x64:d=0.2','-f','lavfi','-i','sine=frequency=440:duration=0.2','-shortest',str(video)],check=True)
    for target in ['mp4','webm','mov','mkv','gif','mp3','wav']:
        assert convert([video],target)[0].stat().st_size>0
