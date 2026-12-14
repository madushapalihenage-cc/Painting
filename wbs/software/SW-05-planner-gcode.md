# SW-05: Stroke Planner and G-code Writer

**Wave:** 2 (after SW-02 is merged) · **Depends on:** SW-02 (and the `Tile` class of SW-04 through the contract) · **Branch:** `wbs/SW-05`

## Goal
Take the strokes of one tile and produce the exact command lines the arm firmware runs. That means:

- painting order
- dipping for fresh paint before the brush runs dry
- rinsing between colours
- converting to arm coordinates, with the alignment correction applied

## Read first
- `wbs/00-shared-contract.md`: sections 2, 3, 5 and 6, and in section 8 the `painter.planner` and `painter.gcode` entries.
- `host/painter/strokes.py`, `kinematics.py`, `transform.py` and `host/config.yaml`.
- `host/painter/tiler.py` (draft) for the `Tile` class. If SW-04 changes it, the contract API stays the same.

## Files you own
- `host/painter/planner.py` (new)
- `host/painter/gcode.py` (new)
- `host/tests/test_planner.py`, `host/tests/test_gcode.py` (new)
- `wbs/handoff/SW-05.md`

## Planner (`plan_tile_ops(cfg, strokes_arm)`)
The input strokes are already in **arm coordinates** and already ordered by colour, light → dark.

1. **Group by colour,** keeping the light → dark order of first appearance.
2. **Order within a colour:**
   - Use greedy nearest-neighbour. Start from the previous position (park for the first colour), and allow each stroke to be reversed if its other end is closer.
   - Fills come before outlines within the same colour.
   - Optional improvement: a 2-opt pass limited to 2 seconds per tile.
3. **Paint budget:**
   - Start each colour with a dip.
   - Keep a counter of painted length. When adding a segment would pass `paint_per_dip_mm`:
     1. Split the segment at the exact point where the budget runs out.
     2. Lift the brush and dip again in the same colour, without a rinse.
     3. Travel back to the split point, lower the brush and carry on.
4. **Colour change:** rinse (water, then towel), then dip in the new colour.
5. **`painting.refill: false`** (markers): no dip, rinse or towel at all. The brush only goes up and down.
6. **Moves:**
   - Each stroke is: travel to start (brush UP), `brush 1`, wait `brush_dwell_ms`, paint along the points, `brush 0`, wait.
   - Lifting between strokes may be skipped when the next stroke starts within 1 mm of the previous end and has the same colour. In that case just keep painting.
7. **Dip:**
   1. Travel to the pan, set `brush 2`, wait.
   2. Paint one circle of radius `swirl_mm` (12 segments) and return to the centre.
   3. Set `brush 0`, wait.
8. **Rinse:**
   1. Water cup: `brush 2`, wait, 2 circles, `brush 0`, wait.
   2. Towel: travel to the towel, `brush 2`, wait.
   3. Wipe in a straight 15 mm line toward −X, then `brush 0`, wait.
9. Finish with `brush 0`.
10. **Reach:** every point of the output must be reachable. If an input point isn't, raise `Unreachable` with the stroke index.

## G-code (`ops_to_gcode`, `tile_gcode`)
- Follow contract §6.
- Include a header comment with the tile number and the colour names, and a comment line before each colour, refill and rinse.
- Format coordinates with 2 decimals. Write `F` only when it changes: travel moves use `travel_feed` and paint moves use `paint_feed`.
- **`tile_gcode(cfg, tile, correction=None, count=1)`:**
  1. Convert each stroke with `tile.sheet_to_arm`.
  2. Apply `correction.apply` if one is given.
  3. Call `plan_tile_ops`, then `ops_to_gcode`.
  4. End with `M3 S0` and `G28`.

## Tests
- **Small hand-made tile:** strokes of two colours.
  - The first command block is a dip in the lighter colour.
  - There is exactly one rinse.
  - The second dip is in the darker colour.
  - It ends with `G28`.
- **Budget:** a single 400 mm straight stroke with `paint_per_dip_mm = 150` gives 3 dips. The painted pieces between dips have lengths 150, 150 and 100 (±0.01), and their ends join exactly.
- **Ordering:** for 50 random short strokes, the nearest-neighbour order has total travel at most 60% of the given order.
- **Markers:** `refill: false` produces no `S2` and no move to the water or the towel.
- **Reach and parsing:** parse every output `G0`/`G1` back. Every point is reachable, and the number of `M3 S1` lines equals the number of painted runs.
- **Correction:** a 1° rotation and a (2, −1) mm shift move every painted point exactly as `Rigid2D.apply` predicts.
- **Round trip with the simulator:** if `painter.simarm` exists (SW-06), stream a tile through it and check that the brush trace matches. Skip this test with `pytest.importorskip` if the module isn't there yet.

## Acceptance criteria
- `cd host && python -m pytest tests/test_planner.py tests/test_gcode.py -q` passes.
- Public names match contract §8.

## Handoff
Write `wbs/handoff/SW-05.md`. Include an excerpt of the G-code for a two-colour tile and the dip count and total travel for a sample.
