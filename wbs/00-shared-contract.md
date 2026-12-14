# Shared Contract (read this first: every package depends on it)

This file fixes everything that more than one package touches. **Do not change it in a work package.** If something here is wrong or missing, say so in your handoff note and work around it in your own files.

---

## 1. Repository layout and ownership

```
firmware/                      SW-01  PlatformIO project for the ESP32
  platformio.ini
  src/*.cpp, src/*.h
  test/                        SW-01  native unit tests
host/                          Python laptop app (package name: painter)
  config.yaml                  SW-02  settings (values below are the defaults)
  requirements.txt             SW-02
  pyproject.toml               SW-07  (installs the `painter` command)
  painter/__init__.py          SW-02
  painter/config.py            SW-02
  painter/kinematics.py        SW-02
  painter/transform.py         SW-02
  painter/strokes.py           SW-02
  painter/image_to_strokes.py  SW-03
  painter/svg_input.py         SW-03
  painter/tiler.py             SW-04
  painter/marks.py             SW-04
  painter/planner.py           SW-05
  painter/gcode.py             SW-05
  painter/connection.py        SW-06
  painter/simarm.py            SW-06
  painter/sender.py            SW-06
  painter/keys.py              SW-06
  painter/register.py          SW-06
  painter/session.py           SW-06
  painter/simulate.py          SW-07
  painter/testpatterns.py      SW-07
  painter/cli.py, __main__.py  SW-07
  tests/test_<module>.py       each package tests its own modules
  tests/test_end_to_end.py     SW-07
wbs/handoff/SW-xx.md           each package writes its own
```

Python 3.11+. Allowed dependencies (`host/requirements.txt`): `numpy`, `opencv-python-headless`, `shapely>=2`, `pyserial`, `pyyaml`, `matplotlib`, `pytest`. Run tests from `host/` with `python -m pytest`.

## 2. Coordinate systems (all lengths in mm, angles in degrees unless stated)

- **Arm coordinates**: origin on the shoulder axis. **+X** points to the right and **+Y** points forward (away from the person, toward the far edge of the paper). Counter-clockwise is positive when viewed from above. All G-code sent to the firmware is in arm coordinates.
- **Sheet coordinates**: origin at the **far-left corner** of the paper as the person sits in front of it. **+X** points right and **+Y** points toward the person (like image pixels). Pictures, strokes, tiles and pencil marks are stored in sheet coordinates.
- **Tile → arm mapping (nominal, base placed perfectly):** tile `i` has sheet rectangle `(x, y, w, h)` and `y0` taken from the config. Its shoulder sits at sheet point `S = (x + w/2, y + h + y0)`.
  - `arm = (sx - S.x, S.y - sy)`
  - `sheet = (S.x + ax, S.y - ay)`

  This is a mirror mapping (Y flips), not a rotation.
- **Correction (from 2-point alignment):** a rigid transform `T` (rotation θ plus shift) **in arm coordinates**. It maps *nominal* arm positions to *actual* arm positions:
  - `arm_actual = T(arm_nominal)`, where `arm_nominal = sheet_to_arm(sheet_point)`.
  - `T = Rigid2D.from_two_points(A_nom, B_nom, A_meas, B_meas)`.
  - `A_nom` and `B_nom` are `base.align_a` and `base.align_b`. `A_meas` and `B_meas` are the arm positions where the user jogged the brush tip onto the real pencil crosses.

## 3. Machine geometry (defaults in `host/config.yaml`)

| Key | Default | Meaning |
|---|---|---|
| `arm.l1`, `arm.l2` | 170, 170 | shoulder→elbow, elbow→brush tip |
| `arm.elbow_sign` | -1 | elbow angle is ≤ 0 (forearm turns clockwise from the upper arm, seen from above) |
| `arm.shoulder_limits` | [55, 235] | allowed shoulder angle θ1 |
| `arm.elbow_limits` | [-165, 0] | allowed elbow angle θ2 |
| `arm.serial_port`, `arm.baud` | auto, 115200 | |
| `tile.width`, `tile.height` | 270, 190 | tile size |
| `tile.y0` | 70 | shoulder axis → near edge of the tile |
| `tile.overlap` | 15 | minimum overlap between tiles |
| `tile.seam_stagger`, `tile.seam_period` | 5, 24 | zig-zag seam inside the overlap |
| `base.pointer_left/right` | [-100,55], [100,55] | pointer notches on the base front edge (arm coords) |
| `base.align_a/b` | [-110,85], [110,85] | alignment crosses (arm coords) |
| `base.footprint` | 460×150 rectangle, y from 55 to -95 | for pictures only |
| `base.park` | [0,150] | where `G28` goes |
| `station.water`, `station.towel` | [-195,35], [-170,45] | water cup and towel (arm coords). Safe zones: left x −215…−150, y 25…55; right (pans) x 150…212, y 20…55 |
| `station.swirl_mm` | 4 | radius of the dip/rinse circles |
| `paper_rgb` | [248,246,238] | colour left unpainted |
| `paints[]` | `{name, rgb, pan:[x,y]}` × 6 | pan positions in arm coords |
| `painting.brush_width` | 4 | |
| `painting.hatch_spacing` | 3.2 | |
| `painting.paint_per_dip_mm` | 150 | painted length per refill |
| `painting.min_stroke_mm` | 2 | |
| `painting.outline` | true | |
| `painting.travel_feed`, `painting.paint_feed` | 3000, 1200 | mm/min |
| `painting.brush_dwell_ms` | 250 | wait after the brush servo moves |
| `painting.margin` | 15 | unpainted border of the sheet |
| `painting.refill` | true | false = markers/pens: never dip or rinse |

The defaults reach every point of the tile, every pan, the water and the towel inside the joint limits. Keep it that way: SW-02's tests check it.

## 4. Kinematics (Python `painter.kinematics` and firmware `kinematics.h` must agree)

```
r² = x² + y²
c  = (r² − l1² − l2²) / (2·l1·l2)          unreachable if |c| > 1
θ2 = elbow_sign · acos(c)
θ1 = atan2(y, x) − atan2(l2·sin θ2, l1 + l2·cos θ2)
θ1 is normalised to [0, 360); if θ1 > shoulder_max and θ1 − 360 ≥ shoulder_min, use θ1 − 360
reachable  ⇔  |c| ≤ 1 and θ1 within shoulder_limits and θ2 within elbow_limits
forward:  x = l1·cos θ1 + l2·cos(θ1+θ2),  y = l1·sin θ1 + l2·sin(θ1+θ2)
```

Test vectors (l1 = l2 = 170, elbow_sign = −1, limits as above), with angles to ±0.01°:

| (x, y) | θ1 | θ2 |
|---|---|---|
| (0, 150) | 153.821 | −127.642 |
| (100, 200) | 112.313 | −97.756 |
| (−135, 70) | 216.024 | −126.864 |
| (135, 260) | 93.059 | −60.997 |
| (−195, 20) | 228.937 | −109.585 |
| (219, 45) | 60.496 | −97.770 |
| (0, 70) | 168.119 | −156.238 |
| (0, 345), (0, 10), (200, −50) | unreachable | |

## 5. Serial protocol (USB, 115200 baud, 8N1, lines end with `\n`, `\r` ignored)

On boot the firmware prints `painter-arm ready v1`. It then moves to park with the brush up.

Each received line produces exactly one final reply line, either `ok` or `error: <reason>`. Some commands print extra lines before that `ok`. Text after `;` is a comment, and empty or comment-only lines reply `ok`. Commands are case-insensitive. Numbers may have decimals.

**Queued commands.** These are executed in order by the motion queue, which holds at least 16 entries. `ok` is sent as soon as the command is *queued*. When the queue is full, the firmware stops reading until there is room, so the host must wait for `ok` before sending the next line.

| Command | Meaning |
|---|---|
| `G0 X<mm> Y<mm> [F<mm/min>]` | travel move (brush state unchanged). Default F = last travel F, starting at 3000 |
| `G1 X<mm> Y<mm> [F<mm/min>]` | painting move. Default F = last paint F, starting at 1200 |
| `M3 S<0\|1\|2>` | brush state: 0 = UP, 1 = PAINT, 2 = DIP |
| `G4 P<ms>` | wait |
| `G28` | brush UP, then travel to `park` |

A move whose target is unreachable replies `error: unreachable` and is not queued. X or Y may be omitted (the current value is kept).

**Immediate commands.**

| Command | Meaning |
|---|---|
| `M400` | waits until the queue is empty and the arm has stopped, then `ok` |
| `M114` | prints `X:<x> Y:<y> S:<θ1> E:<θ2> B:<brush>` then `ok` |
| `M112` | emergency stop: clear the queue, brush UP, stop where it is, `ok` |
| `M500` | save settings to flash |
| `M501` | load settings from flash |
| `M502` | reset settings to defaults (not saved until `M500`) |
| `M503` | print all settings as the commands that would set them, then `ok` |
| `LINKS <l1> <l2>` | set link lengths |
| `LIMITS <smin> <smax> <emin> <emax>` | set joint limits |
| `ELBOW <1\|-1>` | set elbow_sign |
| `PARK <x> <y>` | set the park position |
| `CALSET <S\|E> <deg_a> <us_a> <deg_b> <us_b>` | linear servo map for the shoulder (S) or elbow (E): pulse = us_a + (θ − deg_a)·(us_b − us_a)/(deg_b − deg_a) |
| `BRUSH <0\|1\|2> <us>` | pulse width for a brush state |
| `CAL <S\|E\|B> <us>` | drive one servo to a raw pulse (500–2500 µs) at once. Allowed only when the queue is empty. After it the position is unknown, and the next move first needs `G28` (moves reply `error: not homed` until then) |

**Firmware defaults (until calibrated):**
- Shoulder: `CALSET S 55 500 235 2500`
- Elbow: `CALSET E 0 500 -180 2500`
- Brush: `BRUSH 0 1000`, `BRUSH 1 1800`, `BRUSH 2 1900`
- `LINKS 170 170`, `LIMITS 55 235 -165 0`, `ELBOW -1`, `PARK 0 150`

**Host rule:** `config.yaml` is the single source of truth for `LINKS`, `LIMITS`, `ELBOW` and `PARK`, so the host sends those four right after connecting. Servo pulse calibration (`CALSET`, `BRUSH`) lives only in the firmware flash.

## 6. G-code the host writes for one tile (SW-05 writes it, SW-06 streams it)

```
; painter tile <index> of <count> (row <r>, col <c>)
; colours: <names in order>
M3 S0
G4 P<dwell>
... for each refill:  G0 to pan, M3 S2, G4, small G1 circle (swirl_mm), M3 S0, G4
... for each stroke:  G0 to start, M3 S1, G4, G1 ... G1, M3 S0, G4
... between colours:  rinse = G0 water, M3 S2, G4, 2 swirl circles, M3 S0, G4,
                      G0 towel, M3 S2, G4, G1 short 15 mm wipe, M3 S0, G4
M3 S0
G28
```

- Coordinates are written with 2 decimals, F as an integer.
- Every `G0`/`G1` target must be reachable by `painter.kinematics.Arm`.

## 7. Files written by the app

A plan lives in a folder, by default `host/out/<picture-name>/`:

```
plan.json        the whole job (format below)
marks.txt        the pencil marks table (human readable)
marks.png        printable diagram of the sheet with every mark and tile outline
preview.png      what will be painted, tiles and base positions
tiles/tile_01.gcode ...   nominal G-code (no alignment correction)
session.json     progress (created by `painter run`)
```

`plan.json`:

```json
{
  "version": 1,
  "source": "picture.jpg",
  "paper": [594, 420],
  "n_colors": 5,
  "created": "2026-12-14T10:00:00",
  "config_snapshot": { "...": "a full copy of config.yaml at planning time" },
  "tiles": [
    {
      "index": 1, "row": 0, "col": 0,
      "rect": [x, y, w, h], "y0": 70,
      "cell": [[x, y], ...],
      "marks": { "L1": {"x": 0, "y": 0, "kind": "pointer", "on_sheet": true},
                 "R1": {}, "A1": {}, "B1": {} },
      "strokes": [ {"color": 0, "kind": "fill", "points": [[x, y], ...]} ]
    }
  ]
}
```

- The tile `cell` is the polygon the tile is responsible for.
- Strokes are in **sheet** coordinates and already cut to the cell.
- Tiles are listed in painting order: `index` starts at 1, rows start at the far edge (row 0, smallest Y), and columns run left to right.

`session.json`:

```json
{ "plan": "plan.json", "done": [1, 2],
  "corrections": {"1": {"theta_deg": 0.4, "tx": -1.2, "ty": 0.8}},
  "updated": "2026-12-14T11:00:00" }
```

## 8. Python public API (other packages rely on these exact names)

### `painter.config` (SW-02)
- `load_config(path=None) -> dict`: `None` means `host/config.yaml`. The dict also gets `cfg["_path"]`.
- `save_config(cfg, path=None)`: writes YAML without `_path`.

### `painter.kinematics` (SW-02)
- `class Unreachable(ValueError)`
- `@dataclass Arm(l1, l2, elbow_sign=-1, shoulder_limits=(55,235), elbow_limits=(-165,0))`
  - `Arm.from_config(cfg)`
  - `.ik(x, y) -> (θ1, θ2)`: raises `Unreachable`
  - `.fk(θ1, θ2) -> (x, y)`
  - `.reachable(x, y) -> bool`

### `painter.transform` (SW-02)
- `@dataclass Rigid2D(theta=0.0 [radians], tx=0.0, ty=0.0)`
  - `.apply(pts)`: takes an array of shape (...,2) and returns the same shape
  - `Rigid2D.from_two_points(a0, b0, a1, b1)`
  - `.to_dict()`: gives `{"theta_deg", "tx", "ty"}`
  - `Rigid2D.from_dict(d)`

### `painter.strokes` (SW-02)
- `@dataclass Stroke(color: int, points: np.ndarray (N,2), kind: str = "fill")`
  - `kind` is `"fill"` or `"outline"`; `color` indexes `cfg["paints"]`
  - `.length()`, `.reversed()`, `.to_dict()`, `Stroke.from_dict(d)`
- `color_order(cfg) -> list[int]`: paint indices ordered light → dark, by luminance 0.2126R + 0.7152G + 0.0722B

### `painter.image_to_strokes` (SW-03)
- `paint_area(cfg, paper_w, paper_h) -> (x, y, w, h)`: the sheet minus the margin
- `image_to_strokes(cfg, path, paper_w, paper_h, n_colors=5) -> list[Stroke]`: sheet coordinates, ordered light → dark
- `rgb_to_strokes(cfg, rgb: np.ndarray, paper_w, paper_h, n_colors=5) -> list[Stroke]`

### `painter.svg_input` (SW-03)
- `svg_to_strokes(cfg, path, paper_w, paper_h) -> list[Stroke]`

### `painter.tiler` (SW-04)
- `@dataclass Tile(index, row, col, x, y, w, h, y0, cell: shapely.Polygon, strokes: list[Stroke])`
  - `.shoulder`
  - `.arm_to_sheet(pts)`, `.sheet_to_arm(pts)`
  - `.marks(cfg, paper_w, paper_h) -> dict`
  - `.to_dict(cfg, paper_w, paper_h)`, `Tile.from_dict(d)`
- `make_tiles(cfg, paper_w, paper_h) -> list[Tile]`
- `assign_strokes(tiles, strokes, min_piece_mm=0.5) -> None`
- `coverage(tiles) -> shapely geometry`

### `painter.marks` (SW-04)
- `marks_table(plan: dict) -> str`
- `draw_marks_sheet(plan: dict, out_png: str) -> None`

### `painter.planner` (SW-05)
- `@dataclass Op(kind: str, x: float = 0, y: float = 0, state: int = 0, ms: int = 0, comment: str = "")`
  - `kind` is one of `"travel"`, `"paint"`, `"brush"`, `"wait"`, `"comment"`
- `plan_tile_ops(cfg, strokes_arm: list[Stroke]) -> list[Op]`: strokes already in arm coordinates

### `painter.gcode` (SW-05)
- `ops_to_gcode(cfg, ops) -> list[str]`
- `tile_gcode(cfg, tile: Tile, correction: Rigid2D | None = None, count: int = 1) -> list[str]`: converts the tile strokes sheet → arm, applies the correction, plans and writes the code; `count` is the tile total, used for the header comment

### `painter.connection` (SW-06)
- `open_connection(cfg, port: str | None = None) -> Connection`
  - `port` `"sim"` gives the simulator; `None` or `"auto"` finds a port
- `Connection`:
  - `.command(line, timeout=30.0) -> list[str]`: returns the extra lines; raises `ArmError` on `error:`
  - `.close()`
  - `.position() -> (x, y)`: uses `M114`
- `class ArmError(RuntimeError)`

### `painter.simarm` (SW-06)
- `SimulatedArm(cfg)`: speaks the exact protocol of section 5 in memory. Used by `open_connection(port="sim")` and by tests.
  - `.trace`: a list of `(x, y, brush_state)` after each executed move

### `painter.sender` (SW-06)
- `stream(conn, lines, on_progress=None) -> None`: Ctrl+C pauses and asks resume/abort; abort sends `M112` then `G28`
- `sync_settings(conn, cfg)`: sends LINKS/LIMITS/ELBOW/PARK

### `painter.keys` (SW-06)
- `get_key() -> str`: one of `"up"`, `"down"`, `"left"`, `"right"`, `"enter"`, `"esc"`, or the character typed. Works on Windows and on macOS/Linux.

### `painter.register` (SW-06)
- `measure_correction(conn, cfg) -> Rigid2D`: interactive 2-point alignment
- `jog(conn, cfg, start=(x, y), prompt="") -> (x, y)`: interactive brush-UP jog with the arrow keys; `+`/`-` change the step (5 / 1 / 0.5 / 0.2 mm), Enter accepts, Esc cancels

### `painter.session` (SW-06)
- `Session.load_or_create(plan_dir) -> Session`
  - `.done`, `.corrections`, `.mark_done(index, correction)`, `.save()`, `.next_tile(n_tiles) -> int | None`

## 9. CLI (SW-07 builds it; physical guides refer to it)

Run from `host/` as `python -m painter <command>`; it is also installed as `painter`. Every command takes `--config PATH` and `--port PORT|sim`.

| Command | What it does |
|---|---|
| `plan <picture.jpg\|png\|svg> --paper <W>x<H> [--colors 5] [--out DIR] [--preview]` | makes the plan folder of section 7. `--paper` also accepts `A4`, `A3`, `A2`, `A1` (landscape; add `-portrait`). With `--test-pattern grid\|seam\|swatch` instead of a picture, it makes a test plan |
| `marks <plan dir>` | prints the marks table and opens/writes `marks.png` |
| `preview <plan dir>` | writes and opens `preview.png` |
| `run <plan dir> [--resume] [--no-align]` | the guided tile loop: place base → align → paint → save → next |
| `send <file.gcode>` | streams one file |
| `jog` | moves the brush with the arrow keys and prints its position |
| `calibrate servos` | guided `CAL`/`CALSET`/`BRUSH`, then `M500` |
| `calibrate station` | jog to each pan, the water and the towel; saves them into `config.yaml` |
| `status` | connects, prints `M114` and `M503` |
