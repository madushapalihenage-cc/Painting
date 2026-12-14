# SW-04: Tiling, Placement Marks and the Mark Sheet

**Wave:** 2 (after SW-02 is merged) · **Depends on:** SW-02 · **Branch:** `wbs/SW-04`

## Goal
The arm can only paint a 270 × 190 mm tile from one position of its base. To paint large paper (A3, A2, A1 or more):

1. Split the sheet into overlapping tiles.
2. Cut every stroke so each piece belongs to exactly one tile.
3. Tell the person exactly where to put the base for each tile, as pencil marks measured from the paper corner.
4. Draw a printable diagram of all marks.

## Read first
- `wbs/00-shared-contract.md`: sections 2, 3 and 7, and in section 8 the `painter.tiler` and `painter.marks` entries. The tile → arm mapping in §2 is essential.
- `host/painter/strokes.py` and `host/config.yaml`.

## Files you own
| File | Status |
|---|---|
| `host/painter/tiler.py` | **draft exists**, untested |
| `host/painter/marks.py` | new |
| `host/tests/test_tiler.py`, `host/tests/test_marks.py` | new |
| `wbs/handoff/SW-04.md` | new |

## Rules for the tile layout (`make_tiles`)
- **Area:** tiles cover `paint_area(cfg, W, H)`, which is the sheet minus `painting.margin`. `paint_area` lives in `painter.image_to_strokes` (SW-03). If SW-03 isn't merged yet, compute it locally with the same formula, `(m, m, W−2m, H−2m)`, and leave a `TODO` to import it.
- **Grid:**
  - Columns: if the area is no wider than a tile, use one centred tile. Otherwise use `n = ceil((area_w − overlap)/(tile_w − overlap))` columns, spaced evenly so the first and last tiles touch the area edges.
  - Rows: the same, with heights.
- **Order:**
  - Rows go from the far edge, row 0 (the smallest sheet Y), toward the person; within a row, columns go left to right.
  - `index` starts at 1 in that order.
  - Why: the base sits on the near side of its tile (contract §2), so it always rests on paper that isn't painted yet.
- **Cells:**
  - Each tile owns a polygon `cell`. The cells must split the paint area exactly, with no gaps and no overlaps.
  - The seam between neighbours runs along the middle of their overlap as a zig-zag. Its amplitude is `seam_stagger`, capped at half the actual overlap minus 1 mm, and its period is `seam_period`. A seam that wanders hides the joint better than a straight line.
  - Both neighbours must use the *same* seam line.
  - Every cell must lie inside its own tile rectangle.
- **`assign_strokes`:** cut each stroke (a shapely `LineString`) with each cell and keep pieces ≥ `min_piece_mm`, with the same colour and kind.
- **Marks** (`Tile.marks`): four marks per tile, labelled with the tile index.
  - `L<i>`, `R<i>`: where the base pointer notches go (`base.pointer_left/right`, converted to sheet coordinates).
  - `A<i>`, `B<i>`: the alignment crosses (`base.align_a/b`).
  - Each mark has `x`, `y` (rounded to 0.1 mm), `kind`, and `on_sheet`. A mark is off the sheet for the last row, where the base stands on the table in front of the paper.

## Mark sheet (`marks.py`)
- **`marks_table(plan)`** returns plain text the person can follow with a ruler. One block per tile:

  ```
  Tile 3 of 6 (row 1, col 2)
    L3  pointer   x = 214.0  y = 402.5   (off the sheet: tape a scrap strip along the near edge)
    R3  pointer   x = 414.0  y = 402.5
    A3  align +   x = 204.0  y = 372.5
    B3  align +   x = 424.0  y = 372.5
  ```

  End with a short how-to:
  - measure from the far-left corner
  - x along the far edge, y toward you
  - draw light pencil crosses
- **`draw_marks_sheet(plan, out_png)`:**
  - matplotlib, with a white background and a mm grid every 10 mm (faint) and every 50 mm (darker).
  - Draw the sheet outline, every tile rectangle (thin), every cell (coloured lightly), each base footprint (dashed) and every mark with its label.
  - Add a figure title with the paper size, and save at a size that prints legibly on A4 (for example 300 dpi, landscape).
  - Use the `Agg` backend so it works without a screen.

## Tests
- **Layouts:** for A4 (297×210), A3 (420×297), A2 (594×420) and A1 (841×594), all landscape:
  - The tile counts are A4: 1, A3: 2×2 = 4, A2: 3×3 = 9, A1: 4×4 = 16. Each is the smallest grid that keeps every overlap ≥ `overlap`; assert that rule, not the hard-coded numbers.
  - The union of cells equals the paint area within 0.5 mm² of area difference.
  - The pairwise cell overlaps have area < 0.5 mm².
  - Each cell lies inside its tile rectangle.
- **Reach:** for every tile, all cell vertices converted with `sheet_to_arm` are reachable by `Arm.from_config(cfg)`.
- **Cutting:** for random polylines across a 3×3 layout, the sum of piece lengths equals the original length within 1 mm per stroke.
- **Mapping:** `sheet_to_arm(arm_to_sheet(p)) == p`, and the default marks of tile 1 on A2 come out at the expected numbers (work them out by hand in the test).
- **Order:** tile `index` order puts rows far → near, so `row` never decreases.
- **Mark sheet:** `draw_marks_sheet` writes a PNG larger than 50 kB, and `marks_table` lists 4 marks per tile.

## Acceptance criteria
- `cd host && python -m pytest tests/test_tiler.py tests/test_marks.py -q` passes.
- Public names match contract §8.

## Handoff
Write `wbs/handoff/SW-04.md`, and attach `wbs/handoff/SW-04-A2-marks.png` made from an A2 layout.
