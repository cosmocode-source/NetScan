"""
gui/widgets/scan_form.py
------------------------
Configuration form widget — the top section of the scanner dashboard.

The user fills in:
  - Target host (hostname or IP)
  - Port range (free text or preset dropdown)
  - Thread count (slider)
  - Timeout (slider)
  - Banner grabbing checkbox
  - Show closed ports checkbox

Exposes:
  get_config() -> dict     – validated form values
  set_scanning(bool)       – lock/unlock UI during a scan
  bind_start(callback)     – register Start button handler
  bind_stop(callback)      – register Stop button handler
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional

from gui.theme import C, F, P
from scanner.presets import PRESETS
from scanner.resolver import parse_port_range
from utils.config import CONFIG
from utils.exceptions import InvalidPortConfigurationError


class ScanForm(ttk.Frame):
    """
    Input form for scan configuration.
    Parent widget must have a dark background matching C.BG_PANEL.
    """

    def __init__(self, parent, **kwargs):
        super().__init__(parent, style="Card.TFrame", **kwargs)
        self._start_cb: Optional[Callable] = None
        self._stop_cb: Optional[Callable] = None
        self._build()

    # ── Public API ────────────────────────────────────────────────────────────

    def get_config(self) -> dict:
        """
        Validate and return form values as a dict.
        Returns None if validation fails (and shows an error dialog).

        Returns:
            {
                "host":         str,
                "port_str":     str,
                "ports":        list[int],
                "timeout":      float,
                "threads":      int,
                "grab_banners": bool,
                "show_closed":  bool,
            }
        """
        host = self._host_var.get().strip()
        if not host:
            messagebox.showerror("Input Error", "Please enter a target host or IP address.")
            return None

        port_str = self._port_var.get().strip()
        if not port_str:
            messagebox.showerror("Input Error", "Please enter a port range or select a preset.")
            return None

        try:
            ports = parse_port_range(port_str)
        except InvalidPortConfigurationError as e:
            messagebox.showerror("Port Error", str(e))
            return None

        return {
            "host":         host,
            "port_str":     port_str,
            "ports":        ports,
            "timeout":      round(self._timeout_var.get(), 1),
            "threads":      int(self._threads_var.get()),
            "grab_banners": bool(self._banner_var.get()),
            "show_closed":  bool(self._closed_var.get()),
        }

    def set_scanning(self, is_scanning: bool) -> None:
        """Disable inputs and swap button states during an active scan."""
        state = "disabled" if is_scanning else "normal"
        ro_state = "disabled" if is_scanning else "readonly"
        for widget in (self._host_entry, self._port_entry,
                       self._preset_combo, self._thread_slider,
                       self._timeout_slider):
            widget.config(state=state)
        for cb in (self._banner_check, self._closed_check):
            cb.config(state=state)
        self._start_btn.config(state="disabled" if is_scanning else "normal")
        self._stop_btn.config(state="normal" if is_scanning else "disabled")

    def bind_start(self, callback: Callable) -> None:
        self._start_cb = callback

    def bind_stop(self, callback: Callable) -> None:
        self._stop_cb = callback

    def set_host_display(self, text: str) -> None:
        """Update the host entry field (used after DNS resolution)."""
        self._host_var.set(text)

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.config(padding=(P.LG, P.MD, P.LG, P.MD))

        # Section heading
        ttk.Label(self, text="⬡  SCAN CONFIGURATION",
                  style="Heading.TLabel").grid(
            row=0, column=0, columnspan=6, sticky="w", pady=(0, P.SM))

        ttk.Separator(self, orient="horizontal").grid(
            row=1, column=0, columnspan=6, sticky="ew", pady=(0, P.MD))

        # ── Row 2: Target host ──────────────────────────────────────────────
        ttk.Label(self, text="Target Host", style="Muted.TLabel").grid(
            row=2, column=0, sticky="w", padx=(0, P.SM))
        self._host_var = tk.StringVar(value="127.0.0.1")
        self._host_entry = ttk.Entry(self, textvariable=self._host_var, width=28,
                                     font=F.MONO_SM)
        self._host_entry.grid(row=2, column=1, sticky="ew", padx=(0, P.LG))

        # ── Row 2: Port range ───────────────────────────────────────────────
        ttk.Label(self, text="Port Range", style="Muted.TLabel").grid(
            row=2, column=2, sticky="w", padx=(0, P.SM))
        self._port_var = tk.StringVar(value="1-1024")
        self._port_entry = ttk.Entry(self, textvariable=self._port_var, width=18,
                                     font=F.MONO_SM)
        self._port_entry.grid(row=2, column=3, sticky="ew", padx=(0, P.SM))

        # Preset dropdown
        self._preset_var = tk.StringVar(value="Custom")
        self._preset_combo = ttk.Combobox(
            self, textvariable=self._preset_var,
            values=list(PRESETS.keys()), state="readonly", width=12)
        self._preset_combo.grid(row=2, column=4, sticky="w", padx=(0, P.LG))
        self._preset_combo.bind("<<ComboboxSelected>>", self._on_preset_changed)

        # ── Row 3: Sliders ──────────────────────────────────────────────────
        ttk.Label(self, text="Threads", style="Muted.TLabel").grid(
            row=3, column=0, sticky="w", padx=(0, P.SM), pady=(P.SM, 0))

        self._threads_var = tk.DoubleVar(value=CONFIG.default_threads)
        self._thread_label_var = tk.StringVar(value=str(CONFIG.default_threads))

        thread_frame = ttk.Frame(self, style="Card.TFrame")
        thread_frame.grid(row=3, column=1, sticky="ew", padx=(0, P.LG), pady=(P.SM, 0))
        self._thread_slider = ttk.Scale(
            thread_frame, from_=CONFIG.min_threads, to=CONFIG.max_threads,
            variable=self._threads_var, orient="horizontal", length=160,
            command=lambda v: self._thread_label_var.set(str(int(float(v)))))
        self._thread_slider.pack(side="left")
        ttk.Label(thread_frame, textvariable=self._thread_label_var,
                  style="Panel.TLabel", font=F.MONO_SM, width=4).pack(side="left", padx=(P.SM, 0))

        ttk.Label(self, text="Timeout (s)", style="Muted.TLabel").grid(
            row=3, column=2, sticky="w", padx=(0, P.SM), pady=(P.SM, 0))

        self._timeout_var = tk.DoubleVar(value=CONFIG.default_timeout)
        self._timeout_label_var = tk.StringVar(value=f"{CONFIG.default_timeout:.1f}")

        timeout_frame = ttk.Frame(self, style="Card.TFrame")
        timeout_frame.grid(row=3, column=3, columnspan=2, sticky="ew", pady=(P.SM, 0))
        self._timeout_slider = ttk.Scale(
            timeout_frame, from_=0.3, to=5.0,
            variable=self._timeout_var, orient="horizontal", length=140,
            command=lambda v: self._timeout_label_var.set(f"{float(v):.1f}"))
        self._timeout_slider.pack(side="left")
        ttk.Label(timeout_frame, textvariable=self._timeout_label_var,
                  style="Panel.TLabel", font=F.MONO_SM, width=4).pack(side="left", padx=(P.SM, 0))

        # ── Row 4: Checkboxes ───────────────────────────────────────────────
        self._banner_var = tk.IntVar(value=0)
        self._banner_check = ttk.Checkbutton(
            self, text="Grab banners", variable=self._banner_var)
        self._banner_check.grid(row=4, column=0, columnspan=2,
                                sticky="w", pady=(P.SM, 0))

        self._closed_var = tk.IntVar(value=0)
        self._closed_check = ttk.Checkbutton(
            self, text="Show closed ports in results",
            variable=self._closed_var)
        self._closed_check.grid(row=4, column=2, columnspan=2,
                                sticky="w", pady=(P.SM, 0))

        # ── Row 5: Buttons ──────────────────────────────────────────────────
        btn_frame = ttk.Frame(self, style="Card.TFrame")
        btn_frame.grid(row=4, column=4, columnspan=2, sticky="e", pady=(P.SM, 0))

        self._start_btn = ttk.Button(
            btn_frame, text="▶  START SCAN", style="Accent.TButton",
            command=self._on_start)
        self._start_btn.pack(side="left", padx=(0, P.SM))

        self._stop_btn = ttk.Button(
            btn_frame, text="■  STOP", style="Danger.TButton",
            state="disabled", command=self._on_stop)
        self._stop_btn.pack(side="left")

        # Configure column weights for stretching
        self.columnconfigure(1, weight=1)
        self.columnconfigure(3, weight=1)

    # ── Event handlers ────────────────────────────────────────────────────────

    def _on_preset_changed(self, event=None) -> None:
        preset_name = self._preset_var.get()
        preset_ports = PRESETS.get(preset_name)
        if preset_ports:
            # Set the port entry to "first-last" range display
            self._port_var.set(f"1-{max(preset_ports)}" if len(preset_ports) > 20
                               else ",".join(str(p) for p in preset_ports[:50]))
        else:
            self._port_var.set("")
            self._port_entry.focus()

    def _on_start(self) -> None:
        if self._start_cb:
            self._start_cb()

    def _on_stop(self) -> None:
        if self._stop_cb:
            self._stop_cb()
