"""Temps exterior (Open-Meteo, sense clau). Guarda a 'weather': {temp, hum, code, is_day}."""
from __future__ import annotations

import asyncio
import logging

from ._http import get_json

log = logging.getLogger(__name__)
KEY = "weather"
URL = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
       "&current=temperature_2m,relative_humidity_2m,weather_code,is_day&timezone=auto")


def parse(data: dict) -> dict:
    c = data["current"]
    return {"temp": float(c["temperature_2m"]), "hum": float(c["relative_humidity_2m"]),
            "code": int(c["weather_code"]), "is_day": bool(c.get("is_day", 1))}


async def run(cfg, store):
    """cfg = config.weather"""
    while True:
        try:
            data = await asyncio.to_thread(get_json, URL.format(lat=cfg.latitude, lon=cfg.longitude))
            store.set(KEY, parse(data))
        except Exception as e:  # noqa: BLE001
            store.set_error(KEY, str(e))
            log.warning("Temps: %s", e)
        await asyncio.sleep(cfg.interval_s)
