"""Settings and custom duration dialogs."""
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFormLayout, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt, QTimer
from .settings import Preferences, MIN_SIZE, MAX_SIZE
from .timers import PRESETS
from .settings_style import base_font_pt, px, stylesheet


class SettingsDialog(QDialog):
    def __init__(self, preferences: Preferences, parent=None, *, test_sound=None, sound_status=None, sound_busy=None):
        super().__init__(parent)
        self.setWindowTitle("School Timer — Ρυθμίσεις")
        # A normal top-level window receives its own taskbar button.
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowTitleHint
                            | Qt.WindowType.WindowSystemMenuHint
                            | Qt.WindowType.WindowCloseButtonHint)
        self.setObjectName("settingsDialog")
        base_pt = base_font_pt(self.font().pointSizeF())
        scale = lambda value: px(value, base_pt)
        self.setStyleSheet(stylesheet(base_pt))
        self.setMinimumWidth(scale(490))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*(scale(14),) * 4)
        layout.setSpacing(scale(14))

        def card(title):
            frame = QFrame()
            frame.setObjectName("settingsCard")
            inner = QVBoxLayout(frame)
            inner.setContentsMargins(*(scale(13),) * 4)
            inner.setSpacing(scale(8))
            heading = QLabel(title)
            heading.setObjectName("cardTitle")
            inner.addWidget(heading)
            layout.addWidget(frame)
            return inner

        def form_in(inner):
            form = QFormLayout()
            form.setHorizontalSpacing(scale(12))
            form.setVerticalSpacing(scale(8))
            inner.addLayout(form)
            return form

        def muted(text, name="muted"):
            label = QLabel(text)
            label.setObjectName(name)
            return label

        def field_label(text):
            label = muted(text)
            label.setMinimumWidth(scale(88))
            return label

        quick = card("Γρήγορη Πρόσβαση")
        grid = QGridLayout()
        grid.setHorizontalSpacing(scale(7))
        grid.setVerticalSpacing(scale(5))
        quick.addLayout(grid)
        # Keep the label in the first grid row, centered on the checkboxes.
        minutes = muted("Λεπτά:")
        minutes.setObjectName("minutesLabel")
        grid.addWidget(minutes, 0, 0, Qt.AlignmentFlag.AlignVCenter)
        self._checks = {}
        for index, value in enumerate(PRESETS):
            check = QCheckBox(str(value))
            check.setChecked(value in preferences.presets)
            grid.addWidget(check, index // 6, 1 + index % 6, Qt.AlignmentFlag.AlignVCenter)
            self._checks[value] = check

        sizes = card("Μέγεθος χρονομέτρων")
        form = form_in(sizes)
        self._sizes = []
        for title, size in (
            ("Ατομικά:", preferences.individual_size),
            ("Ομαδικό:", preferences.group_size),
        ):
            controls = QWidget()
            size_row = QHBoxLayout(controls)
            size_row.setContentsMargins(0, 0, 0, 0)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(MIN_SIZE, MAX_SIZE)
            slider.setValue(size)
            label = QLabel(f"{slider.value()}%")
            label.setMinimumWidth(scale(38))
            label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            slider.valueChanged.connect(lambda value, label=label: label.setText(f"{value}%"))
            size_row.addWidget(slider)
            size_row.addWidget(label)
            form.addRow(field_label(title), controls)
            self._sizes.append(slider)
        hint = muted("Ποσοστό της μικρής πλευράς της οθόνης", "hint")
        hint.setWordWrap(True)
        sizes.addWidget(hint)
        appearance = card("Εμφάνιση")
        appearance_form = form_in(appearance)
        opacity_controls = QWidget()
        opacity_row = QHBoxLayout(opacity_controls)
        opacity_row.setContentsMargins(0, 0, 0, 0)
        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(25, 100)
        self.opacity.setValue(preferences.opacity)
        opacity_label = QLabel(f"{self.opacity.value()}%")
        opacity_label.setMinimumWidth(scale(38))
        opacity_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.opacity.valueChanged.connect(
            lambda value: opacity_label.setText(f"{value}%"))
        opacity_row.addWidget(self.opacity)
        opacity_row.addWidget(opacity_label)
        appearance_form.addRow(field_label("Αδιαφάνεια:"), opacity_controls)

        audio_layout = card("Ήχος")
        volume_form = form_in(audio_layout)
        volume_controls = QWidget()
        volume_row = QHBoxLayout(volume_controls)
        volume_row.setContentsMargins(0, 0, 0, 0)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(preferences.volume)
        volume_label = QLabel(f"{self.volume.value()}%")
        volume_label.setMinimumWidth(scale(38))
        volume_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.volume.valueChanged.connect(
            lambda value: volume_label.setText(f"{value}%"))
        volume_row.addWidget(self.volume)
        volume_row.addWidget(volume_label)
        volume_form.addRow(field_label("Ένταση:"), volume_controls)
        button = QPushButton("Δοκιμή ήχου")
        button.setObjectName("secondaryAction")
        button.setEnabled(test_sound is not None)
        status = muted("", "hint")
        status.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        status.setWordWrap(True)

        def play_test():
            started = test_sound(self.volume.value())
            if sound_busy is not None and sound_busy():
                button.setEnabled(False)
            status.setText(sound_status() if sound_status is not None else
                           ("Δοκιμή ήχου WAV." if started else
                            "Το WAV δεν ξεκίνησε. Δοκιμή ήχου συστήματος."))

        if sound_status is not None:
            status_timer = QTimer(self)
            status_timer.setInterval(150)
            def refresh_status():
                status.setText(sound_status())
                if sound_busy is not None:
                    button.setEnabled(test_sound is not None and not sound_busy())
            status_timer.timeout.connect(refresh_status)
            status_timer.start()
        button.clicked.connect(play_test)
        audio_layout.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)
        audio_layout.addWidget(status)

        footer = QHBoxLayout()
        footer.setSpacing(scale(8))
        footer.addStretch()
        save = QPushButton("Αποθήκευση")
        save.setObjectName("primaryAction")
        save.setDefault(True)
        save.clicked.connect(self.accept)
        cancel = QPushButton("Άκυρο")
        cancel.setObjectName("secondaryAction")
        cancel.clicked.connect(self.reject)
        footer.addWidget(save)
        footer.addWidget(cancel)
        layout.addLayout(footer)

    def preferences(self):
        i_size, g_size = self._sizes
        return Preferences(
            tuple(value for value, check in self._checks.items() if check.isChecked()),
            i_size.value(), g_size.value(), self.opacity.value(), self.volume.value(),
        )
