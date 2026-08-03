"""
utils/exporter.py
-----------------
Save scan results to disk in multiple formats.

Three export formats:
  1. TXT  — Human-readable nmap-style output.
  2. JSON — Machine-readable structured data.
  3. CSV  — Spreadsheet-friendly tabular data.

All functions raise ExporterWriteError on IO failure.
"""

import csv
import json
import os
from datetime import datetime
from typing import List

from scanner.engine import ScanResult
from scanner.session import ScanSession
from utils.exceptions import ExporterWriteError


def export_txt(session: ScanSession, filepath: str) -> None:
    """
    Write an nmap-style plain-text report.

    Example output:
        NetScan Report — 2024-01-15 14:32:00
        Target: 127.0.0.1  |  Ports scanned: 1024  |  Duration: 3.2s
        ─────────────────────────────────────────────────────────
        PORT       STATE     SERVICE    BANNER
        22/tcp     open      ssh        SSH-2.0-OpenSSH_8.9
        80/tcp     open      http       HTTP/1.1 200 OK ...
        ─────────────────────────────────────────────────────────
        8 open ports found.
    """
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            _write_txt_header(f, session)
            f.write(f"{'PORT':<12}{'STATE':<10}{'SERVICE':<14}BANNER\n")
            f.write("─" * 80 + "\n")
            for r in sorted(session.results, key=lambda x: (x.state != "open", x.port)):
                port_str = f"{r.port}/tcp"
                f.write(
                    f"{port_str:<12}{r.state:<10}{r.service:<14}{r.banner[:50]}\n"
                )
            f.write("─" * 80 + "\n")
            f.write(f"\n{session.open_count} open port(s) found.\n")
    except OSError as e:
        raise ExporterWriteError(filepath, str(e))


def export_json(session: ScanSession, filepath: str) -> None:
    """
    Write results as a JSON file with full metadata.
    """
    payload = {
        "netscan_report": {
            "generated_at":  datetime.now().isoformat(),
            "target_host":   session.host,
            "target_ip":     session.ip,
            "total_ports":   session.total_ports,
            "open_count":    session.open_count,
            "closed_count":  session.closed_count,
            "filtered_count": session.filtered_count,
            "duration_s":    round(session.duration_seconds, 2),
            "cancelled":     session.cancelled,
        },
        "results": [r.to_dict() for r in sorted(
            session.results, key=lambda x: (x.state != "open", x.port)
        )],
    }
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except OSError as e:
        raise ExporterWriteError(filepath, str(e))


def export_csv(session: ScanSession, filepath: str) -> None:
    """
    Write results as a CSV file with a header row.
    """
    fieldnames = ["port", "protocol", "state", "service", "banner", "scan_time_ms"]
    try:
        with open(filepath, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in sorted(session.results, key=lambda x: (x.state != "open", x.port)):
                writer.writerow(r.to_dict())
    except OSError as e:
        raise ExporterWriteError(filepath, str(e))


# ── Internal helpers ──────────────────────────────────────────────────────────

def _write_txt_header(f, session: ScanSession) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    f.write("=" * 80 + "\n")
    f.write(f"  NetScan Report — {now}\n")
    f.write(f"  Target : {session.host}")
    if session.host != session.ip:
        f.write(f"  ({session.ip})")
    f.write(f"\n  Ports  : {session.total_ports:,} scanned\n")
    f.write(f"  Time   : {session.duration_seconds:.1f}s\n")
    if session.cancelled:
        f.write("  NOTE   : Scan was cancelled before completion.\n")
    f.write("=" * 80 + "\n\n")
