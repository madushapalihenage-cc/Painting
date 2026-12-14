# HW-07: Accuracy Test and the First A4 Painting

**Needs:** HW-06 done, A4 paper (cheap printer paper first), a fine marker, masking tape, then watercolour paper.
**Time:** 2–3 hours, including the tuning.

## 1. Set up the paper
- Tape the A4 sheet to the table in **landscape**, all four edges taped, so it can't move or curl.
- The base board goes on the **near** side of the sheet, with the board's front edge toward the paper.
- For a single A4 sheet the app tells you where to put the pointer notches: run `marks` (step 2) and follow tile 1. On one A4 sheet the pointer marks fall just off the near edge, so tape a strip of scrap paper along that edge to draw them on.

## 2. Marker accuracy test
1. Take the brush out of the guide block and push a **marker** in instead. Wrap tape around it until it slides like the brush did, and set its tip so it touches the paper when lowered.
2. In `host/config.yaml`, set `refill: false` (markers never dip). Remember to set it back to `true` for painting.
3. Make and run the grid test:

   ```
   cd host
   python -m painter plan --test-pattern grid --paper A4 --out out/grid
   python -m painter marks out/grid
   python -m painter run out/grid
   ```

4. Draw marks L1 and R1 with a ruler, measured as the marks table says: from the far-left corner of the sheet, x along the far edge, y toward you. Place the base with its notches on them.
5. The app asks you to align on the crosses A1 and B1. Draw them too, then jog the brush tip onto each cross and press Enter.
6. When it's done, measure:
   - **Rectangle size:** the 200 × 150 mm rectangle should be 200 × 150 within ±1.5 mm.
   - **Rectangle shape:** its two diagonals should be equal within 2 mm. Unequal diagonals mean a skewed shape.
   - **Grid lines:** they should be straight, not bowed, and 10 mm apart.

| What you see | What to change |
|---|---|
| Everything too small by a few % | reduce `l1` and `l2` in `config.yaml` by that % (and the reverse if it's too big) |
| Skewed rectangle (unequal diagonals) | redo `calibrate servos`, more carefully at the shoulder 90°/180° and the elbow 0°/−90° steps |
| Lines bowed (curved) | the link lengths in `config.yaml` don't match the real arm: re-measure them |
| Wobbly lines | tighten the horn screws and link bolts; check that the base doesn't slide (add weight) |
| Gaps where the pen didn't touch | lower the PAINT height in `calibrate servos`, or add weight to the pen |

Repeat until the rectangle is within 1.5 mm.

## 3. Brush and paint test
1. Put the brush back and set `refill: true`. Wet the paint pans with a drop of water each. Fill the water lid to two-thirds.
2. Make a swatch test on watercolour paper:

   ```
   python -m painter plan --test-pattern swatch --paper A4 --out out/swatch
   python -m painter run out/swatch
   ```

3. Watch a few dips. Check that:
   - the brush goes into each pan and rinses in the water
   - the brush wipes on the towel
   - it isn't too wet or too dry when it paints
4. Then tune these in `config.yaml`:
   - `paint_per_dip_mm`: lower it if strokes fade before the next dip (try 100); raise it if they're blobby.
   - `brush_width` and `hatch_spacing`: if the filled patches show stripes of white, lower `hatch_spacing`.
   - `paint_feed`: a slower brush lays down more paint.

## 4. First real painting
Pick a simple picture: big shapes, 2–3 colours (a cartoon, a flower, a logo).

```
python -m painter plan mypicture.jpg --paper A4 --colors 3 --preview
python -m painter run out/mypicture
```

Look at `preview.png` before painting: it shows exactly what will be painted.

## Done when
- [ ] The grid test is within 1.5 mm.
- [ ] The dips and rinses work.
- [ ] One A4 watercolour is finished.

**Next:** HW-08.
