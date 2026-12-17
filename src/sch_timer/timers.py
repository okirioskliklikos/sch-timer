"""Countdown model, independent of Qt and wall-clock changes."""
from dataclasses import dataclass
from math import ceil
from random import choice
from time import monotonic
from typing import Callable

PRESETS = (1, 2, 3, 4, 5, 7, 8, 10, 15, 20, 30)
PALETTE = ("#75ECD4", "#FFB280", "#B4C9FF", "#E9ABFF", "#F6E477", "#9EE881")
GROUP_COLOR = "#FFDC65"
MAX_MINUTES = 999


def format_time(seconds: int) -> str:
    minutes, seconds = divmod(max(0, seconds), 60)
    return f"{minutes:02d}:{seconds:02d}"


@dataclass(frozen=True)
class Countdown:
    id: int
    group: bool
    deadline: float
    color: str

    def remaining(self, now: float) -> int:
        return max(0, ceil(self.deadline - now))


class TimerManager:
    def __init__(self, clock: Callable[[], float] = monotonic,
                 select_color: Callable = choice):
        self.clock = clock
        self.select_color = select_color
        self.individuals: list[Countdown] = []
        self.group: Countdown | None = None
        self._next_id = 1

    def start(self, minutes: int, *, group: bool = False) -> Countdown:
        if type(minutes) is not int or not 1 <= minutes <= MAX_MINUTES:
            raise ValueError(f"Minutes must be an integer from 1 to {MAX_MINUTES}")
        used = {timer.color for timer in self.individuals}
        colors = [color for color in PALETTE if color not in used]
        color = GROUP_COLOR if group else self.select_color(colors or PALETTE)
        timer = Countdown(self._next_id, group, self.clock() + minutes * 60, color)
        self._next_id += 1
        if group:
            self.group = timer
        else:
            # The newest timer appears above the existing bottom-anchored list.
            self.individuals.insert(0, timer)
        return timer

    def remove(self, timer_id: int) -> bool:
        if self.group is not None and self.group.id == timer_id:
            self.group = None
            return True
        for timer in self.individuals:
            if timer.id == timer_id:
                self.individuals.remove(timer)
                return True
        return False

    def active(self) -> list[Countdown]:
        return self.individuals + ([self.group] if self.group else [])

    def expire(self) -> list[Countdown]:
        now = self.clock()
        expired = [timer for timer in self.active() if timer.deadline <= now]
        for timer in expired:
            self.remove(timer.id)
        return expired
