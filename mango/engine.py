"""Local conversion registry and transactional output handling."""
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
def load_images():
    global Image, ImageOps
    if 'Image' not in globals():
        from PIL import Image, ImageOps
        import pillow_heif
        pillow_heif.register_heif_opener()
        Image.init()

IMAGES = {'.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff','.avif','.heic','.heif'}
AUDIO = {'.mp3','.wav','.flac','.ogg','.m4a','.aac','.opus'}
VIDEO = {'.mp4','.mov','.mkv','.webm','.avi'}
FORMATS = {'jpg':'JPEG','png':'PNG','webp':'WEBP','bmp':'BMP','tiff':'TIFF','avif':'AVIF','pdf':'PDF'}

def targets(path):
    ext = Path(path).suffix.lower()
    if ext in IMAGES:
        load_images()
        return [k for k,v in FORMATS.items() if v in Image.SAVE and '.'+k != ext]
    if ext in {'.md','.txt'}: return [x for x in ['webp','pdf','md','txt','png'] if '.'+x != ext]
    if ext == '.pdf': return ['webp','png','jpg','md','txt','split','extract']
    if shutil.which('ffmpeg') and shutil.which('ffprobe'):
        if ext in AUDIO: return [x for x in ['mp3','wav','flac','ogg','m4a','aac','opus'] if '.'+x != ext]
        if ext in VIDEO: return [x for x in ['mp4','webm','mov','mkv','gif','mp3','wav'] if '.'+x != ext]
    return []

def common_targets(paths):
    if not paths or any(not Path(p).is_file() for p in paths): return []
    first = targets(paths[0])
    result = [x for x in first if all(x in targets(p) for p in paths[1:])]
    if len(paths)>1 and all(Path(p).suffix.lower()=='.pdf' for p in paths): result.append('merge')
    return result

class Cancelled(Exception): pass

def publish(temp, source, extension, output_dir=None):
    folder = Path(output_dir) if output_dir else source.parent
    for i in range(1,100000):
        candidate = folder / (source.stem + (f' ({i})' if i>1 else '') + '.'+extension)
        try:
            # Windows rename is atomic and refuses to replace an existing destination.
            os.rename(temp,candidate)
            return candidate
        except FileExistsError: continue
    raise RuntimeError('Too many filename collisions')

def transaction(source, extension, writer, cancel, output_dir=None):
    folder = Path(output_dir) if output_dir else source.parent
    fd,name = tempfile.mkstemp(prefix='.mango-',suffix='.'+extension,dir=folder)
    os.close(fd)
    try:
        writer(Path(name))
        if cancel.is_set(): raise Cancelled('Cancelled')
        if not Path(name).stat().st_size: raise ValueError('Empty conversion output')
        return publish(name,source,extension,output_dir)
    finally:
        Path(name).unlink(missing_ok=True)

def flatten(image):
    load_images()
    rgba=image.convert('RGBA')
    background=Image.new('RGB',rgba.size,'white')
    background.paste(rgba,mask=rgba.getchannel('A'))
    return background

def convert(paths, target, cancel=None, progress=lambda *a:None, output_dir=None, pages=None):
    cancel=cancel or threading.Event()
    paths=[Path(p) for p in paths]
    load_images()
    if target not in common_targets(paths): raise ValueError('Unsupported selection or target')
    outputs=[]
    def save(source,ext,writer):
        if cancel.is_set(): raise Cancelled('Cancelled')
        result=transaction(source,ext,writer,cancel,output_dir)
        outputs.append(result)
        return result
    if target=='merge':
        from pypdf import PdfWriter
        def merge(out):
            with PdfWriter() as writer:
                for p in paths: writer.append(p)
                writer.write(out)
        save(paths[0],'pdf',merge)
        return outputs
    if target=='pdf' and all(p.suffix.lower() in IMAGES for p in paths):
        def pdf(out):
            frames=[]
            try:
                for p in paths:
                    if cancel.is_set(): raise Cancelled('Cancelled')
                    with Image.open(p) as im: frames.append(flatten(ImageOps.exif_transpose(im)))
                frames[0].save(out,'PDF',save_all=True,append_images=frames[1:],resolution=150)
            finally:
                for im in frames: im.close()
        save(paths[0],'pdf',pdf)
        return outputs
    for index,source in enumerate(paths):
        progress(index,len(paths),source.name)
        if source.suffix.lower() in IMAGES:
            def image(out):
                with Image.open(source) as original:
                    im=ImageOps.exif_transpose(original)
                    if target in {'jpg','bmp'}: im=flatten(im)
                    im.save(out,FORMATS[target],quality=92,icc_profile=original.info.get('icc_profile'))
                with Image.open(out) as check: check.verify()
            save(source,target,image)
        elif source.suffix.lower() in {'.md','.txt'}:
            import html
            import markdown
            import pymupdf
            from html.parser import HTMLParser
            text=source.read_text(encoding='utf-8-sig')
            if target=='md':
                # Escape Markdown syntax so plain text remains literal text.
                import re
                text=re.sub(r'([\\`*_{}\[\]()#+.!>|-])',r'\\\1',text)
                save(source,'md',lambda out:out.write_text(text,encoding='utf-8'))
            else:
                markup=markdown.markdown(text,extensions=['tables','fenced_code']) if source.suffix.lower()=='.md' else '<pre>'+html.escape(text)+'</pre>'
                if target=='txt':
                    class PlainText(HTMLParser):
                        def __init__(self): super().__init__(); self.parts=[]
                        def handle_data(self,data): self.parts.append(data)
                        def handle_endtag(self,tag):
                            if tag in {'p','h1','h2','h3','li','pre','tr','blockquote'}: self.parts.append('\n')
                    parser=PlainText(); parser.feed(markup)
                    save(source,'txt',lambda out:out.write_text(''.join(parser.parts),encoding='utf-8'))
                else:
                    # Allow textual tags only, without resource URLs or raw HTML attributes.
                    class SafeMarkup(HTMLParser):
                        allowed={'p','br','pre','code','h1','h2','h3','h4','h5','h6','strong','em','ul','ol','li','blockquote','table','thead','tbody','tr','td','th','hr'}
                        def __init__(self): super().__init__(); self.parts=[]; self.skip=0
                        def handle_starttag(self,tag,attrs):
                            if tag in {'script','style'}: self.skip+=1
                            elif not self.skip and tag in self.allowed: self.parts.append('<'+tag+'>')
                        def handle_endtag(self,tag):
                            if tag in {'script','style'}: self.skip=max(0,self.skip-1)
                            elif not self.skip and tag in self.allowed: self.parts.append('</'+tag+'>')
                        def handle_data(self,data):
                            if not self.skip: self.parts.append(html.escape(data))
                    sanitizer=SafeMarkup(); sanitizer.feed(markup)
                    safe='<html><head><style>body{font-family:sans-serif;font-size:11pt;margin:32pt}pre{white-space:pre-wrap}h1{color:#423526}</style></head><body>'+''.join(sanitizer.parts)+'</body></html>'
                    with pymupdf.open(stream=safe.encode('utf-8'),filetype='html') as document:
                        data=document.convert_to_pdf()
                    if target=='pdf': save(source,'pdf',lambda out:out.write_bytes(data))
                    else:
                        with pymupdf.open(stream=data,filetype='pdf') as document:
                            for n,page in enumerate(document):
                                page_source=source if len(document)==1 else source.with_stem(f'{source.stem} - page {n+1}')
                                def render(out,page=page):
                                    pix=page.get_pixmap(matrix=pymupdf.Matrix(2,2),alpha=False)
                                    with Image.frombytes('RGB',(pix.width,pix.height),pix.samples) as im: im.save(out,FORMATS[target],quality=92)
                                save(page_source,target,render)
        elif source.suffix.lower()=='.pdf':
            import pymupdf
            with pymupdf.open(source) as doc:
                if target in {'txt','md'}:
                    save(source,target,lambda out: out.write_text(''.join(page.get_text() for page in doc),encoding='utf-8'))
                else:
                    indices=list(range(len(doc))) if target!='extract' else pages
                    if not indices or any(n<0 or n>=len(doc) for n in indices): raise ValueError('Invalid page range')
                    for n in indices:
                        page_source=source.with_stem(f'{source.stem} - page {n+1}')
                        if target in {'split','extract'}:
                            def page_pdf(out,n=n):
                                with pymupdf.open() as part:
                                    part.insert_pdf(doc,from_page=n,to_page=n)
                                    part.save(out)
                            save(page_source,'pdf',page_pdf)
                        else:
                            def render_pdf(out,n=n):
                                pix=doc[n].get_pixmap(matrix=pymupdf.Matrix(2,2),alpha=False)
                                with Image.frombytes('RGB',(pix.width,pix.height),pix.samples) as im: im.save(out,FORMATS.get(target,'JPEG'),quality=92)
                            save(page_source,target,render_pdf)
        else:
            def media(out):
                probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type','-of','csv=p=0',str(source)],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
                if probe.returncode: raise ValueError('FFprobe could not read the source')
                if target in AUDIO_TARGETS and 'audio' not in probe.stdout: raise ValueError('Source has no audio stream')
                args=['ffmpeg','-v','error','-nostdin','-y','-i',str(source),'-map_metadata','0']
                if target in AUDIO_TARGETS: args+=['-vn']
                elif target=='webm': args+=['-c:v','libvpx-vp9','-crf','32','-b:v','0','-c:a','libopus']
                elif target in {'mp4','mov','mkv'}: args+=['-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-c:a','aac']
                elif target=='gif': args+=['-vf','fps=12,scale=640:-1:flags=lanczos']
                with tempfile.TemporaryFile() as errors:
                    process=subprocess.Popen(args+[str(out)],stdout=subprocess.DEVNULL,stderr=errors,creationflags=subprocess.CREATE_NO_WINDOW)
                    while process.poll() is None:
                        if cancel.wait(.1):
                            process.terminate(); process.wait(); raise Cancelled('Cancelled')
                    if process.returncode:
                        errors.seek(0); raise RuntimeError(errors.read().decode(errors='replace')[-2000:])
                check=subprocess.run(['ffprobe','-v','error',str(out)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
                if check.returncode: raise ValueError('Output validation failed')
            save(source,target,media)
    progress(len(paths),len(paths),'Done')
    return outputs

AUDIO_TARGETS={'mp3','wav','flac','ogg','m4a','aac','opus'}
