import os
import time

from PyQt6.QtCore import QPointF, QRect, QRectF, Qt
from PyQt6.QtGui import (QColor, QImage, QKeySequence, QPainter, QPainterPath,
                         QPen, QShortcut)
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QWidget

from .colorwheel import ColorWheelDialog


class ShotCanvas(QWidget):
    def __init__(self, image, parent=None):
        super().__init__(parent)
        self.image = image
        self.rects = []
        self.current = None
        self.color = QColor(0, 0, 0)
        self.tool = None
        self._origin = None
        self.selection = None
        self.current_selection = None
        self._sel_origin = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_tool(self, tool):
        self.tool = tool
        cursor = (Qt.CursorShape.CrossCursor if tool is not None
                  else Qt.CursorShape.ArrowCursor)
        self.setCursor(cursor)
        self.update()

    def _fit(self):
        scale = min(self.width() / self.image.width(),
                    self.height() / self.image.height())
        ox = (self.width() - self.image.width() * scale) / 2
        oy = (self.height() - self.image.height() * scale) / 2
        return scale, ox, oy

    def _to_image(self, pos):
        scale, ox, oy = self._fit()
        return QPointF((pos.x() - ox) / scale, (pos.y() - oy) / scale)

    def paintEvent(self, event):
        p = QPainter(self)
        scale, ox, oy = self._fit()
        target = QRectF(ox, oy, self.image.width() * scale,
                        self.image.height() * scale)
        p.drawImage(target, self.image)
        for rect, color in self.rects:
            p.fillRect(self._widget_rect(rect), color)
        selection = self.current_selection or self.selection
        if selection is not None and self.tool == 'select':
            outside = QPainterPath()
            outside.addRect(target)
            inside = QPainterPath()
            inside.addRect(self._widget_rect(selection.normalized()))
            p.fillPath(outside.subtracted(inside), QColor(0, 0, 0, 110))
        if selection is not None:
            p.setPen(QPen(QColor(255, 255, 255), 2, Qt.PenStyle.DashLine))
            p.drawRect(self._widget_rect(selection.normalized()))
        if self.current is not None:
            p.fillRect(self._widget_rect(self.current.normalized()), self.color)
        self._draw_hint(p)
        p.end()

    def _draw_hint(self, p):
        if self.tool == 'select':
            text = 'Arraste para selecionar a area · clique para limpar a selecao'
        elif self.tool == 'rect':
            text = 'Arraste para criar uma tarja'
        else:
            text = ''
        if not text:
            return
        metrics = p.fontMetrics()
        w = metrics.horizontalAdvance(text) + 16
        h = metrics.height() + 8
        box = QRectF(12, self.height() - h - 12, w, h)
        p.fillRect(box, QColor(0, 0, 0, 160))
        p.setPen(QColor(255, 255, 255))
        p.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

    def _widget_rect(self, rect):
        scale, ox, oy = self._fit()
        return QRectF(rect.x() * scale + ox, rect.y() * scale + oy,
                      rect.width() * scale, rect.height() * scale)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            if self.selection is not None:
                self.selection = None
                self.update()
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = self._clamp_point(self._to_image(event.position()))
        if self.tool == 'rect':
            self._origin = pos
            self.current = QRectF(pos, pos)
            self.update()
        elif self.tool == 'select':
            self._sel_origin = pos
            self.current_selection = QRectF(pos, pos)
            self.update()

    def mouseMoveEvent(self, event):
        pos = self._clamp_point(self._to_image(event.position()))
        if self.current is not None:
            self.current = QRectF(self._origin, pos)
            self.update()
        elif self.current_selection is not None:
            self.current_selection = QRectF(self._sel_origin, pos)
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.current is not None:
            rect = self.current.normalized()
            if rect.width() >= 2 and rect.height() >= 2:
                self.rects.append((rect, QColor(self.color)))
            self.current = None
            self.update()
        elif self.current_selection is not None:
            rect = self.current_selection.normalized()
            if rect.width() >= 4 and rect.height() >= 4:
                self.selection = rect
            else:
                self.selection = None
            self.current_selection = None
            self.update()

    def _clamp_point(self, point):
        return QPointF(max(0, min(self.image.width(), point.x())),
                       max(0, min(self.image.height(), point.y())))

    def composed(self):
        result = QImage(self.image)
        p = QPainter(result)
        for rect, color in self.rects:
            p.fillRect(rect, color)
        p.end()
        if self.selection is not None:
            sel = self.selection.normalized()
            crop = QRect(int(sel.x()), int(sel.y()),
                         int(sel.width()), int(sel.height()))
            result = result.copy(crop)
        return result


class EditorWindow(QWidget):
    def __init__(self, image, save_dir):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.canvas = ShotCanvas(image, self)
        self.save_dir = save_dir
        self.result_action = None

        panel = QWidget(self)
        panel.setStyleSheet('background-color: rgba(30, 30, 30, 230);'
                            'border-radius: 8px;')
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(8, 6, 8, 6)
        self._panel = panel

        tools = QButtonGroup(panel)
        tools.setExclusive(True)
        self._tool_buttons = {}
        for label, tool in [('Retângulo', 'rect'), ('Seleção', 'select')]:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setStyleSheet('color: white; padding: 6px 14px;')
            tools.addButton(btn)
            layout.addWidget(btn)
            self._tool_buttons[tool] = btn
        tools.buttonToggled.connect(self._tool_toggled)
        self._tool_buttons['rect'].setChecked(True)

        specs = [
            ('Cor', self.pick_color, 'Ctrl+R'),
            ('Desfazer', self.undo, 'Ctrl+Z'),
            ('Limpar', self.clear_rects, None),
            ('Salvar', self.save, 'Ctrl+S'),
            ('Copiar', self.copy, 'Ctrl+C'),
            ('Cancelar', self.close, 'Esc'),
        ]
        for label, handler, shortcut in specs:
            btn = QPushButton(label)
            btn.setStyleSheet('color: white; padding: 6px 14px;')
            btn.clicked.connect(handler)
            layout.addWidget(btn)
            if shortcut:
                sc = QShortcut(QKeySequence(shortcut), self)
                sc.activated.connect(handler)
        layout.addWidget(self._color_chip())

        self.setLayout(QHBoxLayout(self))
        self.layout().setContentsMargins(0, 0, 0, 0)
        self.layout().addWidget(self.canvas)
        panel.adjustSize()

    def _tool_toggled(self, button, checked):
        if checked:
            tool = next(t for t, b in self._tool_buttons.items() if b is button)
            self.canvas.set_tool(tool)

    def _color_chip(self):
        chip = QWidget()
        chip.setFixedSize(26, 26)
        chip.setStyleSheet('background-color: %s; border: 2px solid white;'
                           'border-radius: 4px;' % self.canvas.color.name())
        self._chip = chip
        return chip

    def resizeEvent(self, event):
        margin = 12
        self._panel.move(self.width() - self._panel.width() - margin, margin)
        super().resizeEvent(event)

    def pick_color(self):
        dialog = ColorWheelDialog(self.canvas.color, self)
        if dialog.exec():
            self.canvas.color = dialog.color()
            self._chip.setStyleSheet(
                'background-color: %s; border: 2px solid white;'
                'border-radius: 4px;' % self.canvas.color.name())

    def undo(self):
        if self.canvas.rects:
            self.canvas.rects.pop()
            self.canvas.update()

    def clear_rects(self):
        self.canvas.rects.clear()
        self.canvas.update()

    def save(self):
        from PyQt6.QtWidgets import QFileDialog
        os.makedirs(self.save_dir, exist_ok=True)
        name = 'screenshot-%s.png' % time.strftime('%Y%m%d-%H%M%S')
        start = os.path.join(self.save_dir, name)
        path, _ = QFileDialog.getSaveFileName(
            self, 'Salvar screenshot', start, 'PNG (*.png)',
            options=QFileDialog.Option.DontUseNativeDialog)
        if not path:
            return
        if not path.lower().endswith('.png'):
            path += '.png'
        if self.canvas.composed().save(path, 'PNG'):
            print('Salvo em %s' % path, flush=True)
            self.result_action = 'save'
            self.close()
        else:
            print('Falha ao salvar %s' % path, flush=True)

    def copy(self):
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QApplication
        image = self.canvas.composed()
        QApplication.clipboard().setImage(image)
        print('Copiado para a area de transferencia', flush=True)
        self.result_action = 'copy'
        self._clipboard_fp = self._fingerprint(image)
        self.hide()
        app = QApplication.instance()
        app.setQuitOnLastWindowClosed(False)
        timer = QTimer(self)
        timer.timeout.connect(self._check_clipboard)
        timer.start(500)
        QTimer.singleShot(3600 * 1000, app.quit)

    @staticmethod
    def _fingerprint(image):
        import hashlib
        if image.isNull():
            return None
        image = image.convertToFormat(QImage.Format.Format_RGBA8888)
        data = bytes(image.constBits().asstring(image.sizeInBytes()))
        return hashlib.sha256(data).digest()

    def _check_clipboard(self):
        from PyQt6.QtWidgets import QApplication
        current = QApplication.clipboard().image()
        if self._fingerprint(current) != self._clipboard_fp:
            QApplication.instance().quit()
