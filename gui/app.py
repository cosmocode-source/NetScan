"""
gui/app.py
----------
Main application window — assembles all widgets and controls scan lifecycle.

Architecture:
  - App is the "controller" layer. It owns:
      - The Tkinter root window
      - The PortScanner instance (created fresh for each scan)
      - The ScanSession (state for the current/last scan)
      - The ScanStatsEngine (real-time metric calculation)
      - The background thread that runs scanner.start()
      - The result_queue (scanner writes, GUI polls)

  - Widgets are "views". They never call the scanner directly.
    They expose get_config(), add_result(), refresh(), etc.
    The App controller wires everything together.

Key concurrency patterns used here:
  1. scanner.start() runs in a background daemon thread.
  2. The scanner pushes ScanResult objects into result_queue (thread-safe).
  3. root.after(POLL_MS, _poll_results) reads results from the queue
     in batches on the main thread and updates all widgets.
  4. root.after(TICK_MS, _stats_tick) refreshes time-based stats labels.

This guarantees Tkinter is NEVER touched from a background thread.
"""

import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List, Optional

from gui.theme import C, F, P, apply_theme
from gui.widgets.charts_panel import ChartsPanel
from gui.widgets.detail_panel import DetailPanel
from gui.widgets.progress_bar import ScanProgressBar
from gui.widgets.results_table import ResultsTable
from gui.widgets.scan_form import ScanForm
from gui.widgets.stats_panel import StatsPanel
from scanner.engine import PortScanner, ScanResult
from scanner.resolver import resolve_host
from scanner.session import ScanSession
from scanner.stats import ScanStatsEngine
from utils.config import CONFIG
from utils.exceptions import (
    ExporterWriteError, HostResolutionError, NetScanError
)
from utils.exporter import export_csv, export_json, export_txt
from utils.logger import clear_history, load_history, save_scan


class App:
    """
    NetScan application controller.
    Instantiate and call .run() to start.
    """

    def __init__(self):
        # ── Tkinter root ──────────────────────────────────────────────────────
        self.root = tk.Tk()
        self.root.title("NetScan  ·  Port Scanner")
        self.root.geometry(CONFIG.window_default_geometry)
        self.root.minsize(CONFIG.window_min_width, CONFIG.window_min_height)
        self.root.configure(bg=C.BG_DARK)

        # Apply dark theme to all ttk widgets
        self._style = ttk.Style(self.root)
        apply_theme(self._style)

        # ── State ─────────────────────────────────────────────────────────────
        self._scanner: Optional[PortScanner] = None
        self._scan_thread: Optional[threading.Thread] = None
        self._session: Optional[ScanSession] = None
        self._stats: Optional[ScanStatsEngine] = None
        self._result_queue: queue.Queue = queue.Queue()
        self._is_scanning: bool = False

        # Speed history collected during scan [(elapsed_s, speed), ...]
        self._speed_history: List[tuple] = []
        self._last_speed_sample: float = 0.0

        # ── Build UI ──────────────────────────────────────────────────────────
        self._build_menu()
        self._build_layout()

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def run(self) -> None:
        """Start the Tkinter event loop."""
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self) -> None:
        """Cleanly stop any running scan before destroying the window."""
        if self._scanner and self._is_scanning:
            self._scanner.stop()
        self.root.destroy()

    # ── Menu bar ──────────────────────────────────────────────────────────────

    def _build_menu(self) -> None:
        menubar = tk.Menu(self.root, bg=C.BG_PANEL, fg=C.TEXT_PRIMARY,
                          activebackground=C.ACCENT_DIM, activeforeground=C.ACCENT,
                          relief="flat", borderwidth=0)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0, bg=C.BG_PANEL, fg=C.TEXT_PRIMARY,
                            activebackground=C.ACCENT_DIM, activeforeground=C.ACCENT)
        file_menu.add_command(label="Export as TXT…",  command=lambda: self._export("txt"))
        file_menu.add_command(label="Export as JSON…", command=lambda: self._export("json"))
        file_menu.add_command(label="Export as CSV…",  command=lambda: self._export("csv"))
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_close)
        menubar.add_cascade(label="File", menu=file_menu)

        # History menu
        hist_menu = tk.Menu(menubar, tearoff=0, bg=C.BG_PANEL, fg=C.TEXT_PRIMARY,
                            activebackground=C.ACCENT_DIM, activeforeground=C.ACCENT)
        hist_menu.add_command(label="Clear History", command=self._clear_history)
        menubar.add_cascade(label="History", menu=hist_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0, bg=C.BG_PANEL, fg=C.TEXT_PRIMARY,
                            activebackground=C.ACCENT_DIM, activeforeground=C.ACCENT)
        help_menu.add_command(label="About NetScan", command=self._show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)

    # ── Layout assembly ───────────────────────────────────────────────────────

    def _build_layout(self) -> None:
        # Title bar
        title_bar = tk.Frame(self.root, bg=C.BG_HEADER, height=44)
        title_bar.pack(fill="x")
        title_bar.pack_propagate(False)
        tk.Label(title_bar, text="⬡ NetScan", font=F.TITLE,
                 fg=C.ACCENT, bg=C.BG_HEADER).pack(side="left", padx=P.LG)
        tk.Label(title_bar, text="Multithreaded TCP Port Scanner", font=F.BODY_SM,
                 fg=C.TEXT_MUTED, bg=C.BG_HEADER).pack(side="left")

        # Main notebook (tabs)
        self._notebook = ttk.Notebook(self.root)
        self._notebook.pack(fill="both", expand=True, padx=0, pady=0)

        # Tab 1 — Scanner dashboard
        self._tab_scanner = ttk.Frame(self._notebook, style="TFrame")
        self._notebook.add(self._tab_scanner, text="  Scanner  ")
        self._build_scanner_tab()

        # Tab 2 — Statistics & charts
        self._tab_charts = ttk.Frame(self._notebook, style="TFrame")
        self._notebook.add(self._tab_charts, text="  Analytics  ")
        self._build_charts_tab()

        # Tab 3 — Scan history
        self._tab_history = ttk.Frame(self._notebook, style="TFrame")
        self._notebook.add(self._tab_history, text="  History  ")
        self._build_history_tab()

        # Status bar at the very bottom
        self._build_status_bar()

    def _build_scanner_tab(self) -> None:
        tab = self._tab_scanner

        # Scan form (top)
        self._scan_form = ScanForm(tab)
        self._scan_form.pack(fill="x", padx=P.MD, pady=(P.MD, 0))
        self._scan_form.bind_start(self._on_start_clicked)
        self._scan_form.bind_stop(self._on_stop_clicked)

        ttk.Separator(tab, orient="horizontal").pack(fill="x", pady=P.SM, padx=P.MD)

        # Progress bar
        self._progress_bar = ScanProgressBar(tab)
        self._progress_bar.pack(fill="x", padx=P.MD, pady=(0, P.SM))

        ttk.Separator(tab, orient="horizontal").pack(fill="x", pady=P.SM, padx=P.MD)

        # Stats panel
        self._stats_panel = StatsPanel(tab)
        self._stats_panel.pack(fill="x", padx=P.MD, pady=(0, P.SM))

        ttk.Separator(tab, orient="horizontal").pack(fill="x", pady=P.SM, padx=P.MD)

        # Results section heading + export buttons
        results_header = ttk.Frame(tab, style="TFrame")
        results_header.pack(fill="x", padx=P.MD, pady=(0, P.XS))
        ttk.Label(results_header, text="RESULTS", style="Heading.TLabel").pack(side="left")

        export_frame = ttk.Frame(results_header, style="TFrame")
        export_frame.pack(side="right")
        ttk.Button(export_frame, text="Export TXT",
                   command=lambda: self._export("txt")).pack(side="left", padx=P.XS)
        ttk.Button(export_frame, text="Export JSON",
                   command=lambda: self._export("json")).pack(side="left", padx=P.XS)
        ttk.Button(export_frame, text="Export CSV",
                   command=lambda: self._export("csv")).pack(side="left")

        # Results table (fills remaining space)
        self._results_table = ResultsTable(tab)
        self._results_table.pack(fill="both", expand=True, padx=P.MD, pady=(0, 0))
        self._results_table.bind_selection(self._on_result_selected)

        ttk.Separator(tab, orient="horizontal").pack(fill="x", padx=P.MD)

        # Detail panel (below results table, fixed height)
        self._detail_panel = DetailPanel(tab)
        self._detail_panel.pack(fill="x", padx=P.MD, pady=(0, P.SM))

    def _build_charts_tab(self) -> None:
        self._charts_panel = ChartsPanel(self._tab_charts)
        self._charts_panel.pack(fill="both", expand=True, padx=P.MD, pady=P.MD)

    def _build_history_tab(self) -> None:
        tab = self._tab_history

        header = ttk.Frame(tab, style="TFrame")
        header.pack(fill="x", padx=P.MD, pady=P.MD)
        ttk.Label(header, text="SCAN HISTORY", style="Heading.TLabel").pack(side="left")
        ttk.Button(header, text="Refresh", command=self._load_history).pack(side="right")
        ttk.Button(header, text="Clear All",
                   command=self._clear_history).pack(side="right", padx=P.SM)

        # History treeview
        tree_frame = ttk.Frame(tab, style="TFrame")
        tree_frame.pack(fill="both", expand=True, padx=P.MD, pady=(0, P.MD))

        hist_cols = ("timestamp", "host", "ports", "open", "duration", "status")
        self._hist_tree = ttk.Treeview(tree_frame, columns=hist_cols, show="headings")
        hist_scroll = ttk.Scrollbar(tree_frame, orient="vertical",
                                    command=self._hist_tree.yview)
        self._hist_tree.configure(yscrollcommand=hist_scroll.set)
        hist_scroll.pack(side="right", fill="y")
        self._hist_tree.pack(side="left", fill="both", expand=True)

        hist_widths = {"timestamp": 160, "host": 160, "ports": 80,
                       "open": 60, "duration": 80, "status": 80}
        hist_headers = {"timestamp": "DATE / TIME", "host": "TARGET",
                        "ports": "PORTS", "open": "OPEN",
                        "duration": "DURATION", "status": "STATUS"}
        for col in hist_cols:
            self._hist_tree.heading(col, text=hist_headers[col])
            self._hist_tree.column(col, width=hist_widths[col])

        self._hist_tree.tag_configure("complete", foreground=C.GREEN)
        self._hist_tree.tag_configure("cancelled", foreground=C.AMBER)

        self._load_history()

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self.root, bg=C.BG_HEADER, height=26)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)
        self._status_var = tk.StringVar(value="Ready")
        tk.Label(bar, textvariable=self._status_var,
                 font=F.BODY_XS, fg=C.TEXT_MUTED, bg=C.BG_HEADER,
                 anchor="w").pack(side="left", padx=P.MD)
        tk.Label(bar, text="NetScan v1.0  ·  Python Port Scanner",
                 font=F.BODY_XS, fg=C.TEXT_FAINT, bg=C.BG_HEADER).pack(side="right", padx=P.MD)

    # ── Scan start/stop ───────────────────────────────────────────────────────

    def _on_start_clicked(self) -> None:
        """Called when user presses Start. Validates, then launches scan."""
        config = self._scan_form.get_config()
        if config is None:
            return  # Validation error already shown by the form

        # Resolve hostname → IP (with user feedback)
        self._set_status(f"Resolving {config['host']}…")
        try:
            ip = resolve_host(config["host"])
        except HostResolutionError as e:
            messagebox.showerror("Host Resolution Failed", str(e))
            self._set_status("Ready")
            return

        if ip != config["host"]:
            self._set_status(f"Resolved {config['host']} → {ip}")
        else:
            self._set_status(f"Scanning {ip}…")

        # Create session and stats engine
        self._session = ScanSession(
            host=config["host"], ip=ip, ports=config["ports"])
        self._session.start()

        self._stats = ScanStatsEngine(total_ports=len(config["ports"]))
        self._stats.start()
        self._speed_history.clear()
        self._last_speed_sample = time.time()

        # Reset UI
        self._results_table.clear()
        self._results_table.set_show_closed(config["show_closed"])
        self._stats_panel.reset()
        self._progress_bar.start_pulse(host=config["host"])
        self._charts_panel.clear()
        self._detail_panel.clear()

        # Create scanner
        self._result_queue = queue.Queue()
        self._scanner = PortScanner(
            host=ip,
            ports=config["ports"],
            timeout=config["timeout"],
            num_threads=config["threads"],
            grab_banners=config["grab_banners"],
            result_queue=self._result_queue,
        )

        # Lock the form
        self._is_scanning = True
        self._scan_form.set_scanning(True)

        # Launch scanner in background daemon thread
        self._scan_thread = threading.Thread(
            target=self._run_scanner_thread, daemon=True)
        self._scan_thread.start()

        # Start polling the result queue
        self._progress_bar.start_progress(
            total=len(config["ports"]), host=config["host"])
        self.root.after(CONFIG.gui_poll_interval_ms, self._poll_results)
        self.root.after(CONFIG.stats_tick_ms, self._stats_tick)

    def _on_stop_clicked(self) -> None:
        """User pressed Stop. Set the stop flag and update status."""
        if self._scanner:
            self._scanner.stop()
        if self._session:
            self._session.cancelled = True
        self._set_status("Stopping scan… waiting for active connections to close.")

    def _on_result_selected(self, result) -> None:
        """Called when user clicks a row in the results table."""
        self._detail_panel.show_result(result)

    def _run_scanner_thread(self) -> None:
        """
        Background thread body.
        Runs scanner.start() and then schedules _on_scan_complete on main thread.
        """
        self._scanner.start()
        # Schedule completion handler on the main thread
        self.root.after(0, self._on_scan_complete)

    # ── Result polling ────────────────────────────────────────────────────────

    def _poll_results(self) -> None:
        """
        Called every gui_poll_interval_ms on the main thread.
        Drains up to gui_batch_size results from the queue and updates all widgets.
        """
        if not self._is_scanning:
            return

        processed = 0
        while processed < CONFIG.gui_batch_size:
            try:
                result: ScanResult = self._result_queue.get_nowait()
            except queue.Empty:
                break

            # Update session and stats engine
            self._session.add_result(result)
            self._stats.update(result)

            # Update results table (main thread — safe)
            self._results_table.add_result(result)
            processed += 1

        # Update progress bar
        scanned = self._stats.scanned_count
        total = self._stats.total_ports
        self._progress_bar.update_progress(scanned, self._session.host)

        # Collect speed sample once per second
        now = time.time()
        if now - self._last_speed_sample >= 1.0:
            self._speed_history.append(
                (self._stats.elapsed_seconds, self._stats.speed_per_sec))
            self._last_speed_sample = now

        # Schedule next poll
        self.root.after(CONFIG.gui_poll_interval_ms, self._poll_results)

    def _stats_tick(self) -> None:
        """
        Called every stats_tick_ms on the main thread.
        Refreshes time-based stat labels (speed, ETA, elapsed).
        """
        if not self._is_scanning:
            return
        self._stats_panel.refresh(self._stats)
        self.root.after(CONFIG.stats_tick_ms, self._stats_tick)

    # ── Scan completion ───────────────────────────────────────────────────────

    def _on_scan_complete(self) -> None:
        """
        Called on the main thread once the scanner thread finishes.
        Drains any remaining results, finalises UI, saves history.
        """
        # Drain remaining results (scanner may have finished mid-poll)
        while True:
            try:
                result: ScanResult = self._result_queue.get_nowait()
                self._session.add_result(result)
                self._stats.update(result)
                self._results_table.add_result(result)
            except queue.Empty:
                break

        self._session.finish()
        self._is_scanning = False

        # Final UI updates
        self._progress_bar.finish(self._stats.total_ports)
        self._stats_panel.refresh(self._stats)
        self._scan_form.set_scanning(False)

        cancelled = self._session.cancelled
        open_count = self._stats.open_count
        duration = self._session.duration_seconds

        if cancelled:
            status = (f"Scan stopped  ·  {open_count} open port(s) found  "
                      f"·  {self._session.scanned_count:,} ports scanned  "
                      f"·  {duration:.1f}s")
        else:
            status = (f"Scan complete  ·  {open_count} open port(s) found  "
                      f"·  {self._stats.total_ports:,} ports  "
                      f"·  {duration:.1f}s")
        self._set_status(status)

        # Render charts
        self._charts_panel.render(self._session, self._speed_history)

        # Save to history
        save_scan(self._session)
        self._load_history()

        # Show summary dialog for completed scans
        if not cancelled:
            self._show_scan_summary()

    # ── History tab ───────────────────────────────────────────────────────────

    def _load_history(self) -> None:
        """Reload history from disk and populate the history Treeview."""
        for item in self._hist_tree.get_children():
            self._hist_tree.delete(item)

        history = load_history()
        for record in history:
            ts = record.get("timestamp", "—")[:19].replace("T", " ")
            host = record.get("host", "—")
            ports = f"{record.get('total_ports', 0):,}"
            opened = str(record.get("open_count", 0))
            dur = f"{record.get('duration_s', 0):.1f}s"
            status = "Cancelled" if record.get("cancelled") else "Complete"
            tag = "cancelled" if record.get("cancelled") else "complete"
            self._hist_tree.insert("", "end",
                                   values=(ts, host, ports, opened, dur, status),
                                   tags=(tag,))

    def _clear_history(self) -> None:
        if messagebox.askyesno("Clear History",
                               "Delete all scan history? This cannot be undone."):
            clear_history()
            self._load_history()

    # ── Export ────────────────────────────────────────────────────────────────

    def _export(self, fmt: str) -> None:
        if not self._session or not self._session.results:
            messagebox.showwarning("No Data", "Run a scan first to export results.")
            return

        ext_map = {"txt": ".txt", "json": ".json", "csv": ".csv"}
        ft_map = {
            "txt":  [("Text files", "*.txt"), ("All files", "*.*")],
            "json": [("JSON files", "*.json"), ("All files", "*.*")],
            "csv":  [("CSV files", "*.csv"), ("All files", "*.*")],
        }
        filepath = filedialog.asksaveasfilename(
            defaultextension=ext_map[fmt],
            filetypes=ft_map[fmt],
            initialfile=f"netscan_{self._session.ip}",
        )
        if not filepath:
            return

        try:
            if fmt == "txt":
                export_txt(self._session, filepath)
            elif fmt == "json":
                export_json(self._session, filepath)
            elif fmt == "csv":
                export_csv(self._session, filepath)
            messagebox.showinfo("Export Successful",
                                f"Results saved to:\n{filepath}")
        except ExporterWriteError as e:
            messagebox.showerror("Export Failed", str(e))

    # ── Dialogs ───────────────────────────────────────────────────────────────

    def _show_scan_summary(self) -> None:
        """Pop up a concise summary after a completed scan."""
        if not self._session or not self._stats:
            return
        s = self._session
        st = self._stats
        msg = (
            f"Target:    {s.host}"
            + (f"  ({s.ip})" if s.host != s.ip else "")
            + f"\nPorts:     {s.total_ports:,} scanned"
            + f"\nDuration:  {s.duration_seconds:.1f} seconds"
            + f"\nSpeed:     avg {st.speed_per_sec:.0f} ports/sec"
            + f"\n\nOpen:      {st.open_count:,}"
            + f"\nFiltered:  {st.filtered_count:,}"
            + f"\nClosed:    {st.closed_count:,}"
        )
        messagebox.showinfo("Scan Complete", msg)

    def _show_about(self) -> None:
        messagebox.showinfo(
            "About NetScan",
            "NetScan  v1.0\n\n"
            "A multithreaded TCP port scanner built with Python and Tkinter.\n\n"
            "Stack: Python 3.10+ · Tkinter · Matplotlib\n"
            "Architecture: Polled-queue, thread pool, session-based state\n\n"
            "For educational and authorised testing purposes only.",
        )

    # ── Status bar ────────────────────────────────────────────────────────────

    def _set_status(self, text: str) -> None:
        self._status_var.set(f"  {text}")
