"""Parser and data model for Valorant crosshair profile codes (OP.GG compatible)."""

from dataclasses import dataclass, asdict
from typing import Dict, Any

# Official Valorant preset color table (index -> hex)
VALORANT_COLORS: Dict[int, str] = {
    0: "#FFFFFF",  # White
    1: "#00FF00",  # Green
    2: "#7FFF00",  # Yellow Green
    3: "#DFFF00",  # Green Yellow
    4: "#FFFF00",  # Yellow
    5: "#00FFFF",  # Cyan
    6: "#FF00FF",  # Pink
    7: "#FF0000",  # Red
}


@dataclass
class CrosshairConfig:
    """Represents the Primary ('P') crosshair settings from a Valorant code."""

    style: str = "cross"  # "cross", "dot", "circle", "x", "star"
    color: str = "#FFFFFF"
    outline_color: str = "#000000"
    outlines: bool = True
    outline_opacity: float = 0.5
    outline_thickness: int = 1

    center_dot: bool = False
    center_dot_opacity: float = 1.0
    center_dot_thickness: int = 2

    show_inner: bool = True
    inner_opacity: float = 1.0
    inner_length_h: int = 6
    inner_length_v: int = 6
    inner_thickness: int = 2
    inner_offset: int = 3

    show_outer: bool = True
    outer_opacity: float = 0.35
    outer_length_h: int = 2
    outer_length_v: int = 2
    outer_thickness: int = 2
    outer_offset: int = 10

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _parse_bool(val: str, default: bool) -> bool:
    try:
        return int(float(val)) != 0
    except ValueError:
        return default


def _parse_float(val: str, default: float) -> float:
    try:
        return float(val)
    except ValueError:
        return default


def _parse_int(val: str, default: int) -> int:
    try:
        return max(0, int(round(float(val))))
    except ValueError:
        return default


def _parse_hex_color(val: str) -> str:
    """Convert Valorant 'u' hex (RRGGBBAA or RRGGBB) to #RRGGBB."""
    cleaned = val.strip().lstrip("#")
    if len(cleaned) >= 6:
        rgb = cleaned[:6]
        if all(c in "0123456789abcdefABCDEF" for c in rgb):
            return f"#{rgb.upper()}"
    return "#FFFFFF"


def parse_valorant_code(code: str) -> CrosshairConfig:
    """Parse a Valorant crosshair export code (e.g. from OP.GG) into CrosshairConfig.

    Reads global/primary ('P') parameters and stops if a secondary section
    ('A' for ADS or 'S' for Sniper) begins.
    """
    cfg = CrosshairConfig()
    tokens = [t.strip() for t in code.strip().split(";") if t.strip() != ""]
    if not tokens:
        raise ValueError("El código de mira está vacío.")

    in_primary = False
    has_primary_marker = "P" in tokens
    i = 0

    # Skip leading version number if present (e.g. "0")
    if tokens and tokens[0].isdigit():
        i = 1

    custom_hex = None
    color_idx = 0

    while i < len(tokens):
        key = tokens[i]

        # Section markers
        if key == "P":
            in_primary = True
            i += 1
            continue
        if key in ("A", "S"):
            if in_primary:
                break
            # Skip tokens until 'P'
            i += 1
            continue

        # Only process top-level (before P) or inside P
        if has_primary_marker and not in_primary:
            # Some codes put 's;1' or 'p;0' before 'P'
            if i + 1 < len(tokens) and tokens[i + 1] not in ("P", "A", "S"):
                i += 2
            else:
                i += 1
            continue

        if i + 1 >= len(tokens):
            break

        val = tokens[i + 1]
        i += 2

        if key == "c":
            color_idx = _parse_int(val, 0)
        elif key == "u":
            custom_hex = _parse_hex_color(val)
        elif key == "h":
            cfg.outlines = _parse_bool(val, cfg.outlines)
        elif key == "o":
            cfg.outline_opacity = _parse_float(val, cfg.outline_opacity)
        elif key == "t":
            cfg.outline_thickness = _parse_int(val, cfg.outline_thickness)
        elif key == "d":
            cfg.center_dot = _parse_bool(val, cfg.center_dot)
        elif key == "a":
            cfg.center_dot_opacity = _parse_float(val, cfg.center_dot_opacity)
        elif key == "z":
            cfg.center_dot_thickness = _parse_int(val, cfg.center_dot_thickness)
        # Inner lines
        elif key == "0b":
            cfg.show_inner = _parse_bool(val, cfg.show_inner)
        elif key == "0a":
            cfg.inner_opacity = _parse_float(val, cfg.inner_opacity)
        elif key == "0l":
            length = _parse_int(val, cfg.inner_length_h)
            cfg.inner_length_h = length
            cfg.inner_length_v = length
        elif key == "0v":
            cfg.inner_length_v = _parse_int(val, cfg.inner_length_v)
        elif key == "0t":
            cfg.inner_thickness = _parse_int(val, cfg.inner_thickness)
        elif key == "0o":
            cfg.inner_offset = _parse_int(val, cfg.inner_offset)
        # Outer lines
        elif key == "1b":
            cfg.show_outer = _parse_bool(val, cfg.show_outer)
        elif key == "1a":
            cfg.outer_opacity = _parse_float(val, cfg.outer_opacity)
        elif key == "1l":
            length = _parse_int(val, cfg.outer_length_h)
            cfg.outer_length_h = length
            cfg.outer_length_v = length
        elif key == "1v":
            cfg.outer_length_v = _parse_int(val, cfg.outer_length_v)
        elif key == "1t":
            cfg.outer_thickness = _parse_int(val, cfg.outer_thickness)
        elif key == "1o":
            cfg.outer_offset = _parse_int(val, cfg.outer_offset)

    if color_idx == 8 and custom_hex:
        cfg.color = custom_hex
    else:
        cfg.color = VALORANT_COLORS.get(color_idx, "#FFFFFF")

    return cfg
