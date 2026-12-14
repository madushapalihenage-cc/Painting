# SW-02: Host Core (config, kinematics, transforms, strokes)

**Wave:** 1 (start immediately) · **Depends on:** contract only · **Branch:** `wbs/SW-02`

## Goal
Build the small, well-tested foundation of the Python app that every other host package imports.

## Read first
- `wbs/00-shared-contract.md`: sections 1, 2, 3, 4, and in section 8 the `painter.config`, `painter.kinematics`, `painter.transform` and `painter.strokes` entries.

## Files you own
| File | Status |
|---|---|
| `host/config.yaml` | **draft exists**. Make the keys and values match contract §3 exactly, and add `painting.refill: true` |
| `host/requirements.txt` | the list in contract §1 |
| `host/painter/__init__.py` | draft exists |
| `host/painter/config.py` | draft exists |
| `host/painter/kinematics.py` | draft exists |
| `host/painter/transform.py` | draft exists |
| `host/painter/strokes.py` | draft exists |
| `host/tests/conftest.py` | a `cfg` fixture that loads the default config |
| `host/tests/test_config.py`, `test_kinematics.py`, `test_transform.py`, `test_strokes.py` | new |
| `wbs/handoff/SW-02.md` | new |

The drafts were written before this WBS and are untested. Review them line by line against the contract and fix anything that differs. The contract wins.

## Requirements
1. The `config.yaml` comments must explain each value in plain words for a non-programmer. The person edits this file.
2. `Arm.ik` must follow contract §4 exactly, including the shoulder-angle wrap rule and the limit checks. Error messages must say which limit was hit.
3. `Rigid2D.from_two_points`:
   - The rotation is the angle between vectors a0→b0 and a1→b1.
   - The shift makes the midpoints of the two pairs coincide after rotation.
   - θ is normalised to (−π, π].
4. `Stroke.points` is always a float `np.ndarray` of shape (N, 2). `from_dict` converts lists.
5. `color_order` is stable for paints of equal luminance (keep config order).

## Tests (pytest, run from `host/`)
- **Kinematics**:
  - every test vector of contract §4
  - `fk(ik(p)) == p` within 1e-6 mm on a 5 mm grid over the default tile, which spans x = −135…135 and y = 70…260 in arm coordinates
  - unreachable cases
- **The default config must be paintable.** Every point on a 5 mm grid over the tile, every `paints[].pan`, `station.water`, `station.towel`, `base.align_a/b` and `base.park` is reachable. Also every point on a circle of radius `station.swirl_mm` around each pan and the water cup. This test protects the physical build: if someone edits the geometry, it fails.
- **Rigid2D**:
  - recovers known transforms: 20 random cases with θ in ±5° and shifts in ±10 mm, recovered to 1e-9
  - `apply` works on arrays of shape (2,), (N,2) and (M,N,2)
  - the dict round trip
- **Config**: a load/save round trip keeps every value, and `_path` isn't written to the file.

## Acceptance criteria
- `cd host && python -m pytest tests/test_config.py tests/test_kinematics.py tests/test_transform.py tests/test_strokes.py -q` passes.
- No changes to files owned by other packages.

## Handoff
Write `wbs/handoff/SW-02.md`: what changed from the drafts, test output, and any contract concern.
