# homefade key hub v1.0

A 40 x 92 mm, 2-layer board with only through-hole parts and nothing to assemble at JLC. It joins **6 Waveshare 0.85" ScreenKey Modules** to an **ESP32-S3-DevKitC-1** (N16R8, 44-pin, header rows 22.86 mm / 0.9" apart). Each key plugs in with the 9-pin MX1.25 cable that comes with it. The dev board plugs into two 1x22 female headers.

![front](keyhub-front.png)

## Pin map

| Signal | ESP32-S3 GPIO | Notes |
|---|---|---|
| CLK (SCLK) | 12 | shared by all 6 keys |
| DIN (MOSI) | 11 | shared |
| DC | 13 | shared |
| RST | 14 | shared: give `reset_pin` to the first display only |
| BL (backlight PWM) | 10 | shared, active high (10k pull-up on each module) |
| CS 1-6 | 4, 5, 6, 7, 15, 16 | one per key |
| KEY 1-6 | 17, 18, 8, 1, 2, 42 | one per key. The switch pulls to GND through 220 Ω, so turn on the internal pull-up |
| AUX (J5) | 40, 41 | spare (GND, 3V3, 40, 41) |
| 5V IN (J4) | 5V pin | optional. Feed 5 V here (e.g. a Mini360 set to 5 V from the fader's 9 V), or just power through the dev board's USB |

The keys run from the dev board's 3V3. Six backlights draw roughly 150 mA in total.

GPIOs 0, 3, 45 and 46 are strapping pins, 19 and 20 are USB, 35 to 37 are used by the octal PSRAM, and 38/48 drive the RGB LED, so none of them are used.

**Connector pin order** follows Waveshare's docs: 1 KEY, 2 DC, 3 CS, 4 SCLK, 5 DIN, 6 GND, 7 VCC, 8 PWM, 9 RST. Pin 1 is at the bottom of each connector, facing the dev board. **Check the cable before plugging in.** With a multimeter, confirm that GND on the hub (K pin 6) reaches the module's GND, and VCC (pin 7) reaches the module's VCC. If the cable is reversed end to end, 3V3 and GND land on the wrong pins.

## Parts (you solder)

| Qty | Part |
|---|---|
| 6 | MX1.25 / Molex PicoBlade 9-pin **vertical through-hole** header (53047-0910 or generic "MX1.25 9P straight DIP") |
| 2 | 1x22 female header, 2.54 mm (or cut from 1x40) |
| 1 | 1x2 male header 2.54 mm (5V IN, optional) |
| 1 | 1x4 male header 2.54 mm (AUX, optional) |
| 4 | M3 standoffs |

## Files

* `fab/homefade-keyhub-gerbers-JLCPCB.zip`: upload to JLCPCB (2 layers, 1.6 mm, any colour, no assembly).
* `hub.kicad_pcb`: KiCad 7 board.
* `make_hub.py` places the parts. `preroute.py` lays the bus down the connector row. `route.sh` runs Freerouting, imports the result and adds GND stitching.

DRC result: 0 unconnected nets. The only remaining warnings are cosmetic (silkscreen overlaps, and one thermal relief on J5 GND with a single spoke).
