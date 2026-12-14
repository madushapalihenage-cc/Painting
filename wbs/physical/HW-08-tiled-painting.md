# HW-08: Big Paper (marking and tiled painting)

**Needs:** HW-07 done. A larger sheet: start with cheap A3 paper, then watercolour paper (A3 to A1).
**Time:** marking about 30 min; painting about 20–40 min per tile, plus drying.

## How it works
- The arm paints one 270 × 190 mm tile at a time.
- The app splits your picture into tiles with a small overlap. A2 gives 3 × 3 = 9 tiles.
- For each tile, it tells you where to put the base, by two pencil marks for the pointer notches.
- After you place the base, you line the brush up on two small pencil crosses, so the app can correct the small error of placing by hand. That keeps the joins between tiles within 1–2 mm.

## Rules for the sheet
- **Orientation:** "far edge" = the edge away from you, and the far-left corner is the origin. All measurements in the app start from that corner: **x along the far edge to the right, y toward you**.
- **Order:** tiles are painted from the **far edge toward you**. The base always sits on the unpainted part nearer to you, so it never touches wet paint.
- **Last row:** the base hangs off the near edge. Tape a strip of scrap paper there for its marks, and make sure the table under it is flat and level with the sheet.
- **Size:** the sheet must lie completely flat. Tape all edges; for watercolour paper, use paper ≥ 300 gsm, or stretch it.

## 1. Plan
```
cd host
python -m painter plan mypicture.jpg --paper A2 --colors 5 --preview
python -m painter marks out/mypicture
```

This writes `out/mypicture/marks.txt` (the table) and `marks.png` (a diagram). Print `marks.png` if you can.

## 2. Draw the marks
For each tile there are 4 marks:

| Mark | What it's for | Draw as |
|---|---|---|
| `L<n>`, `R<n>` | where the left and right pointer notches go | a short pencil line across the notch position, very light |
| `A<n>`, `B<n>` | alignment crosses for the brush tip | a small, light pencil cross, 4 mm arms |

- Use a long steel ruler and a set square from the far-left corner. Measure x along the far edge first, then y square to it.
- Mark everything lightly. It will be under paint, so keep it faint. Erase any left showing after the painting is completely dry.
- **Tip:** check a few marks twice. A wrong mark gives a warning during alignment ("A–B distance differs …"). Remeasure if you see it.

## 3. A3 seam test first (recommended)
With markers and `refill: false`:

```
python -m painter plan --test-pattern seam --paper A3 --out out/seam
python -m painter run out/seam
```

The lines that cross the seams should meet within 1–2 mm. If they don't:
- you probably aren't jogging precisely onto the crosses
- or the base slides while painting (add weight)
- or the marks are mis-measured

## 4. Paint
```
python -m painter run out/mypicture
```

For each tile, the app:
1. Says `Tile 4 of 9 … put its left pointer on mark L4 and its right pointer on mark R4`. Lift the base (don't drag it) and set it down with the notches on the marks. Press Enter.
2. Moves the raised brush near cross A. Jog it with the arrow keys until the brush tip is **exactly** over the cross, then press Enter. Do the same for B.
3. Paints the tile, dipping and rinsing as needed.
4. Asks: next tile, or pause.

### Pausing and resuming
Press `p` to stop after a tile. For example, let a section dry, top up the water, or carry on tomorrow. To continue:

```
python -m painter run out/mypicture --resume
```

Progress is saved after every tile in `out/mypicture/session.json`.

### During painting
- **Water:** empty and refill the water lid every 2–3 tiles.
- **Paints:** re-wet them when they dry out.
- **Emergency:** press **Ctrl+C** to pause the arm, then choose resume or abort. Unplugging the 5 V adapter also stops it instantly.

## Done when
- [ ] The seam test on A3 meets within 2 mm.
- [ ] A full multi-tile painting is finished.

Then experiment with:
- fewer colours and bigger shapes
- different brushes (update `brush_width`)
- bigger sheets, which only add more tiles
