"""Validation for persistent settings, without GUI dependencies."""
from dataclasses import dataclass
from .timers import PRESETS

MIN_SIZE = 2
MAX_SIZE = 35
INDIVIDUAL_SIZE = 4
GROUP_SIZE = 9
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


def size_pixels(percent: int, width: int, height: int) -> int:
    """Convert a size percentage into a Qt logical font pixel size."""
    return max(1, round(min(width, height) * percent / 100))


def _load_size(settings, kind, default, short_side):
    value = settings.value(f"{kind}/size_percent")
    if value is not None:
        return parse_size(value, default, MIN_SIZE, MAX_SIZE)
    legacy = settings.value(f"{kind}/size")
    try:
        percent = round(int(legacy) * 100 / max(1, short_side))
    except (ValueError, TypeError):
        return default
    return parse_size(percent, default, MIN_SIZE, MAX_SIZE)


@dataclass(frozen=True)
class Preferences:
    presets: tuple[int, ...] = PRESETS
    individual_size: int = INDIVIDUAL_SIZE
    group_size: int = GROUP_SIZE
    opacity: int = DEFAULT_OPACITY
    volume: int = DEFAULT_VOLUME

    @classmethod
    def load(cls, settings, short_side: int = 1080):
        shared = settings.value("timers/presets")
        if shared is None:
            # Preserve durations enabled in either old menu, including empty lists.
            old = (settings.value("individual/presets"), settings.value("group/presets"))
            enabled = set().union(*(parse_presets(value) for value in old))
            presets = tuple(value for value in PRESETS if value in enabled)
        else:
            presets = parse_presets(shared)
        return cls(
            presets,
            _load_size(settings, "individual", INDIVIDUAL_SIZE, short_side),
            _load_size(settings, "group", GROUP_SIZE, short_side),
            parse_size(settings.value("overlay/opacity"), DEFAULT_OPACITY, 25, 100),
            parse_size(settings.value("sound/volume"), DEFAULT_VOLUME, 0, 100),
        )

    def save(self, settings):
        settings.setValue("timers/presets", ",".join(map(str, self.presets)))
        settings.setValue("individual/size_percent", self.individual_size)
        settings.setValue("group/size_percent", self.group_size)
        settings.setValue("overlay/opacity", self.opacity)
        settings.setValue("sound/volume", self.volume)
        settings.sync()
