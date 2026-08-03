"""
gui/theme.py
------------
Visual design system for NetScan.

ALL colors, fonts, padding, and widget style definitions live here.
No other file should hardcode a hex color or pixel size.

Theme: Dark terminal aesthetic — inspired by the look of professional
security tools (nmap, Wireshark dark mode, mitmproxy).

To apply:
    from gui.theme import apply_theme, C, F, P
    apply_theme(style)           # configure ttk widget styles
    label.config(bg=C.BG_DARK)  # use color constants directly
"""

import tkinter as tk
from tkinter import ttk


class C:
    """Color constants."""
    # ── Backgrounds ──────────────────────────────────────────────────────────
    BG_DARK       = "#0d1117"   # Root window / main bg
    BG_PANEL      = "#161b22"   # Card / panel bg
    BG_INPUT      = "#21262d"   # Entry / Combobox bg
    BG_HEADER     = "#1c2128"   # Table header bg
    BG_HOVER      = "#2d333b"   # Hover state bg

    # ── Borders ───────────────────────────────────────────────────────────────
    BORDER        = "#30363d"   # Widget borders and separators
    BORDER_FOCUS  = "#58a6ff"   # Focused widget border

    # ── Text ─────────────────────────────────────────────────────────────────
    TEXT_PRIMARY  = "#e6edf3"   # Main readable text
    TEXT_MUTED    = "#8b949e"   # Labels, hints, placeholders
    TEXT_FAINT    = "#484f58"   # Disabled / ghost text

    # ── Accent / status ───────────────────────────────────────────────────────
    ACCENT        = "#58a6ff"   # Primary accent (cyan-blue)
    ACCENT_DIM    = "#1f4173"   # Dimmed accent (button hover bg)
    GREEN         = "#3fb950"   # Open port / success
    GREEN_DIM     = "#1a4a26"   # Open port row bg (subtle)
    AMBER         = "#d29922"   # Filtered / warning
    AMBER_DIM     = "#4a3b10"   # Filtered row bg (subtle)
    RED           = "#f85149"   # Closed / error
    RED_DIM       = "#4a1a18"   # Error row bg

    # ── Stat card colors ──────────────────────────────────────────────────────
    STAT_OPEN     = "#3fb950"
    STAT_CLOSED   = "#8b949e"
    STAT_FILTERED = "#d29922"
    STAT_SPEED    = "#58a6ff"
    STAT_ETA      = "#a371f7"   # Purple for time


class F:
    """Font constants."""
    MONO          = ("Courier New", 11)
    MONO_SM       = ("Courier New", 10)
    MONO_LG       = ("Courier New", 13, "bold")
    BODY          = ("Segoe UI", 11)
    BODY_SM       = ("Segoe UI", 10)
    BODY_XS       = ("Segoe UI", 9)
    HEADING       = ("Segoe UI", 13, "bold")
    HEADING_SM    = ("Segoe UI", 11, "bold")
    STAT_VALUE    = ("Segoe UI", 22, "bold")
    STAT_LABEL    = ("Segoe UI", 9)
    TITLE         = ("Segoe UI", 16, "bold")


class P:
    """Padding / spacing constants."""
    XS  = 4
    SM  = 8
    MD  = 12
    LG  = 18
    XL  = 24


def apply_theme(style: ttk.Style) -> None:
    """
    Configure all ttk widget styles to use the dark theme.
    Call once at application startup before any widgets are created.
    """
    style.theme_use("clam")  # "clam" supports color overrides best

    # ── General ──────────────────────────────────────────────────────────────
    style.configure(".",
        background=C.BG_DARK,
        foreground=C.TEXT_PRIMARY,
        font=F.BODY,
        bordercolor=C.BORDER,
        troughcolor=C.BG_INPUT,
        selectbackground=C.ACCENT_DIM,
        selectforeground=C.TEXT_PRIMARY,
        fieldbackground=C.BG_INPUT,
        insertcolor=C.ACCENT,
    )

    # ── Frame ────────────────────────────────────────────────────────────────
    style.configure("TFrame", background=C.BG_DARK)
    style.configure("Panel.TFrame", background=C.BG_PANEL,
                    relief="flat", borderwidth=1)
    style.configure("Card.TFrame", background=C.BG_PANEL)

    # ── Label ────────────────────────────────────────────────────────────────
    style.configure("TLabel", background=C.BG_DARK, foreground=C.TEXT_PRIMARY)
    style.configure("Panel.TLabel", background=C.BG_PANEL)
    style.configure("Muted.TLabel", background=C.BG_PANEL, foreground=C.TEXT_MUTED,
                    font=F.BODY_SM)
    style.configure("Heading.TLabel", background=C.BG_DARK, foreground=C.TEXT_PRIMARY,
                    font=F.HEADING)
    style.configure("Status.TLabel", background=C.BG_HEADER, foreground=C.TEXT_MUTED,
                    font=F.BODY_XS)

    # ── Entry ────────────────────────────────────────────────────────────────
    style.configure("TEntry",
        fieldbackground=C.BG_INPUT,
        foreground=C.TEXT_PRIMARY,
        bordercolor=C.BORDER,
        insertcolor=C.ACCENT,
        padding=(6, 4),
    )
    style.map("TEntry",
        bordercolor=[("focus", C.BORDER_FOCUS)],
        fieldbackground=[("disabled", C.BG_DARK)],
        foreground=[("disabled", C.TEXT_FAINT)],
    )

    # ── Button ───────────────────────────────────────────────────────────────
    style.configure("TButton",
        background=C.BG_INPUT,
        foreground=C.TEXT_PRIMARY,
        bordercolor=C.BORDER,
        padding=(12, 6),
        relief="flat",
    )
    style.map("TButton",
        background=[("active", C.BG_HOVER), ("disabled", C.BG_DARK)],
        foreground=[("disabled", C.TEXT_FAINT)],
    )
    # Accent button (Start Scan)
    style.configure("Accent.TButton",
        background=C.ACCENT_DIM,
        foreground=C.ACCENT,
        bordercolor=C.ACCENT,
        font=F.BODY,
        padding=(16, 8),
    )
    style.map("Accent.TButton",
        background=[("active", "#1b3a6b"), ("disabled", C.BG_DARK)],
        foreground=[("disabled", C.TEXT_FAINT)],
    )
    # Stop button
    style.configure("Danger.TButton",
        background=C.RED_DIM,
        foreground=C.RED,
        bordercolor=C.RED,
        padding=(16, 8),
    )
    style.map("Danger.TButton",
        background=[("active", "#5a1e1b"), ("disabled", C.BG_DARK)],
        foreground=[("disabled", C.TEXT_FAINT)],
    )

    # ── Checkbutton ──────────────────────────────────────────────────────────
    style.configure("TCheckbutton",
        background=C.BG_PANEL,
        foreground=C.TEXT_PRIMARY,
        indicatorcolor=C.BG_INPUT,
    )
    style.map("TCheckbutton",
        background=[("active", C.BG_PANEL)],
        indicatorcolor=[("selected", C.ACCENT)],
    )

    # ── Combobox ─────────────────────────────────────────────────────────────
    style.configure("TCombobox",
        fieldbackground=C.BG_INPUT,
        background=C.BG_INPUT,
        foreground=C.TEXT_PRIMARY,
        bordercolor=C.BORDER,
        arrowcolor=C.TEXT_MUTED,
        padding=(6, 4),
    )
    style.map("TCombobox",
        fieldbackground=[("readonly", C.BG_INPUT)],
        foreground=[("disabled", C.TEXT_FAINT)],
    )

    # ── Scale ────────────────────────────────────────────────────────────────
    style.configure("TScale",
        background=C.BG_PANEL,
        troughcolor=C.BG_INPUT,
        sliderlength=14,
    )

    # ── Progressbar ──────────────────────────────────────────────────────────
    # Must include 'Horizontal' in the name so ttk can find the layout
    style.configure("Scan.Horizontal.TProgressbar",
        troughcolor=C.BG_INPUT,
        background=C.ACCENT,
        bordercolor=C.BORDER,
        thickness=8,
    )

    # ── Treeview ─────────────────────────────────────────────────────────────
    style.configure("Treeview",
        background=C.BG_PANEL,
        foreground=C.TEXT_PRIMARY,
        fieldbackground=C.BG_PANEL,
        bordercolor=C.BORDER,
        rowheight=24,
        font=F.MONO_SM,
    )
    style.configure("Treeview.Heading",
        background=C.BG_HEADER,
        foreground=C.TEXT_MUTED,
        bordercolor=C.BORDER,
        font=F.BODY_SM,
        relief="flat",
    )
    style.map("Treeview",
        background=[("selected", C.ACCENT_DIM)],
        foreground=[("selected", C.ACCENT)],
    )
    style.map("Treeview.Heading",
        background=[("active", C.BG_HOVER)],
    )

    # ── Notebook (tabs) ───────────────────────────────────────────────────────
    style.configure("TNotebook",
        background=C.BG_DARK,
        bordercolor=C.BORDER,
        tabmargins=[0, 0, 0, 0],
    )
    style.configure("TNotebook.Tab",
        background=C.BG_PANEL,
        foreground=C.TEXT_MUTED,
        padding=(14, 6),
        font=F.BODY_SM,
    )
    style.map("TNotebook.Tab",
        background=[("selected", C.BG_DARK), ("active", C.BG_HOVER)],
        foreground=[("selected", C.TEXT_PRIMARY)],
    )

    # ── Scrollbar ────────────────────────────────────────────────────────────
    style.configure("TScrollbar",
        background=C.BG_INPUT,
        troughcolor=C.BG_PANEL,
        arrowcolor=C.TEXT_MUTED,
        bordercolor=C.BORDER,
    )
    style.map("TScrollbar",
        background=[("active", C.BG_HOVER)],
    )

    # ── Separator ────────────────────────────────────────────────────────────
    style.configure("TSeparator", background=C.BORDER)
