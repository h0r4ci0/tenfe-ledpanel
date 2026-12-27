from __future__ import annotations

import asyncio
import logging
import threading

import uvicorn

from ..control import ir
from ..control.web.server import create_app
from ..providers import dht11, notices, transit, weather

log = logging.getLogger(__name__)


async def supervise(name, factory):
    """Reinicia una tasca amb backoff si falla; si acaba amb normalitat, la deixa."""
    delay = 1
    while True:
        try:
            await factory()
            log.info("Tasca '%s' finalitzada", name)
            return
        except asyncio.CancelledError:
            raise
        except (Exception, SystemExit):
            log.exception("La tasca '%s' ha fallat; reintent en %ss", name, delay)
        await asyncio.sleep(delay)
        delay = min(delay * 2, 60)


class Runtime(threading.Thread):
    """Bucle asyncio en un fil propi: web, IR i providers."""

    def __init__(self, cfg, controller, store, frame_provider):
        super().__init__(name="asyncio-runtime", daemon=True)
        self.cfg = cfg
        self.controller = controller
        self.store = store
        self.frame_provider = frame_provider

    def run(self):
        asyncio.run(self._main())

    async def _web(self):
        app = create_app(self.controller, self.frame_provider)
        conf = uvicorn.Config(app, host=self.cfg.web.host, port=self.cfg.web.port, log_level="warning")
        await uvicorn.Server(conf).serve()

    async def _main(self):
        tasks = [supervise("web", self._web)]
        if self.cfg.ir.enabled:
            tasks.append(supervise("ir", lambda: ir.run(self.cfg.ir, self.controller)))
        if self.cfg.sensors.dht11.enabled:
            tasks.append(supervise("dht11", lambda: dht11.run(self.cfg.sensors.dht11, self.store)))
        if self.cfg.transit.enabled:
            tasks.append(supervise("transit", lambda: transit.run(self.cfg.transit, self.store)))
        if self.cfg.weather.enabled:
            tasks.append(supervise("weather", lambda: weather.run(self.cfg.weather, self.store)))
        if self.cfg.notices.enabled:
            tasks.append(supervise("notices", lambda: notices.run(self.cfg.transit, self.cfg.notices, self.store)))
        await asyncio.gather(*tasks)
