"""Settings and custom duration dialogs."""
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt, QTimer
from .settings import Preferences, MIN_SIZE, MAX_SIZE
from .timers import PRESETS


class SettingsDialog(QDialog):
    def __init__(self, preferences: Preferences, parent=None, *, test_sound=None, sound_status=None, sound_busy=None):
        super().__init__(parent)
        self.setWindowTitle("School Timer — Ρυθμίσεις")
        # A normal top-level window receives its own taskbar button.
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowTitleHint
                            | Qt.WindowType.WindowSystemMenuHint
                            | Qt.WindowType.WindowCloseButtonHint)
        layout = QVBoxLayout(self)
        quick = QGroupBox("Γρήγορη Πρόσβαση")
        quick_form = QFormLayout(quick)
        choices = QWidget()
        grid = QGridLayout(choices)
        grid.setContentsMargins(0, 0, 0, 0)
        self._checks = {}
        for index, value in enumerate(PRESETS):
            check = QCheckBox(str(value))
            check.setChecked(value in preferences.presets)
            grid.addWidget(check, index // 6, index % 6)
            self._checks[value] = check
        quick_form.addRow("Λεπτά:", choices)
        layout.addWidget(quick)

        sizes = QGroupBox("Μέγεθος χρονομέτρων")
        form = QFormLayout(sizes)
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
            slider.valueChanged.connect(lambda value, label=label: label.setText(f"{value}%"))
            size_row.addWidget(slider)
            size_row.addWidget(label)
            form.addRow(title, controls)
            self._sizes.append(slider)
        form.addRow(QLabel("Ποσοστό της μικρής πλευράς της οθόνης"))
        layout.addWidget(sizes)
        appearance = QGroupBox("Εμφάνιση")
        appearance_form = QFormLayout(appearance)
        opacity_controls = QWidget()
        opacity_row = QHBoxLayout(opacity_controls)
        opacity_row.setContentsMargins(0, 0, 0, 0)
        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(25, 100)
        self.opacity.setValue(preferences.opacity)
        opacity_label = QLabel(f"{self.opacity.value()}%")
        self.opacity.valueChanged.connect(
            lambda value: opacity_label.setText(f"{value}%"))
        opacity_row.addWidget(self.opacity)
        opacity_row.addWidget(opacity_label)
        appearance_form.addRow("Αδιαφάνεια:", opacity_controls)
        layout.addWidget(appearance)

        audio = QGroupBox("Ήχος")
        audio_layout = QVBoxLayout(audio)
        volume_form = QFormLayout()
        volume_controls = QWidget()
        volume_row = QHBoxLayout(volume_controls)
        volume_row.setContentsMargins(0, 0, 0, 0)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(preferences.volume)
        volume_label = QLabel(f"{self.volume.value()}%")
        self.volume.valueChanged.connect(
            lambda value: volume_label.setText(f"{value}%"))
        volume_row.addWidget(self.volume)
        volume_row.addWidget(volume_label)
        volume_form.addRow("Ένταση:", volume_controls)
        audio_layout.addLayout(volume_form)
        button = QPushButton("Δοκιμή ήχου")
        button.setEnabled(test_sound is not None)
        status = QLabel()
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
        audio_layout.addWidget(button)
        audio_layout.addWidget(status)
        layout.addWidget(audio)
        buttons = QDialogButtonBox()
        buttons.addButton("Αποθήκευση", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton("Άκυρο", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def preferences(self):
        i_size, g_size = self._sizes
        return Preferences(
            tuple(value for value, check in self._checks.items() if check.isChecked()),
            i_size.value(), g_size.value(), self.opacity.value(), self.volume.value(),
        )
