"""Per-frame screen image sequences for the animation (frames 1..240 at 30 fps).
Usage: python -I make_screen_sequences.py <render folder>
Writes <render>/seq/{living,kitchen,fan,sonos}/0001.png ... and seq/fader_pct.txt
"""
import math
import os
import shutil
import sys

R = sys.argv[1]
S = os.path.join(R, "screens")
FPS, N = 30, 240
PRESS_F = 31  # Living key bottoms out at frame 31-35


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)


def fader(t):
    if t < 1.3:
        return 40.0
    if t < 2.0:
        return 40.0 + (18.8 - 40.0) * smooth((t - 1.3) / 0.7)
    if t < 2.3:
        return 18.8 + (20.0 - 18.8) * smooth((t - 2.0) / 0.3)
    if t < 2.8:
        return 20.0
    if t < 6.0:
        return 20.0 + 65.0 * (0.5 - 0.5 * math.cos(math.pi * (t - 2.8) / 3.2))
    return 85.0


def level(t):  # Living light level
    return 20.0 if t < 2.8 else fader(t)


rows = []
for name in ("living", "kitchen", "fan", "sonos"):
    os.makedirs(os.path.join(R, "seq", name), exist_ok=True)
for f in range(1, N + 1):
    t = (f - 1) / FPS
    p = fader(t)
    L = level(t)
    if f < PRESS_F:
        liv, fan = "living_idle_020.png", "fan_active_040.png"
    else:
        liv, fan = "living_active_%03d.png" % round(L), "fan_idle_040.png"
    for name, src in (("living", liv), ("kitchen", "kitchen_idle.png"), ("fan", fan), ("sonos", "sonos_idle.png")):
        shutil.copyfile(os.path.join(S, src), os.path.join(R, "seq", name, "%04d.png" % f))
    rows.append("%d %.4f %.4f" % (f, p, L))
open(os.path.join(R, "seq", "fader_pct.txt"), "w").write("\n".join(rows) + "\n")
print("ok", N)
