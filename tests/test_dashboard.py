"""Proves de la pantalla dashboard i dels providers (sense xarxa ni maquinari).

Execució:  python -m pytest tests/test_dashboard.py     (o:  python tests/test_dashboard.py)
"""
from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ledpanel.config import ROOT, load_config
from ledpanel.core.datastore import DataStore
from ledpanel.providers import notices, transit, weather
from ledpanel.render.fonts import FontManager
from ledpanel.render.icons import ICONS, weather_icon
from ledpanel.render.text import marquee_offset
from ledpanel.screens import registry
from ledpanel.screens.base import Context


# ---------------------------------------------------------------- providers
def test_transit_normalize_metro_and_departures():
    metro = {"arrivals": [{"line": "4", "destination": "Dr. Lluch", "arrival_in_min": 4},
                          {"line": "10", "destination": None, "arrival_in_min": 7},
                          {"line": "2", "destination": "Llíria", "arrival_in_min": None}]}
    out = transit.normalize(metro, "metro", ["4", "6", "8", "10"])
    assert [(o["label"], o["destination"], o["minutes"]) for o in out] == [("T4", "Dr. Lluch", 4), ("T10", "", 7)]

    dep = {"departures": [{"line": "C2", "headsign": "Moixent", "arrival_in_min": 6}]}
    assert transit.normalize(dep, "train", [])[0]["label"] == "C2"
    assert transit.normalize({"arrivals": [{"line": "1", "destination": "x", "arrival_in_min": 3}]}, "metro", ["4"])[0]["label"] == "L1"


def test_weather_parse_and_icons():
    v = weather.parse({"current": {"temperature_2m": 16.2, "relative_humidity_2m": 72, "weather_code": 2, "is_day": 1}})
    assert v == {"temp": 16.2, "hum": 72.0, "code": 2, "is_day": True}
    assert weather_icon(0, True) == "sun" and weather_icon(0, False) == "moon"
    assert weather_icon(61) == "rain" and weather_icon(95) == "storm" and weather_icon(None) == "cloud"
    for name, rows in ICONS.items():
        assert len(rows) == 7 and all(len(r) == 7 for r in rows), name


def test_card_notice_variants():
    a = notices.card_notice({"status": "expiring", "label": "SUMA Jove", "expires": "2026-12-15"}, "SUM")
    assert a == {"text": "Renova la targeta SUM abans del 15 des.", "level": "warn"}
    b = notices.card_notice({"status": "expiring", "name": "Targeta Abono", "days_left": 6})
    assert b["text"] == "Renova la targeta Abono (queden 6 dies)"
    c = notices.card_notice({"estat": "expired", "id": "suma"})
    assert c["level"] == "error" and "caducada" in c["text"]
    assert notices.card_notice({"status": "ok"}) is None
    assert notices.parse_date("15/12/2026") == date(2026, 12, 15)
    # formes de llista habituals
    assert len(notices.extract_cards({"cards": [{"status": "ok"}]})) == 1
    assert notices.extract_cards({"suma": {"status": "ok"}})[0]["id"] == "suma"


# ---------------------------------------------------------------- text
def test_marquee_offset():
    assert marquee_offset(5.0, 30, 40, 14) == 0                      # cap: no es mou
    assert marquee_offset(0.5, 100, 40, 14) == 0                     # pausa inicial
    seq = [marquee_offset(t / 10, 100, 40, 14) for t in range(0, 200)]
    assert max(seq) == 63 and seq == sorted(seq[: seq.index(63) + 1]) + seq[seq.index(63) + 1:]


# ---------------------------------------------------------------- pantalla
def _ctx(store, hms=(10, 24, 0)):
    cfg = load_config()
    registry.discover()
    fixed = datetime(2026, 12, 9, *hms)
    return Context(size=(64, 32), fonts=FontManager(ROOT / cfg.fonts_dir), data=store, config=cfg,
                   now=lambda: fixed), registry.build(["dashboard"])["dashboard"]


def _lit(img, box):
    x0, y0, x1, y1 = box
    return sum(1 for x in range(x0, x1) for y in range(y0, y1) if img.getpixel((x, y))[3])


def test_dashboard_renders_with_data():
    s = DataStore()
    s.set("transit", {"items": [{"label": "T4", "kind": "metro", "destination": "Dr. Lluch", "minutes": 4},
                                {"label": "T6", "kind": "metro", "destination": "Marítim", "minutes": 0}]})
    s.set("weather", {"temp": 16.2, "hum": 100, "code": 3, "is_day": True})
    s.set("notice", {"items": [{"text": "Renova la targeta SUM", "level": "warn"}]})
    ctx, scr = _ctx(s)
    scr.on_enter(ctx)
    img = scr.render(ctx)
    assert img.size == (64, 32)
    assert _lit(img, (0, 9, 64, 16)) > 40 and _lit(img, (0, 17, 64, 24)) > 40   # dues files
    assert _lit(img, (0, 25, 64, 32)) > 10                                        # bàner
    assert _lit(img, (50, 25, 64, 32)) == 0                                       # lloc lliure per als fardatxos
    for _ in range(200):                                                          # marquesines i rotació, sense errors
        scr.update(1 / 15, ctx)
        scr.render(ctx)


def test_dashboard_without_data_does_not_crash():
    ctx, scr = _ctx(DataStore())
    img = scr.render(ctx)
    assert _lit(img, (0, 9, 64, 16)) > 0          # «Sense dades»
    assert _lit(img, (0, 25, 64, 32)) == 0        # sense bàner


def test_dashboard_stale_transit_shows_dashes_and_countdown():
    s = DataStore()
    s.set("transit", {"items": [{"label": "T4", "kind": "metro", "destination": "X", "minutes": 5}]})
    ctx, scr = _ctx(s)
    items, stale = scr._transit(ctx)
    assert items[0]["minutes"] == 5 and not stale
    import time
    r = s.get("transit")
    s._data["transit"] = type(r)(r.value, time.time() - 130)      # fa 2 min i 10 s
    items, stale = scr._transit(ctx)
    assert items[0]["minutes"] == 3 and not stale
    s._data["transit"] = type(r)(r.value, time.time() - 3600)
    assert scr._transit(ctx)[1] is True


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok  ", fn.__name__)
    print(f"{len(fns)} proves OK")
