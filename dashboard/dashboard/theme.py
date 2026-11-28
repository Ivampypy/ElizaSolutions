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
}
THEME_NAMES = list(THEMES)


def get_theme(name: str) -> dict:
    t = dict(THEMES.get(name, THEMES[THEME_NAMES[0]]))
    p = t["primary"]
    t["months"] = [p, mix(p, "#FFFFFF", 0.4), mix(p, "#FFFFFF", 0.7)]
    light, dark = mix(p, "#FFFFFF", 0.8), mix(p, "#000000", 0.2)
    t["rates"] = [mix(light, dark, i / 5) for i in range(6)]
    t["heat"] = [mix(p, "#FFFFFF", 0.92), p, t["ink"]]
    return t
