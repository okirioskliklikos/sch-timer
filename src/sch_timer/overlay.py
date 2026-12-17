"""Transparent, no-focus countdown windows; all drawing is text-shaped."""
from math import ceil
from PySide6.QtCore import Qt, QPoint, QPointF, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


SHADOW_RADIUS = 6


class TimerOverlay(QWidget):
    def __init__(self, color: str, size: int, opacity: int = 75, *, max_width=None):
        flags = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                 | Qt.WindowType.WindowStaysOnTopHint
                 | Qt.WindowType.WindowTransparentForInput
                 | Qt.WindowType.WindowDoesNotAcceptFocus)
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.color = QColor(color)
        self._value = "00:00"
        self._size = size
        self._font_size = size
        self._max_width = max_width
        self._animation = None
        self._set_dimensions()
        self.set_opacity(opacity)

    def set_opacity(self, percent: int):
        self.setWindowOpacity(percent / 100)

    def _font(self):
        font = QFont("DejaVu Sans Mono")
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setBold(True)
        font.setPixelSize(self._font_size)
        return font

    def _outline_width(self):
        return max(1.5, min(4.0, self._font_size / 30))

    def _padding(self):
        return max(12, ceil(self._outline_width() / 2 + SHADOW_RADIUS) + 2)

    def _set_dimensions(self):
        self._font_size = self._size
        # Reserve a stable width for the current number of digits. If an
        # unusually large font or portrait display would clip, scale to fit.
        while True:
            path = QPainterPath()
            path.addText(QPointF(0, 0), self._font(), "8" * (len(self._value) - 3) + ":88")
            rect = path.boundingRect()
            padding = self._padding()
            width = ceil(rect.width() + 2 * padding)
            if self._max_width is None or width <= self._max_width or self._font_size == 1:
                break
            self._font_size = max(1, min(self._font_size - 1,
                int(self._font_size * max(1, self._max_width - 2 * padding) / rect.width())))
        self.setFixedSize(width, ceil(rect.height() + 2 * padding))

    def set_size(self, size: int, *, max_width=None):
        if size != self._size or max_width != self._max_width:
            self._size = size
            self._max_width = max_width
            self._set_dimensions()
            self.update()

    def set_text(self, text: str):
        if text != self._value:
            changed_width = len(text) != len(self._value)
            self._value = text
            if changed_width:
                self._set_dimensions()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addText(QPointF(0, 0), self._font(), self._value)
        b = path.boundingRect()
        path.translate((self.width() - b.width()) / 2 - b.left(),
                       (self.height() - b.height()) / 2 - b.top())
        # Concentric translucent strokes fade from the outline outward,
        # without translating the shadow in either direction.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for radius, alpha in ((SHADOW_RADIUS, 25), (4, 42), (2, 80)):
            pen = QPen(QColor(0, 0, 0, alpha), self._outline_width() + 2 * radius)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawPath(path)
        pen = QPen(QColor("#101010"), self._outline_width())
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(self.color)
        painter.drawPath(path)
        painter.end()

    def move_to(self, point: QPoint, animate: bool = False, finished=None):
        if self._animation:
            self._animation.stop()
            self._animation.deleteLater()
            self._animation = None
        if not animate or self.pos() == point:
            self.move(point)
            if finished:
                finished()
            return
        animation = QPropertyAnimation(self, b"pos", self)
        animation.setDuration(240)
        animation.setStartValue(self.pos())
        animation.setEndValue(point)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation = animation

        def done():
            self._animation = None
            animation.deleteLater()
            if finished:
                finished()

        animation.finished.connect(done)
        animation.start()
