"""
gui/widgets/stats_panel.py
--------------------------
Live statistics dashboard widget.

Shows five key metrics in styled "stat cards":
  OPEN | CLOSED | FILTERED | SPEED | ETA

Each card has a large number (StringVar) and a small label below it.
The StatsEngine (scanner/stats.py) computes the values;
this widget only renders them.

Usage:
    panel = StatsPanel(parent)
    panel.refresh(stats_engine)   # called by the GUI tick every 500ms
    panel.reset()                 # called at start of each scan
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional

from gui.theme import C, F, P


class StatsPanel(ttk.Frame):
    """
    Five-card statistics strip.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, style="Card.TFrame", **kwargs)
        self._cards: dict = {}
        self._build()

    # ── Public API ────────────────────────────────────────────────────────────

    def reset(self) -> None:
        """Clear all stat values back to zero/dashes."""
        self._cards["open"]["var"].set("0")
        self._cards["closed"]["var"].set("0")
        self._cards["filtered"]["var"].set("0")
        self._cards["speed"]["var"].set("—")
        self._cards["eta"]["var"].set("—")
        self._cards["elapsed"]["var"].set("0:00")

    def refresh(self, stats) -> None:
        """
        Update all cards from a ScanStatsEngine instance.
        Called from the main-thread GUI tick (root.after).
        """
        self._cards["open"]["var"].set(f"{stats.open_count:,}")
        self._cards["closed"]["var"].set(f"{stats.closed_count:,}")
        self._cards["filtered"]["var"].set(f"{stats.filtered_count:,}")
        self._cards["speed"]["var"].set(stats.format_speed(stats.speed_per_sec))
        self._cards["eta"]["var"].set(stats.format_time(stats.eta_seconds))
        self._cards["elapsed"]["var"].set(stats.format_time(stats.elapsed_seconds))

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.config(padding=(P.MD, P.SM, P.MD, P.SM))

        card_defs = [
            ("open",     "OPEN",      C.STAT_OPEN,     "0"),
            ("closed",   "CLOSED",    C.STAT_CLOSED,   "0"),
            ("filtered", "FILTERED",  C.STAT_FILTERED, "0"),
            ("speed",    "SPEED",     C.STAT_SPEED,    "—"),
            ("eta",      "ETA",       C.STAT_ETA,      "—"),
            ("elapsed",  "ELAPSED",   C.TEXT_MUTED,    "0:00"),
        ]

        for col, (key, label, color, default) in enumerate(card_defs):
            # Card container
            card = ttk.Frame(self, style="Card.TFrame", padding=(P.MD, P.SM))
            card.grid(row=0, column=col, padx=(0, P.SM), sticky="nsew")

            # Big value label
            var = tk.StringVar(value=default)
            val_label = tk.Label(
                card, textvariable=var,
                font=F.STAT_VALUE, fg=color, bg=C.BG_PANEL,
                anchor="center")
            val_label.pack(fill="x")

            # Small descriptor label beneath
            tk.Label(card, text=label, font=F.STAT_LABEL,
                     fg=C.TEXT_MUTED, bg=C.BG_PANEL).pack(fill="x")

            # Divider line on right (skip last card)
            if col < len(card_defs) - 1:
                sep = tk.Frame(self, bg=C.BORDER, width=1)
                sep.grid(row=0, column=col, sticky="nse", padx=(0, P.SM))

            self._cards[key] = {"var": var, "label": label, "color": color}
            self.columnconfigure(col, weight=1)
