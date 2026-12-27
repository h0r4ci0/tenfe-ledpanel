"""Icones de píxel 7x7. Cada caràcter és un color de la paleta; '.' i 'K' són transparents."""
from __future__ import annotations

from PIL import Image

PALETTE = {
    "Y": (255, 200, 0),     # groc (sol, llamp, avís)
    "O": (255, 140, 0),     # taronja
    "W": (225, 225, 225),   # núvol blanc
    "G": (120, 120, 130),   # núvol gris
    "B": (0, 150, 255),     # pluja
    "C": (150, 220, 255),   # neu / lluna
    "R": (255, 60, 40),
}

ICONS: dict[str, list[str]] = {
    "sun": [
        "...Y...",
        ".Y.Y.Y.",
        "..YYY..",
        "Y.YYY.Y",
        "..YYY..",
        ".Y.Y.Y.",
        "...Y...",
    ],
    "moon": [
        "..CCC..",
        ".CC....",
        "CC.....",
        "CC.....",
        "CC.....",
        ".CC..CC",
        "..CCCC.",
    ],
    "partly": [
        "YY.....",
        "YY.WW..",
        "..WWWW.",
        ".WWWWWW",
        "WWWWWWW",
        ".WWWWW.",
        ".......",
    ],
    "cloud": [
        ".......",
        "..WWW..",
        ".WWWWW.",
        "WWWWWWW",
        "WWWWWWW",
        ".WWWWW.",
        ".......",
    ],
    "fog": [
        ".......",
        "GGGGGG.",
        ".......",
        ".GGGGGG",
        ".......",
        "GGGGGG.",
        ".......",
    ],
    "rain": [
        "..GGG..",
        ".GGGGG.",
        "GGGGGGG",
        ".......",
        ".B.B.B.",
        "B.B.B..",
        ".......",
    ],
    "snow": [
        "..GGG..",
        ".GGGGG.",
        "GGGGGGG",
        ".......",
        ".C.C.C.",
        "..C.C.C",
        ".......",
    ],
    "storm": [
        "..GGG..",
        ".GGGGG.",
        "GGGGGGG",
        "...YY..",
        "..YY...",
        "...Y...",
        "..Y....",
    ],
    "house": [
        "...O...",
        "..OOO..",
        ".OOOOO.",
        "OOOOOOO",
        ".OOKOO.",
        ".OOKOO.",
        ".OOKOO.",
    ],
    "warn": [
        "...Y...",
        "..YYY..",
        "..YKY..",
        ".YYKYY.",
        ".YYKYY.",
        "YYYYYYY",
        "YYYKYYY",
    ],
}


def weather_icon(code: int | None, is_day: bool = True) -> str:
    """Codi WMO (Open-Meteo) -> nom d'icona."""
    if code is None:
        return "cloud"
    if code in (0, 1):
        return "sun" if is_day else "moon"
    if code == 2:
        return "partly"
    if code == 3:
        return "cloud"
    if code in (45, 48):
        return "fog"
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        return "rain"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code in (95, 96, 99):
        return "storm"
    return "cloud"


def draw_icon(img: Image.Image, x: int, y: int, name: str) -> None:
    px = img.load()
    w, h = img.size
    for dy, row in enumerate(ICONS[name]):
        for dx, ch in enumerate(row):
            c = PALETTE.get(ch)
            if c is None:
                continue
            X, Y = x + dx, y + dy
            if 0 <= X < w and 0 <= Y < h:
                px[X, Y] = (*c, 255)
