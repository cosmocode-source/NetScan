"""
scanner/banner.py
-----------------
Attempt to read a service banner from an open port.

A "banner" is the first chunk of text a service sends when you connect.
For example:
  - SSH sends:  "SSH-2.0-OpenSSH_8.9"
  - FTP sends:  "220 (vsFTPd 3.0.5)"
  - HTTP needs a request first — we send a minimal HEAD to get headers back.

grab_banner() is always safe to call:
  - Any socket or network error returns an empty string, never raises.
  - All bytes are decoded with errors='ignore' — bad bytes never crash the app.
"""

import socket
from utils.config import CONFIG

# ── Protocol probes ──────────────────────────────────────────────────────────
# For protocols that need a prompt before speaking, define what to send.
# Empty bytes means "just connect and listen" (the server speaks first).
BANNER_PROBES: dict[int, bytes] = {
    # Web — send a minimal HTTP request to get response headers
    80:    b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n",
    8080:  b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n",
    8000:  b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n",
    8008:  b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n",
    8443:  b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n",
    8888:  b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n",
    9090:  b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n",
    # These services speak first on connect — send nothing, just read
    21:    b"",    # FTP
    22:    b"",    # SSH
    25:    b"",    # SMTP
    110:   b"",    # POP3
    143:   b"",    # IMAP
    465:   b"",    # SMTPS
    587:   b"",    # SMTP Submission
    993:   b"",    # IMAPS
    995:   b"",    # POP3S
    3306:  b"",    # MySQL (sends handshake packet on connect)
    5432:  b"",    # PostgreSQL
    6379:  b"*1\r\n$4\r\nPING\r\n",   # Redis PING command
    27017: b"",    # MongoDB
}

# Ports we never try to banner (binary protocols that would corrupt state)
_SKIP_BANNER_PORTS = {135, 139, 445}


def grab_banner(ip: str, port: int, timeout: float = None) -> str:
    """
    Connect to ip:port and attempt to read a service banner.

    Returns:
        A cleaned, printable string (max ~200 chars) or "" on any failure.

    Never raises — all exceptions are caught and return "".
    """
    if port in _SKIP_BANNER_PORTS:
        return ""

    timeout = timeout or CONFIG.banner_timeout
    probe = BANNER_PROBES.get(port)  # None means "don't know this port"

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect((ip, port))

            # If we have a probe string, send it; otherwise wait for server
            if probe is not None and len(probe) > 0:
                sock.sendall(probe)
            elif probe is None:
                # Unknown port — don't send anything, just try to read
                pass

            # Read up to banner_read_bytes
            data = sock.recv(CONFIG.banner_read_bytes)

    except Exception:
        return ""

    if not data:
        return ""

    # Decode, clean non-printable characters, strip whitespace
    text = data.decode("utf-8", errors="ignore")
    text = "".join(ch if ch.isprintable() or ch in "\t" else " " for ch in text)
    text = " ".join(text.split())  # collapse whitespace runs
    return text[:200]              # truncate to safe display length
