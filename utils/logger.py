"""
utils/logger.py
---------------
Scan history manager — persists a summary of each scan to a JSON file.

Why this exists:
  Users often want to refer back to previous scans.
  This module appends a compact summary after each scan completes
  and can load all past scans for the History tab.

Design decisions:
  - Only metadata and open ports are stored (not all 65k results).
  - Newest scans are returned first (reversed on load).
  - If the history file is corrupted, it resets gracefully.

Usage:
    from utils.logger import save_scan, load_history
    save_scan(session)
    history = load_history()   # list of dicts, newest first
"""

import json
import os
from datetime import datetime
from typing import List

from utils.config import CONFIG


def save_scan(session) -> None:
    """
    Append a scan session summary to the history file.

    'session' should be a ScanSession instance with a to_history_dict() method.
    Does nothing (silently) if writing fails.
    """
    record = session.to_history_dict()
    record["timestamp"] = datetime.now().isoformat()

    history = _load_raw()
    history.append(record)

    try:
        with open(CONFIG.history_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
    except OSError:
        pass  # Non-critical — never crash the app over a history write failure


def load_history() -> List[dict]:
    """
    Return all past scan summaries, newest first.

    Returns an empty list if the file doesn't exist or is corrupted.
    """
    return list(reversed(_load_raw()))


def clear_history() -> None:
    """Delete all scan history (called from a GUI menu action)."""
    try:
        if os.path.exists(CONFIG.history_file):
            os.remove(CONFIG.history_file)
    except OSError:
        pass


def _load_raw() -> List[dict]:
    """Internal: load the raw history list (oldest first) from disk."""
    if not os.path.exists(CONFIG.history_file):
        return []
    try:
        with open(CONFIG.history_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        return []
    except (json.JSONDecodeError, OSError):
        return []
