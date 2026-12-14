# SW-07: CLI, Preview, Test Patterns, End-to-End Tests and User README

**Wave:** 3 (after SW-03, SW-04, SW-05 and SW-06 are all merged) · **Branch:** `wbs/SW-07`

## Goal
Join all the host modules into the `painter` command the person uses (contract §9). Add the preview pictures and the test patterns used during hardware bring-up. Prove the whole chain works on the simulated arm, and write the user-facing README for the software.

## Read first
- `wbs/00-shared-contract.md`: all of it, especially §7 (files) and §9 (CLI).
- The handoff notes in `wbs/handoff/SW-0*.md` and the modules they describe.
- The person's guides that use your commands: `wbs/physical/HW-06-flash-calibrate.md`, `HW-07-first-painting.md` and `HW-08-tiled-painting.md`. Your command names, prompts and outputs must match what they tell the person to do. If you must differ, change nothing there, but list each difference in the handoff.

## Files you own
- `host/painter/cli.py`, `host/painter/__main__.py`, `host/painter/simulate.py`, `host/painter/testpatterns.py` (new)
- `host/pyproject.toml`: installable with `pip install -e host`, entry point `painter = painter.cli:main`
- `host/tests/test_cli.py`, `host/tests/test_end_to_end.py`
- `host/README.md`: the user guide for the software
- `README.md` (repository root): a short project overview linking to `wbs/README.md`, `host/README.md`, `firmware/README.md` and the physical guides
- `wbs/handoff/SW-07.md`

## Commands (contract §9)
Use `argparse` with subcommands. All commands take `--config` and `--port`, and all errors print one clear sentence, with no traceback unless `--debug` is given.

1. **`plan`**:
   1. Parse `--paper` (`WxH` in mm, or `A4`, `A3`, `A2`, `A1`, landscape by default, `-portrait` suffix).
   2. Load the picture (svg → `svg_to_strokes`, otherwise `image_to_strokes`) or a `--test-pattern`.
   3. Then `make_tiles` and `assign_strokes`.
   4. Write the plan folder of contract §7: `plan.json` (with `config_snapshot`), `marks.txt`, `marks.png`, `preview.png` and the nominal `tiles/tile_NN.gcode`.
   5. Print a summary: tile count, colours used with their paint names, painted length per colour, number of dips, and estimated time (sum of move lengths ÷ feed + dwell times).
   6. `--preview` opens `preview.png` with the system viewer.
2. **`marks`, `preview`**: re-create and show those outputs from an existing `plan.json`.
3. **`run`**: the guided loop. Use `Session` and `config_snapshot` from the plan; if the current config differs, print a warning listing the changed keys.
   1. Connect, call `sync_settings` and `G28`.
   2. Take the next tile from the session.
   3. Print: `Tile 4 of 9 (row 2, col 1). Lift the base and put its left pointer on mark L4 and its right pointer on mark R4. Then press Enter.` If the marks are off the sheet, add `(L4/R4 are on the scrap strip in front of the paper)`.
   4. Unless `--no-align`, call `measure_correction` and show the shift and rotation found.
   5. Make the G-code with `tile_gcode(cfg, tile, correction, count)` and stream it.
   6. Call `session.mark_done`.
   7. Ask: `Next tile? [Enter] = continue, [p] = pause here (resume later with --resume)`.
   8. At the end, print `Finished: all N tiles painted.`
4. **`send`, `jog`, `status`**: as in contract §9.
5. **`calibrate servos`**: walks the person through this. The geometry must match HW-06.
   1. **Shoulder:** jog the raw pulse with `CAL S <us>` using the arrow keys (±10 µs, `+`/`-` changes the step to 50, 10 or 2) until the upper arm lies along the **90° line** drawn on the base. Press Enter. Then do the same for the **180° line**. Send `CALSET S 90 <us90> 180 <us180>`.
   2. **Elbow:** first **straight** (forearm in line with the upper arm, 0°), then **bent to the right at a right angle** (−90°). Send `CALSET E 0 <us0> -90 <us90>`.
   3. **Brush:** UP (the brush clears the tray rim by 5 mm), PAINT (the servo horn just below the brush collar, so the brush rests on the paper under its own weight) and DIP (the horn fully down, at least 5 mm below the collar). Send `BRUSH 0..2`.
   4. Measure the link lengths: ask for the shoulder-axis → elbow-axis and the elbow-axis → brush-tip distances in mm. Write them into `config.yaml` and send `LINKS`.
   5. Send `M500` and `G28`, and print the `M503` output.
6. **`calibrate station`**: jog (`register.jog`) to each pan in turn, then the water and the towel, with the prompt `Put the brush tip over the centre of <name> and press Enter`. Write the positions into `config.yaml` with `save_config`, refusing any unreachable point, then print them.

## `testpatterns.py`
Produces strokes in sheet coordinates for `plan --test-pattern`:

- **`grid`:** a 10 mm grid across one tile area, plus a 200 × 150 mm rectangle and its diagonals, in a single dark colour. Used with markers for the accuracy test.
- **`seam`:** for A3 (2 × 2 tiles): diagonal lines and circles that cross every seam, one colour. Used to check the alignment.
- **`swatch`:** one 30 × 20 mm filled patch per paint, in a row. Used to check dips and colour order.

## `simulate.py`
- **`preview.png`:** the sheet outline, tile rectangles and cells, base footprints (dashed), strokes drawn with their paint RGB and width `brush_width` (in data units), and any unreachable points marked as red ×. Use the `Agg` backend.
- **`--animate`:** optionally writes an MP4/GIF of the arm painting tile 1. Skip it if ffmpeg isn't installed.

## End-to-end tests (`tests/test_end_to_end.py`, using `port="sim"`)
1. **Picture on A2:** generate a synthetic test picture (shapes in 4 colours) and run `plan` on A2.
   - `plan.json` matches contract §7.
   - The marks for every tile are present.
2. **Full run:** run `run` over all tiles with monkeypatched key presses (Enter at each prompt; alignment keys giving a known small error per tile). Then check that:
   - each tile is marked done in `session.json`, with its correction
   - the painted brush trace from `SimulatedArm.trace`, converted back to sheet coordinates, covers at least 85% of the planned painted length, and no painted point lies outside the paint area
   - no painted point is farther than 1.5 mm from the planned strokes once each tile's correction is undone
3. **Resume:** stop after tile 3 (`p`), then `run --resume` paints only tiles 4–9.
4. **Calibration:** `calibrate station` with fake keys updates a temp copy of `config.yaml`.
5. **Test patterns:** `--test-pattern grid` with `refill: false` makes G-code with no `S2`.

## `host/README.md` (for a non-programmer)
1. Installing Python 3.11+ on Windows and on macOS, then `pip install -e host`.
2. Plugging in the arm, finding the port, and `painter status`.
3. A worked example: `painter plan cat.jpg --paper A2 --colors 5 --preview`, then `painter marks out/cat`, then `painter run out/cat`.
4. Every command with an example.
5. Troubleshooting:
   - port not found
   - `error: unreachable`
   - arm shaking (power)
   - seams not lining up (redo the alignment; check that the base hasn't slid)

## Acceptance criteria
- `cd host && python -m pytest -q` passes. That is all the tests, including other packages'.
- `pip install -e host` gives a working `painter --help`.
- `painter plan <sample> --paper A3` runs in under 60 s, and the folder contents match contract §7.

## Handoff
Write `wbs/handoff/SW-07.md`. Include:
- the full `painter --help` text
- a sample `marks.txt`
- `preview.png` saved as `wbs/handoff/SW-07-preview.png`
- any differences from the HW guides
