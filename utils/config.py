"""
utils/config.py
---------------
Centralized configuration for NetScan.

All default values (timeouts, thread counts, file paths, UI limits)
live here. Never hardcode these values in individual modules.
Import the CONFIG singleton:

    from utils.config import CONFIG
    timeout = CONFIG.default_timeout
"""

import os
from dataclasses import dataclass, field


@dataclass
class AppConfig:
    # ── Scanning defaults ───────────────────────────────────────────────────
    default_timeout: float = 1.0          # Socket connect timeout (seconds)
    default_threads: int = 150            # Default worker thread count
    min_threads: int = 10
    max_threads: int = 500
    banner_timeout: float = 1.5           # Separate timeout for banner reads
    banner_read_bytes: int = 1024         # Max bytes to read from a banner

    # ── Queue / polling ─────────────────────────────────────────────────────
    gui_poll_interval_ms: int = 80        # How often GUI polls the result queue
    gui_batch_size: int = 100             # Max results processed per GUI poll tick
    stats_tick_ms: int = 500             # How often stats/speed labels refresh

    # ── Speed calculation ───────────────────────────────────────────────────
    speed_window_seconds: float = 2.0    # Sliding window for rolling speed avg

    # ── File paths ──────────────────────────────────────────────────────────
    history_file: str = field(
        default_factory=lambda: os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "scan_history.json",
        )
    )

    # ── UI limits ───────────────────────────────────────────────────────────
    max_results_displayed: int = 10_000  # Hard cap on Treeview rows
    window_min_width: int = 960
    window_min_height: int = 720
    window_default_geometry: str = "1100x780"

    # ── Port range limits ───────────────────────────────────────────────────
    port_min: int = 1
    port_max: int = 65535


# Application-wide singleton — import and use everywhere
CONFIG = AppConfig()
