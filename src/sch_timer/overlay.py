"""Transparent, no-focus countdown windows; all drawing is text-shaped."""
from math import ceil
from PySide6.QtCore import Qt, QPoint, QPointF, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


SHADOW_RADIUS = 3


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
        self._slots = len(self._value)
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

    def _layout_glyphs(self):
        # Use fixed cells and a shared baseline rather than the changing
        # ink bounds of the current number. Even proportional fallback fonts
        # get equal-width digit cells.
        font = self._font()
        metrics = QFontMetricsF(font)
        self._digit_advance = max(metrics.horizontalAdvance(d) for d in "0123456789")
        self._colon_advance = metrics.horizontalAdvance(":")
        self._glyphs = {}
        digit_bounds = None
        for char in "0123456789:":
            path = QPainterPath()
            path.addText(QPointF(0, 0), font, char)
            if char != ":":
                path.translate((self._digit_advance - metrics.horizontalAdvance(char)) / 2, 0)
                bounds = path.boundingRect()
                digit_bounds = bounds if digit_bounds is None else digit_bounds.united(bounds)
            self._glyphs[char] = path

        colon_x = (self._slots - 3) * self._digit_advance
        last_x = colon_x + self._colon_advance + self._digit_advance
        return (digit_bounds.united(digit_bounds.translated(last_x, 0))
                .united(self._glyphs[":"].boundingRect().translated(colon_x, 0)))

    def _set_dimensions(self):
        self._font_size = self._size
        # Reserve a stable frame for every possible digit, and fit the
        # available screen width when necessary.
        while True:
            rect = self._layout_glyphs()
            padding = self._padding()
            width = ceil(rect.width() + 2 * padding)
            if self._max_width is None or width <= self._max_width or self._font_size == 1:
                break
            self._font_size = max(1, min(self._font_size - 1,
                int(self._font_size * max(1, self._max_width - 2 * padding) / rect.width())))
        height = ceil(rect.height() + 2 * padding)
        self._text_origin = QPointF((width - rect.width()) / 2 - rect.left(),
                                    (height - rect.height()) / 2 - rect.top())
        self.setFixedSize(width, height)

    def _text_path(self):
        result = QPainterPath()
        x = self._text_origin.x()
        y = self._text_origin.y()
        # The minutes may shrink from three digits to two; reserve the
        # initial cells and keep the colon and seconds in their original slots.
        for char in self._value.rjust(self._slots):
            if char != " ":
                result.addPath(self._glyphs[char].translated(x, y))
            x += self._colon_advance if char == ":" else self._digit_advance
        return result

    def set_size(self, size: int, *, max_width=None):
        if size != self._size or max_width != self._max_width:
            self._size = size
            self._max_width = max_width
            self._set_dimensions()
            self.update()

    def set_text(self, text: str):
        if text != self._value:
            self._value = text
            if len(text) > self._slots:
                self._slots = len(text)
                self._set_dimensions()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = self._text_path()
        # Concentric translucent strokes fade from the outline outward,
        # without translating the shadow in either direction.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for radius, alpha in ((SHADOW_RADIUS, 25), (2, 42), (1, 80)):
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
