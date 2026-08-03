"""
scanner/stats.py
----------------
ScanStatsEngine — real-time metrics calculator.

Why this exists:
  Speed, ETA, and rolling averages are non-trivial calculations.
  Without a dedicated module, these calculations end up inline inside
  GUI widget methods, making them hard to test and easy to get wrong.

  ScanStatsEngine receives ScanResult objects via update() and
  keeps all metrics up to date.  The GUI reads these properties to
  refresh its labels.

Usage:
    stats = ScanStatsEngine(total_ports=1024)
    stats.start()

    # called each time a result arrives:
    stats.update(result)

    # called from GUI tick (every 500ms):
    print(stats.speed_per_sec)
    print(stats.eta_seconds)
    print(stats.elapsed_seconds)
"""

import time
from collections import deque
from typing import Deque, Tuple

from scanner.engine import ScanResult
from utils.config import CONFIG


class ScanStatsEngine:
    """
    Computes and stores real-time scanning statistics.

    Properties (all safe to read from the GUI main thread):
        open_count      – Ports found open so far
        closed_count    – Ports found closed so far
        filtered_count  – Ports that timed out (filtered) so far
        scanned_count   – Total ports processed so far
        total_ports     – Total ports in this scan
        progress_pct    – Completion percentage (0.0 – 100.0)
        speed_per_sec   – Rolling average of ports/sec over the last N seconds
        eta_seconds     – Estimated seconds remaining
        elapsed_seconds – Seconds since scan started
    """

    def __init__(self, total_ports: int):
        self.total_ports = total_ports

        self.open_count: int = 0
        self.closed_count: int = 0
        self.filtered_count: int = 0
        self.scanned_count: int = 0

        self._start_time: float = 0.0

        # Sliding window: deque of (timestamp, cumulative_count) pairs
        # Used to compute rolling speed without distortion from slow starts
        window_size = int(CONFIG.speed_window_seconds * 20)  # ~20 samples/sec
        self._window: Deque[Tuple[float, int]] = deque(maxlen=window_size)

    def start(self) -> None:
        """Record start time and reset all counters."""
        self._start_time = time.time()
        self.open_count = 0
        self.closed_count = 0
        self.filtered_count = 0
        self.scanned_count = 0
        self._window.clear()

    def update(self, result: ScanResult) -> None:
        """
        Process one ScanResult.
        This method is called by the GUI poll loop on the main thread,
        so no locking is needed here.
        """
        self.scanned_count += 1

        if result.state == "open":
            self.open_count += 1
        elif result.state == "closed":
            self.closed_count += 1
        else:
            self.filtered_count += 1

        # Add a sample to the rolling window
        self._window.append((time.time(), self.scanned_count))

    # ── Computed properties ───────────────────────────────────────────────────

    @property
    def elapsed_seconds(self) -> float:
        if self._start_time == 0:
            return 0.0
        return time.time() - self._start_time

    @property
    def progress_pct(self) -> float:
        if self.total_ports == 0:
            return 0.0
        return min(100.0, self.scanned_count / self.total_ports * 100)

    @property
    def speed_per_sec(self) -> float:
        """
        Rolling average speed over the last CONFIG.speed_window_seconds.

        Uses the oldest and newest sample in the sliding window to
        compute ports/sec without penalising the warmup period.
        """
        if len(self._window) < 2:
            # Not enough data yet — use overall average
            elapsed = self.elapsed_seconds
            return self.scanned_count / elapsed if elapsed > 0 else 0.0

        oldest_ts, oldest_count = self._window[0]
        newest_ts, newest_count = self._window[-1]
        dt = newest_ts - oldest_ts
        if dt <= 0:
            return 0.0
        return (newest_count - oldest_count) / dt

    @property
    def eta_seconds(self) -> float:
        speed = self.speed_per_sec
        if speed <= 0:
            return 0.0
        remaining = self.total_ports - self.scanned_count
        return remaining / speed

    @staticmethod
    def format_time(seconds: float) -> str:
        """Format seconds into MM:SS or HH:MM:SS string."""
        seconds = max(0, int(seconds))
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"

    @staticmethod
    def format_speed(speed: float) -> str:
        """Format a ports/sec speed value into a readable string."""
        if speed >= 1000:
            return f"{speed / 1000:.1f}k/s"
        return f"{speed:.0f}/s"
