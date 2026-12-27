"""Pròximes eixides des de l'API de transport (valencia-transit-api).

Guarda al DataStore (clau 'transit'):  {"items": [{"label", "kind", "destination", "minutes"}, ...]}
ordenat per minuts. Accepta les respostes de /metro/{estacio}/next ("arrivals")
i de /departures/{id} ("departures").
"""
from __future__ import annotations

import asyncio
import logging

from ._http import get_json

log = logging.getLogger(__name__)
KEY = "transit"


def badge_label(line: str, kind: str, tram_lines) -> str:
    line = (line or "?").strip()
    if kind == "metro":
        return ("T" if line in tram_lines else "L") + line
    return line


def normalize(data: dict, kind: str, tram_lines) -> list[dict]:
    rows = data.get("arrivals")
    if rows is None:
        rows = data.get("departures", [])
    out = []
    for x in rows:
        m = x.get("arrival_in_min")
        if m is None:
            continue
        out.append({
            "label": badge_label(str(x.get("line", "")), kind, tram_lines),
            "kind": kind,
            "destination": (x.get("destination") or x.get("headsign") or "").strip(),
            "minutes": int(m),
        })
    return out


async def run(cfg, store):
    """cfg = config.transit"""
    while True:
        items, errors = [], []
        for src in cfg.sources:
            try:
                data = await asyncio.to_thread(get_json, cfg.api_base.rstrip("/") + src.url)
                items += normalize(data, src.kind, cfg.tram_lines)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{src.url}: {e}")
        if items or not errors:
            items.sort(key=lambda i: i["minutes"])
            store.set(KEY, {"items": items})
        else:
            store.set_error(KEY, "; ".join(errors))
            log.warning("Transport: %s", errors[0])
        await asyncio.sleep(cfg.interval_s)
