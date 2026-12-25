import time
from typing import Callable


class ClickStreak:
    def __init__(self, needed: int, gap: float = 2.0, clock: Callable[[], float] = time.monotonic) -> None:
        self.needed = needed
        self.gap = gap
        self.clock = clock
        self.count = 0
        self.last = 0.0

    def hit(self) -> bool:
        now = self.clock()
        if self.count and now - self.last > self.gap:
            self.count = 0
        self.count += 1
        self.last = now
        if self.count >= self.needed:
            self.count = 0
            return True
        return False

    def reset(self) -> None:
        self.count = 0
