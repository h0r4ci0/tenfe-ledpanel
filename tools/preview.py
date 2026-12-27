#!/usr/bin/env python3
"""Renderitza una pantalla amb dades de mostra i la guarda com a PNG amb efecte de LEDs.

Ús:  python tools/preview.py [pantalla] [eixida.png] [--t SEGONS] [--hora HH:MM:SS]
Exemple:  python tools/preview.py dashboard /tmp/dash.png --t 7
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw  # noqa: E402

from ledpanel.config import ROOT, load_config  # noqa: E402
from ledpanel.core.datastore import DataStore  # noqa: E402
from ledpanel.render.compositor import compose  # noqa: E402
from ledpanel.render.fonts import FontManager  # noqa: E402
from ledpanel.screens import registry  # noqa: E402
from ledpanel.screens.base import Context  # noqa: E402


def led_effect(frame: Image.Image, scale: int = 12) -> Image.Image:
    w, h = frame.size
    out = Image.new("RGB", (w * scale, h * scale), (8, 8, 8))
    d = ImageDraw.Draw(out)
    r = scale * 0.42
    for y in range(h):
        for x in range(w):
            c = frame.getpixel((x, y))
            c = c if any(c) else (22, 22, 22)
            cx, cy = x * scale + scale / 2, y * scale + scale / 2
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c)
    return out


def sample_store(store: DataStore):
    store.set("transit", {"items": [
        {"label": "T4", "kind": "metro", "destination": "Dr. Lluch", "minutes": 4},
        {"label": "T6", "kind": "metro", "destination": "Marítim", "minutes": 12},
    ]})
    store.set("weather", {"temp": 16.2, "hum": 72, "code": 2, "is_day": True})
    store.set("indoor", {"temp": 22.0, "hum": 48})
    store.set("notice", {"items": [{"text": "Renova la targeta SUM abans del 15 des.", "level": "warn"}]})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("screen", nargs="?", default="dashboard")
    ap.add_argument("out", nargs="?", default="preview.png")
    ap.add_argument("--t", type=float, default=0.0, help="segons simulats des que s'entra a la pantalla")
    ap.add_argument("--hora", default="10:24:00")
    args = ap.parse_args()

    cfg = load_config()
    registry.discover()
    screens = registry.build([args.screen])
    screen = screens[args.screen]
    store = DataStore()
    sample_store(store)
    h, m, s = (int(x) for x in args.hora.split(":"))
    fixed = datetime(2026, 12, 9, h, m, s)
    ctx = Context(size=(cfg.display.cols * cfg.display.chain_length, cfg.display.rows * cfg.display.parallel),
                  fonts=FontManager(ROOT / cfg.fonts_dir), data=store, config=cfg, now=lambda: fixed)
    screen.on_enter(ctx)
    t = 0.0
    while t < args.t:
        screen.update(1 / 15, ctx)
        t += 1 / 15
    frame = compose(ctx.size, [screen.render(ctx)])
    led_effect(frame).save(args.out)
    frame.save(args.out.replace(".png", "_1x.png"))
    print("guardat", args.out)


if __name__ == "__main__":
    main()
