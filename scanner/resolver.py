"""
scanner/resolver.py
-------------------
Convert user-supplied input into scannable targets.

Three responsibilities:
  1. Resolve a hostname/domain to an IPv4 address.
  2. Parse a port string ("22,80,100-200") into a sorted int list.
  3. Expand a CIDR block into individual IP strings.

All errors are raised as typed exceptions from utils.exceptions.
"""

import ipaddress
import socket
from typing import List

from utils.exceptions import HostResolutionError, InvalidPortConfigurationError
from utils.config import CONFIG


def resolve_host(hostname: str) -> str:
    """
    Convert a hostname or domain name to an IPv4 address string.

    If the input is already a valid IP address it is returned unchanged.
    Raises HostResolutionError if DNS lookup fails.

    Example:
        resolve_host("localhost")  -> "127.0.0.1"
        resolve_host("google.com") -> "142.250.80.46"  (varies)
    """
    hostname = hostname.strip()
    if not hostname:
        raise HostResolutionError("<empty>")

    # Check if already a valid IP — return as-is
    try:
        ipaddress.ip_address(hostname)
        return hostname
    except ValueError:
        pass

    # Perform DNS resolution
    try:
        resolved = socket.gethostbyname(hostname)
        return resolved
    except socket.gaierror:
        raise HostResolutionError(hostname)


def parse_port_range(port_str: str) -> List[int]:
    """
    Parse a flexible port string into a sorted list of unique port integers.

    Accepted formats:
        "80"            → [80]
        "1-1024"        → [1, 2, ..., 1024]
        "22,80,443"     → [22, 80, 443]
        "1-100,443,8080"→ [1..100, 443, 8080]

    Raises InvalidPortConfigurationError if:
        - Input is empty or unparseable.
        - Any port is outside the 1–65535 range.
    """
    port_str = port_str.strip()
    if not port_str:
        raise InvalidPortConfigurationError("Port string is empty.")

    ports: set = set()
    segments = [s.strip() for s in port_str.split(",")]

    for segment in segments:
        if not segment:
            continue

        if "-" in segment:
            # Range segment, e.g. "1-1024"
            parts = segment.split("-", 1)
            if len(parts) != 2:
                raise InvalidPortConfigurationError(
                    f"Invalid range '{segment}'. Expected format: start-end"
                )
            try:
                start = int(parts[0].strip())
                end = int(parts[1].strip())
            except ValueError:
                raise InvalidPortConfigurationError(
                    f"Non-numeric port in range '{segment}'."
                )
            if start > end:
                raise InvalidPortConfigurationError(
                    f"Range start ({start}) is greater than end ({end})."
                )
            _validate_port_bounds(start, segment)
            _validate_port_bounds(end, segment)
            ports.update(range(start, end + 1))
        else:
            # Single port
            try:
                port = int(segment)
            except ValueError:
                raise InvalidPortConfigurationError(
                    f"'{segment}' is not a valid port number."
                )
            _validate_port_bounds(port, segment)
            ports.add(port)

    if not ports:
        raise InvalidPortConfigurationError("No valid ports were found in the input.")

    return sorted(ports)


def expand_cidr(cidr: str) -> List[str]:
    """
    Expand a CIDR notation string into a list of individual IP strings.

    The network address (.0) and broadcast address (.255) are excluded.

    Example:
        expand_cidr("192.168.1.0/30")
        → ["192.168.1.1", "192.168.1.2"]
    """
    cidr = cidr.strip()
    try:
        network = ipaddress.ip_network(cidr, strict=False)
    except ValueError as exc:
        raise InvalidPortConfigurationError(f"Invalid CIDR '{cidr}': {exc}")

    # .hosts() automatically excludes network and broadcast addresses
    return [str(host) for host in network.hosts()]


# ── Private helpers ──────────────────────────────────────────────────────────

def _validate_port_bounds(port: int, context: str) -> None:
    """Raise InvalidPortConfigurationError if port is out of the valid range."""
    if not (CONFIG.port_min <= port <= CONFIG.port_max):
        raise InvalidPortConfigurationError(
            f"Port {port} (in '{context}') is out of valid range "
            f"{CONFIG.port_min}–{CONFIG.port_max}."
        )
