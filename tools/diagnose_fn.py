"""Standalone Fn-key diagnostic; writes fn-diagnostic.json and exits after 90 s."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from PySide6.QtWidgets import QApplication,QDialog,QVBoxLayout,QLabel,QPushButton
from PySide6.QtCore import QTimer
from mango.fn import FnListener
app=QApplication([]);dialog=QDialog();dialog.setWindowTitle('Mango - Test tasto Fn');dialog.resize(480,230)
layout=QVBoxLayout(dialog);label=QLabel('Premi il tasto Fn 3 volte.\n\nQuesto test ascolta SOLO gli eventi Fn forniti da Windows.\nNon registra altri tasti.');layout.addWidget(label)
listener=FnListener();ready=listener.start()
status=QLabel('Eventi Fn ricevuti: 0' if ready else 'API Fn non disponibile: '+listener.error);layout.addWidget(status)
listener.pressed.connect(lambda:status.setText('Eventi Fn ricevuti: '+str(listener.events)))
button=QPushButton('Fine test');layout.addWidget(button);button.clicked.connect(app.quit)
QTimer.singleShot(90000,app.quit)
dialog.show();dialog.raise_();dialog.activateWindow();app.exec()
Path('fn-diagnostic.json').write_text(json.dumps({'registered':ready,'events':listener.events,'error':listener.error},indent=2))
listener.stop()
