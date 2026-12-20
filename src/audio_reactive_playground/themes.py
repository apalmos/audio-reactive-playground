from dataclasses import dataclass
from typing import Tuple

RGB = Tuple[int, int, int]
RGBA = Tuple[int, int, int, int]


@dataclass(frozen=True)
class Theme:
    name: str
    bg: RGB
    fg: RGB
    fg_muted: RGB
    grid: RGB
    accent: RGB
    accent_soft: RGB
    grain_strength: float = 3.5

    def rgba(self, color: RGB, alpha: float) -> RGBA:
        a = max(0, min(255, int(round(alpha * 255))))
        return (color[0], color[1], color[2], a)


THEMES: dict[str, Theme] = {
    # Deep warm charcoal canvas with bone lines and muted terracotta accent
    "charcoal": Theme(
        name="charcoal",
        bg=(18, 17, 16),
        fg=(236, 230, 220),
        fg_muted=(122, 115, 105),
        grid=(44, 41, 37),
        accent=(209, 122, 74),
        accent_soft=(156, 98, 66),
        grain_strength=3.5,
    ),
    # Warm archival paper canvas with deep charcoal ink and burnt sienna accent
    "paper": Theme(
        name="paper",
        bg=(242, 237, 229),
        fg=(26, 24, 22),
        fg_muted=(138, 130, 118),
        grid=(214, 206, 194),
        accent=(186, 88, 52),
        accent_soft=(196, 138, 108),
        grain_strength=4.0,
    ),
    # Espresso dark canvas with ivory lines and warm ochre/amber accent
    "amber": Theme(
        name="amber",
        bg=(14, 13, 11),
        fg=(240, 232, 216),
        fg_muted=(118, 108, 94),
        grid=(38, 34, 29),
        accent=(217, 160, 91),
        accent_soft=(150, 114, 70),
        grain_strength=3.5,
    ),
}


def get_theme(name: str) -> Theme:
    key = name.lower().strip()
    if key not in THEMES:
        available = ", ".join(THEMES.keys())
        raise ValueError(f"Unknown theme '{name}'. Available themes: {available}")
    return THEMES[key]
