"""Ajudes de text per a pantalles de poc espai: retall i desplaçament (marquesina)."""
from __future__ import annotations

from PIL import Image

PAUSE_START = 2.0
PAUSE_END = 1.2


def marquee_offset(t: float, text_w: int, win_w: int, speed: float) -> int:
    """Desplaçament (px) en l'instant t. Si el text cap, 0. Si no: pausa, desplaça, pausa, torna a començar."""
    overflow = text_w - win_w
    if overflow <= 0:
        return 0
    scroll_t = (overflow + 3) / speed
    cycle = PAUSE_START + scroll_t + PAUSE_END
    t = t % cycle
    if t < PAUSE_START:
        return 0
    return min(overflow + 3, int((t - PAUSE_START) * speed))


def draw_clipped(img: Image.Image, font, x: int, y: int, win_w: int, text: str, color, offset: int = 0) -> None:
    """Dibuixa `text` dins d'una finestra de win_w px d'ample començant a x, retallat i desplaçat."""
    tmp = Image.new("RGBA", (win_w, font.height + 2), (0, 0, 0, 0))
    font.draw(tmp, -offset, 0, text, color)
    img.paste(tmp, (x, y), tmp)


def fit(font, text: str, max_w: int) -> str:
    """Retalla el text amb punts suspensius si no cap (per a textos que no es desplacen)."""
    if font.width(text) <= max_w:
        return text
    while text and font.width(text + "…") > max_w:
        text = text[:-1]
    return text + "…"
