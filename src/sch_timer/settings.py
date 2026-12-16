"""Validation for persistent settings, without GUI dependencies."""
from dataclasses import dataclass
from .timers import PRESETS

INDIVIDUAL_SIZE = 43
GROUP_SIZE = 96
DEFAULT_OPACITY = 75
DEFAULT_VOLUME = 35


def parse_presets(value) -> tuple[int, ...]:
    if value is None:
        return PRESETS
    if isinstance(value, str):
        if not value.strip():
            return ()
        value = value.split(",")
    if not isinstance(value, (tuple, list)):
        return PRESETS
    try:
        selected = {int(item) for item in value}
    except (ValueError, TypeError):
        return PRESETS
    return tuple(value for value in PRESETS if value in selected)


def parse_size(value, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(value)))
    except (ValueError, TypeError):
        return default


@dataclass(frozen=True)
class Preferences:
    individual_presets: tuple[int, ...] = PRESETS
    group_presets: tuple[int, ...] = PRESETS
    individual_size: int = INDIVIDUAL_SIZE
    group_size: int = GROUP_SIZE
    opacity: int = DEFAULT_OPACITY
    volume: int = DEFAULT_VOLUME

    @classmethod
    def load(cls, settings):
        return cls(
            parse_presets(settings.value("individual/presets")),
            parse_presets(settings.value("group/presets")),
            parse_size(settings.value("individual/size"), INDIVIDUAL_SIZE, 20, 72),
            parse_size(settings.value("group/size"), GROUP_SIZE, 48, 180),
            parse_size(settings.value("overlay/opacity"), DEFAULT_OPACITY, 25, 100),
            parse_size(settings.value("sound/volume"), DEFAULT_VOLUME, 0, 100),
        )

    def save(self, settings):
        settings.setValue("individual/presets", ",".join(map(str, self.individual_presets)))
        settings.setValue("group/presets", ",".join(map(str, self.group_presets)))
        settings.setValue("individual/size", self.individual_size)
        settings.setValue("group/size", self.group_size)
        settings.setValue("overlay/opacity", self.opacity)
        settings.setValue("sound/volume", self.volume)
        settings.sync()
