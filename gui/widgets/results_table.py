"""
gui/widgets/results_table.py
-----------------------------
Scrollable, sortable results table built on ttk.Treeview.

Features:
  - Color-coded rows: green (open), amber (filtered), muted (closed)
  - Click any column header to sort (toggles asc/desc)
  - Right-click context menu: copy port, copy banner, copy IP:port
  - Filter bar above the table (by state or text search)
  - Auto-fit column widths on first results
  - Thread-safe: all updates go through add_result() on main thread

Usage in app.py:
    table = ResultsTable(parent)
    table.clear()
    # In GUI poll loop (main thread only):
    table.add_result(scan_result)
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Optional

from gui.theme import C, F, P
from scanner.engine import ScanResult
from utils.config import CONFIG


class ResultsTable(ttk.Frame):
    """
    Treeview-based results table with filtering, sorting, and context menu.
    """

    COLUMNS = ("port", "protocol", "state", "service", "banner")
    COL_WIDTHS = {"port": 70, "protocol": 75, "state": 80,
                  "service": 100, "banner": 400}
    COL_HEADERS = {"port": "PORT", "protocol": "PROTO", "state": "STATE",
                   "service": "SERVICE", "banner": "BANNER"}

    def __init__(self, parent, show_closed: bool = False, **kwargs):
        super().__init__(parent, style="TFrame", **kwargs)
        self._show_closed = show_closed
        self._all_results: List[ScanResult] = []
        self._sort_col: Optional[str] = None
        self._sort_asc: bool = True
        self._filter_text: str = ""
        self._filter_state: str = "All"
        self._selection_callback = None
        self._build()

    # ── Public API ────────────────────────────────────────────────────────────

    def bind_selection(self, callback) -> None:
        """
        Register a callback to fire when the user selects a row.
        Signature: callback(result: ScanResult)
        """
        self._selection_callback = callback

    def clear(self) -> None:
        """Remove all rows. Called at the start of each new scan."""
        for item in self._tree.get_children():
            self._tree.delete(item)
        self._all_results.clear()
        self._row_count_var.set("0 results")

    def add_result(self, result: ScanResult) -> None:
        """
        Insert one result into the table (must be called from main thread).
        Applies current filter before inserting.
        """
        self._all_results.append(result)

        if not self._passes_filter(result):
            return

        self._insert_row(result)
        count = len(self._tree.get_children())
        self._row_count_var.set(f"{count:,} result{'s' if count != 1 else ''}")

    def set_show_closed(self, show: bool) -> None:
        """Toggle whether closed ports are shown. Triggers a full re-render."""
        self._show_closed = show
        self._rerender()

    def get_visible_results(self) -> List[ScanResult]:
        """Return only the ScanResult objects currently visible in the table."""
        visible = []
        for item_id in self._tree.get_children():
            tag_data = self._tree.item(item_id, "values")
            port = int(tag_data[0])
            for r in self._all_results:
                if r.port == port:
                    visible.append(r)
                    break
        return visible

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build(self) -> None:
        # ── Filter bar ────────────────────────────────────────────────────────
        filter_bar = ttk.Frame(self, style="Card.TFrame", padding=(P.SM, P.XS))
        filter_bar.pack(fill="x")

        ttk.Label(filter_bar, text="Filter:", style="Muted.TLabel",
                  font=F.BODY_SM).pack(side="left", padx=(0, P.XS))

        # State dropdown
        self._state_filter_var = tk.StringVar(value="All")
        state_combo = ttk.Combobox(
            filter_bar, textvariable=self._state_filter_var,
            values=["All", "Open", "Filtered", "Closed"],
            state="readonly", width=9, font=F.BODY_SM)
        state_combo.pack(side="left", padx=(0, P.MD))
        state_combo.bind("<<ComboboxSelected>>", self._on_filter_changed)

        # Text search
        ttk.Label(filter_bar, text="Search:", style="Muted.TLabel",
                  font=F.BODY_SM).pack(side="left", padx=(0, P.XS))
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", self._on_filter_changed)
        search_entry = ttk.Entry(filter_bar, textvariable=self._search_var,
                                 width=20, font=F.MONO_SM)
        search_entry.pack(side="left")

        # Result count label
        self._row_count_var = tk.StringVar(value="0 results")
        ttk.Label(filter_bar, textvariable=self._row_count_var,
                  style="Muted.TLabel", font=F.BODY_SM).pack(side="right")

        # ── Treeview + scrollbar ──────────────────────────────────────────────
        tree_frame = ttk.Frame(self, style="TFrame")
        tree_frame.pack(fill="both", expand=True)

        self._tree = ttk.Treeview(
            tree_frame, columns=self.COLUMNS, show="headings",
            selectmode="browse")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical",
                                  command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self._tree.pack(side="left", fill="both", expand=True)

        # Configure columns and headers
        for col in self.COLUMNS:
            self._tree.heading(col, text=self.COL_HEADERS[col],
                               command=lambda c=col: self._sort_by(c))
            anchor = "center" if col in ("port", "protocol", "state") else "w"
            self._tree.column(col, width=self.COL_WIDTHS[col],
                               anchor=anchor, stretch=(col == "banner"))

        # Row tags for color coding
        self._tree.tag_configure("open",
            foreground=C.GREEN, background=C.GREEN_DIM)
        self._tree.tag_configure("filtered",
            foreground=C.AMBER, background=C.AMBER_DIM)
        self._tree.tag_configure("closed",
            foreground=C.TEXT_FAINT)
        self._tree.tag_configure("open_alt",
            foreground=C.GREEN, background="#1e3d25")

        # Right-click context menu
        self._context_menu = tk.Menu(self, tearoff=0,
                                     bg=C.BG_PANEL, fg=C.TEXT_PRIMARY,
                                     activebackground=C.ACCENT_DIM,
                                     activeforeground=C.ACCENT,
                                     font=F.BODY_SM, borderwidth=1,
                                     relief="flat")
        self._context_menu.add_command(label="Copy Port",
                                       command=self._copy_port)
        self._context_menu.add_command(label="Copy IP:Port",
                                       command=self._copy_ip_port)
        self._context_menu.add_command(label="Copy Banner",
                                       command=self._copy_banner)
        self._tree.bind("<Button-3>", self._show_context_menu)
        # Left-click row selection -> detail panel
        self._tree.bind("<<TreeviewSelect>>", self._on_tree_select)

    # ── Filter logic ──────────────────────────────────────────────────────────

    def _passes_filter(self, result: ScanResult) -> bool:
        """Return True if this result should be shown given current filters."""
        # State filter
        state_filter = self._state_filter_var.get().lower()
        if state_filter != "all" and result.state != state_filter:
            return False

        # Closed ports setting
        if not self._show_closed and result.state == "closed":
            return False

        # Text search
        search = self._search_var.get().strip().lower()
        if search:
            haystack = f"{result.port} {result.service} {result.banner}".lower()
            if search not in haystack:
                return False

        return True

    def _on_filter_changed(self, *args) -> None:
        """Re-render table when filter settings change."""
        self._rerender()

    def _rerender(self) -> None:
        """Clear and re-insert all stored results applying current filters."""
        for item in self._tree.get_children():
            self._tree.delete(item)
        for result in self._all_results:
            if self._passes_filter(result):
                self._insert_row(result)
        count = len(self._tree.get_children())
        self._row_count_var.set(f"{count:,} result{'s' if count != 1 else ''}")

    # ── Row insertion ─────────────────────────────────────────────────────────

    def _insert_row(self, result: ScanResult) -> None:
        """Insert a single ScanResult row (main thread only)."""
        if len(self._tree.get_children()) >= CONFIG.max_results_displayed:
            return

        values = (
            result.port,
            "TCP",
            result.state.upper(),
            result.service or "—",
            result.banner or "—",
        )
        tag = result.state  # "open", "closed", "filtered"
        self._tree.insert("", "end", values=values, tags=(tag,))

    # ── Sorting ───────────────────────────────────────────────────────────────

    def _sort_by(self, col: str) -> None:
        """Sort the visible rows by column. Clicking again reverses order."""
        if self._sort_col == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            self._sort_asc = True

        # Collect all rows as (values, tags)
        rows = [(self._tree.set(child, col), child)
                for child in self._tree.get_children("")]

        # Numeric sort for port column, string for others
        reverse = not self._sort_asc
        try:
            rows.sort(key=lambda x: int(x[0]) if col == "port" else x[0].lower(),
                      reverse=reverse)
        except ValueError:
            rows.sort(key=lambda x: x[0].lower(), reverse=reverse)

        for idx, (_, child) in enumerate(rows):
            self._tree.move(child, "", idx)

        # Update header arrow
        for c in self.COLUMNS:
            arrow = ""
            if c == col:
                arrow = "  ↑" if self._sort_asc else "  ↓"
            self._tree.heading(c, text=self.COL_HEADERS[c] + arrow)

    # ── Context menu ──────────────────────────────────────────────────────────

    def _show_context_menu(self, event) -> None:
        row = self._tree.identify_row(event.y)
        if row:
            self._tree.selection_set(row)
            try:
                self._context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                self._context_menu.grab_release()

    def _selected_values(self):
        sel = self._tree.selection()
        if sel:
            return self._tree.item(sel[0], "values")
        return None

    def _copy_port(self) -> None:
        vals = self._selected_values()
        if vals:
            self._tree.clipboard_clear()
            self._tree.clipboard_append(str(vals[0]))

    def _copy_ip_port(self) -> None:
        vals = self._selected_values()
        if vals:
            # Look up the IP from stored results
            port = int(vals[0])
            for r in self._all_results:
                if r.port == port:
                    self._tree.clipboard_clear()
                    self._tree.clipboard_append(f"{r.ip}:{r.port}")
                    break

    def _copy_banner(self) -> None:
        vals = self._selected_values()
        if vals and vals[4] != "—":
            self._tree.clipboard_clear()
            self._tree.clipboard_append(str(vals[4]))

    def _on_tree_select(self, event=None) -> None:
        """Fire the selection callback with the matching ScanResult."""
        if not self._selection_callback:
            return
        vals = self._selected_values()
        if not vals:
            return
        port = int(vals[0])
        state = vals[2].lower()   # "OPEN" -> "open"
        # Find matching result (port + state to avoid confusion if multiple scans)
        for r in self._all_results:
            if r.port == port and r.state == state:
                self._selection_callback(r)
                return
        # Fallback: match by port only
        for r in self._all_results:
            if r.port == port:
                self._selection_callback(r)
                return

