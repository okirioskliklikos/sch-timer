"""Offscreen Qt smoke tests; skip when the runtime is not installed."""
import os
import unittest
from importlib.util import find_spec

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

@unittest.skipUnless(find_spec("PySide6"), "PySide6 not installed")
class OverlayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_flags_and_render(self):
        from PySide6.QtCore import Qt
        from sch_timer.overlay import TimerOverlay
        widget = TimerOverlay("#75ECD4", 43)
        self.addCleanup(widget.close)
        self.assertTrue(widget.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))
        for flag in (Qt.WindowType.WindowTransparentForInput,
                     Qt.WindowType.WindowDoesNotAcceptFocus,
                     Qt.WindowType.WindowStaysOnTopHint):
            self.assertTrue(widget.windowFlags() & flag)
        widget.set_text("01:00")
        initial = widget.width()
        self.assertFalse(widget.grab().isNull())
        widget.set_text("100:00")
        self.assertGreater(widget.width(), initial)
        widget.set_size(60)
        self.assertGreater(widget.width(), initial)
