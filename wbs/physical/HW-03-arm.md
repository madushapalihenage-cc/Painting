# HW-03: Arm Links and Servo Mounting

**Needs:** HW-02 board, aluminium bar, 2 × MG996R, 2 × horn discs, 2 × brackets, bolts, drill, hacksaw, file.
**Time:** 2–3 hours.

**Important:** in this step you fix the servos and drill the links, but you do **not** screw the links onto the servo horns yet. The servos must first be centred by the firmware (HW-05, step 5); otherwise the arm can't reach the whole tile.

## How it fits together (seen from the side)

```
              forearm (bar) ─────────────────────────────┐  brush guide block (HW-04)
                 ▲ horn                                   │
          ┌──────┴─────┐ elbow servo (shaft up)           │ brush (hangs straight down,
 upper arm (bar) ──────┴───────────────── ▲ horn                 drops onto the paper)
                                   ┌──────┴─────┐ shoulder servo (shaft up, above O)
 ══════════════════════════════════╧════════════╧═══ base board ══════
```

- The upper arm sits on the shoulder horn.
- The elbow servo stands on the far end of the upper arm.
- The forearm sits on the elbow horn, above everything else, so it can swing over the upper arm.

## 1. Cut and drill the two links
Cut two pieces of the 25 × 3 mm bar, each **210 mm** long. File off the sharp edges. Draw a centre line along each.

**Upper arm:**
1. Mark **P1** at 20 mm from one end (the shoulder axis) and **P2** at 190 mm (the elbow axis). P1 to P2 must be **170.0 mm**.
2. Centre-punch P1. Drill a **7–8 mm hole** at P1: the horn's centre screw has to pass through it.
3. Put a horn disc centred on P1, with its hub down, and mark 4 of its outer screw holes through it. Drill them at 3 mm (or the size of your horn holes).

**Forearm:**
1. Mark **P3** at 20 mm from one end (the elbow axis) and **P4** at 190 mm (the brush axis). P3 to P4 must be **170.0 mm**.
2. Drill P3 and the horn holes exactly as for the upper arm.
3. Leave P4 for HW-04.

Write the measured distances P1–P2 and P3–P4 on the bars. You'll enter them in HW-06.

## 2. Shoulder servo on the board
- The servo must stand **upright with its shaft pointing straight up**, and the **shaft centre exactly over O**. The shaft is not in the middle of the servo body, so check by looking from above.
- **Fixing:** use the aluminium bracket if it holds the servo upright. If it doesn't, make a plywood block with a rectangular hole the servo drops into (about 41 × 20 mm), rest the servo's flanges on the block, and screw them down with M3 bolts. Then screw the block to the board with the M4 wood screws.
- The servo body should be roughly lengthwise along the X line. Its cable exits toward the back of the board.
- **Check:** the shaft is vertical (a set square against it) and over O to within 1 mm.

## 3. Elbow servo on the upper arm
- Fix the second MG996R on top of the upper arm at its far end: **shaft pointing up, centred exactly over P2**. Use the same bracket or plywood-block method, bolted through the bar with M3 bolts, nuts and washers.
- Keep the servo body over the bar, so the weight sits close to the bar.
- **Check:** looking down, the shaft centre is over P2, and P1 to shaft centre is 170 mm (±0.5).

## 4. Horn discs
Press a horn disc onto each servo shaft (shoulder and elbow), but **don't fit the horn screw yet**. Bolting the links to the horns happens in HW-05 after centring. You can bolt the bars onto the horns off the servo now (M3 × 12, nuts on top), then slide horn plus bar onto the shaft later, which is easier.

## 5. Cables
- Plug a 30 cm extension onto the elbow servo lead. Run it along the upper arm with cable ties, then down to the board, leaving a **loose loop** at the shoulder big enough for the arm to swing 180° without pulling.
- The brush servo lead (HW-04) will follow the forearm and upper arm the same way, with a loop at the elbow.

## 6. Check
- [ ] Shoulder shaft is vertical, over O.
- [ ] Elbow shaft is vertical, over P2, 170 mm from P1.
- [ ] Forearm P3–P4 is 170 mm.
- [ ] The bars are bolted to their horns but not yet fixed on the shafts.
- [ ] Cables have slack loops.

**Next:** HW-04.
