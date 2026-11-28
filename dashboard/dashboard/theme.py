"""Color themes for the dashboard.

To change a color, edit it here. To add a theme, copy one block and give it a new name.
The app reads the chosen theme on every run, so the switcher in the header changes everything live.

Only 9 base colors per theme are required. Month colors, the heatmap ramp and rate ramp are
derived from `primary`. `groups` is the list of colors used when charts split by segment.
"""
from __future__ import annotations


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    """Blend color a towards color b. t=0 gives a, t=1 gives b."""
    (r1, g1, b1), (r2, g2, b2) = _rgb(a), _rgb(b)
    return "#{:02X}{:02X}{:02X}".format(round(r1 + (r2 - r1) * t), round(g1 + (g2 - g1) * t), round(b1 + (b2 - b1) * t))


THEMES: dict[str, dict] = {
    # Yellow and graphite. Values are the well-known T-Bank colors, check them against the brand page.
    "T-Bank": dict(
        bg="#F4F5F7", surface="#FFFFFF", line="#E4E7EC", ink="#333333", muted="#6B7280",
        primary="#333333", accent="#FFDD2D", free="#FFDD2D", danger="#E5484D", tint="#FFF4B8",
        groups=["#333333", "#FFDD2D", "#428BF9", "#8A8F98", "#E0B800", "#9CC4FB"],
    ),
    # Swiss-bank look: signal red on warm grey.
    "Swiss red": dict(
        bg="#F5F3F0", surface="#FFFFFF", line="#E4DFD9", ink="#1C1C1C", muted="#6F6A63",
        primary="#E60000", accent="#4D4D4D", free="#C9C3BA", danger="#B00020", tint="#FDE8E8",
        groups=["#E60000", "#4D4D4D", "#F28C8C", "#8C857B", "#A80000", "#CFC8BE"],
    ),
    # Green retail-bank look.
    "Green": dict(
        bg="#F2F6F3", surface="#FFFFFF", line="#DCE6DF", ink="#16251B", muted="#5C6F62",
        primary="#21A038", accent="#F2B705", free="#FFD54A", danger="#D64545", tint="#E3F4E7",
        groups=["#21A038", "#F2B705", "#7BD08A", "#16251B", "#0E7A28", "#B8C7BC"],
    ),
    # Colors taken from your reference screenshots: indigo, teal and orange.
    "Indigo": dict(
        bg="#F6F7FB", surface="#FFFFFF", line="#E3E6F0", ink="#111827", muted="#6B7280",
        primary="#5B5BD6", accent="#0F9D8A", free="#F59E0B", danger="#DC2626", tint="#ECECFC",
        groups=["#5B5BD6", "#0F9D8A", "#E8590C", "#8F8FE6", "#0B7A6B", "#F59E0B"],
    ),
    "T-Bank dark": dict(
        bg="#12161C", surface="#1D242E", line="#475569", ink="#F3F5F7", muted="#ADB7C6",
        primary="#F3F5F7", accent="#FFDD2D", free="#FFDD2D", danger="#FF7378", tint="#36331D",
        groups=["#F3F5F7", "#FFDD2D", "#72ACFF", "#B49CFF", "#56D6B7", "#FF9E72"],
        is_dark=True,
    ),
}
BASE_THEME_NAMES = ["T-Bank", "Swiss red", "Green", "Indigo"]
# Keep the previous name readable in saved configurations, independently of UI choices.
THEME_NAMES = [*BASE_THEME_NAMES, "T-Bank dark"]


def contrast_ratio(a: str, b: str) -> float:
    """WCAG relative-luminance contrast for semantic foreground selection."""
    def luminance(value: str) -> float:
        channels = [channel / 255 for channel in _rgb(value)]
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
        return sum(weight * channel for weight, channel in zip((0.2126, 0.7152, 0.0722), linear))
    lower, upper = sorted((luminance(a), luminance(b)))
    return (upper + 0.05) / (lower + 0.05)


def _visible_color(color: str, surface: str, minimum: float = 3) -> str:
    if contrast_ratio(color, surface) >= minimum:
        return color
    target = max(("#000000", "#FFFFFF"), key=lambda candidate: contrast_ratio(candidate, surface))
    for step in range(1, 21):
        candidate = mix(color, target, step / 20)
        if contrast_ratio(candidate, surface) >= minimum:
            return candidate
    return target


def get_theme(name: str, color_mode: str | None = None) -> dict:
    """Resolve a brand palette and an independent light/dark display mode.

    The legacy T-Bank dark name still selects dark mode when mode is omitted.
    An explicit mode wins, including light mode with that legacy alias.
    """
    base_name = "T-Bank" if name == "T-Bank dark" else name
    if base_name not in BASE_THEME_NAMES:
        base_name = BASE_THEME_NAMES[0]
    mode = color_mode if color_mode is not None else ("dark" if name == "T-Bank dark" else "light")
    if mode not in {"light", "dark"}:
        raise ValueError("Color mode must be light or dark")
    t = dict(THEMES[base_name])
    t.update(brand=base_name, color_mode=mode, is_dark=mode == "dark")
    interactive = t["accent"] if base_name == "T-Bank" else t["primary"]
    t["interactive"] = interactive
    t["on_interactive"] = max(("#000000", "#FFFFFF"), key=lambda foreground: contrast_ratio(foreground, interactive))
    if t["is_dark"]:
        t.update(bg="#12161C", surface="#1D242E", line="#475569", ink="#F3F5F7", muted="#ADB7C6")
        t["primary"] = t["ink"] if base_name == "T-Bank" else _visible_color(t["primary"], t["surface"])
        t["accent"] = _visible_color(t["accent"], t["surface"])
        t["free"] = _visible_color(t["free"], t["surface"])
        t["danger"] = "#FF7378"
        t["tint"] = mix(interactive, t["surface"], 0.85)
        t["groups"] = [_visible_color(color, t["surface"]) for color in t["groups"]]
    p = t["primary"]
    t["months"] = [p, mix(p, "#FFFFFF", 0.4), mix(p, "#FFFFFF", 0.7)]
    low, high = mix(p, "#FFFFFF", 0.8), mix(p, "#000000", 0.2)
    t["rates"] = [mix(low, high, i / 5) for i in range(6)]
    t["heat"] = [mix(p, "#FFFFFF", 0.92), p, t["ink"]]
    if t["is_dark"]:
        t["months"] = [_visible_color(color, t["surface"]) for color in
                       (p, mix(p, t["surface"], 0.3), mix(p, t["surface"], 0.6))]
        low, high = mix(p, t["surface"], 0.8), p
        t["rates"] = [mix(low, high, i / 5) for i in range(6)]
        t["heat"] = [t["surface"], mix(p, t["surface"], 0.4), p]
    t["control_border"] = "#5F6F85" if t["is_dark"] else t["line"]
    return t
