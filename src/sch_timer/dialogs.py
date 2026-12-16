"""Settings and custom duration dialogs."""
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox,
    QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt, QTimer
from .settings import Preferences
from .timers import PRESETS


class SettingsDialog(QDialog):
    def __init__(self, preferences: Preferences, parent=None, *, test_sound=None, sound_status=None, output_choices=None, sound_busy=None):
        super().__init__(parent)
        self.setWindowTitle("School Timer — Ρυθμίσεις")
        # A normal top-level window receives its own taskbar button.
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowTitleHint
                            | Qt.WindowType.WindowSystemMenuHint
                            | Qt.WindowType.WindowCloseButtonHint)
        layout = QVBoxLayout(self)
        self._controls = []
        for title, chosen, size, low, high in (
            ("Ατομικά χρονόμετρα", preferences.individual_presets,
             preferences.individual_size, 20, 72),
            ("Ομαδικά χρονόμετρα", preferences.group_presets,
             preferences.group_size, 48, 180),
        ):
            group = QGroupBox(title)
            form = QFormLayout(group)
            choices = QWidget()
            row = QHBoxLayout(choices)
            row.setContentsMargins(0, 0, 0, 0)
            checks = {}
            for value in PRESETS:
                check = QCheckBox(str(value))
                check.setChecked(value in chosen)
                row.addWidget(check)
                checks[value] = check
            form.addRow("Λεπτά:", choices)
            controls = QWidget()
            size_row = QHBoxLayout(controls)
            size_row.setContentsMargins(0, 0, 0, 0)
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(low, high)
            slider.setValue(size)
            label = QLabel(str(size))
            slider.valueChanged.connect(lambda value, label=label: label.setText(str(value)))
            size_row.addWidget(slider)
            size_row.addWidget(label)
            form.addRow("Μέγεθος:", controls)
            layout.addWidget(group)
            self._controls.append((checks, slider))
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
        self.output_device = preferences.output_device
        self.output_combo = None
        if output_choices is not None:
            audio_layout.addWidget(QLabel("Συσκευή εξόδου:"))
            self.output_combo = QComboBox()
            self.output_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            self.output_combo.setMinimumContentsLength(32)
            self.output_combo.addItem("Προεπιλογή Windows (WASAPI)", "")
            for key, name in output_choices:
                self.output_combo.addItem(name, key)
            if preferences.output_device:
                index = self.output_combo.findData(preferences.output_device)
                if index < 0:
                    self.output_combo.addItem("Μη διαθέσιμη αποθηκευμένη συσκευή",
                                              preferences.output_device)
                    index = self.output_combo.count() - 1
                self.output_combo.setCurrentIndex(index)
            audio_layout.addWidget(self.output_combo)
        button = QPushButton("Δοκιμή ήχου")
        button.setEnabled(test_sound is not None)
        status = QLabel()
        status.setWordWrap(True)

        def play_test():
            started = test_sound(self.selected_output())
            if sound_busy is not None and sound_busy():
                button.setEnabled(False)
            status.setText("Δοκιμή ήχου WAV." if started else
                           "Το WAV δεν ξεκίνησε. Δοκιμή ήχου συστήματος.")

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

    def selected_output(self):
        if self.output_combo is not None:
            return self.output_combo.currentData() or ''
        return self.output_device

    def preferences(self):
        (individual, i_size), (group, g_size) = self._controls
        return Preferences(
            tuple(value for value, check in individual.items() if check.isChecked()),
            tuple(value for value, check in group.items() if check.isChecked()),
            i_size.value(), g_size.value(), self.opacity.value(), self.selected_output(),
        )
