# HW-04: Brush Lift (gravity drop)

**Needs:** forearm from HW-03, MG90S servo, the 40 × 30 × 20 mm wood block, a brush, washers, cable ties, glue.
**Time:** about 1 hour.

## The idea
The brush slides freely up and down in a vertical hole and rests on the paper **under its own weight**. That gives the same light pressure everywhere, even if the arm sags a little or the paper isn't perfectly flat. The small servo only **lifts** the brush, by pushing up on a collar fixed to the handle.

- **UP**: the servo lifts the brush high enough to clear the paint tray.
- **PAINT** and **DIP**: the servo arm swings down out of the way. The brush drops until it touches the paper (or the paint, or the water) and rests there.

```
        collar (cable tie + washer) ──►  ═╪═    ◄── servo horn pushes up here
                                         │
  forearm ═════════════════════[ block with vertical hole ]
                                         │
                                         │ brush handle slides freely
                                         ▼ bristles touch the paper
```

## 1. Brush guide block
1. Measure your brush handle's diameter where it will pass through the block (usually 5–6 mm).
2. Drill a **vertical hole** through the 20 mm thickness of the block, **1–1.5 mm larger** than the handle (for example 7 mm for a 5.5 mm handle). The brush must drop through by itself with no sticking. Smooth the hole with sandpaper rolled on a nail, and rub candle wax inside.
3. Fix the block to the end of the forearm so the **hole centre is exactly at P4**, 170 mm from P3. The hole must be vertical when the arm is level. Use two M3 bolts through the bar into the block, or epoxy plus a bolt.

## 2. Collar and weight
1. Push the brush up through the hole. With the bristles just touching the table (the arm level, at its working height), mark the handle **15 mm above the top of the block**.
2. Wrap a cable tie tightly around the handle at that mark, with a washer resting on it. This collar is what the servo pushes up. The brush can drop until the collar rests on the block.
3. If the brush is too light to bend its bristles a little on the paper, tape 2–3 washers onto the handle as weight. About 20–30 g in total works for a #6–8 round brush.

## 3. Servo
1. Glue or cable-tie the MG90S to the side of the forearm near the block, with its horn (single arm) **reaching under the collar**.
2. As the horn swings up, it should lift the collar about **25 mm**: enough for the bristles to clear the paint pans and the water-cup rim. As it swings down, it should drop at least **5 mm below** where the collar rests on the block.
3. The exact positions are set in HW-06, so you don't need to fix the horn angle yet.
4. Plug a 30 cm extension onto the servo lead and run it along the forearm, then the upper arm, with a slack loop at the elbow.

## 4. Check
- [ ] The brush drops freely by itself from any height in the hole.
- [ ] The hole centre is at P4, 170 mm from P3, and vertical.
- [ ] Moving the horn by hand (gently) lifts the brush about 25 mm, and the brush falls back freely when the horn swings away.

**Next:** HW-05.
