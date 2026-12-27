from __future__ import annotations

import json
import urllib.parse
import urllib.request

UA = {"User-Agent": "ledpanel/1.0"}


def get_json(url: str, timeout: float = 8.0):
    """GET síncron que torna JSON. Es crida amb asyncio.to_thread. Escapa els caràcters no ASCII de la URL."""
    parts = urllib.parse.urlsplit(url)
    safe = urllib.parse.urlunsplit((
        parts.scheme, parts.netloc,
        urllib.parse.quote(parts.path, safe="/%"),
        urllib.parse.quote(parts.query, safe="=&%,:+"),
        "",
    ))
    req = urllib.request.Request(safe, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))
