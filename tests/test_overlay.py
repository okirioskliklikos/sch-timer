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

    def test_sound_test_button_and_status_are_centered(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QLabel, QPushButton
        from sch_timer.dialogs import SettingsDialog
        from sch_timer.settings import Preferences
        message = "Αναπαραγωγή WAV ολοκληρώθηκε — 40%."
        dialog = SettingsDialog(Preferences(), test_sound=lambda volume: True,
                                sound_status=lambda: message)
        self.addCleanup(dialog.close)
        dialog.show()
        self.app.processEvents()
        button = next(b for b in dialog.findChildren(QPushButton)
                      if b.text() == "Δοκιμή ήχου")
        button.click()
        self.app.processEvents()
        status = next(label for label in dialog.findChildren(QLabel)
                      if label.text() == message)
        self.assertTrue(status.alignment() & Qt.AlignmentFlag.AlignHCenter)
        self.assertLessEqual(abs(button.geometry().center().x() - status.geometry().center().x()), 1)
        self.assertLess(button.geometry().bottom(), status.geometry().top())

    def test_shared_presets_and_independent_percentage_sliders(self):
        from PySide6.QtWidgets import QCheckBox, QLabel
        from sch_timer.dialogs import SettingsDialog
        from sch_timer.settings import Preferences
        from sch_timer.timers import PRESETS
        dialog = SettingsDialog(Preferences(presets=(2, 5)))
        self.addCleanup(dialog.close)
        checks = dialog.findChildren(QCheckBox)
        self.assertEqual(tuple(int(c.text()) for c in checks), PRESETS)
        self.assertEqual([int(c.text()) for c in checks if c.isChecked()], [2, 5])
        for c in checks:
            if c.text() in ("7", "8", "20", "30"):
                c.setChecked(True)
        individual, group = dialog._sizes
        for slider in (individual, group):
            self.assertEqual((slider.minimum(), slider.maximum()), (2, 35))
        individual.setValue(2)
        group.setValue(35)
        self.assertEqual(dialog.preferences().presets, (2, 5, 7, 8, 20, 30))
        self.assertEqual(dialog.preferences().individual_size, 2)
        self.assertEqual(dialog.preferences().group_size, 35)
        labels = [label.text() for label in dialog.findChildren(QLabel)]
        self.assertIn("2%", labels)
        self.assertIn("35%", labels)

    def test_settings_style_and_first_row_alignment(self):
        from PySide6.QtWidgets import QFrame, QLabel, QPushButton
        from sch_timer.dialogs import SettingsDialog
        from sch_timer.settings import Preferences
        from sch_timer.settings_style import CHECK_ICON, WINDOW_BG, PRIMARY
        dialog = SettingsDialog(Preferences())
        self.addCleanup(dialog.close)
        dialog.show()
        self.app.processEvents()
        minutes = dialog.findChild(QLabel, "minutesLabel")
        for value in (1, 2, 3, 4, 5, 7):
            self.assertLessEqual(abs(minutes.geometry().center().y()
                                     - dialog._checks[value].geometry().center().y()), 1)
        self.assertLess(minutes.geometry().center().y(), dialog._checks[8].geometry().center().y())
        self.assertEqual(len(dialog.findChildren(QFrame, "settingsCard")), 4)
        self.assertIn(WINDOW_BG, dialog.styleSheet())
        self.assertIn(PRIMARY, dialog.styleSheet())
        self.assertTrue(CHECK_ICON.is_file())
        save = dialog.findChild(QPushButton, "primaryAction")
        cancel = next(b for b in dialog.findChildren(QPushButton) if b.text() == "Άκυρο")
        self.assertLess(save.geometry().center().x(), cancel.geometry().center().x())
        cancel.click()
        self.assertEqual(dialog.result(), dialog.DialogCode.Rejected)

    def test_both_menus_use_shared_presets(self):
        from PySide6.QtWidgets import QMenu
        from sch_timer.app import Controller
        from sch_timer.settings import Preferences
        from sch_timer.timers import TimerManager
        controller = Controller.__new__(Controller)
        controller.preferences = Preferences(presets=(2, 7, 8, 20, 30))
        controller.manager = TimerManager()
        controller.actions = {}
        controller.individual_menu = QMenu()
        controller.group_menu = QMenu()
        for group, menu in ((False, controller.individual_menu), (True, controller.group_menu)):
            controller._build_menu(group)
            self.assertEqual([a.text() for a in menu.actions() if not a.isSeparator()],
                             ["2 λεπτά", "7 λεπτά", "8 λεπτά", "20 λεπτά", "30 λεπτά", "Προσαρμογή…"])

    def test_centered_shadow_and_padding_at_large_size(self):
        from math import floor, ceil
        from sch_timer.overlay import TimerOverlay, SHADOW_RADIUS
        self.assertEqual(SHADOW_RADIUS, 3)
        for size in (22, 378, 756):
            widget = TimerOverlay("#75ECD4", size, 100)
            self.addCleanup(widget.close)
            widget.set_text("88:88")
            image = widget.grab().toImage()
            bounds = widget._text_path().boundingRect()
            half_outline = widget._outline_width() / 2
            # Verify visible shadow outside the outline on all four sides.
            radius = SHADOW_RADIUS - 1
            top = floor(bounds.top() - half_outline - radius)
            bottom = ceil(bounds.bottom() + half_outline + radius) - 1
            left = floor(bounds.left() - half_outline - radius)
            right = ceil(bounds.right() + half_outline + radius) - 1
            for row in (top, bottom):
                self.assertTrue(any(image.pixelColor(x, row).alpha() > 0
                                    for x in range(image.width())))
            for col in (left, right):
                self.assertTrue(any(image.pixelColor(col, y).alpha() > 0
                                    for y in range(image.height())))
            rows = [y for y in range(widget.height()) if any(
                image.pixelColor(x, y).alpha() > 0 for x in range(image.width()))]
            cols = [x for x in range(widget.width()) if any(
                image.pixelColor(x, y).alpha() > 0 for y in range(image.height()))]
            for extent, expected in ((rows[0], bounds.top() - half_outline - SHADOW_RADIUS),
                                     (rows[-1] + 1, bounds.bottom() + half_outline + SHADOW_RADIUS),
                                     (cols[0], bounds.left() - half_outline - SHADOW_RADIUS),
                                     (cols[-1] + 1, bounds.right() + half_outline + SHADOW_RADIUS)):
                self.assertAlmostEqual(extent, expected, delta=1.5)
            self.assertGreater(min(rows[0], widget.height() - 1 - rows[-1],
                                   cols[0], widget.width() - 1 - cols[-1]), 0)

    def test_unchanged_digits_stay_pixel_identical_during_countdown(self):
        from PySide6.QtCore import QRect
        from sch_timer.overlay import TimerOverlay
        for size in (43, 96, 378):
            widget = TimerOverlay("#75ECD4", size, 100)
            self.addCleanup(widget.close)
            widget.set_text("12:31")
            widget.move(53, 87)
            geometry = widget.geometry()
            origin = widget._text_origin
            # Compare the entire unchanged left-hand part including the
            # colon (far enough from the final changing digit).
            crop = QRect(0, 0, int(origin.x() + 2 * widget._digit_advance
                                   + widget._colon_advance / 2), widget.height())
            expected = widget.grab().toImage().copy(crop)
            for seconds in range(39, 29, -1):
                widget.set_text(f"12:{seconds}")
                self.assertEqual(widget.geometry(), geometry)
                self.assertEqual(widget._text_origin, origin)
                self.assertEqual(widget.grab().toImage().copy(crop), expected)

    def test_proportional_font_fallback_keeps_digit_cells_fixed(self):
        from PySide6.QtCore import QRect
        from PySide6.QtGui import QFont
        from sch_timer.overlay import TimerOverlay

        class ProportionalOverlay(TimerOverlay):
            def _font(self):
                font = QFont("DejaVu Sans")
                font.setPixelSize(self._font_size)
                return font

        widget = ProportionalOverlay("#75ECD4", 96, 100)
        self.addCleanup(widget.close)
        widget.set_text("12:31")
        origin = widget._text_origin
        crop = QRect(0, 0, int(origin.x() + 2 * widget._digit_advance
                               + widget._colon_advance / 2), widget.height())
        expected = widget.grab().toImage().copy(crop)
        for seconds in range(39, 29, -1):
            widget.set_text(f"12:{seconds}")
            self.assertEqual(widget.grab().toImage().copy(crop), expected)

    def test_long_countdown_keeps_frame_when_minutes_lose_a_digit(self):
        from sch_timer.overlay import TimerOverlay
        widget = TimerOverlay("#75ECD4", 96, 100)
        self.addCleanup(widget.close)
        widget.set_text("100:00")
        geometry = widget.geometry()
        origin = widget._text_origin
        widget.set_text("99:59")
        self.assertEqual(widget.geometry(), geometry)
        self.assertEqual(widget._text_origin, origin)
        self.assertEqual(widget._slots, 6)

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
