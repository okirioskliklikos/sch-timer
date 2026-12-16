"""Transparent, no-focus countdown windows; all drawing is text-shaped."""
from PySide6.QtCore import Qt, QPoint, QPointF, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


class TimerOverlay(QWidget):
    def __init__(self, color: str, size: int, opacity: int = 75):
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
        self._animation = None
        self._set_dimensions()
        self.set_opacity(opacity)

    def set_opacity(self, percent: int):
        self.setWindowOpacity(percent / 100)

    def _font(self):
        font = QFont("DejaVu Sans Mono")
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setBold(True)
        font.setPixelSize(self._size)
        return font

    def _set_dimensions(self):
        path = QPainterPath()
        # Reserve a stable width for the current number of digits.
        path.addText(QPointF(0, 0), self._font(), "8" * (len(self._value) - 3) + ":88")
        rect = path.boundingRect()
        self.setFixedSize(int(rect.width() + 24), int(rect.height() + 22))

    def set_size(self, size: int):
        if size != self._size:
            self._size = size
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
                       (self.height() - b.height()) / 2 - b.top() - 1)
        shadow = QPainterPath(path)
        shadow.translate(0, 2)
        painter.setBrush(QColor(0, 0, 0, 68))
        for width, alpha in ((9, 25), (6, 42), (3, 80)):
            pen = QPen(QColor(0, 0, 0, alpha), width)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawPath(shadow)
        pen = QPen(QColor("#101010"), max(1.5, self._size / 30))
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
