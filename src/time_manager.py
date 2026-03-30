"""In-game calendar: year, month, age, speed control."""

from enum import IntEnum
from investment_data import Age, AGE_NAMES


class Speed(IntEnum):
    PAUSED = 0
    X1     = 1
    X2     = 2
    X5     = 3
    X20    = 4


SPEED_LABELS = {
    Speed.PAUSED: "||",
    Speed.X1:     "1x",
    Speed.X2:     "2x",
    Speed.X5:     "5x",
    Speed.X20:    "20x",
}

# Base: 1 real minute per game-year at 1x  →  60s/yr ÷ 12 = 5s/month
SECONDS_PER_MONTH = {
    Speed.PAUSED: 0.0,
    Speed.X1:     5.0,
    Speed.X2:     2.5,
    Speed.X5:     1.0,
    Speed.X20:    0.25,
}

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]

AGE_THRESHOLDS = [
    (1783, Age.INDUSTRIAL),
    (1900, Age.CORPORATE),
    (1980, Age.DIGITAL),
]

START_YEAR = 1700
WIN_YEAR   = 2026
WIN_MONTH  = 1


class TimeManager:
    def __init__(self):
        self.reset()

    def reset(self):
        self.year = START_YEAR
        self.month = 1
        self.current_age = Age.COLONIAL
        self.speed = Speed.X1
        self._accumulator = 0.0

    def update(self, dt: float) -> list[str]:
        """Advance time. Returns list of events emitted this frame."""
        events = []
        interval = SECONDS_PER_MONTH[self.speed]
        if interval <= 0:
            return events

        self._accumulator += dt
        while self._accumulator >= interval:
            self._accumulator -= interval
            self.month += 1
            events.append("month_advanced")

            if self.month > 12:
                self.month = 1
                self.year += 1
                events.append("year_advanced")

                # Age transition check
                target_age = Age.COLONIAL
                for threshold_year, age in AGE_THRESHOLDS:
                    if self.year >= threshold_year:
                        target_age = age
                if target_age != self.current_age:
                    self.current_age = target_age
                    events.append("age_transitioned")

        return events

    @property
    def is_win_date(self) -> bool:
        return self.year >= WIN_YEAR and self.month == WIN_MONTH

    def get_date_string(self) -> str:
        return f"{MONTH_NAMES[self.month - 1]} {self.year}"

    def get_age_name(self) -> str:
        return AGE_NAMES[self.current_age]
