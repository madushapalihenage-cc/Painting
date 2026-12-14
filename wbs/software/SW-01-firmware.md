# SW-01: ESP32 Firmware

**Wave:** 1 (start immediately) · **Depends on:** `wbs/00-shared-contract.md` only · **Branch:** `wbs/SW-01`

## Goal
Write the firmware for an ESP32 DevKit V1 that drives a two-link SCARA painting arm (2 × MG996R servos) and a brush-lift servo (MG90S). It takes the G-code-like commands of **contract section 5** over USB serial. It turns brush positions (mm) into joint angles using the maths in **contract section 4**, and moves in straight, smooth lines.

## Read first
- `wbs/00-shared-contract.md`, sections 2, 4 and 5. They are the specification and they win over anything here.

## Files you own
- `firmware/platformio.ini`
- `firmware/src/` (all files)
- `firmware/test/` (all files)
- `firmware/README.md`
- `wbs/handoff/SW-01.md`

## Hardware facts
| Signal | ESP32 pin |
|---|---|
| Shoulder servo | GPIO 18 |
| Elbow servo | GPIO 19 |
| Brush servo | GPIO 21 |
| Onboard LED | GPIO 2: on while moving, blinks fast after an `error` |

- The servos are powered from a separate 5 V supply. The ESP32 only sends signals (3.3 V logic, 50 Hz).
- Use the **LEDC** peripheral at 50 Hz with 16-bit resolution (about 0.3 µs per step). Do not use the ESP32Servo library, whose resolution is too coarse. Clamp every pulse to 500–2500 µs.

## Required design
Keep the hardware-independent logic in plain C++ headers so it can be unit-tested on a PC:

| File | Content | Arduino-free? |
|---|---|---|
| `src/kinematics.h/.cpp` | `bool ik(const Settings&, float x, float y, float& t1, float& t2)` and `void fk(...)`, exactly as contract §4 | yes |
| `src/settings.h/.cpp` | the `Settings` struct (links, limits, elbow sign, park, CALSET pairs, brush pulses, default feeds), defaults as in contract §5, and `angleToPulse()` | yes |
| `src/parser.h/.cpp` | parses one line into a `Command` struct (type, X/Y/F/S/P presence and values, arguments for LINKS/CALSET/etc.). Strips comments, ignores case, rejects garbage with an error message | yes |
| `src/motion.h/.cpp` | the motion queue (≥16 entries: move, brush, wait, home) and a planner that produces a brush position at a fixed tick (100 Hz) | yes, except the time source passed in |
| `src/servos.h/.cpp` | LEDC setup, `writePulse(channel, us)` | no |
| `src/storage.h/.cpp` | save/load `Settings` with `Preferences` (NVS), namespace `painter`; a version field, falling back to defaults on mismatch | no |
| `src/main.cpp` | serial line reader, the queued/immediate dispatch of contract §5, the 100 Hz tick, LED | no |

### Motion requirements
- **Straight lines:** interpolate in Cartesian space (mm) and run IK on every tick, so lines on paper are straight.
- **Speed profile:** each move uses a trapezoidal profile.
  - Acceleration is a constant `ACCEL = 400 mm/s²`, adjustable with the `ACCEL <mm/s²>` command and included in `M503`.
  - Feed is in mm/min.
- **Corners:** to avoid stopping at every vertex of a curve, a move may end at a junction speed instead of 0:
  - if the next queued entry is a move of the same kind (G0 or G1), the end speed is `v · max(0, cos(angle between the two directions))`;
  - otherwise it is 0.

  When the next move isn't queued yet as deceleration begins, plan for 0. A simple, correct version beats a clever, buggy one.
- **Brush command (`M3`):** sets the brush pulse at once when it reaches the front of the queue. The host adds `G4` waits itself.
- **Unreachable targets:** check the target before queueing (`error: unreachable`). Also check every interpolated point: the straight line between two reachable points can leave the reachable area near the inner dead zone. If an interpolated point is unreachable, the firmware stops the move at the last good point, goes brush UP and reports `error: path left reach` on the next reply. Keep this simple.
- **Start-up:** set the brush to UP first, then put the arm servos at park (pulses computed from IK) without interpolation. The position is then known, so homing is not needed after boot.

### Serial
- 115200 baud.
- Read whole lines, with a maximum length of 96 characters (longer: `error: line too long`).
- When the queue is full, stop reading bytes; the host waits for `ok`.
- `M400` must not block the tick loop. Implement it as a "pending reply" that is sent when the queue is empty and the motion is idle.

## Tests
- **`firmware/test/test_native/`** (PlatformIO `[env:native]` with Unity):
  - IK test vectors from contract §4 (±0.01°)
  - a round trip through fk(ik(p))
  - parser cases: comments, lower case, missing X, bad numbers, every command
  - `angleToPulse` with the default CALSET values
  - the motion planner: the brush positions over time for a single 100 mm move at F1200 reach the target, never exceed the feed, and stay on the straight line (within 0.01 mm)
- **If PlatformIO can't download platforms in your environment:** also provide `firmware/test/run_native_tests.sh`. It compiles the Arduino-free files plus a tiny test main with `g++ -std=c++17`, so the logic can be checked without PlatformIO. Say in the handoff which way you ran them.

## Acceptance criteria
1. `cd firmware && pio run -e esp32dev` builds with no warnings from your code. If you can't run it (no network), say so clearly in the handoff; don't claim it built.
2. `pio test -e native` passes, or `firmware/test/run_native_tests.sh` passes.
3. `M503` output, pasted back line by line, sets the same settings.
4. `firmware/README.md` explains:
   - how to build and flash (PlatformIO CLI and VS Code)
   - the command list (link to the contract)
   - how settings persist

## Out of scope
- Wi-Fi.
- Any knowledge of tiles, paints or the sheet: the host sends arm coordinates only.

## Handoff
Write `wbs/handoff/SW-01.md`:
- what is done
- test output (pasted)
- anything that differs from the contract and why
- how the host should handle `error: path left reach`
