"""Settings-dialog styling adapted from School Intercom's UI guide.

Keep it local to the dialog so the tray menus and transparent overlays
retain their existing platform-specific behavior.
"""
import math
import sys
from pathlib import Path

PRIMARY = "#1d5a99"
PRIMARY_DARK = "#164a80"
WINDOW_BG = "#f3f5f9"
CARD_BG = "#ffffff"
CARD_BORDER = "#dde3ec"
TEXT = "#1f2937"
TEXT_MUTED = "#5b6575"
CONTROL_BORDER = "#8a96a6"
CHECK_ICON = Path(__file__).parent / "assets" / "check.svg"


def base_font_pt(system_pt):
    return max(12.0, system_pt) * (0.9 if sys.platform == "win32" else 1.0)


def px(value, base_pt):
    return max(1, math.floor(value * base_pt / 9.75 + 0.5))


def stylesheet(base_pt):
    p = lambda n: px(n, base_pt)
    handle = p(14) // 2 * 2
    groove = max(2, p(4) // 2 * 2)
    return f"""
    QWidget {{
        color: {TEXT};
        font-size: {base_pt:.2f}pt;
    }}
    QDialog#settingsDialog {{ background: {WINDOW_BG}; }}
    QFrame#settingsCard {{
        background: {CARD_BG};
        border: 1px solid {CARD_BORDER};
        border-radius: {p(8)}px;
    }}
    QLabel#cardTitle {{
        font-weight: 600;
        font-size: {base_pt * 1.15:.2f}pt;
    }}
    QLabel#muted, QLabel#minutesLabel {{ color: {TEXT_MUTED}; }}
    QLabel#hint {{
        color: {TEXT_MUTED};
        font-size: {base_pt * 0.92:.2f}pt;
    }}
    QCheckBox {{ spacing: {p(9)}px; background: transparent; }}
    QCheckBox::indicator {{
        width: {p(14)}px;
        height: {p(14)}px;
        background: {CARD_BG};
        border: 1px solid {CONTROL_BORDER};
        border-radius: {p(3)}px;
    }}
    QCheckBox::indicator:checked {{
        background: {PRIMARY};
        border-color: {PRIMARY};
        image: url("{CHECK_ICON.as_posix()}");
    }}
    QSlider {{ min-height: {handle + 8}px; }}
    QSlider::groove:horizontal {{
        height: {groove}px;
        background: {CARD_BORDER};
        border-radius: {groove // 2}px;
    }}
    QSlider::sub-page:horizontal {{
        background: {PRIMARY};
        border-radius: {groove // 2}px;
    }}
    QSlider::handle:horizontal {{
        background: {CARD_BG};
        border: 2px solid {PRIMARY};
        width: {handle}px;
        height: {handle}px;
        margin: -{(handle + 4 - groove) // 2}px 0;
        border-radius: {(handle + 4) // 2}px;
    }}
    QPushButton#primaryAction, QPushButton#secondaryAction {{
        border-radius: {p(6)}px;
        padding: 0 {p(14)}px;
        min-height: {p(32) - 2}px;
    }}
    QPushButton#primaryAction {{
        background: {PRIMARY};
        border: 1px solid {PRIMARY};
        color: {CARD_BG};
        font-weight: 600;
    }}
    QPushButton#primaryAction:hover {{ background: {PRIMARY_DARK}; }}
    QPushButton#secondaryAction {{
        background: {CARD_BG};
        border: 1px solid {CONTROL_BORDER};
    }}
    QPushButton#secondaryAction:hover {{ background: {WINDOW_BG}; }}
    QPushButton:disabled {{
        background: {CARD_BG};
        border: 1px solid {CARD_BORDER};
        color: {TEXT_MUTED};
    }}
    QPushButton:focus, QCheckBox:focus {{ outline: 1px dotted {PRIMARY}; }}
    """
