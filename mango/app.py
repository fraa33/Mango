import sys, threading, traceback, winreg
from pathlib import Path
from PySide6.QtCore import Qt,QSettings,QThread,Signal,QLockFile,QStandardPaths
from PySide6.QtGui import QColor,QPainter,QPixmap,QIcon,QAction
from PySide6.QtWidgets import (QApplication,QSystemTrayIcon,QMenu,QFileDialog,QDialog,QVBoxLayout,QLabel,QPushButton,QCheckBox,QComboBox,QLineEdit,QProgressBar,QInputDialog)
from .engine import convert,Cancelled
from .windows import Keyboard,selected_files
from .wheel import Wheel

class Job(QThread):
    progress=Signal(int,int,str)
    result=Signal(str)
    def __init__(self,paths,target,output,pages):
        super().__init__(); self.paths=paths; self.target=target; self.output=output; self.pages=pages; self.cancel=threading.Event()
    def run(self):
        try:
            outputs=convert(self.paths,self.target,self.cancel,self.progress.emit,self.output or None,self.pages)
            self.result.emit(f'Created {len(outputs)} file(s)\n'+str(outputs[0]))
        except Cancelled: self.result.emit('Cancelled. Completed files are retained.')
        except Exception as exc: self.result.emit('Conversion failed: '+str(exc))

class Mango:
    def __init__(self,app):
        self.app=app; self.settings=QSettings('Mango','Mango'); self.jobs=[]; self.recent='No conversions yet.'
        pix=QPixmap(64,64); pix.fill(Qt.transparent); p=QPainter(pix); p.setRenderHint(QPainter.Antialiasing); p.setBrush(QColor('#f5a84b')); p.setPen(Qt.NoPen); p.drawRoundedRect(5,5,54,54,19,19); p.setPen(QColor('#242623')); font=p.font(); font.setPixelSize(36); font.setBold(True); p.setFont(font); p.drawText(pix.rect(),Qt.AlignCenter,'m'); p.end()
        self.icon=QIcon(pix); app.setWindowIcon(self.icon)
        self.wheel=Wheel(); self.wheel.chosen.connect(self.start)
        self.keyboard=Keyboard(); self.keyboard.activate.connect(self.activate); self.keyboard.escape.connect(self.wheel.hide)
        self.keyboard.shift_only=self.settings.value('shift',True,type=bool); self.keyboard.start()
        self.tray=QSystemTrayIcon(self.icon,app); self.tray.setToolTip('Mango · local file conversion')
        menu=QMenu(); enabled=menu.addAction('Enable Mango'); enabled.setCheckable(True); enabled.setChecked(True); enabled.toggled.connect(self.enable)
        menu.addAction('Convert files…',self.pick); menu.addAction('Settings…',self.preferences); menu.addAction('Recent conversion',self.status); menu.addSeparator(); menu.addAction('Exit',self.exit)
        self.tray.setContextMenu(menu); self.tray.activated.connect(lambda reason:self.home() if reason in (QSystemTrayIcon.DoubleClick,QSystemTrayIcon.Trigger) else None); self.tray.show()
        self.apply_theme()
        self.tray.showMessage('Mango is ready','Select files in Explorer and tap Shift, or use Shift + Enter. Right-click Mango for settings.')
        if '--smoke-test' not in sys.argv: self.home()
    def home(self):
        if hasattr(self,'home_dialog'):
            self.home_dialog.show(); self.home_dialog.raise_(); self.home_dialog.activateWindow(); return
        self.home_dialog=QDialog(); d=self.home_dialog; d.setWindowTitle('Mango'); d.resize(440,330)
        d.setStyleSheet("QDialog{background:#242623;color:#f5f2e9} QLabel{color:#f5f2e9} QPushButton{background:#f5a84b;color:#242623;border:0;border-radius:12px;padding:14px;font-weight:600} QPushButton:hover{background:#ffc779}")
        layout=QVBoxLayout(d); layout.setContentsMargins(30,25,30,25); layout.setSpacing(18)
        title=QLabel('Mango'); title.setStyleSheet('font-size:32px;color:#f5a84b;font-weight:600'); layout.addWidget(title)
        subtitle=QLabel('Your files. One small wheel.'); subtitle.setStyleSheet('font-size:18px'); layout.addWidget(subtitle)
        description=QLabel('Select a file in Explorer, then tap Shift.\nOr start dragging it and press Shift.\nChoose a format on the circular wheel.'); description.setWordWrap(True); layout.addWidget(description)
        formats=QLabel('WEBP   /   PDF   /   MD   /   TXT   /   PNG'); formats.setStyleSheet('color:#f5a84b'); layout.addWidget(formats)
        button=QPushButton('Choose a file and open conversion wheel'); button.clicked.connect(self.pick); layout.addWidget(button)
        hint=QLabel('Dimmed formats are unavailable for the selected file.\nClosing this window keeps Mango in the system tray.'); hint.setWordWrap(True); hint.setStyleSheet('color:#b5b7ad;font-size:11px'); layout.addWidget(hint)
        d.show()
    def apply_theme(self):
        theme=self.settings.value('theme','Dark'); self.wheel.dark=theme=='Dark' or (theme=='System' and self.app.styleHints().colorScheme()==Qt.ColorScheme.Dark)
        self.wheel.reduced=self.settings.value('reduced',False,type=bool)
    def enable(self,value):
        self.keyboard.enabled=value
        if not value:self.wheel.hide()
    def activate(self,hwnd,drag):
        try:
            paths=selected_files(hwnd)
            if not self.wheel.open(paths,drag) and not drag:
                self.tray.showMessage('Mango','No supported conversion for this selection. Use Open Mango to choose a file.')
        except Exception as exc:
            self.recent='Explorer selection unavailable: '+str(exc)
    def pick(self):
        files,_=QFileDialog.getOpenFileNames(None,'Mango · Choose files')
        if files:
            if hasattr(self,'home_dialog'): self.home_dialog.hide()
            if not self.wheel.open(files): self.tray.showMessage('Mango','No shared supported conversion for this selection.')
    def start(self,paths,target):
        pages=None
        if target=='extract':
            text,ok=QInputDialog.getText(None,'Extract PDF pages','Page numbers, separated by commas (1, 3, 5):')
            if not ok:return
            try: pages=[int(x.strip())-1 for x in text.split(',')]
            except ValueError: self.tray.showMessage('Mango','Invalid page numbers'); return
        dialog=QDialog(); dialog.setWindowTitle('Mango · Converting'); dialog.resize(360,130)
        layout=QVBoxLayout(dialog); label=QLabel('Starting…'); label.setWordWrap(True); layout.addWidget(label); bar=QProgressBar(); bar.setRange(0,0); layout.addWidget(bar); cancel=QPushButton('Cancel'); layout.addWidget(cancel)
        job=Job(paths,target,self.settings.value('output',''),pages); self.jobs.append((job,dialog))
        cancel.clicked.connect(job.cancel.set); dialog.rejected.connect(job.cancel.set)
        def progress(done,total,name):
            label.setText(f'{done} / {total} · {name}'); bar.setRange(0,total); bar.setValue(done)
        job.progress.connect(progress)
        def result(message):
            self.recent=message; dialog.close(); self.tray.showMessage('Mango',message)
        job.result.connect(result)
        job.finished.connect(lambda:self.jobs.remove((job,dialog)))
        dialog.show(); job.start()
    def status(self): self.tray.showMessage('Mango',self.recent)
    def preferences(self):
        d=QDialog(); d.setWindowTitle('Mango · Settings'); d.setMinimumWidth(390); layout=QVBoxLayout(d)
        layout.addWidget(QLabel('Mango\nLocal files. A little less friction.'))
        shift=QCheckBox('Activate on a standalone Shift tap'); shift.setChecked(self.keyboard.shift_only); layout.addWidget(shift)
        layout.addWidget(QLabel('Shift + Enter remains available. Drag + Shift opens the wheel.'))
        theme=QComboBox(); theme.addItems(['Dark','Light','System']); theme.setCurrentText(self.settings.value('theme','Dark')); layout.addWidget(theme)
        reduced=QCheckBox('Reduce motion'); reduced.setChecked(self.settings.value('reduced',False,type=bool)); layout.addWidget(reduced)
        layout.addWidget(QLabel('Output folder (empty = beside each source)')); output=QLineEdit(self.settings.value('output','')); layout.addWidget(output)
        browse=QPushButton('Choose output folder…'); browse.clicked.connect(lambda:output.setText(QFileDialog.getExistingDirectory(d,'Output folder') or output.text())); layout.addWidget(browse)
        startup=QCheckBox('Launch Mango when I sign in'); startup.setChecked(self.settings.value('startup',False,type=bool)); layout.addWidget(startup)
        layout.addWidget(QLabel('JPEG, BMP and PDF flatten transparency onto white.\nAnimated image input exports its first frame.\nAll processing stays on this computer.'))
        save=QPushButton('Save settings'); layout.addWidget(save)
        def persist():
            if output.text() and not Path(output.text()).is_dir():
                output.setPlaceholderText('Choose an existing folder'); return
            self.settings.setValue('shift',shift.isChecked()); self.keyboard.shift_only=shift.isChecked()
            self.settings.setValue('theme',theme.currentText()); self.settings.setValue('reduced',reduced.isChecked()); self.settings.setValue('output',output.text())
            key=winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run')
            try:
                if startup.isChecked():
                    command=f'"{sys.executable}"' if getattr(sys,'frozen',False) else f'"{Path(sys.executable).with_name("pythonw.exe")}" "{Path(__file__).resolve().parent.parent / "main.py"}"'
                    winreg.SetValueEx(key,'Mango',0,winreg.REG_SZ,command)
                else:
                    try:winreg.DeleteValue(key,'Mango')
                    except FileNotFoundError:pass
            finally:winreg.CloseKey(key)
            self.settings.setValue('startup',startup.isChecked()); self.apply_theme(); d.accept()
        save.clicked.connect(persist); d.exec()
    def exit(self):
        self.keyboard.stop(); self.wheel.hide()
        for job,dialog in list(self.jobs): job.cancel.set()
        for job,dialog in list(self.jobs): job.wait()
        self.tray.hide(); self.app.quit()

def main():
    if '--smoke-test' in sys.argv:
        import tempfile
        try:
            with tempfile.TemporaryDirectory() as folder:
                fixture=Path(folder)/'smoke.md'; fixture.write_text('# Mango\n\nBuild verification.',encoding='utf-8')
                for target in ['pdf','png','webp','txt']: convert([fixture],target)
        except Exception:
            Path(__file__).resolve().parent.joinpath('smoke-error.log').write_text(traceback.format_exc(),encoding='utf-8')
            raise SystemExit(1)
    app=QApplication(sys.argv); app.setQuitOnLastWindowClosed(False); app.setApplicationName('Mango')
    lock=QLockFile(str(Path(QStandardPaths.writableLocation(QStandardPaths.TempLocation))/'mango-session.lock'))
    if not lock.tryLock(100): return
    mango=Mango(app)
    if '--smoke-test' in sys.argv:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500,mango.exit)
    app.exec()
