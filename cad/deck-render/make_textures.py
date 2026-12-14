"""Make the 6 ScreenKey screen images (128x128 like the real 0.85in LCD, upscaled 4x)."""
import sys, os
from PIL import Image, ImageDraw, ImageFont

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, "tex")
os.makedirs(out, exist_ok=True)
S = 512
mdi = ImageFont.truetype(os.path.join(here, "mdi.ttf"), 250)
lab = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 64)
val = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 52)

KEYS = [  # (file, icon, label, colour, active, value)
    ("k1", "\U000F0335", "Living",  (255, 196, 80),  True,  "65%"),
    ("k2", "\U000F0769", "Kitchen", (255, 214, 140), False, "on"),
    ("k3", "\U000F06B5", "Bedroom", (255, 170, 90),  False, "off"),
    ("k4", "\U000F0210", "Fan",     (120, 210, 255), False, "40%"),
    ("k5", "\U000F00AC", "Blinds",  (170, 230, 160), False, "80%"),
    ("k6", "\U000F04C3", "Sonos",   (200, 160, 255), False, "22%"),
]
for f, icon, label, col, active, v in KEYS:
    bg = (34, 26, 10) if active else (6, 6, 8)
    im = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(im)
    if active:
        d.rounded_rectangle([10, 10, S - 10, S - 10], 40, outline=col, width=18)
    icol = col if v != "off" else (90, 90, 95)
    d.text((S / 2, 210), icon, font=mdi, fill=icol, anchor="mm")
    d.text((S / 2, 390), label, font=lab, fill=(235, 235, 235), anchor="mm")
    d.text((S / 2, 460), v, font=val, fill=col if active else (140, 140, 145), anchor="mm")
    im.save(os.path.join(out, f + ".png"))
print("ok")
