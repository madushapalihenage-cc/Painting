# HW-05: Wiring, Flashing the Firmware, Centring the Servos

**Needs:** HW-02, HW-03 and HW-04 done, the electronics from HW-01, a laptop, and the firmware merged (SW-01).
**Time:** about 2 hours.

## 1. Wiring diagram

```
 5V 5A adapter ──► DC jack screw terminal
                     (+) ──────────► lever connector "+5V" ──┬── red   wire of shoulder servo
                     (−) ──────────► lever connector "GND" ──┼── brown wire of shoulder servo
                                                            ├── red / brown of elbow servo
                     1000 µF capacitor across +5V and GND    ├── red / brown of brush servo
                     (stripe side = GND!)                    └── one jumper to ESP32 GND pin

 ESP32 (powered ONLY by the laptop USB cable)
   GPIO 18 ◄── orange (signal) wire of SHOULDER servo
   GPIO 19 ◄── orange (signal) wire of ELBOW servo
   GPIO 21 ◄── orange (signal) wire of BRUSH servo
   GND     ◄── to the lever connector GND (shared ground: essential)
```

### Rules
- **Never** connect the 5 V adapter to the ESP32's 5V/VIN pin while USB is plugged in.
- **Never** power the servos from the ESP32.
- The servo plugs are 3-pin female. Push male jumper pins into them.
  - For the **power** wires (red and brown), cut the other end of the jumper off, strip 10 mm, and clamp it in the lever connector.
  - For the **signal** wire (orange), use a male-to-female jumper straight to the ESP32 pin.
- Mind the capacitor's polarity: the stripe marked "−" goes to GND.
- Fix the ESP32, the lever connectors and the DC jack to the back half of the board with double-sided tape or cable ties. Keep them clear of the arm's swing.

## 2. Install the software (once)
1. Install **VS Code**, then the **PlatformIO IDE** extension. (Or `pip install platformio` for the command line.)
2. Install the USB driver if your laptop doesn't see the board: **CP210x** (Silicon Labs) or **CH340**, depending on the chip on your ESP32.
3. Install Python 3.11+ and the app: from the repository folder, run `pip install -e host`. The app's README (`host/README.md`) has the details.

## 3. Flash the firmware
1. Plug the ESP32 into the laptop by USB. **The 5 V adapter stays unplugged for now.**
2. Open the `firmware` folder in VS Code (PlatformIO), then click **Upload**. On the command line: `cd firmware && pio run -e esp32dev -t upload`.
3. If uploading hangs at "Connecting…", hold the **BOOT** button on the ESP32 until the upload starts.
4. Open the serial monitor at 115200 baud (`pio device monitor -b 115200`). Press the **EN/RST** button. You should see `painter-arm ready v1`.
5. Type `M503` and press Enter. It prints the settings, then `ok`.

## 4. First power-up of the servos
1. Check that the shoulder and elbow links are **not screwed onto their shafts** (HW-03, step 4). Lift them off if needed.
2. Plug in the 5 V adapter. The servos may twitch once; that's normal.
3. If anything buzzes loudly, gets hot or smells: unplug the adapter and recheck the wiring.

## 5. Centre the servos and fix the links
In the serial monitor, type these one at a time:

```
CAL S 1500
CAL E 1500
CAL B 1500
```

Each servo is now in the middle of its range. Without moving the shafts:

1. **Upper arm:** push the upper arm (on its horn) onto the shoulder shaft so the bar points along the **145° line** drawn on the board, toward the front-left. The spline only allows steps of about 15°; choose the tooth that is closest. Fit the horn's centre screw.
2. **Forearm:** push the forearm onto the elbow shaft so it makes a **right angle to the right** of the upper arm, seen from above, closest tooth. Fit the screw.
3. **Brush servo:** fit its horn pointing **level** (horizontal) under the collar.

## 6. Movement check
Type these, watching the arm. Keep fingers away, and unplug the adapter to stop at any time.

```
CAL S 1300      (shoulder swings one way)
CAL S 1700      (and the other way)
CAL S 1500
CAL E 1300
CAL E 1700
CAL E 1500
CAL B 1000      (brush lifts or drops; note which)
CAL B 2000
```

- Motion should be smooth, with no cable pulling at the ends of travel.
- If the arm shakes at rest, check the shared ground and the capacitor, and make sure the adapter is really 5 V 4 A+.
- Send `G28` at the end to leave the "not homed" state. The arm will move to a rough park position. It is not accurate yet; that's fixed in HW-06.

## Done when
- [ ] `painter-arm ready v1` appears on reset.
- [ ] All three servos move with `CAL`.
- [ ] The links are fixed at the centred positions.
- [ ] No buzzing or heat.

**Next:** HW-06 (also needs the app, SW-07, merged).
