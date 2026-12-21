"""Radial format wheel shown at the cursor; sectors adapt to the selection."""
import math
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QRectF, QPropertyAnimation, QTimer
from PySide6.QtGui import QColor,QPainter,QPainterPath,QPen,QFont,QCursor
from PySide6.QtWidgets import QWidget,QApplication
from .engine import common_targets

WHEEL_TARGETS = ['webp','pdf','md','txt','png','jpg','mp3','mp4','ico','compress','resize','merge']
WHEEL_SIZE = 370
DRAWING_SIZE = 390

class Wheel(QWidget):
    chosen=Signal(list,str)
    def __init__(self):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAcceptDrops(True); self.setMouseTracking(True); self.setFixedSize(WHEEL_SIZE, WHEEL_SIZE)
        self.paths=[]; self.options=[]; self.hover=-1; self.dark=True; self.dragging=False; self.reduced=False
        self.timeout=QTimer(self); self.timeout.setSingleShot(True); self.timeout.timeout.connect(self.hide)
        self.watch=QTimer(self); self.watch.timeout.connect(self.check_drag)
        self.animation=QPropertyAnimation(self,b'windowOpacity',self); self.animation.setDuration(140)
    def open(self,paths,dragging=False):
        self.paths=paths; self.available=common_targets(paths); self.options=[x for x in WHEEL_TARGETS if x in self.available]; self.hover=-1; self.dragging=dragging
        if not self.options: return False
        point=QCursor.pos(); screen=QApplication.screenAt(point) or QApplication.primaryScreen(); area=screen.availableGeometry()
        x = max(area.left(), min(point.x() - self.width() // 2, area.right() + 1 - self.width()))
        y = max(area.top(), min(point.y() - self.height() // 2, area.bottom() + 1 - self.height()))
        self.move(x, y)
        self.show(); self.raise_(); self.timeout.start(15000)
        if not self.reduced:
            self.animation.stop(); self.animation.setStartValue(0.0); self.animation.setEndValue(1.0); self.animation.start()
        else: self.setWindowOpacity(1)
        if dragging: self.watch.start(60)
        self.update(); return True
    def hideEvent(self,event):
        self.watch.stop(); self.timeout.stop(); self.animation.stop()
        super().hideEvent(event)
    def check_drag(self):
        from .windows import u
        if not u.GetAsyncKeyState(1)&0x8000:
            self.watch.stop(); self.hide()
    def sector(self,pos):
        dx = (pos.x() / self.width() - 0.5) * DRAWING_SIZE
        dy = (pos.y() / self.height() - 0.5) * DRAWING_SIZE
        if not 83<=math.hypot(dx,dy)<=177 or not self.options: return -1
        angle=(math.degrees(math.atan2(dy,dx))+90)%360
        return int(angle/(360/len(self.options)))
    def mouseMoveEvent(self,e): self.hover=self.sector(e.position()); self.update()
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton:
            index=self.sector(e.position())
            if index>=0 and self.options[index] not in self.available: return
            if index>=0: self.chosen.emit(self.paths,self.options[index])
            self.hide()
    def dragEnterEvent(self,e):
        paths=[url.toLocalFile() for url in e.mimeData().urls() if url.isLocalFile()]
        options=[x for x in WHEEL_TARGETS if x in common_targets(paths)]
        if options:
            self.paths=paths; self.available=options; self.options=options; self.hover=-1; self.dragging=True
            e.setDropAction(Qt.CopyAction); e.accept(); self.update()
        else: e.ignore()
    def dragMoveEvent(self,e):
        self.hover=self.sector(e.position()); self.update()
        if self.hover>=0 and self.options[self.hover] in self.available: e.setDropAction(Qt.CopyAction); e.accept()
        else: e.ignore()
    def dropEvent(self,e):
        paths=[url.toLocalFile() for url in e.mimeData().urls() if url.isLocalFile()]
        index=self.sector(e.position())
        if index>=0 and self.options[index] in common_targets(paths):
            e.setDropAction(Qt.CopyAction); e.accept(); self.chosen.emit(paths,self.options[index])
        else: e.ignore()
        self.watch.stop(); self.hide()
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        p.setWindow(0, 0, DRAWING_SIZE, DRAWING_SIZE)
        bg=QColor('#242623' if self.dark else '#faf8f1'); fg=QColor('#f5f2e9' if self.dark else '#292c25')
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0,0,0,25)); p.drawEllipse(QRectF(10,12,370,370))
        count=len(self.options)
        for i,label in enumerate(self.options):
            step=360/count; start=90-i*step-2; span=step-4
            path=QPainterPath(); path.arcMoveTo(QRectF(18,18,354,354),start)
            path.arcTo(QRectF(18,18,354,354),start,-span)
            end=math.radians(start-span)
            path.lineTo(195+83*math.cos(end),195-83*math.sin(end))
            path.arcTo(QRectF(112,112,166,166),start-span,span); path.closeSubpath()
            active=label in self.available
            p.setBrush(QColor('#f5a84b') if i==self.hover and active else bg); p.drawPath(path)
            angle=math.radians(-90+(i+.5)*step); x=195+130*math.cos(angle); y=195+130*math.sin(angle)
            p.setPen(QColor('#242623') if i==self.hover and active else (fg if active else QColor('#767870'))); p.setFont(QFont('Segoe UI',11,QFont.DemiBold))
            p.drawText(QRectF(x-43,y-15,86,30),Qt.AlignCenter,label.upper()); p.setPen(Qt.NoPen)
        p.setBrush(bg); p.drawEllipse(QRectF(122,122,146,146))
        p.setPen(QColor('#f5a84b')); p.setFont(QFont('Segoe UI',19,QFont.DemiBold)); p.drawText(QRectF(120,148,150,35),Qt.AlignCenter,'Mango')
        p.setPen(fg); p.setFont(QFont('Segoe UI',9))
        label=f'{len(self.paths)} files' if len(self.paths)>1 else (Path(self.paths[0]).name if self.paths else '')
        if len(label)>21: label=label[:18]+'…'
        p.drawText(QRectF(122,188,146,30),Qt.AlignCenter,label)
        p.setFont(QFont('Segoe UI',8)); p.drawText(QRectF(120,216,150,20),Qt.AlignCenter,'DROP OR CLICK · ESC')
