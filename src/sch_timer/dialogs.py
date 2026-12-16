"""Settings and custom duration dialogs."""
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox,
    QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt
from .settings import Preferences
from .timers import PRESETS


class SettingsDialog(QDialog):
    def __init__(self, preferences: Preferences, parent=None):
        super().__init__(parent)
        self.setWindowTitle("School Timer — Ρυθμίσεις")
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
        buttons = QDialogButtonBox()
        buttons.addButton("Αποθήκευση", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton("Άκυρο", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def preferences(self):
        (individual, i_size), (group, g_size) = self._controls
        return Preferences(
            tuple(value for value, check in individual.items() if check.isChecked()),
            tuple(value for value, check in group.items() if check.isChecked()),
            i_size.value(), g_size.value(),
        )
