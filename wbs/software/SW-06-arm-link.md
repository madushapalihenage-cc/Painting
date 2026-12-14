# SW-06: Arm Link (serial, simulator, streaming, jog, alignment, saved progress)

**Wave:** 2 (after SW-02 is merged) · **Depends on:** SW-02 · **Branch:** `wbs/SW-06`

## Goal
Everything between the laptop and the arm:

- find and open the USB serial port
- an in-memory **simulated arm** that behaves exactly like the firmware, so everything can be tested without hardware
- streaming command files safely, with pause and abort
- keyboard jogging
- the **2-point alignment** that corrects hand-placement errors after each move of the base
- the saved progress file for long multi-tile paintings

## Read first
- `wbs/00-shared-contract.md`: sections 2, 5 and 7, and in section 8 the `connection`, `simarm`, `sender`, `keys`, `register` and `session` entries. The serial protocol (§5) is the specification for both the real link and the simulator.
- `host/painter/kinematics.py`, `transform.py`, `config.py`.

## Files you own
- `host/painter/connection.py`, `simarm.py`, `sender.py`, `keys.py`, `register.py`, `session.py` (all new)
- `host/tests/test_simarm.py`, `test_connection.py`, `test_sender.py`, `test_register.py`, `test_session.py`
- `wbs/handoff/SW-06.md`

## Requirements

### `simarm.SimulatedArm(cfg)`
- Implements every command of contract §5 with the same replies, including:
  - the boot banner
  - `error: unreachable`
  - `error: not homed` after `CAL`
  - the `M114` format
  - `M503` output that can be pasted back
  - settings kept in memory
- **Motion:** executes moves instantly. No real time; the queue is virtual.
- **`.trace`:** appends `(x, y, brush_state)` for the end point of each move, and for points every 1 mm along paint moves, so tests can check what would be painted.
- **Reach:** uses `painter.kinematics.Arm` with its own current LINKS/LIMITS/ELBOW, as set by commands, not the config.

### `connection.py`
- **`open_connection(cfg, port=None)`:**
  - `"sim"` gives a `Connection` around `SimulatedArm`.
  - `None` or `"auto"` uses `cfg["arm"]["serial_port"]` if it isn't `auto`. Otherwise it picks the first port whose USB description or VID matches the common ESP32 USB chips (CP210x VID 0x10C4, CH340 VID 0x1A86, FTDI VID 0x0403). If there are several, it lists them and asks. If there are none, it raises a clear error that says how to pass `--port`.
  - For a real port: open it at `cfg["arm"]["baud"]`. Opening resets the ESP32, so wait up to 5 s for `painter-arm ready`. If the banner never comes, send an empty line and accept `ok`.
- **`Connection.command(line, timeout)`:**
  - Sends the line and collects reply lines until `ok` (returns the extra lines) or `error: ...` (raises `ArmError` with the text).
  - Raises a timeout error after `timeout`.
  - Logs every line it sends and receives to `~/.painter/serial.log`, keeping the last 5 MB.
- **`Connection.position()`:** parses `M114`.

### `sender.py`
- **`sync_settings(conn, cfg)`:** sends `LINKS`, `LIMITS`, `ELBOW`, `PARK` from the config (contract §5 host rule).
- **`stream(conn, lines, on_progress=None)`:**
  - Sends lines one at a time, waiting for `ok`, and skips blank and comment-only lines locally.
  - Calls `on_progress(done, total, current_comment)`. Default: a one-line text progress bar with an estimated time left.
  - **Ctrl+C** stops sending and asks: `[r]esume  [a]bort`.
    - Resume continues with the next line.
    - Abort sends `M112`, `M3 S0`, `G28` and raises `KeyboardInterrupt`.
  - **On an `ArmError`:** send `M3 S0` and stop. Say which line failed (number and text).
  - Finishes with `M400`, so the function returns only once the arm has stopped.

### `keys.py`
- **`get_key()`:** reads one keypress without Enter.
  - Windows: `msvcrt`.
  - macOS/Linux: `termios` + `tty`, decoding the arrow escape sequences.
  - Returns the names given in contract §8.

### `register.py`
- **`jog(conn, cfg, start, prompt)`:**
  1. Brush UP and travel to `start`.
  2. Arrow keys move the brush: up = +Y (away from you), down = −Y, left = −X, right = +X.
  3. `+`/`-` cycle the step size through 5, 1, 0.5 and 0.2 mm.
  4. After each move, print the position and step on one updating line.
  5. Enter returns the position; Esc raises `KeyboardInterrupt`.
  6. Refuse a move into an unreachable spot with a message instead of an error.
- **`measure_correction(conn, cfg)`:**
  1. Jog to cross A, starting at the nominal `base.align_a`, with the prompt "Move the brush tip exactly over cross A, then press Enter".
  2. Do the same for B.
  3. Compute `Rigid2D.from_two_points(align_a, align_b, measured_a, measured_b)`.
  4. Check the result:
     - If the A–B distance measured differs from the nominal by more than 3 mm, warn that one of the crosses is probably wrong and offer to redo.
     - If |θ| > 5° or the shift is > 15 mm, warn that the base is far off its marks and should be re-placed.
  5. Return the transform.

### `session.py`
- **`Session.load_or_create(plan_dir)`:** reads or creates `session.json` (contract §7).
- **`mark_done(index, correction)`:** stores the correction (`Rigid2D.to_dict()`) and saves at once. The write is atomic: write a temp file, then `os.replace`.
- **`next_tile(n)`:** returns the lowest index not done, or `None`.

## Tests (all without hardware)
- **SimulatedArm:** every command of contract §5 gives the documented reply.
  - An unreachable `G1` gives an error and the position stays put.
  - `CAL` followed by `G1` gives `not homed`; `G28` clears it.
  - `M503` output pasted back reproduces the settings.
- **Connection over "sim":**
  - `position()` after `G0 X10 Y200` returns `(10, 200)`.
  - The `ArmError` message contains the firmware text.
- **Stream:** a 500-line file through sim takes under 2 s. Simulate an error at line 100 with a deliberately unreachable point: `stream` sends `M3 S0`, raises, and reports line 100.
- **Jog:** use a fake key source by monkeypatching `get_key` with a list of keys. Right ×3 at the 1 mm step, `+` to 0.5 mm, up ×2, then Enter returns `(start.x + 3, start.y + 1)`.
- **Alignment:** monkeypatch the key presses so the measured points equal the nominal crosses moved by a known 1.5° rotation and a (3, −2) mm shift. The transform is recovered within 0.01 mm and 0.01°.
- **Session:** save, reload and `next_tile` behave correctly, and an interrupted save never leaves a broken file.

## Acceptance criteria
- `cd host && python -m pytest tests/test_simarm.py tests/test_connection.py tests/test_sender.py tests/test_register.py tests/test_session.py -q` passes.
- Nothing in these modules imports matplotlib or opencv, so they load fast.

## Handoff
Write `wbs/handoff/SW-06.md`. Include the exact text the person sees during alignment, and the known differences from real hardware timing.
