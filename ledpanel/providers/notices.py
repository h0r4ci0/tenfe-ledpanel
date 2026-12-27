"""Avisos per al bàner: targetes a punt de caducar (GET /cards de l'API de transport).

Guarda a 'notice': {"items": [{"text": "...", "level": "warn"|"error"}]}.
La lectura dels camps és tolerant: prova diversos noms habituals (vegeu les llistes *_KEYS).
"""
from __future__ import annotations

import asyncio
import logging
import re
from datetime import date, datetime

from ._http import get_json

log = logging.getLogger(__name__)
KEY = "notice"

STATUS_KEYS = ("status", "estat", "state")
LABEL_KEYS = ("label", "name", "nom", "title", "id")
DAYS_KEYS = ("days_left", "days_remaining", "days", "dies", "dies_restants", "queden")
DATE_KEYS = ("expires", "expiry", "expires_on", "expiry_date", "valid_until", "caducitat",
             "nueva_validez", "date")
MONTHS = ["gen.", "febr.", "març", "abr.", "maig", "juny", "jul.", "ag.", "set.", "oct.", "nov.", "des."]


def _first(d: dict, keys):
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return None


def parse_date(v) -> date | None:
    if not v:
        return None
    s = str(v).strip()[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def extract_cards(data) -> list[dict]:
    if isinstance(data, list):
        return [c for c in data if isinstance(c, dict)]
    if isinstance(data, dict):
        for k in ("cards", "targetes", "items"):
            if isinstance(data.get(k), list):
                return [c for c in data[k] if isinstance(c, dict)]
        vals = [dict(v, id=v.get("id", k)) for k, v in data.items() if isinstance(v, dict)]
        return vals or ([data] if _first(data, STATUS_KEYS) else [])
    return []


def card_notice(card: dict, label_override: str | None = None) -> dict | None:
    status = str(_first(card, STATUS_KEYS) or "").lower()
    if status not in ("expiring", "expired"):
        return None
    label = label_override or str(_first(card, LABEL_KEYS) or "").strip()
    label = re.sub(r"^(targeta|tarjeta|card)\s+", "", label, flags=re.I)
    if status == "expired":
        return {"text": f"Targeta {label} caducada".replace("  ", " "), "level": "error"}
    d = parse_date(_first(card, DATE_KEYS))
    days = _first(card, DAYS_KEYS)
    if d:
        tail = f" abans del {d.day} {MONTHS[d.month - 1]}"
    elif days is not None:
        tail = f" (queden {days} dies)"
    else:
        tail = ""
    return {"text": f"Renova la targeta {label}{tail}".replace("  ", " "), "level": "warn"}


async def run(transit_cfg, notices_cfg, store):
    while True:
        try:
            data = await asyncio.to_thread(get_json, transit_cfg.api_base.rstrip("/") + "/cards")
            items = [n for c in extract_cards(data) if (n := card_notice(c, notices_cfg.card_label))]
            store.set(KEY, {"items": items})
        except Exception as e:  # noqa: BLE001
            store.set_error(KEY, str(e))
            log.warning("Avisos: %s", e)
        await asyncio.sleep(notices_cfg.interval_s)
