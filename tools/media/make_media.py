import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "frontend", "public", "media")
os.makedirs(OUT, exist_ok=True)

TOP = np.array([230, 100, 140], np.float32)
MID = np.array([190, 60, 100], np.float32)
BOT = np.array([130, 30, 60], np.float32)
AMBER = np.array([60, 170, 255], np.float32)
LILAC = np.array([255, 190, 214], np.float32)


def gradient(w, h):
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = MID + (TOP - MID) * np.clip(1 - y * 2, 0, 1)
    low = BOT + (MID - BOT) * np.clip(2 - y * 2, 0, 1)
    return np.where(y < 0.5, top, low) * np.ones((1, w, 1), np.float32)


def glow(canvas, cx, cy, radius, color, power):
    h, w = canvas.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2) / radius
    k = np.clip(1 - d, 0, 1) ** 2 * power
    canvas += k[..., None] * color[None, None, :]


def write_video(path, frames, fps):
    tmp = path + ".tmp.mp4"
    h, w = frames[0].shape[:2]
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
         "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp],
        stdin=subprocess.PIPE,
    )
    for frame in frames:
        proc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg failed")
    os.replace(tmp, path)


def broadcast_frames(w=640, h=360, seconds=6, fps=24):
    total = seconds * fps
    base = gradient(w, h)
    rng = np.random.default_rng(7)
    sparks = [(rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.5, 1.5), rng.integers(1, 4)) for _ in range(46)]
    frames = []
    for i in range(total):
        t = i / total
        canvas = base.copy()
        cx, cy = w * 0.28, h * 0.52
        glow(canvas, cx, cy, 260, AMBER, 0.55 + 0.1 * math.sin(2 * math.pi * t))
        glow(canvas, w * 0.85, h * 0.15, 280, LILAC, 0.25)
        for ring in range(4):
            phase = (t * 1 + ring / 4) % 1.0
            radius = 20 + phase * 300
            alpha = (1 - phase) ** 1.6
            overlay = canvas.copy()
            cv2.circle(overlay, (int(cx), int(cy)), int(radius), (255, 235, 220), 2, cv2.LINE_AA)
            canvas = canvas * (1 - 0.8 * alpha) + overlay * (0.8 * alpha)
        cv2.circle(canvas, (int(cx), int(cy)), 9, (255, 245, 235), -1, cv2.LINE_AA)
        for k, (sx, sy, speed, turns) in enumerate(sparks):
            y = (sy - t * h * speed * turns * 0.25) % h
            x = sx + 14 * math.sin(2 * math.pi * (t * turns + k * 0.13))
            a = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * (t * turns + k * 0.31)))
            cv2.circle(canvas, (int(x), int(y)), 1 + (k % 3 == 0), (255 * a, 235 * a, 255 * a), -1, cv2.LINE_AA)
        bars = 22
        for b in range(bars):
            bx = int(w * 0.46 + b * 11)
            amp = 0.5 + 0.5 * math.sin(2 * math.pi * (t * 2 + b / bars * 1.5))
            top = int(h * 0.52 - amp * 70)
            cv2.rectangle(canvas, (bx, top), (bx + 5, int(h * 0.52 + amp * 70)), (255, 225, 245), -1, cv2.LINE_AA)
        frames.append(canvas)
    return frames


def login_frames(w=960, h=540, seconds=8, fps=24):
    total = seconds * fps
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    frames = []
    for i in range(total):
        t = 2 * math.pi * i / total
        wave = np.sin(xs / 150 + t) + np.sin(ys / 110 - t) + np.sin((xs + ys) / 210 + 2 * t)
        v = (wave + 3) / 6
        canvas = np.empty((h, w, 3), np.float32)
        for c in range(3):
            canvas[..., c] = BOT[c] + (TOP[c] - BOT[c]) * v
        glow(canvas, w * (0.3 + 0.12 * math.sin(t)), h * (0.4 + 0.1 * math.cos(t)), 380, AMBER, 0.45)
        glow(canvas, w * (0.75 - 0.1 * math.cos(t)), h * 0.7, 320, LILAC, 0.3)
        frames.append(canvas)
    return frames


def history_gif(path, w=480, h=270, count=24):
    base = gradient(w, h)
    images = []
    for i in range(count):
        t = i / count
        canvas = base.copy()
        glow(canvas, w * 0.8, h * 0.2, 240, LILAC, 0.25)
        rows = 6
        for r in range(rows):
            y = int(((r + (1 - t)) / rows) * (h + 50) - 30)
            alpha = 0.18 + 0.12 * (r % 2)
            overlay = canvas.copy()
            cv2.rectangle(overlay, (36, y), (w - 36, y + 34), (255, 245, 250), -1, cv2.LINE_AA)
            canvas = canvas * (1 - alpha) + overlay * alpha
            cv2.circle(canvas, (60, y + 17), 7, (60 + 20 * (r % 3), 200 - 40 * (r % 2), 255), -1, cv2.LINE_AA)
            cv2.rectangle(canvas, (82, y + 10), (82 + 150 + 28 * ((r * 7) % 5), y + 16), (255, 240, 255), -1, cv2.LINE_AA)
            cv2.rectangle(canvas, (82, y + 22), (82 + 80 + 20 * ((r * 3) % 6), y + 26), (225, 200, 245), -1, cv2.LINE_AA)
        cv2.line(canvas, (36, int(h * 0.5)), (w - 36, int(h * 0.5)), (120, 190, 255), 1, cv2.LINE_AA)
        rgb = cv2.cvtColor(np.clip(canvas, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)
        images.append(Image.fromarray(rgb))
    images[0].save(path, save_all=True, append_images=images[1:], duration=70, loop=0, optimize=True)


def gear(canvas, cx, cy, radius, teeth, angle, color):
    pts = []
    for k in range(teeth * 4):
        a = angle + k * (2 * math.pi / (teeth * 4))
        r = radius * (1.18 if (k % 4) in (0, 1) else 1.0)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    cv2.fillPoly(canvas, [np.array(pts, np.int32)], color, cv2.LINE_AA)
    cv2.circle(canvas, (int(cx), int(cy)), int(radius * 0.45), (170, 70, 100), -1, cv2.LINE_AA)


def settings_png(path, w=480, h=270):
    canvas = gradient(w, h)
    glow(canvas, w * 0.3, h * 0.6, 240, AMBER, 0.4)
    gear(canvas, w * 0.34, h * 0.56, 62, 10, 0.1, (255, 240, 250))
    gear(canvas, w * 0.62, h * 0.4, 42, 8, 0.35, (245, 205, 235))
    gear(canvas, w * 0.72, h * 0.72, 30, 7, 0.2, (140, 200, 255))
    cv2.imwrite(path, np.clip(canvas, 0, 255).astype(np.uint8))


def resume_png(path, w=240, h=240):
    canvas = gradient(w, h)
    glow(canvas, w * 0.5, h * 0.5, 160, AMBER, 0.5)
    for k, r in enumerate((80, 56, 32)):
        cv2.circle(canvas, (w // 2, h // 2), r, (255, 235, 245), 3, cv2.LINE_AA)
    pts = np.array([[w // 2 - 12, h // 2 - 20], [w // 2 - 12, h // 2 + 20], [w // 2 + 22, h // 2]], np.int32)
    cv2.fillPoly(canvas, [pts], (255, 250, 255), cv2.LINE_AA)
    cv2.imwrite(path, np.clip(canvas, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    write_video(os.path.join(OUT, "broadcast.mp4"), broadcast_frames(), 24)
    write_video(os.path.join(OUT, "login.mp4"), login_frames(), 24)
    history_gif(os.path.join(OUT, "history.gif"))
    settings_png(os.path.join(OUT, "settings.png"))
    resume_png(os.path.join(OUT, "resume.png"))
