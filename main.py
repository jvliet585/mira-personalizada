"""Mira X - Lightweight Valorant/OP.GG Crosshair Overlay with Dark Gaming UI."""

import ctypes
import os
import sys
import tkinter as tk
from tkinter import colorchooser, messagebox, simpledialog, ttk
import webbrowser
from typing import Callable, Dict, List, Optional

from crosshair_parser import CrosshairConfig, parse_valorant_code
from overlay import CrosshairOverlay, draw_crosshair_on_canvas, enable_dpi_awareness
from presets import load_presets, save_presets

# Virtual-Key codes for global hotkeys
VK_F8 = 0x77
VK_F9 = 0x78
VK_INSERT = 0x2D

# Crosshair X inspired dark-red palette
BG_ROOT = "#090B0E"
BG_SIDEBAR = "#0E1015"
BG_CARD = "#12151C"
BG_ELEM = "#181C25"
BG_INPUT = "#0E1117"
BORDER_SUBTLE = "#232836"
RED_ACCENT = "#E5242E"
RED_BRIGHT = "#FF2D2D"
RED_HOVER = "#C91C25"
FG_TEXT = "#F0F2F5"
FG_MUTED = "#7F8796"


class RedSlider(tk.Canvas):
    """Custom sleek red-accent slider matching the Crosshair X UI."""

    def __init__(
        self,
        parent: tk.Widget,
        min_val: float,
        max_val: float,
        value: float,
        step: float = 1.0,
        on_change: Optional[Callable[[float], None]] = None,
        width: int = 230,
        height: int = 22,
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=BG_CARD,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.min_val = min_val
        self.max_val = max_val
        self.step = step
        self.value = value
        self.on_change = on_change
        self.pad = 10

        self.bind("<Button-1>", self._on_drag)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<Configure>", lambda _e: self._redraw())
        self._redraw()

    def set(self, val: float) -> None:
        self.value = max(self.min_val, min(self.max_val, val))
        self._redraw()

    def _on_drag(self, event: tk.Event) -> None:
        w = max(self.winfo_width(), 40)
        usable = w - 2 * self.pad
        ratio = max(0.0, min(1.0, (event.x - self.pad) / usable))
        raw = self.min_val + ratio * (self.max_val - self.min_val)
        snapped = round(raw / self.step) * self.step
        snapped = max(self.min_val, min(self.max_val, round(snapped, 4)))
        if snapped != self.value:
            self.value = snapped
            self._redraw()
            if self.on_change:
                self.on_change(self.value)

    def _redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 40)
        h = max(self.winfo_height(), 22)
        cy = h // 2
        usable = w - 2 * self.pad
        ratio = (self.value - self.min_val) / max(1e-6, (self.max_val - self.min_val))
        tx = self.pad + ratio * usable

        # Base track
        self.create_line(self.pad, cy, w - self.pad, cy, fill="#2A2F3D", width=3, capstyle=tk.ROUND)
        # Active red track
        if tx > self.pad:
            self.create_line(self.pad, cy, tx, cy, fill=RED_ACCENT, width=3, capstyle=tk.ROUND)
        # Outer glow + white/red thumb
        self.create_oval(tx - 6, cy - 6, tx + 6, cy + 6, fill=RED_BRIGHT, outline="")
        self.create_oval(tx - 3, cy - 3, tx + 3, cy + 3, fill="#FFFFFF", outline="")


class CrosshairApp:
    """Main Crosshair X inspired UI + Win32 click-through overlay."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("MIRA X — Overlay Personalizado")
        self.root.geometry("980x640")
        self.root.resizable(False, False)
        self.root.configure(bg=BG_ROOT)
        self._set_window_icon()

        self.presets: List[Dict[str, str]] = load_presets()
        self.current_preset_idx = 0
        self.current_cfg = parse_valorant_code(self.presets[0]["code"])
        self.preview_mode = "dark"  # "dark", "grid", "light"
        self.panel_visible = True
        self.active_nav = "CROSSHAIRS"

        # Variables
        self.code_var = tk.StringVar(value=self.presets[0]["code"])
        self.style_var = tk.StringVar(value="Cross")
        self.outline_var = tk.BooleanVar(value=self.current_cfg.outlines)
        self.active_profile_var = tk.StringVar(value=self.presets[0]["name"].upper())
        self.status_var = tk.StringVar(value="STATUS: ACTIVE")

        # Overlay state
        self.scale = 1.0
        self.alpha = 1.0
        self.offset_x = 0
        self.offset_y = 0

        self.overlay = CrosshairOverlay(self.root)

        self.nav_buttons: Dict[str, tk.Frame] = {}
        self.preset_shape_btns: Dict[str, tk.Button] = {}
        self.center_pages: Dict[str, tk.Frame] = {}

        self._setup_styles()
        self._build_layout()
        self._select_preset(0)

        self._prev_keys = {VK_F8: False, VK_F9: False, VK_INSERT: False}
        self._poll_hotkeys()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _set_window_icon(self) -> None:
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base_dir, "icon.ico")
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except tk.TclError:
                pass

    def _setup_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox",
            fieldbackground=BG_INPUT,
            background=BG_ELEM,
            foreground=FG_TEXT,
            arrowcolor=FG_TEXT,
            bordercolor=BORDER_SUBTLE,
        )
        style.configure("Dark.TCheckbutton", background=BG_CARD, foreground=FG_TEXT, font=("Segoe UI", 9))
        style.map("Dark.TCheckbutton", background=[("active", BG_CARD)])

    def _build_layout(self) -> None:
        # Top + Main Container
        body = tk.Frame(self.root, bg=BG_ROOT)
        body.pack(fill="both", expand=True)

        # 1. LEFT SIDEBAR
        sidebar = tk.Frame(body, bg=BG_SIDEBAR, width=180, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=BG_SIDEBAR, pady=16, padx=14)
        brand.pack(fill="x")
        tk.Label(brand, text="≡  MIRA", bg=BG_SIDEBAR, fg=FG_TEXT, font=("Segoe UI", 12, "bold")).pack(side="left")
        tk.Label(brand, text=" X", bg=BG_SIDEBAR, fg=RED_BRIGHT, font=("Segoe UI", 12, "bold")).pack(side="left")

        tk.Frame(sidebar, bg=BORDER_SUBTLE, height=1).pack(fill="x", pady=(0, 8))

        for nav_id, icon_txt, label in (
            ("CROSSHAIRS", "┼", "CROSSHAIRS"),
            ("PROFILES", "▤", "PROFILES (OP.GG)"),
            ("OVERLAY", "◫", "OVERLAY"),
            ("HOTKEYS", "⌨", "HOTKEYS"),
        ):
            self._add_nav_item(sidebar, nav_id, icon_txt, label)

        # Bottom Active Profile box
        prof_box = tk.Frame(sidebar, bg=BG_SIDEBAR, padx=14, pady=14)
        prof_box.pack(side="bottom", fill="x")
        tk.Frame(prof_box, bg=BORDER_SUBTLE, height=1).pack(fill="x", pady=(0, 10))
        tk.Label(prof_box, text="ACTIVE PROFILE", bg=BG_SIDEBAR, fg=RED_ACCENT, font=("Segoe UI", 7, "bold")).pack(
            anchor="w"
        )
        tk.Label(
            prof_box,
            textvariable=self.active_profile_var,
            bg=BG_SIDEBAR,
            fg=FG_TEXT,
            font=("Segoe UI", 9, "bold"),
            wraplength=150,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

        # 2. RIGHT COLUMN (Preview + Layers + Apply)
        right_col = tk.Frame(body, bg=BG_ROOT, width=290, padx=10, pady=10)
        right_col.pack(side="right", fill="y")
        right_col.pack_propagate(False)
        self._build_right_column(right_col)

        # 3. CENTER COLUMN (Switchable pages)
        center_col = tk.Frame(body, bg=BG_ROOT, padx=6, pady=10)
        center_col.pack(side="left", fill="both", expand=True)

        self._build_crosshairs_page(center_col)
        self._build_profiles_page(center_col)
        self._build_overlay_page(center_col)
        self._build_hotkeys_page(center_col)
        self._switch_nav("CROSSHAIRS")

        # 4. BOTTOM STATUS BAR
        status_bar = tk.Frame(self.root, bg="#07080B", height=26, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        status_bar.pack(side="bottom", fill="x")
        status_bar.pack_propagate(False)

        self.status_dot = tk.Label(status_bar, text="●", bg="#07080B", fg=RED_BRIGHT, font=("Segoe UI", 9))
        self.status_dot.pack(side="left", padx=(14, 4))
        tk.Label(status_bar, textvariable=self.status_var, bg="#07080B", fg=RED_ACCENT, font=("Segoe UI", 8, "bold")).pack(
            side="left"
        )
        tk.Label(status_bar, text="MIRA X  v2.0  |  OP.GG COMPATIBLE", bg="#07080B", fg=FG_MUTED, font=("Segoe UI", 8)).pack(
            side="right", padx=14
        )

    def _add_nav_item(self, parent: tk.Frame, nav_id: str, icon_txt: str, label: str) -> None:
        row = tk.Frame(parent, bg=BG_SIDEBAR, cursor="hand2")
        row.pack(fill="x", pady=2)

        indicator = tk.Frame(row, bg=BG_SIDEBAR, width=3)
        indicator.pack(side="left", fill="y")

        lbl = tk.Label(
            row,
            text=f"  {icon_txt}   {label}",
            bg=BG_SIDEBAR,
            fg=FG_MUTED,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            pady=9,
        )
        lbl.pack(side="left", fill="x", expand=True)

        for w in (row, lbl):
            w.bind("<Button-1>", lambda _e, n=nav_id: self._switch_nav(n))

        self.nav_buttons[nav_id] = row

    def _switch_nav(self, nav_id: str) -> None:
        self.active_nav = nav_id
        for nid, frame in self.nav_buttons.items():
            children = frame.winfo_children()
            indicator, lbl = children[0], children[1]
            if nid == nav_id:
                frame.configure(bg="#191318")
                indicator.configure(bg=RED_BRIGHT)
                lbl.configure(bg="#191318", fg=FG_TEXT)
            else:
                frame.configure(bg=BG_SIDEBAR)
                indicator.configure(bg=BG_SIDEBAR)
                lbl.configure(bg=BG_SIDEBAR, fg=FG_MUTED)

        for pid, page in self.center_pages.items():
            if pid == nav_id:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()

    def _make_card(self, parent: tk.Widget, title: str) -> tk.Frame:
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BORDER_SUBTLE, highlightthickness=1, padx=12, pady=10)
        card.pack(fill="x", pady=(0, 8))
        tk.Label(card, text=title, bg=BG_CARD, fg=RED_ACCENT, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 8))
        return card

    def _build_crosshairs_page(self, parent: tk.Frame) -> None:
        page = tk.Frame(parent, bg=BG_ROOT)
        self.center_pages["CROSSHAIRS"] = page

        # PRESETS BAR
        presets_card = self._make_card(page, "PRESETS")
        row = tk.Frame(presets_card, bg=BG_CARD)
        row.pack(fill="x")

        shapes = [
            ("dot", "•  DOT"),
            ("cross", "+  CROSS"),
            ("circle", "○  CIRCLE"),
            ("x", "✕  X"),
            ("star", "✳  STAR"),
        ]
        for style_key, label in shapes:
            btn = tk.Button(
                row,
                text=label,
                command=lambda s=style_key: self._set_shape_style(s),
                bg=BG_ELEM,
                fg=FG_TEXT,
                activebackground="#23181C",
                activeforeground=FG_TEXT,
                relief="flat",
                highlightthickness=1,
                highlightbackground=BORDER_SUBTLE,
                padx=10,
                pady=6,
                cursor="hand2",
                font=("Segoe UI", 8, "bold"),
            )
            btn.pack(side="left", fill="x", expand=True, padx=3)
            self.preset_shape_btns[style_key] = btn

        # GENERAL CARD
        gen = self._make_card(page, "GENERAL")

        # Style dropdown
        r_style = tk.Frame(gen, bg=BG_CARD)
        r_style.pack(fill="x", pady=3)
        tk.Label(r_style, text="Style", bg=BG_CARD, fg=FG_MUTED, width=16, anchor="w", font=("Segoe UI", 9)).pack(
            side="left"
        )
        self.style_combo = ttk.Combobox(
            r_style,
            textvariable=self.style_var,
            values=["Cross", "Dot", "Circle", "X", "Star"],
            state="readonly",
            style="Dark.TCombobox",
            width=18,
        )
        self.style_combo.pack(side="left")
        self.style_combo.bind("<<ComboboxSelected>>", self._on_style_combo)

        # Color row
        r_col = tk.Frame(gen, bg=BG_CARD)
        r_col.pack(fill="x", pady=4)
        tk.Label(r_col, text="Color", bg=BG_CARD, fg=FG_MUTED, width=16, anchor="w", font=("Segoe UI", 9)).pack(side="left")
        self.color_swatch = tk.Button(
            r_col, bg=self.current_cfg.color, width=3, relief="flat", cursor="hand2", command=self._pick_main_color
        )
        self.color_swatch.pack(side="left", padx=(0, 8))
        self.color_hex_lbl = tk.Label(
            r_col, text=self.current_cfg.color, bg=BG_INPUT, fg=FG_TEXT, padx=8, pady=2, font=("Consolas", 9)
        )
        self.color_hex_lbl.pack(side="left")

        # Outline enable
        r_out = tk.Frame(gen, bg=BG_CARD)
        r_out.pack(fill="x", pady=3)
        tk.Label(r_out, text="Outline", bg=BG_CARD, fg=FG_MUTED, width=16, anchor="w", font=("Segoe UI", 9)).pack(
            side="left"
        )
        ttk.Checkbutton(r_out, text="Enable", variable=self.outline_var, style="Dark.TCheckbutton", command=self._on_outline_toggle).pack(
            side="left"
        )

        # Outline Color
        r_ocol = tk.Frame(gen, bg=BG_CARD)
        r_ocol.pack(fill="x", pady=4)
        tk.Label(r_ocol, text="Outline Color", bg=BG_CARD, fg=FG_MUTED, width=16, anchor="w", font=("Segoe UI", 9)).pack(
            side="left"
        )
        self.outline_swatch = tk.Button(
            r_ocol, bg=self.current_cfg.outline_color, width=3, relief="flat", cursor="hand2", command=self._pick_outline_color
        )
        self.outline_swatch.pack(side="left", padx=(0, 8))
        self.outline_hex_lbl = tk.Label(
            r_ocol, text=self.current_cfg.outline_color, bg=BG_INPUT, fg=FG_TEXT, padx=8, pady=2, font=("Consolas", 9)
        )
        self.outline_hex_lbl.pack(side="left")

        # Red Sliders: Thickness, Gap, Size, Opacity
        self.thick_val_lbl, self.thick_slider = self._add_general_slider(gen, "Thickness", 1, 10, 1, self._on_thick)
        self.gap_val_lbl, self.gap_slider = self._add_general_slider(gen, "Gap", 0, 20, 1, self._on_gap)
        self.size_val_lbl, self.size_slider = self._add_general_slider(gen, "Size", 0, 24, 1, self._on_size)
        self.opac_val_lbl, self.opac_slider = self._add_general_slider(gen, "Opacity", 10, 100, 5, self._on_opacity)

        # OP.GG IMPORT CARD
        opgg = self._make_card(page, "OP.GG / VALORANT CODE")
        code_row = tk.Frame(opgg, bg=BG_CARD)
        code_row.pack(fill="x")
        tk.Entry(
            code_row,
            textvariable=self.code_var,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief="flat",
            font=("Consolas", 9),
        ).pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 6))

        tk.Button(
            code_row,
            text="APLICAR",
            command=self._apply_code_from_entry,
            bg=RED_ACCENT,
            fg="#FFFFFF",
            activebackground=RED_HOVER,
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", padx=(0, 4))

        tk.Button(
            code_row,
            text="OP.GG ↗",
            command=lambda: webbrowser.open("https://op.gg/es/valorant/crosshairs"),
            bg=BG_ELEM,
            fg=FG_TEXT,
            relief="flat",
            padx=10,
            pady=5,
            cursor="hand2",
            font=("Segoe UI", 8, "bold"),
        ).pack(side="right")

    def _add_general_slider(
        self,
        parent: tk.Frame,
        label: str,
        min_v: float,
        max_v: float,
        step: float,
        cb: Callable[[float], None],
    ):
        row = tk.Frame(parent, bg=BG_CARD)
        row.pack(fill="x", pady=3)
        tk.Label(row, text=label, bg=BG_CARD, fg=FG_MUTED, width=16, anchor="w", font=("Segoe UI", 9)).pack(side="left")

        val_lbl = tk.Label(row, text="0", bg=BG_INPUT, fg=FG_TEXT, width=5, pady=2, font=("Consolas", 9))
        val_lbl.pack(side="left", padx=(0, 10))

        slider = RedSlider(row, min_v, max_v, min_v, step=step, on_change=cb)
        slider.pack(side="left", fill="x", expand=True)
        return val_lbl, slider

    def _build_profiles_page(self, parent: tk.Frame) -> None:
        page = tk.Frame(parent, bg=BG_ROOT)
        self.center_pages["PROFILES"] = page

        card = self._make_card(page, "SAVED PROFILES (OP.GG / PRO)")
        self.preset_list = tk.Listbox(
            card,
            bg=BG_INPUT,
            fg=FG_TEXT,
            selectbackground=RED_ACCENT,
            selectforeground="#FFFFFF",
            relief="flat",
            highlightthickness=0,
            font=("Segoe UI", 10),
            height=15,
            activestyle="none",
        )
        self.preset_list.pack(fill="both", expand=True, pady=(0, 10))
        self.preset_list.bind("<<ListboxSelect>>", self._on_preset_select)
        self._refresh_preset_list()

        btns = tk.Frame(card, bg=BG_CARD)
        btns.pack(fill="x")
        tk.Button(
            btns,
            text="+ GUARDAR MIRA ACTUAL",
            command=self._save_current_preset,
            bg=RED_ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        tk.Button(
            btns,
            text="ELIMINAR",
            command=self._delete_selected_preset,
            bg=BG_ELEM,
            fg=FG_TEXT,
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            font=("Segoe UI", 9),
        ).pack(side="right")

    def _build_overlay_page(self, parent: tk.Frame) -> None:
        page = tk.Frame(parent, bg=BG_ROOT)
        self.center_pages["OVERLAY"] = page

        card = self._make_card(page, "OVERLAY POSITION & SCALE")
        self.scale_lbl, self.scale_slider = self._add_general_slider(card, "Scale (x)", 0.5, 3.0, 0.1, self._on_scale_change)
        self.ox_lbl, self.ox_slider = self._add_general_slider(card, "Offset X (px)", -25, 25, 1, self._on_ox_change)
        self.oy_lbl, self.oy_slider = self._add_general_slider(card, "Offset Y (px)", -25, 25, 1, self._on_oy_change)

        self.scale_lbl.configure(text="1.0")
        self.scale_slider.set(1.0)
        self.ox_lbl.configure(text="0")
        self.ox_slider.set(0)
        self.oy_lbl.configure(text="0")
        self.oy_slider.set(0)

        tips = self._make_card(page, "RECOMENDACIONES PARA JUEGOS")
        tk.Label(
            tips,
            text=(
                "• Left 4 Dead 2 / CS2 / Fortnite: Usa modo 'Ventana sin bordes' (Borderless)\n"
                "  para que el overlay se vea siempre encima sin parpadeos.\n"
                "• En CS2 o L4D2 puedes ocultar la mira original escribiendo 'crosshair 0' en consola.\n"
                "• Este overlay NO lee memoria ni inyecta DLLs: es 100% seguro con VAC / EAC."
            ),
            bg=BG_CARD,
            fg=FG_MUTED,
            justify="left",
            font=("Segoe UI", 9),
        ).pack(anchor="w")

    def _build_hotkeys_page(self, parent: tk.Frame) -> None:
        page = tk.Frame(parent, bg=BG_ROOT)
        self.center_pages["HOTKEYS"] = page

        card = self._make_card(page, "GLOBAL HOTKEYS")
        for key, desc in (
            ("F8", "Mostrar / Ocultar la mira en pantalla"),
            ("F9", "Cambiar al siguiente preset guardado"),
            ("Insert (Ins)", "Ocultar / Mostrar este panel de configuración"),
        ):
            r = tk.Frame(card, bg=BG_ELEM, padx=10, pady=8)
            r.pack(fill="x", pady=4)
            tk.Label(r, text=key, bg=RED_ACCENT, fg="#FFFFFF", padx=10, pady=2, font=("Consolas", 9, "bold")).pack(side="left")
            tk.Label(r, text=desc, bg=BG_ELEM, fg=FG_TEXT, font=("Segoe UI", 9)).pack(side="left", padx=12)

    def _build_right_column(self, parent: tk.Frame) -> None:
        # PREVIEW CARD
        prev_card = self._make_card(parent, "PREVIEW")
        self.preview_canvas = tk.Canvas(
            prev_card,
            width=242,
            height=220,
            bg="#0A0C10",
            highlightthickness=0,
            bd=0,
        )
        self.preview_canvas.pack(pady=(0, 8))

        p_btns = tk.Frame(prev_card, bg=BG_CARD)
        p_btns.pack(fill="x")
        for mode, lbl in (("dark", "Oscuro"), ("grid", "Cuadrícula"), ("light", "Claro")):
            tk.Button(
                p_btns,
                text=lbl,
                command=lambda m=mode: self._set_preview_mode(m),
                bg=BG_ELEM,
                fg=FG_MUTED,
                relief="flat",
                padx=8,
                pady=3,
                cursor="hand2",
                font=("Segoe UI", 8),
            ).pack(side="left", fill="x", expand=True, padx=2)

        # LAYERS CARD
        layers_card = self._make_card(parent, "LAYERS")
        self.layer_inner_btn = self._add_layer_row(layers_card, "INNER LINES", self._toggle_inner_layer)
        self.layer_dot_btn = self._add_layer_row(layers_card, "CENTER DOT", self._toggle_dot_layer)
        self.layer_outer_btn = self._add_layer_row(layers_card, "OUTER LINES", self._toggle_outer_layer)

        # ACTION BUTTONS (BOTTOM RIGHT)
        actions = tk.Frame(parent, bg=BG_ROOT)
        actions.pack(side="bottom", fill="x", pady=(6, 0))

        tk.Button(
            actions,
            text="GUARDAR",
            command=self._save_current_preset,
            bg=BG_ELEM,
            fg=FG_TEXT,
            relief="flat",
            padx=10,
            pady=9,
            cursor="hand2",
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        tk.Button(
            actions,
            text="OCULTAR PANEL",
            command=self._toggle_panel,
            bg=BG_ELEM,
            fg=FG_TEXT,
            relief="flat",
            padx=8,
            pady=9,
            cursor="hand2",
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.apply_btn = tk.Button(
            actions,
            text="⚡ ACTIVA",
            command=self._toggle_overlay,
            bg=RED_ACCENT,
            fg="#FFFFFF",
            activebackground=RED_HOVER,
            relief="flat",
            padx=12,
            pady=9,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
        )
        self.apply_btn.pack(side="right", fill="x", expand=True)

    def _add_layer_row(self, parent: tk.Frame, name: str, toggle_cb: Callable[[], None]) -> tk.Button:
        row = tk.Frame(parent, bg=BG_ELEM, padx=10, pady=6)
        row.pack(fill="x", pady=3)
        tk.Label(row, text=name, bg=BG_ELEM, fg=FG_TEXT, font=("Segoe UI", 8, "bold")).pack(side="left")
        btn = tk.Button(
            row,
            text="ON",
            command=toggle_cb,
            bg=RED_ACCENT,
            fg="#FFFFFF",
            relief="flat",
            width=5,
            cursor="hand2",
            font=("Segoe UI", 8, "bold"),
        )
        btn.pack(side="right")
        return btn

    # ---- Logic & Callbacks ----

    def _sync_ui_from_config(self) -> None:
        cfg = self.current_cfg
        style_map = {"cross": "Cross", "dot": "Dot", "circle": "Circle", "x": "X", "star": "Star"}
        self.style_var.set(style_map.get(cfg.style, "Cross"))
        for k, btn in self.preset_shape_btns.items():
            btn.configure(highlightbackground=RED_BRIGHT if k == cfg.style else BORDER_SUBTLE)

        self.color_swatch.configure(bg=cfg.color)
        self.color_hex_lbl.configure(text=cfg.color)
        self.outline_var.set(cfg.outlines)
        self.outline_swatch.configure(bg=cfg.outline_color)
        self.outline_hex_lbl.configure(text=cfg.outline_color)

        thick = cfg.center_dot_thickness if cfg.style == "dot" else cfg.inner_thickness
        self.thick_val_lbl.configure(text=str(thick))
        self.thick_slider.set(thick)

        self.gap_val_lbl.configure(text=str(cfg.inner_offset))
        self.gap_slider.set(cfg.inner_offset)

        self.size_val_lbl.configure(text=str(cfg.inner_length_h))
        self.size_slider.set(cfg.inner_length_h)

        op_pct = int(round(self.alpha * 100))
        self.opac_val_lbl.configure(text=str(op_pct))
        self.opac_slider.set(op_pct)

        # Layers badges
        self.layer_inner_btn.configure(
            text="ON" if cfg.show_inner else "OFF",
            bg=RED_ACCENT if cfg.show_inner else "#2C313E",
        )
        self.layer_dot_btn.configure(
            text="ON" if cfg.center_dot else "OFF",
            bg=RED_ACCENT if cfg.center_dot else "#2C313E",
        )
        self.layer_outer_btn.configure(
            text="ON" if cfg.show_outer else "OFF",
            bg=RED_ACCENT if cfg.show_outer else "#2C313E",
        )

    def _apply_and_redraw(self) -> None:
        self.overlay.set_crosshair(
            self.current_cfg,
            scale=self.scale,
            alpha=self.alpha,
            offset_x=self.offset_x,
            offset_y=self.offset_y,
        )
        self._redraw_preview()

    def _redraw_preview(self) -> None:
        c = self.preview_canvas
        c.delete("all")
        w, h = 242, 220

        bg = "#0A0C10" if self.preview_mode != "light" else "#D5DAE3"
        c.configure(bg=bg)

        if self.preview_mode == "grid":
            for x in range(0, w, 20):
                c.create_line(x, 0, x, h, fill="#151922")
            for y in range(0, h, 20):
                c.create_line(0, y, w, y, fill="#151922")

        # Red corner brackets like Crosshair X
        m, L = 14, 14
        for x0, y0, x1, y1 in (
            (m, m, m + L, m), (m, m, m, m + L),
            (w - m, m, w - m - L, m), (w - m, m, w - m, m + L),
            (m, h - m, m + L, h - m), (m, h - m, m, h - m - L),
            (w - m, h - m, w - m - L, h - m), (w - m, h - m, w - m, h - m - L),
        ):
            c.create_line(x0, y0, x1, y1, fill=RED_ACCENT, width=1)

        draw_crosshair_on_canvas(c, w / 2, h / 2, self.current_cfg, scale=self.scale * 1.5)

    def _set_preview_mode(self, mode: str) -> None:
        self.preview_mode = mode
        self._redraw_preview()

    def _set_shape_style(self, style_key: str) -> None:
        self.current_cfg.style = style_key
        if style_key == "dot":
            self.current_cfg.center_dot = True
            if self.current_cfg.center_dot_thickness < 2:
                self.current_cfg.center_dot_thickness = 4
        elif style_key in ("cross", "x", "star"):
            self.current_cfg.show_inner = True
            if self.current_cfg.inner_length_h == 0:
                self.current_cfg.inner_length_h = 6
                self.current_cfg.inner_length_v = 6
        self._sync_ui_from_config()
        self._apply_and_redraw()

    def _on_style_combo(self, _e: tk.Event) -> None:
        self._set_shape_style(self.style_var.get().lower())

    def _pick_main_color(self) -> None:
        chosen = colorchooser.askcolor(color=self.current_cfg.color, title="Color de Mira")
        if chosen and chosen[1]:
            self.current_cfg.color = chosen[1].upper()
            self._sync_ui_from_config()
            self._apply_and_redraw()

    def _pick_outline_color(self) -> None:
        chosen = colorchooser.askcolor(color=self.current_cfg.outline_color, title="Color de Contorno")
        if chosen and chosen[1]:
            self.current_cfg.outline_color = chosen[1].upper()
            self._sync_ui_from_config()
            self._apply_and_redraw()

    def _on_outline_toggle(self) -> None:
        self.current_cfg.outlines = self.outline_var.get()
        self._apply_and_redraw()

    def _on_thick(self, val: float) -> None:
        v = int(val)
        if self.current_cfg.style == "dot":
            self.current_cfg.center_dot_thickness = v
        else:
            self.current_cfg.inner_thickness = v
        self.thick_val_lbl.configure(text=str(v))
        self._apply_and_redraw()

    def _on_gap(self, val: float) -> None:
        v = int(val)
        self.current_cfg.inner_offset = v
        self.gap_val_lbl.configure(text=str(v))
        self._apply_and_redraw()

    def _on_size(self, val: float) -> None:
        v = int(val)
        self.current_cfg.inner_length_h = v
        self.current_cfg.inner_length_v = v
        self.size_val_lbl.configure(text=str(v))
        self._apply_and_redraw()

    def _on_opacity(self, val: float) -> None:
        v = int(val)
        self.alpha = max(0.1, min(1.0, v / 100.0))
        self.opac_val_lbl.configure(text=str(v))
        self._apply_and_redraw()

    def _on_scale_change(self, val: float) -> None:
        self.scale = round(val, 2)
        self.scale_lbl.configure(text=f"{self.scale:.1f}")
        self._apply_and_redraw()

    def _on_ox_change(self, val: float) -> None:
        self.offset_x = int(val)
        self.ox_lbl.configure(text=str(self.offset_x))
        self._apply_and_redraw()

    def _on_oy_change(self, val: float) -> None:
        self.offset_y = int(val)
        self.oy_lbl.configure(text=str(self.offset_y))
        self._apply_and_redraw()

    def _toggle_inner_layer(self) -> None:
        self.current_cfg.show_inner = not self.current_cfg.show_inner
        self._sync_ui_from_config()
        self._apply_and_redraw()

    def _toggle_dot_layer(self) -> None:
        self.current_cfg.center_dot = not self.current_cfg.center_dot
        self._sync_ui_from_config()
        self._apply_and_redraw()

    def _toggle_outer_layer(self) -> None:
        self.current_cfg.show_outer = not self.current_cfg.show_outer
        self._sync_ui_from_config()
        self._apply_and_redraw()

    def _refresh_preset_list(self) -> None:
        self.preset_list.delete(0, tk.END)
        for item in self.presets:
            self.preset_list.insert(tk.END, f"  {item['name']}")

    def _select_preset(self, idx: int) -> None:
        if not self.presets:
            return
        idx = idx % len(self.presets)
        self.current_preset_idx = idx
        self.preset_list.selection_clear(0, tk.END)
        self.preset_list.selection_set(idx)
        self.preset_list.see(idx)

        self.active_profile_var.set(self.presets[idx]["name"].upper())
        code = self.presets[idx]["code"]
        self.code_var.set(code)
        self._load_code(code)

    def _on_preset_select(self, _e: tk.Event) -> None:
        sel = self.preset_list.curselection()
        if sel:
            self._select_preset(sel[0])

    def _apply_code_from_entry(self) -> None:
        self.active_profile_var.set("CUSTOM OP.GG")
        self._load_code(self.code_var.get())

    def _load_code(self, code: str) -> None:
        try:
            cfg = parse_valorant_code(code)
        except ValueError as exc:
            messagebox.showerror("Código inválido", str(exc))
            return
        self.current_cfg = cfg
        self._sync_ui_from_config()
        self._apply_and_redraw()

    def _save_current_preset(self) -> None:
        name = simpledialog.askstring("Guardar Mira", "Nombre del perfil:", parent=self.root)
        if not name or not name.strip():
            return
        self.presets.append({"name": name.strip(), "code": self.code_var.get().strip()})
        save_presets(self.presets)
        self._refresh_preset_list()
        self._select_preset(len(self.presets) - 1)

    def _delete_selected_preset(self) -> None:
        if len(self.presets) <= 1:
            messagebox.showinfo("Aviso", "Debe quedar al menos una mira guardada.")
            return
        sel = self.preset_list.curselection()
        if not sel:
            return
        idx = sel[0]
        self.presets.pop(idx)
        save_presets(self.presets)
        self._refresh_preset_list()
        self._select_preset(min(idx, len(self.presets) - 1))

    def _toggle_overlay(self) -> None:
        vis = self.overlay.toggle_visible()
        if vis:
            self.apply_btn.configure(text="⚡ ACTIVA", bg=RED_ACCENT)
            self.status_var.set("STATUS: ACTIVE")
            self.status_dot.configure(fg=RED_BRIGHT)
        else:
            self.apply_btn.configure(text="⚡ OCULTA", bg=BG_ELEM)
            self.status_var.set("STATUS: HIDDEN")
            self.status_dot.configure(fg=FG_MUTED)

    def _toggle_panel(self) -> None:
        self.panel_visible = not self.panel_visible
        if self.panel_visible:
            self.root.deiconify()
            self.root.lift()
        else:
            self.root.withdraw()

    def _poll_hotkeys(self) -> None:
        user32 = ctypes.windll.user32
        for vk, callback in (
            (VK_F8, self._toggle_overlay),
            (VK_F9, lambda: self._select_preset(self.current_preset_idx + 1)),
            (VK_INSERT, self._toggle_panel),
        ):
            pressed = (user32.GetAsyncKeyState(vk) & 0x8000) != 0
            if pressed and not self._prev_keys[vk]:
                callback()
            self._prev_keys[vk] = pressed
        self.root.after(80, self._poll_hotkeys)

    def _on_close(self) -> None:
        self.root.destroy()


def main() -> None:
    enable_dpi_awareness()
    root = tk.Tk()
    CrosshairApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
