from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent


class DisplayCfg(BaseModel):
    backend: Literal["auto", "led", "emulator"] = "auto"
    rows: int = 32
    cols: int = 64
    chain_length: int = 1
    parallel: int = 1
    hardware_mapping: str = "regular"
    gpio_slowdown: int = 4
    brightness: int = 60
    pwm_bits: int = 9
    limit_refresh_rate_hz: int = 120
    disable_hardware_pulsing: bool = False
    multiplexing: int = 0
    row_address_type: int = 0
    scan_mode: int = 0
    drop_privileges: bool = False


class RenderCfg(BaseModel):
    fps: int = 30


class WebCfg(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8080


class IrCfg(BaseModel):
    enabled: bool = True
    device_name: str = "gpio_ir_recv"
    debounce_s: float = 0.25
    codes: dict[str, str] = Field(default_factory=dict)


class Dht11Cfg(BaseModel):
    enabled: bool = True
    interval_s: int = 45
    simulate: bool = False


class SensorsCfg(BaseModel):
    dht11: Dht11Cfg = Dht11Cfg()


class TransitSource(BaseModel):
    url: str  # camí relatiu a api_base, p. ex. "/metro/Garbí/next?limit=8"
    kind: Literal["metro", "bus", "train"] = "metro"


class TransitCfg(BaseModel):
    enabled: bool = True
    api_base: str = "http://127.0.0.1:8000"
    interval_s: int = 20
    rows: int = 2
    sources: list[TransitSource] = [TransitSource(url="/metro/Garbí/next?limit=8")]
    tram_lines: list[str] = ["4", "6", "8", "10"]  # línies que s'etiqueten T4, T6... (la resta L1, L2...)
    # color de l'etiqueta per text d'etiqueta (T4, L1, C2...) o per tipus (bus, train, metro)
    colors: dict[str, list[int]] = {
        "T4": [255, 70, 0], "T6": [0, 130, 255], "T8": [150, 60, 200], "T10": [0, 170, 150],
        "L1": [190, 170, 0], "L2": [220, 40, 160], "L3": [210, 20, 30], "L5": [0, 160, 60],
        "L7": [240, 100, 150], "L9": [150, 100, 40],
        "metro": [90, 90, 90], "bus": [200, 30, 30], "train": [0, 100, 200],
    }


class WeatherCfg(BaseModel):
    enabled: bool = True
    interval_s: int = 600
    latitude: float = 39.4699
    longitude: float = -0.3763
    source: Literal["auto", "outdoor", "indoor"] = "auto"  # auto: exterior i, si falla, el DHT11


class NoticesCfg(BaseModel):
    enabled: bool = True
    interval_s: int = 900
    card_label: str | None = "SUM"  # text que es mostra com «targeta SUM»; null = el nom que torne l'API


class DashboardCfg(BaseModel):
    rotate_s: float = 5.0       # cada quant alterna data <-> temps a la capçalera
    banner_width: int = 44      # ample del bàner d'avisos (deixa lloc per als fardatxos a la dreta)
    scroll_px_s: float = 14.0   # velocitat del text que no cap


class ScreensCfg(BaseModel):
    order: list[str] = ["dashboard", "clock", "indoor", "test"]
    default: str = "dashboard"


class Config(BaseModel):
    display: DisplayCfg = DisplayCfg()
    render: RenderCfg = RenderCfg()
    fonts_dir: str = "fonts"
    web: WebCfg = WebCfg()
    ir: IrCfg = IrCfg()
    sensors: SensorsCfg = SensorsCfg()
    transit: TransitCfg = TransitCfg()
    weather: WeatherCfg = WeatherCfg()
    notices: NoticesCfg = NoticesCfg()
    dashboard: DashboardCfg = DashboardCfg()
    screens: ScreensCfg = ScreensCfg()


def load_config(path: str | Path | None = None) -> Config:
    path = Path(path) if path else ROOT / "config.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return Config(**data)
