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
        self.assertAlmostEqual(widget.windowOpacity(), .75, delta=.01)
        widget.set_opacity(50)
        self.assertAlmostEqual(widget.windowOpacity(), .5, delta=.01)
        widget.set_text("01:00")
        initial = widget.width()
        self.assertFalse(widget.grab().isNull())
        widget.set_text("100:00")
        self.assertGreater(widget.width(), initial)
        widget.set_size(60)
        self.assertGreater(widget.width(), initial)

    def test_sound_button_and_opacity_setting(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QPushButton
        from sch_timer.dialogs import SettingsDialog
        from sch_timer.settings import Preferences
        calls = []
        dialog = SettingsDialog(Preferences(), test_sound=lambda selected: calls.append(selected) or True,
                                output_choices=[("speaker", "Speakers — WASAPI")])
        self.addCleanup(dialog.close)
        self.assertEqual(dialog.windowType(), Qt.WindowType.Window)
        buttons = [button for button in dialog.findChildren(QPushButton)
                   if button.text() == "Δοκιμή ήχου"]
        self.assertEqual(len(buttons), 1)
        dialog.output_combo.setCurrentIndex(1)
        buttons[0].click()
        self.assertEqual(calls, ["speaker"])
        self.assertEqual(dialog.preferences().output_device, "speaker")
        self.assertEqual(dialog.preferences().opacity, 75)
        dialog.opacity.setValue(60)
        self.assertEqual(dialog.preferences().opacity, 60)
