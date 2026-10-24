import shutil,subprocess
import pytest
from mango.engine import convert

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg absent')
def test_media(tmp_path):
    audio=tmp_path/'tone.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=0.2',str(audio)],check=True)
    for target in ['mp3','flac','ogg','m4a','aac','opus']:
        assert convert([audio],target)[0].stat().st_size>0
    video=tmp_path/'clip.avi'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=orange:s=64x64:d=0.2','-f','lavfi','-i','sine=frequency=440:duration=0.2','-shortest',str(video)],check=True)
    for target in ['mp4','webm','mov','mkv','gif','mp3','wav']:
        assert convert([video],target)[0].stat().st_size>0
