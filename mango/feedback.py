"""Short-lived conversion feedback. Animation exists only while this card is visible."""
from PySide6.QtCore import Qt,QVariantAnimation,QEasingCurve,QRectF,QPointF,QTimer
from PySide6.QtGui import QPainter,QColor,QPen,QPainterPath
from PySide6.QtWidgets import QDialog,QWidget,QVBoxLayout,QLabel,QPushButton,QProgressBar

class FileAnimation(QWidget):
    def __init__(self,reduced=False,parent=None):
        super().__init__(parent); self.setFixedHeight(100); self.phase=0.; self.complete=False; self.reduced=reduced
        self.motion=QVariantAnimation(self); self.motion.setStartValue(0.); self.motion.setEndValue(1.); self.motion.setDuration(1400); self.motion.setLoopCount(-1)
        self.motion.valueChanged.connect(self.frame)
    def frame(self,value): self.phase=float(value); self.update()
    def showEvent(self,event):
        if not self.reduced and not self.complete:self.motion.start()
        super().showEvent(event)
    def hideEvent(self,event): self.motion.stop(); super().hideEvent(event)
    def finish(self):
        self.motion.stop(); self.complete=True; self.phase=0.
        if not self.reduced:
            self.motion.setLoopCount(1); self.motion.setDuration(420); self.motion.setEasingCurve(QEasingCurve.OutCubic); self.motion.start()
        else:self.phase=1.;self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);cx=self.width()/2
        p.setBrush(QColor('#30332c'));p.setPen(Qt.NoPen);p.drawEllipse(QRectF(cx-44,6,88,88))
        p.setPen(QPen(QColor('#f5a84b'),2.5,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin));p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(cx-15,28,30,39),4,4)
        if self.complete:
            path=QPainterPath();path.moveTo(cx-8,48);path.lineTo(cx-2,54);path.lineTo(cx+10,40)
            p.setOpacity(self.phase);p.drawPath(path)
            p.drawArc(QRectF(cx-40,10,80,80),90*16,-int(360*16*self.phase))
        else:
            p.drawLine(QPointF(cx-7,41),QPointF(cx+7,41));p.drawLine(QPointF(cx-7,49),QPointF(cx+3,49))
            p.drawArc(QRectF(cx-40,10,80,80),int(-360*16*self.phase),100*16)

class ConversionCard(QDialog):
    def __init__(self,target,reduced=False):
        super().__init__();self.setWindowTitle('Mango');self.resize(410,260)
        self.setStyleSheet('QDialog{background:#242623} QLabel{color:#f5f2e9} QPushButton{background:#f5a84b;color:#242623;border:0;border-radius:9px;padding:10px} QProgressBar{border:0;background:#363930;height:4px;color:transparent} QProgressBar::chunk{background:#f5a84b}')
        layout=QVBoxLayout(self);layout.setContentsMargins(24,16,24,24)
        self.art=FileAnimation(reduced,self);layout.addWidget(self.art)
        self.title=QLabel('Creating '+target.upper());self.title.setStyleSheet('font-size:20px;font-weight:600');layout.addWidget(self.title)
        self.label=QLabel('Preparing your file...');self.label.setWordWrap(True);self.label.setTextFormat(Qt.PlainText);layout.addWidget(self.label)
        self.bar=QProgressBar();self.bar.setRange(0,0);layout.addWidget(self.bar)
        self.button=QPushButton('Cancel');layout.addWidget(self.button)
    def progress(self,done,total,name):
        self.label.setText(f'{done} / {total} - {name}');self.bar.setRange(0,total);self.bar.setValue(done)
    def result(self,message,success):
        self.title.setText('File created' if success else 'Conversion stopped')
        self.label.setText(message);self.bar.hide()
        if success:self.art.finish()
        else:self.art.motion.stop()
        self.button.setText('Close');self.button.clicked.connect(self.close)
        # Success cards auto-close once the completion animation has played.
        if success:QTimer.singleShot(3500,self.close)
