# Painting Arm: Work Breakdown Structure (WBS)

A home-built watercolour painting robot for under 100 AUD:

- A **SCARA arm** (two flat links swinging over the paper, plus a brush lift) on a small movable base board.
- An **ESP32** controller.
- A **Python laptop app**.

The arm paints one A4-sized tile (270 × 190 mm) at a time. On bigger paper, the app tells you where to move the base after each tile, until the whole sheet is painted.

This folder holds two kinds of work package:

- **Software packages (`software/SW-xx-*.md`)**: hand each file to a separate coding agent (Sonnet). Each file is self-contained. The agent reads it plus `00-shared-contract.md`, and nothing else is needed.
- **Physical packages (`physical/HW-xx-*.md`)**: step-by-step instructions for you: buying, building, wiring, calibrating and painting.

---

## 1. WBS tree

```
1  Painting Arm
├── 1.0  Shared contract ............................ 00-shared-contract.md (fixed, owned by you)
├── 1.1  Software (agents)
│   ├── SW-01  ESP32 firmware ......................... software/SW-01-firmware.md
│   ├── SW-02  Core maths & config (host) ............. software/SW-02-core.md
│   ├── SW-03  Picture/SVG -> brush strokes ........... software/SW-03-image-to-strokes.md
│   ├── SW-04  Tiling, placement marks, mark sheet .... software/SW-04-tiler.md
│   ├── SW-05  Stroke planner & G-code writer ......... software/SW-05-planner-gcode.md
│   ├── SW-06  Arm link: serial, simulator, jog,
│   │          alignment, saved progress .............. software/SW-06-arm-link.md
│   └── SW-07  CLI, preview, test patterns,
│              end-to-end tests, user README .......... software/SW-07-cli-integration.md
└── 1.2  Physical (you)
    ├── HW-01  Buy the parts .......................... physical/HW-01-buy-parts.md
    ├── HW-02  Base board, tray & pointers ............ physical/HW-02-base-board.md
    ├── HW-03  Arm links & servo mounting ............. physical/HW-03-arm.md
    ├── HW-04  Brush lift ............................. physical/HW-04-brush-lift.md
    ├── HW-05  Wiring & power ......................... physical/HW-05-wiring.md
    ├── HW-06  Flash firmware & calibrate ............. physical/HW-06-flash-calibrate.md
    ├── HW-07  Accuracy test & first A4 painting ...... physical/HW-07-first-painting.md
    └── HW-08  Big paper: marking & tiled painting .... physical/HW-08-tiled-painting.md
```

## 2. Dependencies and order

```
Software waves (agents)                      Physical (you)
--------------------------------------       -----------------------------------
Wave 1:  SW-01  SW-02   (in parallel)         HW-01 order parts  (day 1, 2–3 weeks shipping)
Wave 2:  SW-03  SW-04  SW-05  SW-06           ... while waiting: read HW-02..HW-05,
         (in parallel, after SW-02)               buy Bunnings/Kmart items, cut wood
Wave 3:  SW-07  (after all of wave 2)         HW-02 -> HW-03 -> HW-04 -> HW-05
                                              HW-06  needs SW-01 + SW-07 merged
                                              HW-07  -> HW-08
```

| Package | Needs finished first | Can be checked without hardware? |
|---|---|---|
| SW-01 | contract | yes (compile, native tests) |
| SW-02 | contract | yes |
| SW-03 | SW-02 | yes |
| SW-04 | SW-02 | yes |
| SW-05 | SW-02 (uses `Tile` from SW-04 by its contract; a draft exists) | yes |
| SW-06 | SW-02 | yes (simulated arm) |
| SW-07 | SW-02..SW-06 | yes (simulated arm) |
| HW-06 | SW-01, SW-07, HW-05 | no |

## 3. How to hand a package to an agent

1. Start a fresh Sonnet session on this repository (`madushapalihenage-cc/painting`).
2. Paste this prompt and fill in the two blanks:

   > You are implementing one work package of the painting-arm project. Read `wbs/00-shared-contract.md` and then `wbs/software/<FILE>.md`, and do exactly what the package says. Work on branch `wbs/<SW-xx>` created from `<BASE BRANCH>`. Commit as you go and push when the acceptance checks pass. Do not change `wbs/00-shared-contract.md` or files owned by other packages. If you think the contract is wrong, say so in your handoff note `wbs/handoff/<SW-xx>.md` instead.

3. When the agent finishes, read its `wbs/handoff/SW-xx.md` and run the acceptance commands listed in the package yourself.
4. Merge the branch, then start the next wave from the merged branch.

## 4. Ground rules for every agent (repeated in each package)

- The **shared contract wins**: function names, file paths, coordinate systems, the serial protocol and the file formats are fixed there. This is what lets packages be built in parallel.
- Stay inside the files your package owns. When you need something another package owns and it isn't there yet, write a small stub inside your tests, not in their file.
- Python 3.11+, type hints, no network access at runtime, tests with `pytest`.
- Dependencies are limited to those in `host/requirements.txt`. To add one, ask in the handoff note.
- Finish by writing `wbs/handoff/SW-xx.md` with:
  - what you built
  - how to run it
  - the test results
  - anything left undone or uncertain

## 5. Existing draft code

An earlier session started the host app before this WBS existed. The drafts are untested starting points. The package that owns each file takes it over and may rewrite it:

| File | Owner |
|---|---|
| `host/config.yaml` | SW-02 (values are fixed by the contract) |
| `host/painter/config.py`, `kinematics.py`, `transform.py`, `strokes.py`, `__init__.py` | SW-02 |
| `host/painter/image_to_strokes.py`, `svg_input.py` | SW-03 |
| `host/painter/tiler.py` | SW-04 |

## 6. Budget summary
About 95 AUD. The full list, with where to buy each part, is in `physical/HW-01-buy-parts.md`.
