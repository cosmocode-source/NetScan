"""
scanner/session.py
------------------
ScanSession — the state container for a single scan run.

Why this exists:
  A scan involves many pieces of state: the target, the port list, the
  accumulated results, start/end timestamps, and completion status.

  Without ScanSession, all of this would live scattered across app.py
  and the various GUI widgets.  ScanSession gives it all one clean home.

  It also makes saving history and reloading past scans trivial — just
  serialise/deserialise the session object.

Usage:
    session = ScanSession(host="192.168.1.1", ip="192.168.1.1", ports=[...])
    session.start()
    session.add_result(result)   # called from the engine callback
    session.finish()
    print(session.duration_seconds)
    print(session.open_count)
"""

import time
from dataclasses import dataclass, field
from typing import List, Optional

from scanner.engine import ScanResult


@dataclass
class ScanSession:
    """
    Holds all state for one complete scan run.

    Fields:
        host          – The original user-supplied target (hostname or IP)
        ip            – Resolved IPv4 address
        ports         – Full list of ports that were / will be scanned
        results       – List of ScanResult objects accumulated during the scan
        start_time    – Unix timestamp when scan started (set by start())
        end_time      – Unix timestamp when scan ended (set by finish())
        cancelled     – True if the user stopped the scan early
    """
    host: str
    ip: str
    ports: List[int]

    results: List[ScanResult] = field(default_factory=list)
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    cancelled: bool = False

    def start(self) -> None:
        """Record the scan start time."""
        self.start_time = time.time()
        self.results.clear()
        self.cancelled = False

    def finish(self) -> None:
        """Record the scan end time."""
        self.end_time = time.time()

    def add_result(self, result: ScanResult) -> None:
        """Append one result (thread-safe only if caller holds a lock)."""
        self.results.append(result)

    # ── Computed properties ───────────────────────────────────────────────────

    @property
    def total_ports(self) -> int:
        return len(self.ports)

    @property
    def scanned_count(self) -> int:
        return len(self.results)

    @property
    def open_count(self) -> int:
        return sum(1 for r in self.results if r.state == "open")

    @property
    def closed_count(self) -> int:
        return sum(1 for r in self.results if r.state == "closed")

    @property
    def filtered_count(self) -> int:
        return sum(1 for r in self.results if r.state == "filtered")

    @property
    def open_results(self) -> List[ScanResult]:
        """Return only open port results, sorted by port number."""
        return sorted([r for r in self.results if r.state == "open"],
                      key=lambda r: r.port)

    @property
    def duration_seconds(self) -> float:
        """Elapsed time in seconds (live during scan, fixed after finish)."""
        if self.start_time is None:
            return 0.0
        end = self.end_time if self.end_time is not None else time.time()
        return end - self.start_time

    @property
    def is_complete(self) -> bool:
        return self.end_time is not None

    def to_history_dict(self) -> dict:
        """
        Serialise session metadata for scan_history.json.
        Stores only open ports to keep the history file small.
        """
        return {
            "host":         self.host,
            "ip":           self.ip,
            "port_range":   f"{min(self.ports)}–{max(self.ports)}" if self.ports else "—",
            "total_ports":  self.total_ports,
            "open_count":   self.open_count,
            "closed_count": self.closed_count,
            "filtered_count": self.filtered_count,
            "duration_s":   round(self.duration_seconds, 2),
            "cancelled":    self.cancelled,
            "open_ports":   [r.to_dict() for r in self.open_results],
        }
