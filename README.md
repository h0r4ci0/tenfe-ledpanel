# LED Panel Dashboard (64×32 RGB)

Panell informatiu en Python per a una matriu LED RGB de **64×32 píxels** (pensat per a Raspberry Pi amb `rpi-rgb-led-matrix`, però també previsualitzable en qualsevol ordinador).

Mostra en temps real l'**hora**, la **data** i l'**oratge** alternats, les **pròximes eixides de transport públic** (Metrovalencia, EMT, Rodalia via `valencia-transit-api`) i un **bàner d'avisos** per a targetes a punt de caducar, reservant un espai inferior dret per a animacions (*fardatxos*).

> **Nota sobre l'abast d'aquest repositori:** Aquest paquet conté el mòdul complet del *dashboard* (pantalla principal, proveïdors de dades `transit`, `weather` i `notices`, renderitzador d'icones 7×7 i marquesina, motor `runtime`, configuració, proves i eina de previsualització). Per a l'execució completa en maquinari, s'integra amb el nucli base de `ledpanel` (`main.py`, `core/datastore.py`, `render/fonts.py`, `render/compositor.py`, `screens/base.py`, `screens/registry.py`, `control/` i la carpeta `fonts/`).

---

## Disseny de la pantalla (64×32 px)

```text
y=0  ┌──────────────────────────────────────────────────────────┐
     │ 10:24     [☀] 16° 72%   (alterna cada 5 s amb Dt 09 des) │  Capçalera
y=7  ├──────────────────────────────────────────────────────────┤  Separador
y=9  │ [T4] Dr. Lluch                                       4m  │  Eixida 1
y=17 │ [T6] Marítim                                        ara  │  Eixida 2
y=25 │ [!] Renova la targeta SUM...          │ (espai lliure)   │  Bàner + animació
     └──────────────────────────────────────────────────────────┘
       x=0                                   x=44            x=64
```

## Característiques principals

- **Capçalera dinàmica:** rellotge amb dos punts parpellejants i rotació automàtica entre la data (en valencià) i la temperatura/humitat (exterior via Open-Meteo o interior via sensor DHT11 com a *fallback*).
- **Transport públic en temps real:** consumeix `valencia-transit-api`, fusiona múltiples parades (metro, tramvia, bus i tren), aplica colors personalitzables per línia (`T4`, `T6`, `L1`, `C2`, etc.) i descompta els minuts localment fins a ~3 minuts si l'API falla abans de mostrar `--`.
- **Avisos de caducitat:** consulta `GET /cards` i mostra un bàner amb marquesina per a targetes pròximes a caducar o caducades.
- **Renderitzat per a baixa resolució:** icones *pixel art* de 7×7 mapejades a codis WMO d'Open-Meteo i desplaçament suau (*marquee*) amb pauses a l'inici i al final quan el text no cap.
- **Arquitectura asíncrona resilient:** cada proveïdor corre en el seu propi bucle `asyncio` supervisat amb *backoff* exponencial, sense bloquejar mai el fil de renderitzat.
- **Eina de previsualització i proves:** genera imatges PNG amb efecte de LEDs i inclou bateria de proves unitàries sense necessitat de xarxa ni Raspberry Pi.

---

## Estructura del projecte

```text
ledpanel-dashboard/
├── config.yaml                    # Configuració general (pantalla, APIs, sensors, dashboard)
├── requirements.txt               # Dependències Python
├── README.md                      # Documentació del projecte
├── LICENSE                        # Llicència MIT
├── .gitignore
├── ledpanel/
│   ├── config.py                  # Models Pydantic i càrrega de config.yaml
│   ├── core/
│   │   └── runtime.py             # Fil asyncio amb supervisió de tasques (web, IR, providers)
│   ├── providers/
│   │   ├── _http.py               # Client HTTP JSON lleuger (urllib, sense dependències extra)
│   │   ├── transit.py             # Pròximes eixides (valencia-transit-api)
│   │   ├── weather.py             # Oratge actual (Open-Meteo, sense clau d'API)
│   │   └── notices.py             # Avisos de targetes (GET /cards)
│   ├── render/
│   │   ├── icons.py               # Icones 7×7 (sol, lluna, núvol, pluja, neu, tempesta, avís...)
│   │   └── text.py                # Retall, el·lipsi i càlcul de marquesina
│   └── screens/
│       └── dashboard.py           # Pantalla principal del panell
├── tools/
│   └── preview.py                 # Genera captures PNG amb efecte LED i dades de mostra
└── tests/
    └── test_dashboard.py          # Proves unitàries de providers, marquesina i renderitzat
```

---

## Requisits i instal·lació

### 1. Preparació de la Raspberry Pi (maquinari)

Afig la configuració següent a `/boot/firmware/config.txt` (en Raspberry Pi OS Bullseye: `/boot/config.txt`) i reinicia:

```ini
dtparam=audio=off
dtoverlay=gpio-ir,gpio_pin=6,gpio_pull=up
dtoverlay=dht11,gpiopin=5
```

*(Opcional per a evitar parpellejos: afig `isolcpus=3` al final de la línia de `/boot/firmware/cmdline.txt`.)*

### 2. Entorn Python i dependències

```bash
sudo apt update
sudo apt install -y python3-dev python3-venv cython3 build-essential python3-evdev ir-keytable

python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Si executes el projecte sobre una matriu LED física, compila i instal·la els *bindings* de [`rpi-rgb-led-matrix`](https://github.com/hzeller/rpi-rgb-led-matrix) dins del mateix entorn virtual:

```bash
cd ~/rpi-rgb-led-matrix
make build-python PYTHON=$(which python)
make install-python PYTHON=$(which python)
```

---

## Configuració (`config.yaml`)

Tots els paràmetres es validen amb Pydantic a `ledpanel/config.py`. Les seccions principals són:

| Secció | Descripció | Paràmetres clau |
| --- | --- | --- |
| `display` | Maquinari i geometria LED | `backend` (`auto`/`led`/`emulator`), `rows`, `cols`, `brightness`, `gpio_slowdown` |
| `transit` | API de transport i parades | `api_base`, `interval_s`, `rows`, `sources` (llista d'`url` + `kind`), `tram_lines`, `colors` |
| `weather` | Oratge exterior/interior | `latitude`, `longitude`, `interval_s`, `source` (`auto`/`outdoor`/`indoor`) |
| `notices` | Avisos de targetes | `enabled`, `interval_s`, `card_label` (p. ex. `"SUM"` o `null`) |
| `dashboard` | Comportament visual | `rotate_s` (alternança data/temps), `banner_width`, `scroll_px_s` |
| `ir` / `sensors` | Comandament IR i DHT11 | `device_name`, `codes`, `simulate` (`true` per a provar sense sensor) |

### Exemple de fonts de transport combinades

```yaml
transit:
  enabled: true
  api_base: http://127.0.0.1:8000
  rows: 2
  sources:
    - {url: "/metro/Garbí/next?limit=8", kind: metro}
    - {url: "/departures/emt-62", kind: bus}
    - {url: "/departures/renfe-nord-c2", kind: train}
```

### Proveïdors de dades

| Proveïdor | Font | Clau al `DataStore` |
| --- | --- | --- |
| `providers/transit.py` | `valencia-transit-api` (`/metro/{estacio}/next`, `/departures/{id}`) | `transit` |
| `providers/weather.py` | Open-Meteo (sense clau d'API) | `weather` |
| `providers/notices.py` | `valencia-transit-api` (`GET /cards`) | `notice` |

---

## Ús

### Execució en Raspberry Pi (amb el nucli complet de `ledpanel`)

```bash
sudo .venv/bin/python main.py
```

Un cop iniciat, la interfície web de control i previsualització estarà disponible a `http://<ip-de-la-pi>:8080`.

### Previsualització sense Raspberry Pi

L'script `tools/preview.py` renderitza la pantalla amb dades de mostra i guarda tant la imatge ampliada amb efecte de LEDs com la versió original 1:1 (`_1x.png`):

```bash
# Vista amb la data (t = 0 s)
python tools/preview.py dashboard preview_data.png --t 0

# Vista amb l'oratge (t = 7 s) i hora personalitzada
python tools/preview.py dashboard preview_temps.png --t 7 --hora 18:30:00
```

### Proves unitàries

Les proves no requereixen connexió a internet ni maquinari LED:

```bash
python -m pytest tests/test_dashboard.py
# o directament sense pytest:
python tests/test_dashboard.py
```

---

## Llicència

Distribuït sota llicència MIT. Consulta el fitxer [`LICENSE`](LICENSE) per a més informació.
