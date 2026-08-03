"""
scanner/engine.py
-----------------
Core scanning engine — the heart of NetScan.

Architecture:
  - ScanResult  : Immutable data class for a single port outcome.
  - PortScanner : Manages a thread pool and a port work queue.

Thread model:
  1. PortScanner.start() fills a queue.Queue with port numbers.
  2. It spawns N worker threads (_worker).
  3. Each worker pulls ports from the queue and calls _scan_single().
  4. Completed ScanResult objects go into a result_queue.
  5. A caller (the GUI or CLI) reads from result_queue to get live results.
  6. The stop_event (threading.Event) lets the GUI cancel a running scan.

The callback pattern is OPTIONAL. The GUI uses result_queue polling instead.
"""

import queue
import socket
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from scanner.banner import grab_banner
from scanner.probes import probe_port, HttpProbeResult
from utils.config import CONFIG


# ── ScanResult ────────────────────────────────────────────────────────────────

@dataclass
class ScanResult:
    """
    Immutable record of a single port scan outcome.

    Fields:
        port          – TCP port number (1–65535)
        ip            – Target IP address string
        state         – "open", "closed", or "filtered"
        service       – Service name from the OS database (e.g. "http", "ssh")
        banner        – Raw banner text read from the port, or ""
        scan_time_ms  – Time taken to probe this port, in milliseconds
        http_probe    – HttpProbeResult if an HTTP probe was run, else None
    """
    port: int
    ip: str
    state: str           # "open" | "closed" | "filtered"
    service: str = ""
    banner: str = ""
    scan_time_ms: float = 0.0
    http_probe: Optional[object] = None   # HttpProbeResult | None

    @property
    def is_open(self) -> bool:
        return self.state == "open"

    def to_dict(self) -> dict:
        """Serialise to a plain dict for JSON/CSV export."""
        return {
            "port":         self.port,
            "ip":           self.ip,
            "protocol":     "tcp",
            "state":        self.state,
            "service":      self.service,
            "banner":       self.banner,
            "scan_time_ms": round(self.scan_time_ms, 2),
        }


# ── PortScanner ───────────────────────────────────────────────────────────────

class PortScanner:
    """
    Multithreaded TCP port scanner.

    Usage:
        scanner = PortScanner(host="127.0.0.1", ports=[22, 80, 443],
                              timeout=1.0, num_threads=100,
                              grab_banners=True,
                              result_queue=some_queue)
        results = scanner.start()   # blocks until done or cancelled
        scanner.stop()              # call from another thread to cancel
    """

    def __init__(
        self,
        host: str,
        ports: List[int],
        timeout: float = None,
        num_threads: int = None,
        grab_banners: bool = False,
        result_queue: Optional[queue.Queue] = None,
        callback: Optional[Callable[["ScanResult"], None]] = None,
    ):
        self.host = host
        self.ports = ports
        self.timeout = timeout or CONFIG.default_timeout
        self.num_threads = min(
            num_threads or CONFIG.default_threads,
            CONFIG.max_threads,
        )
        self.grab_banners = grab_banners

        # result_queue: the GUI reads from this to get live updates
        self.result_queue = result_queue or queue.Queue()

        # Optional direct callback (used by CLI test runner)
        self._callback = callback

        # Internal work queue — filled with port numbers
        self._work_queue: queue.Queue = queue.Queue()

        # Stop flag — set this from any thread to cancel the scan
        self._stop_event = threading.Event()

        # Completed results collected by workers
        self._results: List[ScanResult] = []
        self._results_lock = threading.Lock()

        # Track how many ports have been processed (for progress)
        self._scanned_count: int = 0
        self._scanned_lock = threading.Lock()

    # ── Public API ────────────────────────────────────────────────────────────

    def start(self) -> List[ScanResult]:
        """
        Run the scan and block until finished or stopped.

        Returns sorted list of ScanResult:
            - Open ports first (by port number)
            - Then filtered, then closed
        """
        self._stop_event.clear()
        self._results.clear()
        self._scanned_count = 0

        # Fill the work queue
        for port in self.ports:
            self._work_queue.put(port)

        # Spawn worker threads
        threads = []
        actual_threads = min(self.num_threads, len(self.ports))
        for _ in range(actual_threads):
            t = threading.Thread(target=self._worker, daemon=True)
            t.start()
            threads.append(t)

        # Wait for all workers to finish
        for t in threads:
            t.join()

        # Return sorted results
        return self._sorted_results()

    def stop(self) -> None:
        """
        Signal all worker threads to stop after their current port.
        Workers will finish the port they are currently scanning,
        then exit cleanly.
        """
        self._stop_event.set()

    @property
    def scanned_count(self) -> int:
        """Thread-safe count of ports processed so far."""
        with self._scanned_lock:
            return self._scanned_count

    @property
    def is_stopped(self) -> bool:
        return self._stop_event.is_set()

    # ── Private methods ───────────────────────────────────────────────────────

    def _worker(self) -> None:
        """
        Worker thread body.

        Pulls ports from _work_queue until it is empty or stop is requested.
        """
        while not self._stop_event.is_set():
            try:
                port = self._work_queue.get_nowait()
            except queue.Empty:
                break

            try:
                result = self._scan_single(port)
            except Exception:
                # Safety net — a crash in one thread must not kill others
                result = ScanResult(
                    port=port, ip=self.host, state="filtered",
                    service="", banner="", scan_time_ms=0.0
                )

            # Store result
            with self._results_lock:
                self._results.append(result)

            # Increment counter
            with self._scanned_lock:
                self._scanned_count += 1

            # Push to live result queue (GUI polls this)
            self.result_queue.put(result)

            # Optional direct callback (CLI usage)
            if self._callback:
                try:
                    self._callback(result)
                except Exception:
                    pass

            self._work_queue.task_done()

    def _scan_single(self, port: int) -> ScanResult:
        """
        Scan exactly one port and return a ScanResult.

        TCP connect scan:
          - connect_ex() returns 0 on success (open).
          - Returns errno otherwise (closed or filtered).
          - A timeout exception maps to "filtered".
        """
        t_start = time.perf_counter()

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(self.timeout)
                err = sock.connect_ex((self.host, port))

            elapsed_ms = (time.perf_counter() - t_start) * 1000

            if err == 0:
                # Port is open — look up service name, banner, and HTTP probe
                service = _get_service_name(port)
                banner = ""
                http_probe = None

                # Run HTTP probe first for known web ports (gives richer info)
                http_probe = probe_port(self.host, port, self.timeout)

                # Fall back to raw banner if not an HTTP port or probe failed
                if http_probe and http_probe.status_code:
                    banner = http_probe.summary()
                elif self.grab_banners:
                    banner = grab_banner(self.host, port, self.timeout)

                return ScanResult(
                    port=port, ip=self.host, state="open",
                    service=service, banner=banner,
                    scan_time_ms=elapsed_ms, http_probe=http_probe,
                )
            else:
                # Connection actively refused — port is closed
                return ScanResult(
                    port=port, ip=self.host, state="closed",
                    scan_time_ms=elapsed_ms,
                )

        except socket.timeout:
            elapsed_ms = (time.perf_counter() - t_start) * 1000
            # Timeout = firewall is silently dropping packets → filtered
            return ScanResult(
                port=port, ip=self.host, state="filtered",
                scan_time_ms=elapsed_ms,
            )
        except OSError:
            elapsed_ms = (time.perf_counter() - t_start) * 1000
            return ScanResult(
                port=port, ip=self.host, state="filtered",
                scan_time_ms=elapsed_ms,
            )

    def _sorted_results(self) -> List[ScanResult]:
        """Return results with open ports first, then sorted by port number."""
        order = {"open": 0, "filtered": 1, "closed": 2}
        return sorted(
            self._results,
            key=lambda r: (order.get(r.state, 9), r.port)
        )


# ── Helper ────────────────────────────────────────────────────────────────────

def _get_service_name(port: int) -> str:
    """
    Return the IANA service name for a port number (e.g. 80 → "http").
    Falls back to empty string if the port is not registered.
    """
    try:
        return socket.getservbyport(port, "tcp")
    except (OSError, socket.error):
        return ""
