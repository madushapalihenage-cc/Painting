# HW-06: Calibrate the Arm with the App

**Needs:**
- HW-05 done
- the app installed (`pip install -e host`), with SW-07 merged
- the 5 V adapter and USB both plugged in

**Time:** 1–1.5 hours.

Calibration teaches the firmware which servo pulse equals which angle, and teaches the app where your paints are. It is saved, so you only redo it if you rebuild something.

Close the serial monitor from HW-05 first: only one program can use the port.

## 1. Check the connection
```
cd host
python -m painter status
```
You should see the arm's position and its settings. If the port isn't found, add `--port COM3` (Windows) or `--port /dev/ttyUSB0` (Linux) or `--port /dev/cu.usbserial-…` (Mac). The app's README lists how to find the name.

## 2. Measure the links
With a steel ruler, measure as exactly as you can:
- **Upper arm:** shoulder axis (the centre of the shoulder horn screw) to elbow axis (the centre of the elbow horn screw).
- **Forearm:** elbow axis to the centre of the brush handle.

You'll be asked for these numbers.

## 3. Servo calibration
```
python -m painter calibrate servos
```
The app tells you what to do at each step. Arrow keys move the servo; `+`/`-` changes the step size; Enter confirms.

| Step | What you line up |
|---|---|
| Shoulder 90° | the upper arm's centre line lies over the **90° line** (straight forward, square to the front edge). Hold a set square against the front edge to extend the line forward |
| Shoulder 180° | the upper arm lies over the **180° line** (along the X line to the left) |
| Elbow 0° | the forearm is **straight in line** with the upper arm. Lay the ruler along both bars |
| Elbow −90° | the forearm is at a **right angle to the right** of the upper arm. Use the set square |
| Brush UP | the bristle tips are about 5 mm above the rim of the water lid |
| Brush PAINT | the servo horn is **just below** the collar, so the brush rests on the paper by its own weight |
| Brush DIP | the horn is fully down, at least 5 mm below the collar |
| Link lengths | type the two numbers from step 2 |

Then the app saves everything into the arm (`M500`) and parks it.

## 4. Tell the app your paints
Open `host/config.yaml` in a text editor. Under `paints:`, give each pan you placed (HW-02):
- a `name`
- an approximate colour as `rgb: [R, G, B]`. Any online colour picker works; look at a swatch painted on your paper.

Keep the same order as the pans. If you use fewer than 6 paints, delete the extra lines.

## 5. Teach the paint, water and towel positions
```
python -m painter calibrate station
```
For each pan, then the water and the towel, the arm moves the brush (raised) to where it thinks the item is. Use the arrow keys to put the brush tip exactly over the **centre** of it, then press Enter. The positions are saved into `config.yaml`.

If the app says a position is **unreachable**, the item is outside its zone (HW-02, step 4). Move the item inward and repeat.

## 6. Quick check
```
python -m painter jog
```
Move around and check:
- the brush tip goes where you expect
- the 90° direction is straight ahead
- nothing hits the tray or the cables

Press Esc to finish.

## Done when
- [ ] `calibrate servos` finished and saved.
- [ ] `config.yaml` has your paint names, colours and positions.
- [ ] `jog` moves smoothly in all directions.

**Next:** HW-07.
