"""Lightweight Win32 click-through transparent crosshair overlay."""

import ctypes
from ctypes import wintypes
import tkinter as tk
from typing import Optional

from crosshair_parser import CrosshairConfig

# Transparent color-key (never used as an actual crosshair color)
TRANSPARENT_KEY = "#010203"

# Win32 constants
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000

HWND_TOPMOST = -1
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040


def enable_dpi_awareness() -> None:
    """Enable Per-Monitor DPI awareness so the crosshair centers accurately."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def draw_crosshair_on_canvas(
    canvas: tk.Canvas,
    cx: float,
    cy: float,
    cfg: CrosshairConfig,
    scale: float = 1.0,
) -> None:
    """Render a CrosshairConfig centered at (cx, cy) on any tk.Canvas."""
    color = cfg.color
    if color.upper() == TRANSPARENT_KEY.upper():
        color = "#010204"

    outline_col = cfg.outline_color
    if outline_col.upper() == TRANSPARENT_KEY.upper():
        outline_col = "#000000"

    show_outline = cfg.outlines and cfg.outline_opacity > 0 and cfg.outline_thickness > 0
    ot = max(1, round(cfg.outline_thickness * scale)) if show_outline else 0

    def draw_rect_with_outline(x0: float, y0: float, x1: float, y1: float) -> None:
        if show_outline:
            canvas.create_rectangle(
                x0 - ot, y0 - ot, x1 + ot, y1 + ot, fill=outline_col, width=0
            )
        canvas.create_rectangle(x0, y0, x1, y1, fill=color, width=0)

    def draw_four_lines(
        length_h: int,
        length_v: int,
        thickness: int,
        offset: int,
    ) -> None:
        t = max(1, round(thickness * scale))
        lh = round(length_h * scale)
        lv = round(length_v * scale)
        off = round(offset * scale)
        half_t = t / 2.0

        if lh > 0:
            draw_rect_with_outline(cx - off - lh, cy - half_t, cx - off, cy + half_t)
            draw_rect_with_outline(cx + off, cy - half_t, cx + off + lh, cy + half_t)

        if lv > 0:
            draw_rect_with_outline(cx - half_t, cy - off - lv, cx + half_t, cy - off)
            draw_rect_with_outline(cx - half_t, cy + off, cx + half_t, cy + off + lv)

    def draw_x_lines(length: int, thickness: int, offset: int) -> None:
        import math

        t = max(1, round(thickness * scale))
        l_px = round(length * scale)
        off = round(offset * scale)
        inv_sqrt2 = 1.0 / math.sqrt(2.0)

        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            x0 = cx + sx * off * inv_sqrt2
            y0 = cy + sy * off * inv_sqrt2
            x1 = cx + sx * (off + l_px) * inv_sqrt2
            y1 = cy + sy * (off + l_px) * inv_sqrt2
            if show_outline:
                canvas.create_line(
                    x0, y0, x1, y1, fill=outline_col, width=t + ot * 2, capstyle=tk.ROUND
                )
            canvas.create_line(x0, y0, x1, y1, fill=color, width=t, capstyle=tk.ROUND)

    style = getattr(cfg, "style", "cross")

    if style == "circle":
        r = max(3, round((cfg.inner_length_h + cfg.inner_offset) * scale))
        t = max(1, round(cfg.inner_thickness * scale))
        if show_outline:
            canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r, outline=outline_col, width=t + ot * 2
            )
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=color, width=t)
    elif style == "x":
        if cfg.show_inner and cfg.inner_opacity > 0 and cfg.inner_thickness > 0:
            draw_x_lines(cfg.inner_length_h, cfg.inner_thickness, cfg.inner_offset)
    elif style == "star":
        if cfg.show_inner and cfg.inner_opacity > 0 and cfg.inner_thickness > 0:
            draw_four_lines(
                cfg.inner_length_h,
                cfg.inner_length_v,
                cfg.inner_thickness,
                cfg.inner_offset,
            )
            draw_x_lines(
                max(2, int(cfg.inner_length_h * 0.8)),
                max(1, cfg.inner_thickness),
                cfg.inner_offset,
            )
    else:
        # "cross" or "dot"
        if style != "dot":
            if cfg.show_outer and cfg.outer_opacity > 0 and cfg.outer_thickness > 0:
                draw_four_lines(
                    cfg.outer_length_h,
                    cfg.outer_length_v,
                    cfg.outer_thickness,
                    cfg.outer_offset,
                )
            if cfg.show_inner and cfg.inner_opacity > 0 and cfg.inner_thickness > 0:
                draw_four_lines(
                    cfg.inner_length_h,
                    cfg.inner_length_v,
                    cfg.inner_thickness,
                    cfg.inner_offset,
                )

    # Center dot (always drawn if enabled or style == "dot")
    if (style == "dot" or cfg.center_dot) and cfg.center_dot_opacity > 0 and cfg.center_dot_thickness > 0:
        dt = max(1, round(cfg.center_dot_thickness * scale))
        half_d = dt / 2.0
        draw_rect_with_outline(cx - half_d, cy - half_d, cx + half_d, cy + half_d)


class CrosshairOverlay:
    """Always-on-top, click-through transparent window centered on screen."""

    CANVAS_SIZE = 240

    def __init__(self, master: tk.Tk) -> None:
        self.master = master
        self.visible = True
        self.config = CrosshairConfig()
        self.scale = 1.0
        self.alpha = 1.0
        self.offset_x = 0
        self.offset_y = 0

        self.win = tk.Toplevel(master)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-transparentcolor", TRANSPARENT_KEY)
        self.win.attributes("-alpha", self.alpha)
        self.win.configure(bg=TRANSPARENT_KEY)

        self.canvas = tk.Canvas(
            self.win,
            width=self.CANVAS_SIZE,
            height=self.CANVAS_SIZE,
            bg=TRANSPARENT_KEY,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self._hwnd: Optional[int] = None
        self.win.update_idletasks()
        self._apply_win32_clickthrough()
        self.reposition()
        self.redraw()
        self._keep_on_top_loop()

    def _apply_win32_clickthrough(self) -> None:
        try:
            hwnd = ctypes.windll.user32.GetParent(self.win.winfo_id())
            if not hwnd:
                hwnd = self.win.winfo_id()
            self._hwnd = hwnd

            ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            new_style = (
                ex_style
                | WS_EX_LAYERED
                | WS_EX_TRANSPARENT
                | WS_EX_TOPMOST
                | WS_EX_TOOLWINDOW
                | WS_EX_NOACTIVATE
            )
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
        except Exception:
            pass

    def _keep_on_top_loop(self) -> None:
        if self.visible and self._hwnd:
            try:
                ctypes.windll.user32.SetWindowPos(
                    self._hwnd,
                    HWND_TOPMOST,
                    0,
                    0,
                    0,
                    0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
                )
            except Exception:
                pass
        self.win.after(1500, self._keep_on_top_loop)

    def reposition(self) -> None:
        screen_w = ctypes.windll.user32.GetSystemMetrics(0)
        screen_h = ctypes.windll.user32.GetSystemMetrics(1)
        x = (screen_w - self.CANVAS_SIZE) // 2 + self.offset_x
        y = (screen_h - self.CANVAS_SIZE) // 2 + self.offset_y
        self.win.geometry(f"{self.CANVAS_SIZE}x{self.CANVAS_SIZE}+{x}+{y}")

    def set_crosshair(
        self,
        cfg: CrosshairConfig,
        scale: float = 1.0,
        alpha: float = 1.0,
        offset_x: int = 0,
        offset_y: int = 0,
    ) -> None:
        self.config = cfg
        self.scale = max(0.3, min(4.0, scale))
        self.alpha = max(0.1, min(1.0, alpha))
        self.offset_x = offset_x
        self.offset_y = offset_y

        self.win.attributes("-alpha", self.alpha)
        self.reposition()
        self.redraw()

    def redraw(self) -> None:
        self.canvas.delete("all")
        center = self.CANVAS_SIZE / 2.0
        draw_crosshair_on_canvas(self.canvas, center, center, self.config, self.scale)

    def set_visible(self, visible: bool) -> None:
        self.visible = visible
        if visible:
            self.win.deiconify()
            self._apply_win32_clickthrough()
            self.reposition()
        else:
            self.win.withdraw()

    def toggle_visible(self) -> bool:
        self.set_visible(not self.visible)
        return self.visible
