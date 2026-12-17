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
        dialog = SettingsDialog(Preferences(), test_sound=lambda volume: calls.append(volume) or True)
        self.addCleanup(dialog.close)
        self.assertEqual(dialog.windowType(), Qt.WindowType.Window)
        buttons = [button for button in dialog.findChildren(QPushButton)
                   if button.text() == "Δοκιμή ήχου"]
        self.assertEqual(len(buttons), 1)
        dialog.volume.setValue(20)
        buttons[0].click()
        self.assertEqual(calls, [20])
        self.assertEqual(dialog.preferences().volume, 20)
        dialog.volume.setValue(0)
        buttons[0].click()
        self.assertEqual(calls, [20, 0])
        self.assertEqual(dialog.preferences().opacity, 75)
        dialog.opacity.setValue(60)
        self.assertEqual(dialog.preferences().opacity, 60)

    def test_shared_presets_and_independent_percentage_sliders(self):
        from PySide6.QtWidgets import QCheckBox, QLabel
        from sch_timer.dialogs import SettingsDialog
        from sch_timer.settings import Preferences
        from sch_timer.timers import PRESETS
        dialog = SettingsDialog(Preferences(presets=(2, 5)))
        self.addCleanup(dialog.close)
        checks = dialog.findChildren(QCheckBox)
        self.assertEqual(len(checks), len(PRESETS))
        self.assertEqual([int(c.text()) for c in checks if c.isChecked()], [2, 5])
        next(c for c in checks if c.text() == "7").setChecked(True)
        individual, group = dialog._sizes
        for slider in (individual, group):
            self.assertEqual((slider.minimum(), slider.maximum()), (2, 35))
        individual.setValue(2)
        group.setValue(35)
        self.assertEqual(dialog.preferences().presets, (2, 5, 7))
        self.assertEqual(dialog.preferences().individual_size, 2)
        self.assertEqual(dialog.preferences().group_size, 35)
        labels = [label.text() for label in dialog.findChildren(QLabel)]
        self.assertIn("2%", labels)
        self.assertIn("35%", labels)

    def test_both_menus_use_shared_presets(self):
        from PySide6.QtWidgets import QMenu
        from sch_timer.app import Controller
        from sch_timer.settings import Preferences
        from sch_timer.timers import TimerManager
        controller = Controller.__new__(Controller)
        controller.preferences = Preferences(presets=(2, 7))
        controller.manager = TimerManager()
        controller.actions = {}
        controller.individual_menu = QMenu()
        controller.group_menu = QMenu()
        for group, menu in ((False, controller.individual_menu), (True, controller.group_menu)):
            controller._build_menu(group)
            self.assertEqual([a.text() for a in menu.actions() if not a.isSeparator()],
                             ["2 λεπτά", "7 λεπτά", "Προσαρμογή…"])

    def test_centered_shadow_and_padding_at_large_size(self):
        from math import floor, ceil
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QPainterPath
        from sch_timer.overlay import TimerOverlay, SHADOW_RADIUS
        self.assertTrue(5 <= SHADOW_RADIUS <= 8)
        for size in (22, 378, 756):
            widget = TimerOverlay("#75ECD4", size, 100)
            self.addCleanup(widget.close)
            widget.set_text("88:88")
            image = widget.grab().toImage()
            path = QPainterPath()
            path.addText(QPointF(0, 0), widget._font(), "88:88")
            bounds = path.boundingRect()
            half_outline = widget._outline_width() / 2
            # Verify visible shadow well outside the outline on all four sides.
            radius = SHADOW_RADIUS - 2
            top = floor((widget.height() - bounds.height()) / 2 - half_outline - radius)
            bottom = ceil((widget.height() + bounds.height()) / 2 + half_outline + radius) - 1
            left = floor((widget.width() - bounds.width()) / 2 - half_outline - radius)
            right = ceil((widget.width() + bounds.width()) / 2 + half_outline + radius) - 1
            for row in (top, bottom):
                self.assertTrue(any(image.pixelColor(x, row).alpha() > 0
                                    for x in range(image.width())))
            for col in (left, right):
                self.assertTrue(any(image.pixelColor(col, y).alpha() > 0
                                    for y in range(image.height())))
            # The outermost occupied rows/columns must be centered.
            rows = [y for y in range(widget.height()) if any(
                image.pixelColor(x, y).alpha() > 0 for x in range(image.width()))]
            cols = [x for x in range(widget.width()) if any(
                image.pixelColor(x, y).alpha() > 0 for y in range(image.height()))]
            self.assertLessEqual(abs(rows[0] - (widget.height() - 1 - rows[-1])), 1)
            self.assertLessEqual(abs(cols[0] - (widget.width() - 1 - cols[-1])), 1)
            self.assertGreater(min(rows[0], widget.height() - 1 - rows[-1],
                                   cols[0], widget.width() - 1 - cols[-1]), 0)

    def test_large_size_fits_narrow_screen(self):
        from sch_timer.overlay import TimerOverlay
        widget = TimerOverlay("#75ECD4", 378, max_width=1056)
        self.addCleanup(widget.close)
        widget.set_text("999:59")
        self.assertLessEqual(widget.width(), 1056)
        self.assertLess(widget._font().pixelSize(), 378)
        widget.set_size(378, max_width=1900)
        self.assertEqual(widget._font().pixelSize(), 378)

    def test_controller_recalculates_from_full_screen_geometry(self):
        from PySide6.QtCore import QRect
        from sch_timer.app import Controller
        from sch_timer.settings import Preferences
        from sch_timer.timers import TimerManager
        from sch_timer.overlay import TimerOverlay

        class Screen:
            rect = QRect(0, 0, 1920, 1080)

            def geometry(self):
                return self.rect

            def availableGeometry(self):
                return self.rect.adjusted(0, 0, 0, -40)

        class App:
            screen = Screen()

            def primaryScreen(self):
                return self.screen

        controller = Controller.__new__(Controller)
        controller.app = App()
        controller.preferences = Preferences(individual_size=4, group_size=9)
        controller.manager = TimerManager()
        controller.windows = {}
        for group in (False, True):
            timer = controller.manager.start(5, group=group)
            widget = TimerOverlay(timer.color, 10)
            controller.windows[timer.id] = widget
            self.addCleanup(widget.close)
        controller._layout()
        self.assertEqual([w._font().pixelSize() for w in controller.windows.values()], [43, 97])
        controller.app.screen.rect = QRect(0, 0, 2560, 1440)
        controller._layout()
        self.assertEqual([w._font().pixelSize() for w in controller.windows.values()], [58, 130])
