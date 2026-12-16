"""Core colour math for colorq.

Colours are stored as 8-bit sRGB channels. Parsing accepts the formats
people actually paste into a terminal: ``#rgb``, ``#rrggbb``, ``#rrggbbaa``,
``rgb(r, g, b)``, ``rgba(r, g, b, a)``, ``hsl(h, s%, l%)`` and a small set
of CSS colour names. Conversions cover HEX, RGB, HSL and HSV, and the
WCAG 2.x relative-luminance / contrast-ratio formulas are implemented
exactly as specified (sRGB linearization, 0.2126/0.7152/0.0722 weights).
"""

from __future__ import annotations

import colorsys
import math
import re
from dataclasses import dataclass

NAMED = {
    "black": (0, 0, 0), "white": (255, 255, 255), "red": (255, 0, 0),
    "green": (0, 128, 0), "lime": (0, 255, 0), "blue": (0, 0, 255),
    "yellow": (255, 255, 0), "cyan": (0, 255, 255), "aqua": (0, 255, 255),
    "magenta": (255, 0, 255), "fuchsia": (255, 0, 255),
    "gray": (128, 128, 128), "grey": (128, 128, 128),
    "silver": (192, 192, 192), "maroon": (128, 0, 0),
    "olive": (128, 128, 0), "purple": (128, 0, 128),
    "teal": (0, 128, 128), "navy": (0, 0, 128),
    "orange": (255, 165, 0), "pink": (255, 192, 203),
    "brown": (165, 42, 42), "gold": (255, 215, 0),
    "indigo": (75, 0, 130), "violet": (238, 130, 238),
    "coral": (255, 127, 80), "salmon": (250, 128, 114),
    "khaki": (240, 230, 140), "beige": (245, 245, 220),
    "ivory": (255, 255, 240), "turquoise": (64, 224, 208),
    "tan": (210, 180, 140), "skyblue": (135, 206, 235),
    "crimson": (220, 20, 60), "tomato": (255, 99, 71),
    "orchid": (218, 112, 214), "plum": (221, 160, 221),
    "slateblue": (106, 90, 205), "seagreen": (46, 139, 87),
    "forestgreen": (34, 139, 34), "royalblue": (65, 105, 225),
    "darkblue": (0, 0, 139), "darkgreen": (0, 100, 0),
    "darkred": (139, 0, 0), "lightgray": (211, 211, 211),
    "lightgrey": (211, 211, 211), "rebeccapurple": (102, 51, 153),
}


@dataclass(frozen=True)
class Color:
    r: int
    g: int
    b: int
    a: float = 1.0

    def __post_init__(self) -> None:
        for name in ("r", "g", "b"):
            v = getattr(self, name)
            if not 0 <= v <= 255:
                raise ValueError(f"channel {name} out of range: {v}")
        if not 0.0 <= self.a <= 1.0:
            raise ValueError(f"alpha out of range: {self.a}")

    # -- representations -------------------------------------------------
    def hex(self, *, alpha: bool = False) -> str:
        base = f"#{self.r:02x}{self.g:02x}{self.b:02x}"
        if alpha or self.a < 1.0:
            base += f"{round(self.a * 255):02x}"
        return base

    def rgb(self) -> str:
        if self.a < 1.0:
            return f"rgba({self.r}, {self.g}, {self.b}, {self.a:g})"
        return f"rgb({self.r}, {self.g}, {self.b})"

    def hsl(self) -> tuple[float, float, float]:
        h, l, s = colorsys.rgb_to_hls(self.r / 255, self.g / 255, self.b / 255)
        return (h * 360, s * 100, l * 100)

    def hsv(self) -> tuple[float, float, float]:
        h, s, v = colorsys.rgb_to_hsv(self.r / 255, self.g / 255, self.b / 255)
        return (h * 360, s * 100, v * 100)

    def hsl_str(self) -> str:
        h, s, l = self.hsl()
        return f"hsl({h:.0f}, {s:.0f}%, {l:.0f}%)"

    def hsv_str(self) -> str:
        h, s, v = self.hsv()
        return f"hsv({h:.0f}, {s:.0f}%, {v:.0f}%)"

    # -- accessibility ---------------------------------------------------
    def luminance(self) -> float:
        return relative_luminance(self)

    def contrast_with(self, other: "Color") -> float:
        return contrast_ratio(self, other)

    def is_dark(self) -> bool:
        return self.luminance() < 0.179


def _linear(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(color: Color) -> float:
    """WCAG 2.x relative luminance in [0, 1]."""
    return (
        0.2126 * _linear(color.r)
        + 0.7152 * _linear(color.g)
        + 0.0722 * _linear(color.b)
    )


def contrast_ratio(fg: Color, bg: Color) -> float:
    """WCAG contrast ratio in [1, 21]; order of arguments does not matter."""
    l1, l2 = relative_luminance(fg), relative_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def wcag_levels(ratio: float) -> dict[str, bool]:
    """Pass/fail for the four WCAG text thresholds at a given ratio."""
    return {
        "AA large text (>= 3.0)": ratio >= 3.0,
        "AA normal text (>= 4.5)": ratio >= 4.5,
        "AAA large text (>= 4.5)": ratio >= 4.5,
        "AAA normal text (>= 7.0)": ratio >= 7.0,
    }


def best_text_on(bg: Color) -> Color:
    """Black or white, whichever contrasts more against ``bg``."""
    black, white = Color(0, 0, 0), Color(255, 255, 255)
    return black if contrast_ratio(black, bg) >= contrast_ratio(white, bg) else white


# -- parsing -------------------------------------------------------------

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3,8})$")
_RGB_RE = re.compile(
    r"^rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})"
    r"(?:\s*,\s*(0|1|0?\.\d+))?\s*\)$"
)
_HSL_RE = re.compile(
    r"^hsla?\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)%\s*,"
    r"\s*(\d+(?:\.\d+)?)%(?:\s*,\s*(0|1|0?\.\d+))?\s*\)$"
)


def parse(text: str) -> Color:
    """Parse a colour string; raise ValueError with a clear message."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty colour")
    s = text.strip().lower()

    if s in NAMED:
        r, g, b = NAMED[s]
        return Color(r, g, b)

    m = _RGB_RE.match(s)
    if m:
        r, g, b = (int(m.group(i)) for i in (1, 2, 3))
        a = float(m.group(4)) if m.group(4) is not None else 1.0
        return Color(r, g, b, a)

    m = _HSL_RE.match(s)
    if m:
        h = float(m.group(1)) % 360
        sat, light = float(m.group(2)), float(m.group(3))
        if not (0 <= sat <= 100 and 0 <= light <= 100):
            raise ValueError(f"saturation/lightness out of range in {text!r}")
        a = float(m.group(4)) if m.group(4) is not None else 1.0
        r, g, b = colorsys.hls_to_rgb(h / 360, light / 100, sat / 100)
        return Color(round(r * 255), round(g * 255), round(b * 255), a)

    m = _HEX_RE.match(s)
    if m and (s.startswith("#") or len(s) in (3, 6)):
        digits = m.group(1)
        if len(digits) == 3:
            digits = "".join(c * 2 for c in digits)
        elif len(digits) == 4:
            digits = "".join(c * 2 for c in digits)
        if len(digits) == 6:
            return Color(*(int(digits[i:i + 2], 16) for i in (0, 2, 4)))
        if len(digits) == 8:
            r, g, b, a = (int(digits[i:i + 2], 16) for i in (0, 2, 4, 6))
            return Color(r, g, b, a / 255)
        raise ValueError(f"hex colour must be 3, 4, 6 or 8 digits: {text!r}")

    raise ValueError(
        f"cannot parse colour {text!r} "
        "(try #rrggbb, rgb(r, g, b), hsl(h, s%, l%) or a CSS name)"
    )


def blend(fg: Color, bg: Color, alpha: float | None = None) -> Color:
    """Composite ``fg`` over ``bg`` (uses fg alpha unless overridden)."""
    a = fg.a if alpha is None else alpha
    if not 0.0 <= a <= 1.0:
        raise ValueError(f"alpha out of range: {a}")
    mix = lambda f, b: round(f * a + b * (1 - a))  # noqa: E731
    return Color(mix(fg.r, bg.r), mix(fg.g, bg.g), mix(fg.b, bg.b))


def mix(c1: Color, c2: Color, weight: float = 0.5) -> Color:
    """Linear mix of two colours in sRGB space; weight is c1's share."""
    if not 0.0 <= weight <= 1.0:
        raise ValueError(f"weight out of range: {weight}")
    return blend(c1, c2, weight)


def gradient(start: Color, end: Color, steps: int) -> list[Color]:
    """``steps`` colours from start to end inclusive (steps >= 2)."""
    if steps < 2:
        raise ValueError("gradient needs at least 2 steps")
    return [mix(end, start, i / (steps - 1)) for i in range(steps)]


def describe(color: Color) -> str:
    h, s, l = color.hsl()
    hv, sv, v = color.hsv()
    lines = [
        f"hex        {color.hex()}",
        f"rgb        {color.rgb()}",
        f"hsl        hsl({h:.1f}, {s:.1f}%, {l:.1f}%)",
        f"hsv        hsv({hv:.1f}, {sv:.1f}%, {v:.1f}%)",
        f"luminance  {color.luminance():.4f}",
        f"on black   {contrast_ratio(color, Color(0, 0, 0)):.2f}:1",
        f"on white   {contrast_ratio(color, Color(255, 255, 255)):.2f}:1",
        f"best text  {best_text_on(color).hex()}",
    ]
    return "\n".join(lines)


def _round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5))
