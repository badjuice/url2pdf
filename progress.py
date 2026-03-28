import math
import sys
import time
from typing import Optional


def format_duration(seconds: float) -> str:
    minutes = int(seconds // 60)
    seconds = int(seconds % 60)
    return f"{minutes:02d}:{seconds:02d}"


class ProgressDisplay:
    def __init__(self, total: int, bar_width: int = 30):
        self.total = max(total, 1)
        self.bar_width = bar_width
        self.start_time = time.perf_counter()
        self.total_bytes = 0
        self.last_length = 0

    def update(
        self,
        completed: int,
        downloaded_bytes: int = 0,
        elapsed_seconds: Optional[float] = None,
    ) -> None:
        self.total_bytes += downloaded_bytes
        now = time.perf_counter()
        running = now - self.start_time if elapsed_seconds is None else elapsed_seconds
        running = max(running, 0.001)
        completed = min(max(completed, 0), self.total)

        percent = int((completed / self.total) * 100)
        filled = int(self.bar_width * percent / 100)
        remainder = self.bar_width - filled
        bar = f"{'=' * filled}{'>' if filled < self.bar_width else ''}{'-' * (remainder - (1 if filled < self.bar_width else 0))}"

        speed = self.total_bytes / running / 1024
        message = (
            f"[{bar}] {completed}/{self.total} {percent:3d}% "
            f"{speed:5.1f}kb/s {format_duration(running)}"
        )

        sys.stdout.write("\r" + message.ljust(self.last_length))
        sys.stdout.flush()
        self.last_length = max(self.last_length, len(message))

    def done(self) -> None:
        sys.stdout.write("\n")
        sys.stdout.flush()
