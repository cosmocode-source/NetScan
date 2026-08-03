"""
gui/widgets/charts_panel.py
----------------------------
Matplotlib charts embedded in Tkinter for the Statistics tab.

Two charts:
  1. Port Categories bar chart — shows open port count by service category
     (Web, Remote Access, Database, Mail, File Transfer, Infrastructure, Other)

  2. Scan Speed timeline — line chart of ports/sec over elapsed time,
     collected during the scan at 1-second intervals.

Usage:
    charts = ChartsPanel(parent)
    charts.render(session, speed_history)
    charts.clear()

Where speed_history = [(elapsed_s, speed_ports_per_sec), ...]
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Tuple

from gui.theme import C, F, P
from scanner.engine import ScanResult
from scanner.presets import PORT_CATEGORIES
from scanner.session import ScanSession

try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


class ChartsPanel(ttk.Frame):
    """
    Renders post-scan analytics charts.
    Falls back gracefully if matplotlib is not installed.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, style="TFrame", **kwargs)
        self._canvas_widget = None
        self._figure = None
        self._build_placeholder()

    # ── Public API ────────────────────────────────────────────────────────────

    def render(self, session: ScanSession,
               speed_history: List[Tuple[float, float]]) -> None:
        """
        Draw charts based on completed scan session data.

        session       – completed ScanSession with results
        speed_history – list of (elapsed_seconds, ports_per_sec) tuples
        """
        if not MATPLOTLIB_AVAILABLE:
            self._show_no_matplotlib()
            return

        self._clear_canvas()

        open_results = [r for r in session.results if r.state == "open"]
        if not open_results:
            self._show_no_data()
            return

        # Create a 2-panel figure
        fig = Figure(figsize=(10, 5), facecolor=C.BG_PANEL, dpi=96)
        fig.subplots_adjust(left=0.10, right=0.97, top=0.88, bottom=0.15,
                            wspace=0.35)

        self._draw_category_chart(fig, open_results)
        self._draw_speed_timeline(fig, speed_history)

        self._embed_figure(fig)

    def clear(self) -> None:
        """Remove charts and show placeholder text."""
        self._clear_canvas()
        self._build_placeholder()

    # ── Chart drawing ─────────────────────────────────────────────────────────

    def _draw_category_chart(self, fig: "Figure",
                              open_results: List[ScanResult]) -> None:
        """Left chart: horizontal bar of open ports by service category."""
        ax = fig.add_subplot(1, 2, 1)
        ax.set_facecolor(C.BG_PANEL)

        # Count open ports per category
        counts = {}
        categorised = set()
        for cat, ports in PORT_CATEGORIES.items():
            cat_count = sum(1 for r in open_results if r.port in ports)
            if cat_count > 0:
                counts[cat] = cat_count
                for r in open_results:
                    if r.port in ports:
                        categorised.add(r.port)

        # "Other" bucket
        other_count = sum(1 for r in open_results if r.port not in categorised)
        if other_count > 0:
            counts["Other"] = other_count

        if not counts:
            ax.text(0.5, 0.5, "No open ports", color=C.TEXT_MUTED,
                    ha="center", va="center", transform=ax.transAxes)
            return

        labels = list(counts.keys())
        values = list(counts.values())

        # Color map per category
        cat_colors = {
            "Web":           "#58a6ff",
            "Remote Access": "#3fb950",
            "Database":      "#d29922",
            "Mail":          "#a371f7",
            "File Transfer": "#f0883e",
            "Infrastructure":"#39d353",
            "Other":         "#8b949e",
        }
        bar_colors = [cat_colors.get(lbl, "#8b949e") for lbl in labels]

        bars = ax.barh(labels, values, color=bar_colors, height=0.6,
                       edgecolor="none")

        # Value labels on bars
        for bar, val in zip(bars, values):
            ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height() / 2,
                    str(val), va="center", ha="left",
                    color=C.TEXT_MUTED, fontsize=8)

        ax.set_title("Open Ports by Category", color=C.TEXT_PRIMARY,
                     fontsize=10, pad=10)
        ax.set_xlabel("Count", color=C.TEXT_MUTED, fontsize=8)
        ax.tick_params(colors=C.TEXT_MUTED, labelsize=8)
        ax.spines[:].set_color(C.BORDER)
        ax.set_xlim(0, max(values) * 1.25)
        ax.invert_yaxis()

        for spine in ax.spines.values():
            spine.set_edgecolor(C.BORDER)

    def _draw_speed_timeline(self, fig: "Figure",
                              speed_history: List[Tuple[float, float]]) -> None:
        """Right chart: scan speed (ports/sec) over elapsed time."""
        ax = fig.add_subplot(1, 2, 2)
        ax.set_facecolor(C.BG_PANEL)

        if len(speed_history) < 2:
            ax.text(0.5, 0.5, "No timeline data", color=C.TEXT_MUTED,
                    ha="center", va="center", transform=ax.transAxes)
            ax.set_title("Scan Speed Timeline", color=C.TEXT_PRIMARY, fontsize=10)
            return

        times  = [t for t, _ in speed_history]
        speeds = [s for _, s in speed_history]

        ax.plot(times, speeds, color=C.ACCENT, linewidth=1.5, alpha=0.9)
        ax.fill_between(times, speeds, alpha=0.15, color=C.ACCENT)

        avg_speed = sum(speeds) / len(speeds)
        ax.axhline(avg_speed, color=C.AMBER, linewidth=0.8,
                   linestyle="--", alpha=0.7,
                   label=f"Avg: {avg_speed:.0f}/s")
        ax.legend(fontsize=7, facecolor=C.BG_PANEL, edgecolor=C.BORDER,
                  labelcolor=C.TEXT_MUTED)

        ax.set_title("Scan Speed Timeline", color=C.TEXT_PRIMARY,
                     fontsize=10, pad=10)
        ax.set_xlabel("Elapsed (s)", color=C.TEXT_MUTED, fontsize=8)
        ax.set_ylabel("Ports / sec", color=C.TEXT_MUTED, fontsize=8)
        ax.tick_params(colors=C.TEXT_MUTED, labelsize=8)
        for spine in ax.spines.values():
            spine.set_edgecolor(C.BORDER)

    # ── Canvas management ─────────────────────────────────────────────────────

    def _embed_figure(self, fig: "Figure") -> None:
        self._clear_canvas()
        canvas = FigureCanvasTkAgg(fig, master=self)
        widget = canvas.get_tk_widget()
        widget.config(bg=C.BG_PANEL, highlightthickness=0)
        widget.pack(fill="both", expand=True)
        canvas.draw()
        self._canvas_widget = widget
        self._figure = fig

    def _clear_canvas(self) -> None:
        if self._canvas_widget:
            self._canvas_widget.destroy()
            self._canvas_widget = None
        if self._figure:
            try:
                import matplotlib.pyplot as plt
                plt.close(self._figure)
            except Exception:
                pass
            self._figure = None
        for child in self.winfo_children():
            child.destroy()

    def _build_placeholder(self) -> None:
        msg = tk.Label(
            self,
            text="📊  Run a scan to see analytics charts here.",
            font=F.BODY,
            fg=C.TEXT_MUTED, bg=C.BG_DARK,
            anchor="center",
        )
        msg.pack(fill="both", expand=True, pady=60)

    def _show_no_data(self) -> None:
        self._clear_canvas()
        msg = tk.Label(
            self,
            text="No open ports found — no chart data to display.",
            font=F.BODY, fg=C.TEXT_MUTED, bg=C.BG_DARK, anchor="center",
        )
        msg.pack(fill="both", expand=True, pady=60)

    def _show_no_matplotlib(self) -> None:
        self._clear_canvas()
        msg = tk.Label(
            self,
            text="matplotlib is not installed.\nRun: pip install matplotlib",
            font=F.BODY, fg=C.RED, bg=C.BG_DARK, anchor="center",
            justify="center",
        )
        msg.pack(fill="both", expand=True, pady=60)
