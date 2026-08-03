"""
gui/widgets/progress_bar.py
---------------------------
Animated progress bar widget showing scan progress.

Lifecycle:
  1. reset()         — called before a scan starts (indeterminate pulse mode)
  2. start_pulse()   — bouncing animation while threads warm up
  3. start_progress(total) — switch to determinate mode once results arrive
  4. update(n, total, host) — update fill and labels
  5. finish()        — snap to 100% and stop animation
"""

import tkinter as tk
from tkinter import ttk

from gui.theme import C, F, P


class ScanProgressBar(ttk.Frame):
    """
    Composite widget: description label + progressbar + counter label.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, style="Card.TFrame", **kwargs)
        self._total = 0
        self._pulsing = False
        self._build()

    # ── Public API ────────────────────────────────────────────────────────────

    def reset(self) -> None:
        """Return to idle state."""
        self._pulsing = False
        self._desc_var.set("Ready — configure a scan above and press Start")
        self._counter_var.set("")
        self._bar["mode"] = "determinate"
        self._bar["value"] = 0
        self._bar.stop()

    def start_pulse(self, host: str) -> None:
        """Show an indeterminate bounce while initialising."""
        self._pulsing = True
        self._desc_var.set(f"Initialising scan against  {host} …")
        self._counter_var.set("Starting threads…")
        self._bar["mode"] = "indeterminate"
        self._bar["maximum"] = 100
        self._bar.start(10)

    def start_progress(self, total: int, host: str) -> None:
        """Switch from pulse to determinate progress."""
        self._pulsing = False
        self._total = total
        self._bar.stop()
        self._bar["mode"] = "determinate"
        self._bar["maximum"] = total
        self._bar["value"] = 0
        self._desc_var.set(f"Scanning  {host}  —  {total:,} ports")

    def update_progress(self, scanned: int, host: str = "") -> None:
        """Update the bar fill and counter label."""
        self._bar["value"] = scanned
        total = self._total or 1
        pct = int(scanned / total * 100)
        self._counter_var.set(f"{pct}%  ({scanned:,} / {total:,})")

    def finish(self, total: int) -> None:
        """Snap bar to 100% on scan completion."""
        self._bar["value"] = total
        self._bar["maximum"] = total
        self._counter_var.set(f"100%  ({total:,} / {total:,})")

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.config(padding=(P.LG, P.SM, P.LG, P.SM))

        # Description label (above bar)
        self._desc_var = tk.StringVar(
            value="Ready — configure a scan above and press Start")
        desc_label = ttk.Label(self, textvariable=self._desc_var,
                               style="Muted.TLabel", font=F.BODY_SM)
        desc_label.pack(anchor="w", pady=(0, P.XS))

        # Progress bar
        self._bar = ttk.Progressbar(
            self, style="Scan.Horizontal.TProgressbar",
            mode="determinate", maximum=100, value=0)
        self._bar.pack(fill="x", pady=(0, P.XS))

        # Counter label (below bar, right-aligned)
        self._counter_var = tk.StringVar(value="")
        counter_label = ttk.Label(self, textvariable=self._counter_var,
                                  style="Muted.TLabel", font=F.MONO_SM)
        counter_label.pack(anchor="e")
