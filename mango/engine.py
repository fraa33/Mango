"""Local conversion registry and transactional output handling.

Targets are discovered per selection via targets()/common_targets(); every
conversion writes through transaction(), so partial output never leaks.
"""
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
COMPRESS_IMAGES = {'.jpg': 'JPEG', '.jpeg': 'JPEG', '.png': 'PNG', '.webp': 'WEBP'}
AUDIO = {'.mp3','.wav','.flac','.ogg','.m4a','.aac','.opus'}
VIDEO = {'.mp4','.mov','.mkv','.webm','.avi'}
FORMATS = {'jpg':'JPEG','png':'PNG','webp':'WEBP','bmp':'BMP','tiff':'TIFF','avif':'AVIF','pdf':'PDF'}

def targets(path):
    ext = Path(path).suffix.lower()
    if ext == '.jpeg': ext = '.jpg'
    if ext in IMAGES:
        load_images()
        result = [k for k,v in FORMATS.items() if v in Image.SAVE and '.'+k != ext]
        if ext == '.png' and 'ICO' in Image.SAVE: result.append('ico')
        return result
    if ext in {'.md','.txt'}: return [x for x in ['webp','pdf','md','txt','png'] if '.'+x != ext]
    if ext == '.pdf': return ['webp','png','jpg','md','txt','split','extract']
    if shutil.which('ffmpeg') and shutil.which('ffprobe'):
        if ext in AUDIO: return [x for x in ['mp3','wav','flac','ogg','m4a','aac','opus'] if '.'+x != ext] + (['mp4'] if ext == '.mp3' else [])
        if ext in VIDEO: return [x for x in ['mp4','webm','mov','mkv','gif','mp3','wav'] if '.'+x != ext]
    return []

def common_targets(paths):
    if not paths or any(not Path(p).is_file() for p in paths): return []
    first = targets(paths[0])
    result = [x for x in first if all(x in targets(p) for p in paths[1:])]
    extensions = {Path(p).suffix.lower() for p in paths}
    if extensions <= (COMPRESS_IMAGES.keys() | {'.pdf'}): result.append('compress')
    if len(paths) > 1 and extensions <= IMAGES: result.append('resize')
    if len(paths)>1 and all(Path(p).suffix.lower()=='.pdf' for p in paths): result.append('merge')
    return result

class Cancelled(Exception): pass
class NoSavings(Exception): pass

def optimize_file(source, out, max_edge):
    extension = source.suffix.lower()
    if extension == '.pdf':
        import pymupdf
        with pymupdf.open(source) as document:
            if document.needs_pass:
                raise ValueError('Password-protected PDF')
            document.save(out, garbage=4, deflate=True, encryption=pymupdf.PDF_ENCRYPT_KEEP)
    else:
        with Image.open(source) as original:
            if getattr(original, 'n_frames', 1) > 1:
                raise ValueError(f'Animated or multipage image: {source.name}')
            image = ImageOps.exif_transpose(original)
            if max_edge is not None:
                image.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
                image.convert('RGBA' if 'A' in image.getbands() or 'transparency' in image.info else 'RGB').save(
                    out, 'PNG', optimize=True, icc_profile=original.info.get('icc_profile'))
            else:
                options = {'optimize': True} if extension != '.webp' else {'method': 4}
                if extension != '.png':
                    options['quality'] = 75
                if extension in {'.jpg', '.jpeg'}:
                    image = flatten(image)
                image.save(out, COMPRESS_IMAGES[extension], icc_profile=original.info.get('icc_profile'), **options)
    if max_edge is None and out.stat().st_size >= source.stat().st_size:
        raise NoSavings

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

def convert(paths, target, cancel=None, progress=lambda *a:None, output_dir=None, pages=None, max_edge=None):
    cancel=cancel or threading.Event()
    paths=[Path(p) for p in paths]
    load_images()
    if target not in common_targets(paths): raise ValueError('Unsupported selection or target')
    if target == 'resize' and (type(max_edge) is not int or max_edge < 1):
        raise ValueError('Enter a positive maximum size')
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
                for p in paths:
                    if cancel.is_set(): raise Cancelled('Cancelled')
                    writer.append(p)
                writer.write(out)
        save(paths[0].with_stem(paths[0].stem + ' - merged'),'pdf',merge)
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
        if target in {'compress', 'resize'}:
            resizing = target == 'resize'
            output_name = source.with_stem(source.stem + (' - resized' if resizing else ' - compressed'))
            try:
                save(output_name, 'png' if resizing else source.suffix[1:],
                     lambda out: optimize_file(source, out, max_edge if resizing else None))
            except NoSavings:
                continue
        elif source.suffix.lower() in IMAGES:
            def image(out):
                with Image.open(source) as original:
                    im=ImageOps.exif_transpose(original)
                    icc_profile=original.info.get('icc_profile')
                    if target == 'png' and im.mode == 'CMYK':
                        im=im.convert('RGB')
                        icc_profile=None
                    if target in {'jpg','bmp'}: im=flatten(im)
                    if target == 'ico':
                        im=ImageOps.pad(im.convert('RGBA'),(256,256),color=(0,0,0,0))
                        im.save(out,'ICO',sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
                    else:
                        im.save(out,FORMATS[target],quality=92,icc_profile=icc_profile)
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
                args=['ffmpeg','-v','error','-nostdin','-y','-i',str(source)]
                if source.suffix.lower()=='.mp3' and target=='mp4':
                    if 'audio' not in probe.stdout: raise ValueError('Source has no audio stream')
                    args+=['-f','lavfi','-i','color=c=black:s=640x360:r=1','-map','1:v:0','-map','0:a:0','-shortest']
                args+=['-map_metadata','0']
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
