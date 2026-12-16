"""System tray controller and desktop overlays."""
import sys
from pathlib import Path
from PySide6.QtCore import QPoint, QSettings, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QPalette
from PySide6.QtWidgets import (
    QApplication, QDialog, QInputDialog, QMenu, QMessageBox, QSystemTrayIcon,
)
from . import APP_NAME
from .dialogs import SettingsDialog
from .overlay import TimerOverlay
from .settings import Preferences
from .sound import SoundPlayer
from .windows_identity import set_windows_app_identity
from .theme import light_taskbar
from .timers import TimerManager, MAX_MINUTES, format_time

ASSETS = Path(__file__).parent / "assets"
MARGIN = 12
GAP = 3


class Controller:
    def __init__(self, app: QApplication):
        self.app = app
        self.manager = TimerManager()
        self.store = QSettings("School Timer", "School Timer")
        self.preferences = Preferences.load(self.store)
        self.windows: dict[int, TimerOverlay] = {}
        self.departing: set[TimerOverlay] = set()
        self.actions: dict[int, QAction] = {}
        self._geometry = None
        self._theme = None
        self.tray = QSystemTrayIcon(app)
        self.tray.setToolTip(APP_NAME)
        self.menu = QMenu()
        self.individual_menu = self.menu.addMenu("Προσθήκη ατομικού")
        self.group_menu = self.menu.addMenu("Προσθήκη ομαδικού")
        self.individual_menu.aboutToShow.connect(lambda: self._build_menu(False))
        self.group_menu.aboutToShow.connect(lambda: self._build_menu(True))
        self.menu.addSeparator()
        self.menu.addAction("Ρυθμίσεις", self._settings)
        self.menu.addSeparator()
        self.menu.addAction("Έξοδος", app.quit)
        self.tray.setContextMenu(self.menu)
        self._update_theme()
        self.tray.show()

        self.sound = SoundPlayer(ASSETS / "expire.wav")

        self.refresh = QTimer(app)
        self.refresh.setInterval(100)
        self.refresh.timeout.connect(self._tick)
        self.refresh.start()
        self.theme_timer = QTimer(app)
        self.theme_timer.setInterval(2000)
        self.theme_timer.timeout.connect(self._update_theme)
        self.theme_timer.start()
        app.aboutToQuit.connect(self._cleanup)

    def _update_theme(self):
        palette_light = self.app.palette().color(QPalette.ColorRole.Window).lightness() > 127
        light = light_taskbar(palette_light)
        if light != self._theme:
            self._theme = light
            icon = "tray-light.svg" if light else "tray-dark.svg"
            self.tray.setIcon(QIcon(str(ASSETS / icon)))

    def _build_menu(self, group: bool):
        menu = self.group_menu if group else self.individual_menu
        # Drop pointers to the actions owned by this submenu before clearing it.
        for key, action in list(self.actions.items()):
            if action.parent() is menu:
                self.actions.pop(key)
        menu.clear()
        presets = self.preferences.group_presets if group else self.preferences.individual_presets
        for minutes in presets:
            label = f"{minutes} " + ("λεπτό" if minutes == 1 else "λεπτά")
            menu.addAction(label, lambda checked=False, minutes=minutes: self._start(minutes, group))
        active = ([self.manager.group] if self.manager.group else []) if group else self.manager.individuals
        if active:
            if presets:
                menu.addSeparator()
            for timer in active:
                action = QAction(menu)
                action.setData(timer.id)
                action.setIcon(self._color_icon(timer.color))
                action.setText(self._active_label(timer))
                action.triggered.connect(lambda checked=False, timer_id=timer.id: self._remove(timer_id))
                menu.addAction(action)
                self.actions[timer.id] = action
        if presets or active:
            menu.addSeparator()
        menu.addAction("Προσαρμογή…", lambda checked=False: self._custom(group))

    @staticmethod
    def _color_icon(color):
        from PySide6.QtGui import QPixmap, QPainter
        from PySide6.QtCore import Qt
        pix = QPixmap(16, 16)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawEllipse(3, 3, 10, 10)
        painter.end()
        return QIcon(pix)

    def _active_label(self, timer):
        return f"{format_time(timer.remaining(self.manager.clock()))} — Αφαίρεση"

    def _custom(self, group):
        minutes, ok = QInputDialog.getInt(
            None, "Προσαρμογή χρόνου", "Διάρκεια σε λεπτά:",
            5, 1, MAX_MINUTES, 1,
        )
        if ok:
            self._start(minutes, group)

    def _start(self, minutes, group):
        if group and self.manager.group:
            self._remove(self.manager.group.id, animate=False)
        timer = self.manager.start(minutes, group=group)
        size = self.preferences.group_size if group else self.preferences.individual_size
        widget = TimerOverlay(timer.color, size, self.preferences.opacity)
        widget.set_text(format_time(timer.remaining(self.manager.clock())))
        self.windows[timer.id] = widget
        self._layout(new_id=timer.id)
        widget.show()

    def _remove(self, timer_id, animate=False):
        if not self.manager.remove(timer_id):
            return
        self._retire(timer_id, animate)
        self._layout(animate=True)

    def _retire(self, timer_id, animate=False):
        action = self.actions.pop(timer_id, None)
        if action is not None:
            action.setEnabled(False)
            action.setText("Ολοκληρώθηκε")
        widget = self.windows.pop(timer_id, None)
        if not widget:
            return
        if animate and self.app.primaryScreen():
            self.departing.add(widget)
            target = QPoint(self.app.primaryScreen().geometry().right() + 1, widget.y())

            def close():
                self.departing.discard(widget)
                widget.close()
                widget.deleteLater()

            widget.move_to(target, animate=True, finished=close)
        else:
            widget.close()
            widget.deleteLater()

    def _layout(self, animate=False, new_id=None):
        screen = self.app.primaryScreen()
        if screen is None:
            return
        rect = screen.availableGeometry()
        self._geometry = rect
        bottom = rect.y() + rect.height() - MARGIN
        for timer in reversed(self.manager.individuals):
            w = self.windows[timer.id]
            bottom -= w.height()
            pos = QPoint(rect.x() + rect.width() - MARGIN - w.width(), bottom)
            w.move_to(pos, animate and timer.id != new_id)
            bottom -= GAP
        if self.manager.group:
            w = self.windows[self.manager.group.id]
            w.move_to(QPoint(rect.x() + (rect.width() - w.width()) // 2, rect.y() + MARGIN))

    def _tick(self):
        if self.sound.poll_failed():
            self.app.beep()
        expired = self.manager.expire()
        if expired:
            # One subtle signal for timers that end on the same tick.
            self._play_sound()
            for timer in expired:
                self._retire(timer.id, animate=not timer.group)
            self._layout(animate=True)
        now = self.manager.clock()
        resized = False
        for timer in self.manager.active():
            w = self.windows[timer.id]
            width = w.width()
            w.set_text(format_time(timer.remaining(now)))
            resized = resized or w.width() != width
            action = self.actions.get(timer.id)
            if action is not None:
                action.setText(self._active_label(timer))
        screen = self.app.primaryScreen()
        if resized or (screen and screen.availableGeometry() != self._geometry):
            self._layout()

    def _play_sound(self, device_key=None):
        testing = device_key is not None
        started = self.sound.play(self.preferences.output_device if not testing else device_key,
                                  testing=testing)
        if not started:
            self.app.beep()
        return started

    def _settings(self):
        dialog = SettingsDialog(self.preferences, test_sound=self._play_sound,
                                sound_status=lambda: self.sound.status,
                                output_choices=self.sound.output_choices(),
                                sound_busy=self.sound.busy)
        dialog.setWindowIcon(QIcon(str(ASSETS / 'app.ico')))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.preferences = dialog.preferences()
            self.preferences.save(self.store)
            for timer in self.manager.active():
                size = self.preferences.group_size if timer.group else self.preferences.individual_size
                self.windows[timer.id].set_size(size)
                self.windows[timer.id].set_opacity(self.preferences.opacity)
            self._layout()

    def _cleanup(self):
        self.refresh.stop()
        self.theme_timer.stop()
        self.sound.close()
        for widget in [*self.windows.values(), *self.departing]:
            widget.close()
        self.tray.hide()


def main() -> int:
    set_windows_app_identity()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(str(ASSETS / "app.ico")))
    app.setQuitOnLastWindowClosed(False)
    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.warning(None, APP_NAME, "Δεν βρέθηκε διαθέσιμο system tray.")
        return 1
    controller = Controller(app)
    return app.exec()
