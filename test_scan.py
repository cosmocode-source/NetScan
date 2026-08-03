"""
test_scan.py
------------
CLI test runner — use this to verify the core engine works BEFORE
opening the GUI.

Run from the project root:
    python test_scan.py

Expected output:
    Resolving 127.0.0.1...
    Resolved: 127.0.0.1
    Starting scan: 127.0.0.1 — 1024 ports — 200 threads
    [OPEN]  22/tcp    ssh         SSH-2.0-OpenSSH_...
    [OPEN]  80/tcp    http        HTTP/1.1 ...
    ...
    ──────────────────────────────
    Done. 3 open port(s) found in 1.8s.
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scanner.resolver import resolve_host, parse_port_range
from scanner.engine import PortScanner, ScanResult
from utils.exceptions import NetScanError


def on_result(result: ScanResult) -> None:
    """Called live for every scanned port (from worker thread)."""
    if result.state == "open":
        banner_preview = result.banner[:60] if result.banner else ""
        print(f"  [OPEN]    {result.port:<6}/tcp   {result.service:<12} {banner_preview}")


def main() -> None:
    target = "127.0.0.1"
    port_range = "1-1024"
    threads = 200
    banner_grab = True

    print(f"\n{'-'*60}")
    print(f"  NetScan CLI Test Runner")
    print(f"{'-'*60}")

    # Resolve
    print(f"  Resolving {target}...")
    try:
        ip = resolve_host(target)
        print(f"  Resolved:  {ip}")
    except NetScanError as e:
        print(f"  ERROR: {e}")
        return

    # Parse ports
    try:
        ports = parse_port_range(port_range)
    except NetScanError as e:
        print(f"  ERROR: {e}")
        return

    print(f"  Target:    {ip}")
    print(f"  Ports:     {len(ports):,} ({port_range})")
    print(f"  Threads:   {threads}")
    print(f"  Banners:   {'yes' if banner_grab else 'no'}")
    print(f"{'-'*60}")
    print()

    start = time.time()

    scanner = PortScanner(
        host=ip,
        ports=ports,
        timeout=0.5,
        num_threads=threads,
        grab_banners=banner_grab,
        callback=on_result,
    )

    results = scanner.start()
    duration = time.time() - start

    open_ports = [r for r in results if r.state == "open"]
    print()
    print(f"{'-'*60}")
    print(f"  Done.  {len(open_ports)} open port(s) in {duration:.2f}s  "
          f"({len(ports)/duration:.0f} ports/sec avg)")
    print(f"{'-'*60}\n")


if __name__ == "__main__":
    main()
