"""Mango tray application: home screen, conversion jobs, settings and smoke test."""
import sys, threading, traceback, winreg
from pathlib import Path
from PySide6.QtCore import Qt,QSettings,QThread,Signal,QLockFile,QStandardPaths,QObject,Slot
from PySide6.QtGui import QColor,QPainter,QPixmap,QIcon,QAction
from PySide6.QtWidgets import QAbstractItemView, QDialogButtonBox, QListWidget, QListWidgetItem
from PySide6.QtWidgets import (QApplication,QSystemTrayIcon,QMenu,QFileDialog,QDialog,QVBoxLayout,QLabel,QPushButton,QCheckBox,QComboBox,QLineEdit,QProgressBar,QInputDialog)
from .engine import convert,Cancelled
from .windows import Keyboard,selected_files,explorer_context
from .wheel import Wheel
from .startup import configure_startup
from .feedback import ConversionCard

class Job(QThread):
    progress=Signal(int,int,str)
    result=Signal(str)
    def __init__(self,paths,target,output,pages,max_edge=None):
        super().__init__(); self.paths=paths; self.target=target; self.output=output; self.pages=pages; self.cancel=threading.Event()
        self.max_edge=max_edge
    def run(self):
        try:
            before=sum(Path(path).stat().st_size for path in self.paths) if self.target=='compress' else 0
            outputs=convert(self.paths,self.target,self.cancel,self.progress.emit,None,self.pages,self.max_edge)
            if not outputs:
                self.result.emit(f'Already optimized ({before:,} bytes). No smaller copies created.')
                return
            message=f'Created {len(outputs)} file(s)\n{outputs[0]}'
            if self.target=='compress':
                after=sum(path.stat().st_size for path in outputs)
                if len(outputs)==len(self.paths):
                    message+=f'\n{before:,} → {after:,} bytes'
                else:
                    message+=f'\nInput total: {before:,} bytes · Copies: {after:,} bytes'
                    message+=f'\nSkipped {len(self.paths)-len(outputs)} file(s) with no savings.'
            self.result.emit(message)
        except Cancelled: self.result.emit('Cancelled. Completed files are retained.')
        except Exception as exc: self.result.emit('Conversion failed: '+str(exc))

class Mango(QObject):
    def __init__(self,app):
        super().__init__(app)
        self.app=app; self.settings=QSettings('Mango','Mango'); self.jobs=[]; self.recent='No conversions yet.'
        pix=QPixmap(64,64); pix.fill(Qt.transparent); p=QPainter(pix); p.setRenderHint(QPainter.Antialiasing); p.setBrush(QColor('#f5a84b')); p.setPen(Qt.NoPen); p.drawRoundedRect(5,5,54,54,19,19); p.setPen(QColor('#242623')); font=p.font(); font.setPixelSize(36); font.setBold(True); p.setFont(font); p.drawText(pix.rect(),Qt.AlignCenter,'m'); p.end()
        self.icon=QIcon(pix); app.setWindowIcon(self.icon)
        self.wheel=Wheel(); self.wheel.chosen.connect(self.start)
        self.keyboard=Keyboard(); self.keyboard.activate.connect(self.activate,Qt.QueuedConnection); self.keyboard.escape.connect(self.wheel.hide)
        self.keyboard.alt_only=self.settings.value('alt',True,type=bool)
        self.keyboard.activation_key=self.settings.value('activation_key','alt')
        self.keyboard.status.connect(self.keyboard_status); self.keyboard.start()
        self.tray=QSystemTrayIcon(self.icon,app); self.tray.setToolTip('Mango · local file conversion')
        menu=QMenu(); enabled=menu.addAction('Enable Mango'); enabled.setCheckable(True); enabled.setChecked(True); enabled.toggled.connect(self.enable)
        menu.addAction('Convert files…',self.pick); menu.addAction('Settings…',self.preferences); menu.addAction('Recent conversion',self.status); menu.addSeparator(); menu.addAction('Exit',self.exit)
        self.tray.setContextMenu(menu); self.tray.activated.connect(lambda reason:self.home() if reason in (QSystemTrayIcon.DoubleClick,QSystemTrayIcon.Trigger) else None); self.tray.show()
        self.apply_theme()
        if '--smoke-test' not in sys.argv:
            if not self.settings.contains('startup'): self.settings.setValue('startup',True)
            configure_startup(self.settings.value('startup',True,type=bool))
        if '--background' not in sys.argv: self.tray.showMessage('Mango is ready','Select files in Explorer and press '+self.shortcut_label()+'. Right-click Mango for settings.')
        if '--smoke-test' not in sys.argv and '--background' not in sys.argv: self.home()
    def home(self):
        if hasattr(self,'home_dialog'):
            self.refresh_status(); self.home_dialog.show(); self.home_dialog.raise_(); self.home_dialog.activateWindow(); return
        self.home_dialog=QDialog(); d=self.home_dialog; d.setWindowTitle('Mango'); d.resize(440,330)
        d.setStyleSheet("QDialog{background:#242623;color:#f5f2e9} QLabel{color:#f5f2e9} QPushButton{background:#f5a84b;color:#242623;border:0;border-radius:12px;padding:14px;font-weight:600} QPushButton:hover{background:#ffc779}")
        layout=QVBoxLayout(d); layout.setContentsMargins(30,25,30,25); layout.setSpacing(18)
        title=QLabel('Mango'); title.setStyleSheet('font-size:32px;color:#f5a84b;font-weight:600'); layout.addWidget(title)
        subtitle=QLabel('Your files. One small wheel.'); subtitle.setStyleSheet('font-size:18px'); layout.addWidget(subtitle)
        description=QLabel('Select a file in Explorer, then press '+self.shortcut_label()+'.\nOr start dragging it and press the same shortcut.\nChoose a format on the circular wheel.'); description.setWordWrap(True); layout.addWidget(description)
        formats=QLabel('WEBP   /   PDF   /   MD   /   TXT   /   PNG'); formats.setStyleSheet('color:#f5a84b'); layout.addWidget(formats)
        button=QPushButton('Choose files and open conversion wheel'); button.clicked.connect(self.pick); layout.addWidget(button)
        hint=QLabel('Only available formats appear for the selected file.\nClosing this window keeps Mango in the system tray.'); hint.setWordWrap(True); hint.setStyleSheet('color:#b5b7ad;font-size:11px'); layout.addWidget(hint)
        self.health_label=QLabel();self.health_label.setWordWrap(True);self.health_label.setTextFormat(Qt.PlainText);self.health_label.setStyleSheet('color:#b5b7ad;font-size:11px');layout.addWidget(self.health_label);self.refresh_status()
        d.show()
    def refresh_status(self):
        if hasattr(self,'health_label'):self.health_label.setText(str(self.settings.value('keyboard_status','Starting keyboard listener...'))+'\n'+str(self.settings.value('last_activation','Select a file in Explorer, then tap Alt.')))
    def apply_theme(self):
        theme=self.settings.value('theme','Dark'); self.wheel.dark=theme=='Dark' or (theme=='System' and self.app.styleHints().colorScheme()==Qt.ColorScheme.Dark)
        self.wheel.reduced=self.settings.value('reduced',False,type=bool)
    def enable(self,value):
        self.keyboard.enabled=value
        if not value:self.wheel.hide()
    def shortcut_label(self):
        return {'alt':'Alt','f8':'F8','ctrl_space':'Ctrl + Space'}.get(self.keyboard.activation_key,'Alt')
    @Slot(str)
    def keyboard_status(self,message):
        self.settings.setValue('keyboard_status',message);self.refresh_status()
    @Slot(int,bool)
    def activate(self,hwnd,drag):
        try:
            if not explorer_context(hwnd):
                self.settings.setValue('last_activation','Shortcut received; focus is not an Explorer file view.');self.refresh_status()
                return
            paths=selected_files(hwnd)
            self.settings.setValue('last_activation','Shortcut received; selected files: '+str(len(paths)))
            self.refresh_status()
            opened=self.wheel.open(paths,drag)
            if opened:self.settings.setValue('last_activation','Wheel opened; selected files: '+str(len(paths)));self.refresh_status()
            if not opened and not drag:
                self.tray.showMessage('Mango','No supported conversion for this selection. Use Open Mango to choose a file.')
        except Exception as exc:
            self.recent='Explorer selection unavailable: '+str(exc)
            self.settings.setValue('last_activation',self.recent)
            self.tray.showMessage('Mango',self.recent)
    def pick(self):
        files,_=QFileDialog.getOpenFileNames(None,'Mango · Choose files')
        if files:
            if hasattr(self,'home_dialog'): self.home_dialog.hide()
            if not self.wheel.open(files): self.tray.showMessage('Mango','No shared supported conversion for this selection.')
    def start(self,paths,target):
        pages=None
        max_edge=None
        if target=='resize':
            max_edge,ok=QInputDialog.getInt(None,'Mango · Resize images','Maximum width or height (pixels)',1600,1,32768)
            if not ok:return
        if target=='merge':
            paths=self.choose_pdf_order(paths)
            if not paths:return
        if target=='extract':
            text,ok=QInputDialog.getText(None,'Extract PDF pages','Page numbers, separated by commas (1, 3, 5):')
            if not ok:return
            try: pages=[int(x.strip())-1 for x in text.split(',')]
            except ValueError: self.tray.showMessage('Mango','Invalid page numbers'); return
        dialog=ConversionCard(target,self.wheel.reduced)
        job=Job(paths,target,'',pages) if max_edge is None else Job(paths,target,'',pages,max_edge)
        self.jobs.append((job,dialog))
        dialog.button.clicked.connect(job.cancel.set); dialog.rejected.connect(job.cancel.set)
        job.progress.connect(dialog.progress)
        def result(message):
            self.recent=message
            success=message.startswith(('Created ', 'Already optimized'))
            dialog.result(message,success)
            self.tray.showMessage('Mango',message)
        job.result.connect(result)
        job.finished.connect(lambda:self.jobs.remove((job,dialog)))
        # Keep completed cards alive until their closing animation/timeout finishes.
        if not hasattr(self,'cards'): self.cards=[]
        self.cards.append(dialog)
        dialog.finished.connect(lambda *_:self.cards.remove(dialog) if dialog in self.cards else None)
        dialog.show(); job.start()
    def choose_pdf_order(self, paths):
        dialog=QDialog()
        dialog.setWindowTitle('Mango · Merge PDFs')
        dialog.resize(560,320)
        layout=QVBoxLayout(dialog)
        layout.addWidget(QLabel('Drag the PDFs into the order you want.'))
        files=QListWidget()
        files.setDragDropMode(QAbstractItemView.InternalMove)
        for path in paths:
            item=QListWidgetItem(str(path))
            item.setData(Qt.UserRole,str(path))
            files.addItem(item)
        layout.addWidget(files)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('Merge')
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        return [files.item(i).data(Qt.UserRole) for i in range(files.count())] if dialog.exec() else []
    def status(self): self.tray.showMessage('Mango',self.recent)
    def preferences(self):
        d=QDialog(); d.setWindowTitle('Mango · Settings'); d.setMinimumWidth(390); layout=QVBoxLayout(d)
        layout.addWidget(QLabel('Mango\nLocal files. A little less friction.'))
        layout.addWidget(QLabel('Activation shortcut'))
        shortcut=QComboBox(); shortcut.addItem('Alt','alt'); shortcut.addItem('F8','f8'); shortcut.addItem('Ctrl + Space','ctrl_space'); shortcut.setCurrentIndex(max(0,shortcut.findData(self.keyboard.activation_key))); layout.addWidget(shortcut)
        layout.addWidget(QLabel('Fn may be hardware-only; choose a shortcut Windows can detect.'))
        health=QLabel(str(self.settings.value('keyboard_status','Starting keyboard listener...'))+'\n'+str(self.settings.value('last_activation','No shortcut received yet.'))); health.setWordWrap(True); health.setTextFormat(Qt.PlainText); layout.addWidget(health)
        theme=QComboBox(); theme.addItems(['Dark','Light','System']); theme.setCurrentText(self.settings.value('theme','Dark')); layout.addWidget(theme)
        reduced=QCheckBox('Reduce motion'); reduced.setChecked(self.settings.value('reduced',False,type=bool)); layout.addWidget(reduced)
        layout.addWidget(QLabel('Output: always beside the original file.'))
        startup=QCheckBox('Launch Mango when I sign in'); startup.setChecked(self.settings.value('startup',True,type=bool)); layout.addWidget(startup)
        layout.addWidget(QLabel('JPEG, BMP and PDF flatten transparency onto white.\nAnimated image input exports its first frame.\nAll processing stays on this computer.'))
        save=QPushButton('Save settings'); layout.addWidget(save)
        def persist():
            self.keyboard.activation_key=shortcut.currentData(); self.keyboard.alt_only=True; self.settings.setValue('activation_key',self.keyboard.activation_key)
            self.settings.setValue('theme',theme.currentText()); self.settings.setValue('reduced',reduced.isChecked())
            configure_startup(startup.isChecked())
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
