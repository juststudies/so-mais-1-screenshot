import math

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import (QBrush, QColor, QConicalGradient, QLinearGradient,
                         QPainter, QPainterPath, QPen)
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPushButton,
                             QVBoxLayout, QWidget)


def _clamp(value, lo=0.0, hi=1.0):
    return max(lo, min(hi, value))


class HueRing(QWidget):
    hue_changed = pyqtSignal(float)

    def __init__(self, hue=0.0, parent=None):
        super().__init__(parent)
        self.hue = hue
        self.setMinimumSize(190, 190)
        self.setMouseTracking(False)

    def _geometry(self):
        side = min(self.width(), self.height())
        r = side / 2 - 6
        return QPointF(self.width() / 2, self.height() / 2), r, r - 26

    def paintEvent(self, event):
        center, outer, inner = self._geometry()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        grad = QConicalGradient(center, 0.0)
        for i in range(13):
            grad.setColorAt(i / 12, QColor.fromHsvF(i / 12, 1.0, 1.0))
        path = QPainterPath()
        path.addEllipse(center, outer, outer)
        hole = QPainterPath()
        hole.addEllipse(center, inner, inner)
        ring = path.subtracted(hole)
        p.fillPath(ring, QBrush(grad))
        p.setPen(QPen(QColor(255, 255, 255), 2))
        p.drawPath(ring)
        angle = math.radians(self.hue)
        mid = (outer + inner) / 2
        marker = QPointF(center.x() + mid * math.cos(angle),
                         center.y() + mid * math.sin(angle))
        p.setBrush(QBrush(QColor.fromHsvF(self.hue / 360.0, 1.0, 1.0)))
        p.setPen(QPen(QColor(255, 255, 255), 2))
        p.drawEllipse(marker, 7, 7)
        p.end()

    def _pick(self, pos):
        center, outer, inner = self._geometry()
        dx = pos.x() - center.x()
        dy = pos.y() - center.y()
        dist = math.hypot(dx, dy)
        if inner - 6 <= dist <= outer + 6:
            self.hue = math.degrees(math.atan2(dy, dx)) % 360.0
            self.hue_changed.emit(self.hue)
            self.update()

    def mousePressEvent(self, event):
        self._pick(event.position())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._pick(event.position())


class SVSquare(QWidget):
    sv_changed = pyqtSignal(float, float)

    def __init__(self, hue=0.0, sat=1.0, val=1.0, parent=None):
        super().__init__(parent)
        self.hue = hue
        self.sat = sat
        self.val = val
        self.setMinimumSize(190, 190)

    def set_hue(self, hue):
        self.hue = hue
        self.update()

    def paintEvent(self, event):
        rect = QRectF(0, 0, self.width(), self.height())
        p = QPainter(self)
        grad_h = QLinearGradient(rect.topLeft(), rect.topRight())
        grad_h.setColorAt(0, QColor(255, 255, 255))
        grad_h.setColorAt(1, QColor.fromHsvF(self.hue / 360.0, 1.0, 1.0))
        p.fillRect(rect, grad_h)
        grad_v = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad_v.setColorAt(0, QColor(0, 0, 0, 0))
        grad_v.setColorAt(1, QColor(0, 0, 0))
        p.fillRect(rect, grad_v)
        marker = QPointF(self.sat * self.width(), (1 - self.val) * self.height())
        p.setBrush(QBrush(QColor.fromHsvF(self.hue / 360.0, self.sat, self.val)))
        p.setPen(QPen(QColor(255, 255, 255), 2))
        p.drawEllipse(marker, 7, 7)
        p.end()

    def _pick(self, pos):
        self.sat = _clamp(pos.x() / self.width())
        self.val = _clamp(1 - pos.y() / self.height())
        self.sv_changed.emit(self.sat, self.val)
        self.update()

    def mousePressEvent(self, event):
        self._pick(event.position())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._pick(event.position())


class ColorWheelDialog(QDialog):
    def __init__(self, color, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Escolher cor')
        h, s, v = color.hueF(), color.saturationF(), color.valueF()
        if h < 0:
            h = 0.0
        self.ring = HueRing(h * 360)
        self.square = SVSquare(h * 360, s, v)
        self.ring.hue_changed.connect(self.square.set_hue)
        self.preview = QLabel()
        self.preview.setFixedHeight(28)
        self.ring.hue_changed.connect(self._refresh)
        self.square.sv_changed.connect(self._refresh)
        ok = QPushButton('OK')
        cancel = QPushButton('Cancelar')
        ok.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addWidget(self.preview, 1)
        buttons.addWidget(ok)
        buttons.addWidget(cancel)
        pickers = QHBoxLayout()
        pickers.addWidget(self.ring)
        pickers.addWidget(self.square)
        layout = QVBoxLayout(self)
        layout.addLayout(pickers)
        layout.addLayout(buttons)
        self._refresh()

    def color(self):
        return QColor.fromHsvF(self.ring.hue / 360.0,
                               self.square.sat, self.square.val)

    def _refresh(self, *args):
        self.preview.setStyleSheet('background-color: %s;' % self.color().name())
