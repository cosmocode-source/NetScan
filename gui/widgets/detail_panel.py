"""
gui/widgets/detail_panel.py
----------------------------
Detail panel — shows full information about the selected port result.

When the user clicks a row in the results table, this panel updates
to show everything: banner, HTTP headers, page title, body preview,
scan timing, and service info.

It is placed below the results table in the Scanner tab.
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional

from gui.theme import C, F, P
from scanner.engine import ScanResult


class DetailPanel(ttk.Frame):
    """
    Scrollable text area showing full details for the selected scan result.
    Stays hidden when nothing is selected.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, style="Card.TFrame", **kwargs)
        self._current_result: Optional[ScanResult] = None
        self._build()
        self.show_placeholder()

    # ── Public API ────────────────────────────────────────────────────────────

    def show_result(self, result: ScanResult) -> None:
        """Populate the panel with data from a ScanResult."""
        self._current_result = result
        self._text.config(state="normal")
        self._text.delete("1.0", "end")

        # ── Header ────────────────────────────────────────────────────────────
        state_color = {
            "open":     C.GREEN,
            "filtered": C.AMBER,
            "closed":   C.TEXT_MUTED,
        }.get(result.state, C.TEXT_MUTED)

        self._text.insert("end", f"  Port {result.port}/TCP", "port")
        self._text.insert("end", f"  {result.state.upper()}", f"state_{result.state}")
        if result.service:
            self._text.insert("end", f"  ·  {result.service}", "service")
        self._text.insert("end", f"  ·  {result.ip}", "muted")
        self._text.insert("end", f"  ·  {result.scan_time_ms:.1f}ms\n", "muted")
        self._text.insert("end", "─" * 72 + "\n", "separator")

        # ── HTTP probe results ─────────────────────────────────────────────────
        if result.http_probe and result.http_probe.status_code:
            p = result.http_probe
            self._text.insert("end", "\n  HTTP RESPONSE\n", "section")

            status_tag = "http_ok" if 200 <= p.status_code < 300 else \
                         "http_redirect" if 300 <= p.status_code < 400 else \
                         "http_error"
            self._text.insert("end",
                f"    Status       {p.status_code} {p.reason}\n", status_tag)

            if p.server:
                self._text.insert("end", f"    Server       ", "label")
                self._text.insert("end", f"{p.server}\n", "value")
            if p.powered_by:
                self._text.insert("end", f"    Powered By   ", "label")
                self._text.insert("end", f"{p.powered_by}\n", "value")
            if p.content_type:
                self._text.insert("end", f"    Content-Type ", "label")
                self._text.insert("end", f"{p.content_type}\n", "value")
            if p.page_title:
                self._text.insert("end", f"    Page Title   ", "label")
                self._text.insert("end", f"{p.page_title}\n", "title")
            if p.redirect_location:
                self._text.insert("end", f"    Redirects To ", "label")
                self._text.insert("end", f"{p.redirect_location}\n", "value")

            if p.raw_headers:
                self._text.insert("end", "\n  RESPONSE HEADERS\n", "section")
                for line in p.raw_headers.splitlines():
                    if ":" in line:
                        key, _, val = line.partition(":")
                        self._text.insert("end", f"    {key.strip()}: ", "label")
                        self._text.insert("end", f"{val.strip()}\n", "muted")
                    else:
                        self._text.insert("end", f"    {line}\n", "muted")

            if p.body_snippet:
                self._text.insert("end", "\n  BODY PREVIEW\n", "section")
                self._text.insert("end",
                    f"    {p.body_snippet[:500]}\n", "body")

        # ── Raw banner ────────────────────────────────────────────────────────
        elif result.banner and result.banner != "—":
            self._text.insert("end", "\n  BANNER\n", "section")
            self._text.insert("end", f"    {result.banner}\n", "value")

        # ── No extra info ─────────────────────────────────────────────────────
        else:
            self._text.insert("end", "\n  ", "muted")
            if result.state == "open":
                self._text.insert("end",
                    "Port is open but did not return a banner or HTTP response.\n"
                    "  This is normal for services like RDP, SMB, or custom applications.\n",
                    "muted")
            elif result.state == "filtered":
                self._text.insert("end",
                    "No response received within the timeout period.\n"
                    "  A firewall is likely silently dropping connection attempts.\n",
                    "muted")
            else:
                self._text.insert("end",
                    "Connection actively refused — no service is listening on this port.\n",
                    "muted")

        self._text.config(state="disabled")
        self._title_var.set(f"  Detail  ·  Port {result.port}  ·  {result.ip}")

    def show_placeholder(self) -> None:
        """Show empty state text when nothing is selected."""
        self._text.config(state="normal")
        self._text.delete("1.0", "end")
        self._text.insert("end",
            "\n  Click any row in the results table to see full details here.\n",
            "muted")
        self._text.config(state="disabled")
        self._title_var.set("  Detail  ·  Select a row above")

    def clear(self) -> None:
        self.show_placeholder()

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.config(padding=0)

        # Header bar
        header = tk.Frame(self, bg=C.BG_HEADER, height=28)
        header.pack(fill="x")
        header.pack_propagate(False)

        self._title_var = tk.StringVar(value="  Detail  ·  Select a row above")
        tk.Label(header, textvariable=self._title_var,
                 font=F.BODY_XS, fg=C.TEXT_MUTED, bg=C.BG_HEADER,
                 anchor="w").pack(side="left", fill="x", expand=True)

        # Scrollable text widget
        text_frame = tk.Frame(self, bg=C.BG_PANEL)
        text_frame.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(text_frame, orient="vertical")
        scrollbar.pack(side="right", fill="y")

        self._text = tk.Text(
            text_frame,
            bg=C.BG_PANEL,
            fg=C.TEXT_PRIMARY,
            font=F.MONO_SM,
            relief="flat",
            bd=0,
            padx=8,
            pady=6,
            wrap="word",
            state="disabled",
            cursor="arrow",
            yscrollcommand=scrollbar.set,
            height=9,
        )
        self._text.pack(fill="both", expand=True)
        scrollbar.config(command=self._text.yview)

        # Text tags for styled output
        self._text.tag_configure("port",      foreground=C.ACCENT,     font=F.HEADING_SM)
        self._text.tag_configure("state_open",     foreground=C.GREEN,  font=F.BODY)
        self._text.tag_configure("state_filtered", foreground=C.AMBER,  font=F.BODY)
        self._text.tag_configure("state_closed",   foreground=C.TEXT_MUTED, font=F.BODY)
        self._text.tag_configure("service",   foreground=C.TEXT_PRIMARY, font=F.BODY_SM)
        self._text.tag_configure("muted",     foreground=C.TEXT_MUTED,  font=F.MONO_SM)
        self._text.tag_configure("separator", foreground=C.BORDER)
        self._text.tag_configure("section",   foreground=C.ACCENT,      font=F.BODY_SM)
        self._text.tag_configure("label",     foreground=C.TEXT_MUTED,  font=F.MONO_SM)
        self._text.tag_configure("value",     foreground=C.TEXT_PRIMARY, font=F.MONO_SM)
        self._text.tag_configure("title",     foreground=C.GREEN,        font=F.BODY_SM)
        self._text.tag_configure("body",      foreground=C.TEXT_MUTED,  font=F.MONO_SM)
        self._text.tag_configure("http_ok",       foreground=C.GREEN,   font=F.MONO_SM)
        self._text.tag_configure("http_redirect", foreground=C.AMBER,   font=F.MONO_SM)
        self._text.tag_configure("http_error",    foreground=C.RED,     font=F.MONO_SM)
