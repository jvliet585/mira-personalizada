"""Mira Personalizada - Lightweight Valorant/OP.GG Crosshair Overlay for Windows."""

import ctypes
import os
import sys
import tkinter as tk
from tkinter import colorchooser, messagebox, simpledialog, ttk
import webbrowser
from typing import Dict, List

from crosshair_parser import CrosshairConfig, parse_valorant_code
from overlay import CrosshairOverlay, draw_crosshair_on_canvas, enable_dpi_awareness
from presets import load_presets, save_presets

# Virtual-Key codes for global hotkeys
VK_F8 = 0x77
VK_F9 = 0x78
VK_INSERT = 0x2D

BG_MAIN = "#12151C"
BG_CARD = "#1A1E28"
BG_INPUT = "#232836"
FG_TEXT = "#EAECEF"
FG_MUTED = "#949BA6"
ACCENT = "#FF4655"
ACCENT_HOVER = "#E03A48"


class CrosshairApp:
    """Control panel + global hotkeys + transparent overlay manager."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Mira Personalizada (Overlay OP.GG / Valorant)")
        self.root.geometry("760x540")
        self.root.resizable(False, False)
        self.root.configure(bg=BG_MAIN)
        self._set_window_icon()

        self.presets: List[Dict[str, str]] = load_presets()
        self.current_preset_idx = 0
        self.current_cfg = parse_valorant_code(self.presets[0]["code"])
        self.preview_dark_bg = True
        self.panel_visible = True

        # Tk variables
        self.code_var = tk.StringVar(value=self.presets[0]["code"])
        self.scale_var = tk.DoubleVar(value=1.0)
        self.alpha_var = tk.DoubleVar(value=1.0)
        self.offset_x_var = tk.IntVar(value=0)
        self.offset_y_var = tk.IntVar(value=0)
        self.outline_var = tk.BooleanVar(value=self.current_cfg.outlines)
        self.dot_var = tk.BooleanVar(value=self.current_cfg.center_dot)
        self.inner_var = tk.BooleanVar(value=self.current_cfg.show_inner)
        self.status_var = tk.StringVar(value="Mira activa  |  F8: Ocultar  |  F9: Siguiente  |  Insert: Panel")

        # Overlay window
        self.overlay = CrosshairOverlay(self.root)

        self._setup_styles()
        self._build_ui()
        self._select_preset(0)

        # Hotkey edge-trigger state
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
        style.configure("TFrame", background=BG_MAIN)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure("TLabel", background=BG_CARD, foreground=FG_TEXT, font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=BG_MAIN, foreground=FG_TEXT, font=("Segoe UI", 13, "bold"))
        style.configure("Muted.TLabel", background=BG_CARD, foreground=FG_MUTED, font=("Segoe UI", 8))
        style.configure("TCheckbutton", background=BG_CARD, foreground=FG_TEXT, font=("Segoe UI", 9))
        style.map("TCheckbutton", background=[("active", BG_CARD)])

    def _build_ui(self) -> None:
        # Header
        header = tk.Frame(self.root, bg=BG_MAIN, padx=16, pady=10)
        header.pack(fill="x")

        tk.Label(
            header,
            text="MIRA PERSONALIZADA",
            bg=BG_MAIN,
            fg=FG_TEXT,
            font=("Segoe UI", 13, "bold"),
        ).pack(side="left")

        tk.Button(
            header,
            text="Abrir OP.GG Miras",
            command=lambda: webbrowser.open("https://op.gg/es/valorant/crosshairs"),
            bg=BG_INPUT,
            fg=FG_TEXT,
            activebackground="#2E3446",
            activeforeground=FG_TEXT,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            font=("Segoe UI", 9),
        ).pack(side="right")

        # Main two-column container
        body = tk.Frame(self.root, bg=BG_MAIN, padx=16)
        body.pack(fill="both", expand=True)

        # LEFT COLUMN: Preview + Presets
        left = tk.Frame(body, bg=BG_CARD, padx=12, pady=12, width=290)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        preview_hdr = tk.Frame(left, bg=BG_CARD)
        preview_hdr.pack(fill="x")
        tk.Label(preview_hdr, text="Vista Previa", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Button(
            preview_hdr,
            text="Fondo",
            command=self._toggle_preview_bg,
            bg=BG_INPUT,
            fg=FG_MUTED,
            relief="flat",
            padx=6,
            pady=1,
            font=("Segoe UI", 8),
            cursor="hand2",
        ).pack(side="right")

        self.preview_canvas = tk.Canvas(
            left,
            width=260,
            height=130,
            bg="#0F1117",
            highlightthickness=1,
            highlightbackground="#2A3040",
        )
        self.preview_canvas.pack(pady=(6, 12))

        tk.Label(left, text="Miras Guardadas", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")

        list_frame = tk.Frame(left, bg=BG_CARD)
        list_frame.pack(fill="both", expand=True, pady=(6, 8))

        self.preset_list = tk.Listbox(
            list_frame,
            bg=BG_INPUT,
            fg=FG_TEXT,
            selectbackground=ACCENT,
            selectforeground="#FFFFFF",
            relief="flat",
            highlightthickness=0,
            font=("Segoe UI", 9),
            activestyle="none",
        )
        self.preset_list.pack(side="left", fill="both", expand=True)
        self.preset_list.bind("<<ListboxSelect>>", self._on_preset_select)

        scrollbar = tk.Scrollbar(list_frame, command=self.preset_list.yview)
        scrollbar.pack(side="right", fill="y")
        self.preset_list.config(yscrollcommand=scrollbar.set)

        self._refresh_preset_list()

        btn_row = tk.Frame(left, bg=BG_CARD)
        btn_row.pack(fill="x")
        tk.Button(
            btn_row,
            text="+ Guardar actual",
            command=self._save_current_preset,
            bg=ACCENT,
            fg="#FFFFFF",
            activebackground=ACCENT_HOVER,
            relief="flat",
            padx=8,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        tk.Button(
            btn_row,
            text="Eliminar",
            command=self._delete_selected_preset,
            bg=BG_INPUT,
            fg=FG_TEXT,
            relief="flat",
            padx=8,
            pady=5,
            font=("Segoe UI", 9),
            cursor="hand2",
        ).pack(side="right")

        # RIGHT COLUMN: Code import + Quick adjustments
        right = tk.Frame(body, bg=BG_CARD, padx=14, pady=12)
        right.pack(side="right", fill="both", expand=True)

        tk.Label(
            right,
            text="Importar código de OP.GG / Valorant",
            bg=BG_CARD,
            fg=FG_TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")
        tk.Label(
            right,
            text="Copia cualquier código de op.gg/es/valorant/crosshairs y pégalo aquí:",
            bg=BG_CARD,
            fg=FG_MUTED,
            font=("Segoe UI", 8),
        ).pack(anchor="w", pady=(2, 6))

        code_row = tk.Frame(right, bg=BG_CARD)
        code_row.pack(fill="x", pady=(0, 12))

        self.code_entry = tk.Entry(
            code_row,
            textvariable=self.code_var,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief="flat",
            font=("Consolas", 9),
        )
        self.code_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 6))

        tk.Button(
            code_row,
            text="Aplicar",
            command=self._apply_code_from_entry,
            bg=ACCENT,
            fg="#FFFFFF",
            activebackground=ACCENT_HOVER,
            relief="flat",
            padx=14,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        ).pack(side="right")

        # Adjustments
        tk.Label(right, text="Ajustes Rápidos", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 10, "bold")).pack(
            anchor="w", pady=(2, 6)
        )

        self._add_slider(right, "Escala:", self.scale_var, 0.5, 3.0, 0.1)
        self._add_slider(right, "Opacidad:", self.alpha_var, 0.1, 1.0, 0.05)
        self._add_slider(right, "Centro X (px):", self.offset_x_var, -20, 20, 1)
        self._add_slider(right, "Centro Y (px):", self.offset_y_var, -20, 20, 1)

        # Toggles
        toggles = tk.Frame(right, bg=BG_CARD)
        toggles.pack(fill="x", pady=(8, 8))

        ttk.Checkbutton(
            toggles, text="Contorno", variable=self.outline_var, command=self._on_quick_edit
        ).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(
            toggles, text="Punto central", variable=self.dot_var, command=self._on_quick_edit
        ).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(
            toggles, text="Líneas int.", variable=self.inner_var, command=self._on_quick_edit
        ).pack(side="left")

        # Quick colors
        color_row = tk.Frame(right, bg=BG_CARD)
        color_row.pack(fill="x", pady=(4, 10))
        tk.Label(color_row, text="Color:", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 9)).pack(side="left", padx=(0, 8))

        for hex_col in ("#00FFFF", "#00FF00", "#FFFFFF", "#FFFF00", "#FF0000", "#FF00FF"):
            tk.Button(
                color_row,
                bg=hex_col,
                width=2,
                relief="flat",
                cursor="hand2",
                command=lambda c=hex_col: self._set_color(c),
            ).pack(side="left", padx=2)

        tk.Button(
            color_row,
            text="Personalizado...",
            command=self._pick_custom_color,
            bg=BG_INPUT,
            fg=FG_TEXT,
            relief="flat",
            padx=8,
            pady=2,
            font=("Segoe UI", 8),
            cursor="hand2",
        ).pack(side="right")

        # Visibility + Minimize tip
        action_row = tk.Frame(right, bg=BG_CARD)
        action_row.pack(fill="x", pady=(8, 0))

        self.toggle_btn = tk.Button(
            action_row,
            text="Ocultar Mira (F8)",
            command=self._toggle_overlay,
            bg=BG_INPUT,
            fg=FG_TEXT,
            relief="flat",
            padx=12,
            pady=6,
            font=("Segoe UI", 9),
            cursor="hand2",
        )
        self.toggle_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        tk.Button(
            action_row,
            text="Ocultar Panel (Insert)",
            command=self._toggle_panel,
            bg=BG_INPUT,
            fg=FG_TEXT,
            relief="flat",
            padx=12,
            pady=6,
            font=("Segoe UI", 9),
            cursor="hand2",
        ).pack(side="right", fill="x", expand=True)

        # Footer status bar
        footer = tk.Frame(self.root, bg=BG_MAIN, padx=16, pady=8)
        footer.pack(fill="x")
        tk.Label(
            footer,
            textvariable=self.status_var,
            bg=BG_MAIN,
            fg=FG_MUTED,
            font=("Segoe UI", 8),
        ).pack(side="left")

    def _add_slider(self, parent: tk.Frame, label: str, var: tk.Variable, frm: float, to: float, res: float) -> None:
        row = tk.Frame(parent, bg=BG_CARD)
        row.pack(fill="x", pady=2)
        tk.Label(row, text=label, bg=BG_CARD, fg=FG_MUTED, width=13, anchor="w", font=("Segoe UI", 9)).pack(
            side="left"
        )
        scale = tk.Scale(
            row,
            variable=var,
            from_=frm,
            to=to,
            resolution=res,
            orient="horizontal",
            bg=BG_CARD,
            fg=FG_TEXT,
            troughcolor=BG_INPUT,
            highlightthickness=0,
            bd=0,
            sliderrelief="flat",
            showvalue=True,
            font=("Segoe UI", 8),
            command=lambda _v: self._apply_overlay(),
        )
        scale.pack(side="right", fill="x", expand=True)

    def _refresh_preset_list(self) -> None:
        self.preset_list.delete(0, tk.END)
        for item in self.presets:
            self.preset_list.insert(tk.END, item["name"])

    def _select_preset(self, idx: int) -> None:
        if not self.presets:
            return
        idx = idx % len(self.presets)
        self.current_preset_idx = idx
        self.preset_list.selection_clear(0, tk.END)
        self.preset_list.selection_set(idx)
        self.preset_list.see(idx)

        code = self.presets[idx]["code"]
        self.code_var.set(code)
        self._load_code(code)

    def _on_preset_select(self, _event: tk.Event) -> None:
        sel = self.preset_list.curselection()
        if sel:
            self._select_preset(sel[0])

    def _apply_code_from_entry(self) -> None:
        self._load_code(self.code_var.get())

    def _load_code(self, code: str) -> None:
        try:
            cfg = parse_valorant_code(code)
        except ValueError as exc:
            messagebox.showerror("Código inválido", str(exc))
            return

        self.current_cfg = cfg
        self.outline_var.set(cfg.outlines)
        self.dot_var.set(cfg.center_dot)
        self.inner_var.set(cfg.show_inner)
        self._apply_overlay()

    def _on_quick_edit(self) -> None:
        self.current_cfg.outlines = self.outline_var.get()
        self.current_cfg.center_dot = self.dot_var.get()
        self.current_cfg.show_inner = self.inner_var.get()
        self._apply_overlay()

    def _set_color(self, hex_color: str) -> None:
        self.current_cfg.color = hex_color
        self._apply_overlay()

    def _pick_custom_color(self) -> None:
        chosen = colorchooser.askcolor(color=self.current_cfg.color, title="Elegir color de mira")
        if chosen and chosen[1]:
            self._set_color(chosen[1].upper())

    def _apply_overlay(self) -> None:
        scale = float(self.scale_var.get())
        alpha = float(self.alpha_var.get())
        ox = int(self.offset_x_var.get())
        oy = int(self.offset_y_var.get())
        self.overlay.set_crosshair(self.current_cfg, scale=scale, alpha=alpha, offset_x=ox, offset_y=oy)
        self._redraw_preview()

    def _redraw_preview(self) -> None:
        self.preview_canvas.delete("all")
        draw_crosshair_on_canvas(
            self.preview_canvas,
            130,
            65,
            self.current_cfg,
            scale=float(self.scale_var.get()),
        )

    def _toggle_preview_bg(self) -> None:
        self.preview_dark_bg = not self.preview_dark_bg
        self.preview_canvas.configure(bg="#0F1117" if self.preview_dark_bg else "#D0D5DF")

    def _save_current_preset(self) -> None:
        name = simpledialog.askstring("Guardar Mira", "Nombre para esta mira:", parent=self.root)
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
        self.toggle_btn.configure(text="Ocultar Mira (F8)" if vis else "Mostrar Mira (F8)")
        state = "Mira activa" if vis else "Mira oculta"
        self.status_var.set(f"{state}  |  F8: Ocultar/Mostrar  |  F9: Siguiente  |  Insert: Panel")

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
