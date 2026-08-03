"""
scanner/probes.py
-----------------
Protocol-specific probers that go deeper than a raw banner read.

Currently implemented:
  - HTTP/HTTPS prober: makes a real GET request using http.client and
    extracts status code, server header, page title, and key headers.

This is called for open ports AFTER the initial TCP connect confirms
the port is open. It runs inside the worker thread, same as banner grabbing.
"""

import http.client
import re
import socket
from dataclasses import dataclass, field
from typing import Optional

from utils.config import CONFIG


@dataclass
class HttpProbeResult:
    """Result of an HTTP probe on an open port."""
    status_code: int = 0
    reason: str = ""
    server: str = ""
    powered_by: str = ""
    content_type: str = ""
    page_title: str = ""
    redirect_location: str = ""
    raw_headers: str = ""
    body_snippet: str = ""     # first ~300 chars of body

    def summary(self) -> str:
        """One-line summary for the results table banner column."""
        parts = []
        if self.status_code:
            parts.append(f"HTTP {self.status_code} {self.reason}")
        if self.server:
            parts.append(f"Server: {self.server}")
        if self.page_title:
            parts.append(f'"{self.page_title}"')
        if self.redirect_location:
            parts.append(f"→ {self.redirect_location}")
        return "  |  ".join(parts)

    def full_detail(self) -> str:
        """Multi-line detail for the detail panel."""
        lines = []
        if self.status_code:
            lines.append(f"HTTP Status  :  {self.status_code} {self.reason}")
        if self.server:
            lines.append(f"Server       :  {self.server}")
        if self.powered_by:
            lines.append(f"Powered By   :  {self.powered_by}")
        if self.content_type:
            lines.append(f"Content-Type :  {self.content_type}")
        if self.page_title:
            lines.append(f"Page Title   :  {self.page_title}")
        if self.redirect_location:
            lines.append(f"Redirects To :  {self.redirect_location}")
        if self.raw_headers:
            lines.append("")
            lines.append("── Response Headers ──────────────────────────────")
            lines.append(self.raw_headers)
        if self.body_snippet:
            lines.append("")
            lines.append("── Body Preview ──────────────────────────────────")
            lines.append(self.body_snippet)
        return "\n".join(lines)


# Ports that speak HTTP (not HTTPS — we don't do TLS here)
HTTP_PORTS = {80, 8080, 8000, 8001, 8008, 8888, 3000, 4000, 5000,
              9000, 9090, 7000, 7080, 8069, 8161}


def probe_http(ip: str, port: int,
               timeout: float = None) -> Optional[HttpProbeResult]:
    """
    Make a real HTTP GET / request and parse the response.

    Returns an HttpProbeResult on success, None if the port does not
    speak HTTP or any error occurs.

    Uses only http.client from the stdlib — no requests library needed.
    """
    timeout = timeout or CONFIG.banner_timeout
    result = HttpProbeResult()

    try:
        conn = http.client.HTTPConnection(ip, port, timeout=timeout)
        conn.request(
            "GET", "/",
            headers={
                "Host": ip,
                "User-Agent": "NetScan/1.0",
                "Accept": "text/html,*/*",
                "Connection": "close",
            }
        )
        resp = conn.getresponse()

        result.status_code = resp.status
        result.reason = resp.reason or ""

        # Extract key headers
        result.server       = resp.getheader("Server", "")
        result.powered_by   = resp.getheader("X-Powered-By", "")
        result.content_type = resp.getheader("Content-Type", "").split(";")[0].strip()
        result.redirect_location = resp.getheader("Location", "")

        # Build raw headers string
        header_lines = [f"{k}: {v}" for k, v in resp.getheaders()]
        result.raw_headers = "\n".join(header_lines)

        # Read body (limit to avoid huge responses)
        try:
            body_bytes = resp.read(4096)
            body = body_bytes.decode("utf-8", errors="ignore")
        except Exception:
            body = ""

        # Extract page title from HTML
        if body:
            title_match = re.search(
                r"<title[^>]*>(.*?)</title>",
                body, re.IGNORECASE | re.DOTALL
            )
            if title_match:
                raw_title = title_match.group(1)
                # Collapse whitespace in title
                result.page_title = " ".join(raw_title.split())[:120]

            # Store a clean body preview (strip HTML tags)
            clean = re.sub(r"<[^>]+>", " ", body)
            clean = " ".join(clean.split())
            result.body_snippet = clean[:400]

        conn.close()
        return result

    except Exception:
        return None


def probe_port(ip: str, port: int,
               timeout: float = None) -> Optional[HttpProbeResult]:
    """
    Dispatcher: run the right prober for the given port.
    Returns None if no deep probe is available for this port.
    """
    if port in HTTP_PORTS:
        return probe_http(ip, port, timeout)
    return None
