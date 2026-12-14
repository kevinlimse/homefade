"""Screens for the deck animation, drawn at the LCD's real 128x128 and upscaled 4x (nearest) to 512.
Outputs to <out>/:  living_active_000..100.png, living_idle_<v>.png, kitchen_idle.png,
fan_active_040.png, fan_idle_040.png, sonos_idle.png"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

here = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
N = 128
mdi = ImageFont.truetype(os.path.join(here, "mdi.ttf"), 62)
lab = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 16)
val = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 14)


def screen(icon, label, col, active, v, level=None):
    bg = (34, 26, 10) if active else (6, 6, 8)
    im = Image.new("RGB", (N, N), bg)
    d = ImageDraw.Draw(im)
    if active:
        d.rounded_rectangle([2, 2, N - 3, N - 3], 10, outline=col, width=4)
    dim = v == "off" or (level is not None and level == 0)
    icol = (90, 90, 95) if dim else col
    if level is not None and not dim:          # icon brightness follows the level
        k = 0.45 + 0.55 * level / 100
        icol = tuple(int(c * k) for c in col)
    d.text((N / 2, 50), icon, font=mdi, fill=icol, anchor="mm")
    d.text((N / 2, 96), label, font=lab, fill=(235, 235, 235), anchor="mm")
    d.text((N / 2, 114), v, font=val, fill=col if active else (140, 140, 145), anchor="mm")
    if active and level is not None:            # thin level bar under the border
        d.rectangle([12, 122, 12 + int((N - 24) * level / 100), 123], fill=col)
    return im.resize((512, 512), Image.NEAREST)


L, LC = "\U000F0335", (255, 196, 80)
for p in range(101):
    screen(L, "Living", LC, True, "off" if p == 0 else f"{p}%", p).save(f"{out}/living_active_{p:03d}.png")
for p in (20,):
    screen(L, "Living", LC, False, f"{p}%", p).save(f"{out}/living_idle_{p:03d}.png")
screen("\U000F0769", "Kitchen", (255, 214, 140), False, "on").save(f"{out}/kitchen_idle.png")
screen("\U000F0210", "Fan", (120, 210, 255), True, "40%", 40).save(f"{out}/fan_active_040.png")
screen("\U000F0210", "Fan", (120, 210, 255), False, "40%").save(f"{out}/fan_idle_040.png")
screen("\U000F04C3", "Sonos", (200, 160, 255), False, "22%").save(f"{out}/sonos_idle.png")
print("ok")
