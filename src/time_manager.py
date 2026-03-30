"""In-game calendar: year, age, speed control."""

from enum import IntEnum
from investment_data import Age, AGE_NAMES


class Speed(IntEnum):
    PAUSED = 0
    SLOW = 1
    NORMAL = 2
    FAST = 3


SPEED_LABELS = {
    Speed.PAUSED: "||",
    Speed.SLOW: ">",
    Speed.NORMAL: ">>",
    Speed.FAST: ">>>",
}

SECONDS_PER_YEAR = {
    Speed.PAUSED: 0.0,
    Speed.SLOW: 3.0,
    Speed.NORMAL: 1.0,
    Speed.FAST: 0.25,
}

AGE_THRESHOLDS = [
    (1783, Age.INDUSTRIAL),
    (1900, Age.CORPORATE),
    (1980, Age.DIGITAL),
]

START_YEAR = 1700


class TimeManager:
    def __init__(self):
        self.reset()

    def reset(self):
        self.year = START_YEAR
        self.current_age = Age.COLONIAL
        self.speed = Speed.NORMAL
        self._accumulator = 0.0

    def update(self, dt: float) -> list[str]:
        """Advance time. Returns list of events: 'year_advanced', 'age_transitioned'."""
        events = []
        interval = SECONDS_PER_YEAR[self.speed]
        if interval <= 0:
            return events

        self._accumulator += dt
        while self._accumulator >= interval:
            self._accumulator -= interval
            self.year += 1
            events.append("year_advanced")

            # Check age transition
            target_age = Age.COLONIAL
            for threshold_year, age in AGE_THRESHOLDS:
                if self.year >= threshold_year:
                    target_age = age
            if target_age != self.current_age:
                self.current_age = target_age
                events.append("age_transitioned")

        return events

    def get_age_name(self) -> str:
        return AGE_NAMES[self.current_age]
