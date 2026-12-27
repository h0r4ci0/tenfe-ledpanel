from __future__ import annotations

from .base import Context, Screen
from .registry import register
from ..render.icons import draw_icon, weather_icon
from ..render.text import draw_clipped, fit, marquee_offset

DAYS = ["Dl", "Dt", "Dc", "Dj", "Dv", "Ds", "Dg"]
MONTHS = ["gen", "feb", "mar", "abr", "mai", "jun", "jul", "ago", "set", "oct", "nov", "des"]

WHITE = (235, 235, 235)
GRAY = (95, 95, 95)
GREEN = (0, 220, 60)
AMBER = (255, 170, 0)
BLUE = (80, 180, 255)
SEP = (70, 70, 70)

# Maqueta 64x32 (y de dalt de cada franja)
Y_HEADER, Y_SEP, Y_ROWS, Y_BANNER = 0, 7, (9, 17), 25


@register
class DashboardScreen(Screen):
    """Capçalera (hora + data/temps), pròximes eixides, bàner d'avisos i espai lliure per als fardatxos."""

    id = "dashboard"
    name = "Panell"
    order = 5

    def __init__(self):
        self._t = 0.0
        self._mq: dict[str, list] = {}  # clau -> [text, temps]

    def on_enter(self, ctx: Context) -> None:
        self._t = 0.0
        self._mq.clear()

    def update(self, dt: float, ctx: Context) -> None:
        self._t += dt
        for st in self._mq.values():
            st[1] += dt

    # ------------------------------------------------------------ utilitats
    def _scroll(self, key: str, text: str, text_w: int, win_w: int, speed: float) -> int:
        st = self._mq.get(key)
        if st is None or st[0] != text:
            st = self._mq[key] = [text, 0.0]
        return marquee_offset(st[1], text_w, win_w, speed)

    @staticmethod
    def _fresh(reading, max_age):
        return reading is not None and reading.value is not None and reading.age() <= max_age

    # ------------------------------------------------------------ capçalera
    def _header(self, img, ctx: Context):
        big, small = ctx.fonts.get("5x7"), ctx.fonts.get("4x6")
        now = ctx.now()
        sep = ":" if now.second % 2 == 0 else " "
        big.draw(img, 0, Y_HEADER, f"{now:%H}{sep}{now:%M}", WHITE)

        weather = self._weather(ctx)
        cfg = ctx.config.dashboard
        show_weather = weather is not None and int(self._t // cfg.rotate_s) % 2 == 1
        x0 = 28
        if show_weather:
            icon, temp, hum = weather
            draw_icon(img, x0, Y_HEADER, icon)
            small.draw(img, x0 + 9, Y_HEADER + 1, f"{round(temp)}°", WHITE)
            small.draw(img, x0 + 23, Y_HEADER + 1, f"{min(99, round(hum))}%", BLUE)
        else:
            date = f"{DAYS[now.weekday()]} {now.day:02d} {MONTHS[now.month - 1]}"
            small.draw(img, x0, Y_HEADER + 1, date, WHITE)

    def _weather(self, ctx: Context):
        cfg = ctx.config.weather
        w = ctx.data.get("weather")
        i = ctx.data.get("indoor")
        outdoor = None
        if self._fresh(w, cfg.interval_s * 3):
            v = w.value
            outdoor = (weather_icon(v["code"], v["is_day"]), v["temp"], v["hum"])
        indoor = None
        if self._fresh(i, ctx.config.sensors.dht11.interval_s * 3) and i.error is None:
            indoor = ("house", i.value["temp"], i.value["hum"])
        if cfg.source == "outdoor":
            return outdoor
        if cfg.source == "indoor":
            return indoor
        return outdoor or indoor

    # ------------------------------------------------------------ transport
    def _transit(self, ctx: Context):
        cfg = ctx.config.transit
        r = ctx.data.get("transit")
        if r is None or r.value is None:
            return None, True
        stale = r.age() > max(cfg.interval_s * 3, 180)   # si l'API cau, descompta uns 3 min i després «--»
        elapsed = int(r.age() // 60)
        items = []
        for it in r.value["items"]:
            m = it["minutes"] - elapsed
            if m >= 0:
                items.append({**it, "minutes": m})
        return items[: cfg.rows], stale

    def _color_for(self, ctx: Context, item) -> tuple:
        colors = ctx.config.transit.colors
        c = colors.get(item["label"]) or colors.get(item["kind"]) or [90, 90, 90]
        return tuple(c)

    def _row(self, img, y, item, stale, ctx: Context):
        small, big = ctx.fonts.get("4x6"), ctx.fonts.get("5x7")
        px = img.load()
        speed = ctx.config.dashboard.scroll_px_s

        # etiqueta de línia (rectangle de color + text)
        label = item["label"]
        bw = max(11, big.width(label) + 2)
        col = self._color_for(ctx, item)
        for dx in range(bw):
            for dy in range(7):
                px[dx, y + dy] = (*col, 255)
        lum = 0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]
        big.draw(img, (bw - big.width(label)) // 2, y, label, (0, 0, 0) if lum > 150 else (255, 255, 255))

        # minuts (dreta): número gran + «m» petita; «ara» si ja arriba
        m = item["minutes"]
        if stale:
            txt_w = small.width("--")
            small.draw(img, 64 - txt_w, y + 1, "--", GRAY)
            right = 64 - txt_w
        elif m == 0:
            txt_w = small.width("ara")
            small.draw(img, 64 - txt_w, y + 1, "ara", AMBER)
            right = 64 - txt_w
        else:
            num = str(min(m, 99))
            w_num = big.width(num)
            right = 64 - (w_num + big.width("m"))
            x = big.draw(img, right, y, num, GREEN)
            big.draw(img, x, y, "m", GREEN)

        # destinació (entre l'etiqueta i els minuts), amb marquesina si no cap
        dx0 = bw + 2
        win = right - 2 - dx0
        dest = item["destination"] or ""
        if dest:
            tw = small.width(dest)
            off = self._scroll(f"row{y}", dest, tw, win, speed)
            draw_clipped(img, small, dx0, y + 1, win, dest, GRAY if stale else WHITE, off)

    def _transit_block(self, img, ctx: Context):
        items, stale = self._transit(ctx)
        small = ctx.fonts.get("4x6")
        if not items:
            msg = "Sense dades" if items is None or stale else "Sense trens"
            small.draw(img, 0, Y_ROWS[0] + 1, msg, GRAY)
            return
        for y, item in zip(Y_ROWS, items):
            self._row(img, y, item, stale, ctx)

    # ------------------------------------------------------------ bàner
    def _banner(self, img, ctx: Context):
        r = ctx.data.get("notice")
        if not self._fresh(r, 6 * 3600) or not r.value["items"]:
            return
        text = "   ·   ".join(n["text"] for n in r.value["items"])
        big = ctx.fonts.get("5x7")
        cfg = ctx.config.dashboard
        draw_icon(img, 0, Y_BANNER, "warn")
        win = cfg.banner_width - 9
        tw = big.width(text)
        off = self._scroll("banner", text, tw, win, cfg.scroll_px_s)
        draw_clipped(img, big, 9, Y_BANNER, win, text, WHITE, off)

    # ------------------------------------------------------------ render
    def render(self, ctx: Context):
        img = self.blank(ctx)
        px = img.load()
        for x in range(img.width):
            px[x, Y_SEP] = (*SEP, 255)
        self._header(img, ctx)
        self._transit_block(img, ctx)
        self._banner(img, ctx)
        return img
