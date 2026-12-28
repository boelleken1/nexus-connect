import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cv2
import numpy as np

W, H = 1920, 1080
FPS = 60
TOTAL = 11.8
FLASH_PEAK = 4.75
PHASE2 = 5.9
CX, CY = W / 2, H / 2
HERE = os.path.dirname(os.path.abspath(__file__))

PALETTE = {
    "blue": (60, 20, 235),
    "cyan": (60, 210, 255),
    "violet": (236, 3, 155),
    "magenta": (235, 25, 190),
    "orange": (255, 150, 30),
    "gold": (255, 205, 80),
}

RING_SPECS = [
    (0.13, 150, 0.0, "blue", 5, [(0, 5.6)], 0.9),
    (0.19, 210, 0.2, "magenta", 4, [(0.4, 4.2)], -0.7),
    (0.26, 275, 0.0, "blue", 7, [(0, 2.6), (3.1, 2.7)], 0.6),
    (0.33, 330, -0.15, "cyan", 3, [(0.2, 5.0)], -1.1),
    (0.4, 395, 0.25, "violet", 5, [(0, 1.8), (2.2, 1.6), (4.3, 1.5)], 0.8),
    (0.48, 455, 0.05, "orange", 4, [(0.6, 3.4)], -0.5),
    (0.56, 520, -0.2, "blue", 6, [(0, 4.8)], 0.45),
    (0.64, 590, 0.3, "magenta", 3, [(0.3, 2.0), (3.0, 2.4)], -0.9),
    (0.72, 650, 0.0, "gold", 3, [(1.0, 1.3), (3.6, 1.1)], 0.7),
    (0.8, 720, -0.1, "cyan", 4, [(0, 3.9)], -0.35),
    (0.88, 790, 0.22, "violet", 3, [(0.5, 2.4), (3.4, 2.2)], 0.5),
    (0.96, 860, -0.28, "orange", 5, [(0, 1.5), (2.0, 1.2), (4.0, 1.9)], -0.6),
]

logo_rgba = cv2.imread(os.path.join(HERE, "logo.png"), cv2.IMREAD_UNCHANGED)
LOGO_H, LOGO_W = logo_rgba.shape[:2]
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
DIST = np.sqrt((XX - CX) ** 2 + (YY - CY) ** 2)
NOISE = (np.random.default_rng(7).random((H, W, 1)).astype(np.float32) - 0.5) * 1.6
BG_CORE = np.array([60, 7, 28], np.float32)
BG_EDGE = np.array([18, 1, 7], np.float32)


def smooth(x, a, b):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


def ease_out(u):
    return 1 - (1 - u) ** 3


def background():
    k = np.clip(DIST / 1150.0, 0, 1)[..., None] ** 1.4
    return BG_CORE * (1 - k) + BG_EDGE * k


def bloom(layer, strengths):
    small = cv2.resize(layer, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    out = layer.astype(np.float32) * strengths[0]
    for sigma, gain in strengths[1:]:
        blurred = cv2.GaussianBlur(small, (0, 0), sigma)
        out += cv2.resize(blurred, (W, H), interpolation=cv2.INTER_LINEAR) * gain
    return out


def ring_layer(t):
    layer = np.zeros((H, W, 3), np.uint8)
    u = np.clip((t - 0.25) / (FLASH_PEAK - 0.25 - 0.1), 0, 1)
    e = u ** 2.3
    tilt = math.radians(17 + 73 * smooth(u, 0.18, 0.92))
    fade_in = smooth(t, 0.1, 1.5)
    fade_out = 1 - smooth(t, FLASH_PEAK - 0.35, FLASH_PEAK + 0.05)
    cam_y = 70 * (1 - smooth(u, 0.0, 0.8))
    for index, (r_frac, r0, h0, color, width, arcs, speed) in enumerate(RING_SPECS):
        r = r0 * (1 - 0.94 * e) + 6
        h = h0 * 900 * (1 - e)
        rgb = PALETTE[color]
        bgr = (rgb[2], rgb[1], rgb[0])
        core = tuple(int(c * 0.72 + 255 * 0.28) for c in bgr)
        spin = speed * t * (1 + 3.2 * e) + index
        for start, length in arcs:
            n = max(12, int(120 * length / 2))
            theta = spin + start + np.linspace(0, length, n)
            x = r * np.cos(theta)
            z = r * np.sin(theta)
            y_rot = h * math.cos(tilt) - z * math.sin(tilt)
            z_rot = h * math.sin(tilt) + z * math.cos(tilt)
            s = 1500 / (1500 + z_rot)
            px = CX + x * s
            py = CY + cam_y - y_rot * s
            pts = np.stack([px, py], 1).astype(np.int32).reshape(-1, 1, 2) * 1
            thick = max(1, int(round(width * (0.7 + 0.5 * (1 - e)))))
            scale = fade_in * fade_out
            dim = tuple(int(c * 0.55 * scale) for c in bgr)
            cv2.polylines(layer, [pts], False, dim, thick + 3, cv2.LINE_AA)
            bright = tuple(int(c * scale) for c in bgr)
            cv2.polylines(layer, [pts], False, bright, thick + 1, cv2.LINE_AA)
            hot = tuple(int(c * scale) for c in core)
            cv2.polylines(layer, [pts], False, hot, max(1, thick - 1), cv2.LINE_AA)
    return layer


def streak_layer(t):
    layer = np.zeros((H, W, 3), np.uint8)
    reach = smooth(t, 3.3, FLASH_PEAK - 0.05)
    if reach <= 0:
        return layer
    fade = 1 - smooth(t, FLASH_PEAK - 0.1, FLASH_PEAK + 0.15)
    rng = np.random.default_rng(11)
    colors = [PALETTE[k] for k in ("blue", "magenta", "orange", "violet", "cyan", "gold")]
    for i in range(110):
        angle = rng.random() * math.tau
        near = 40 + rng.random() * 160
        far = 330 + rng.random() * 1200
        c = colors[i % len(colors)]
        head = near + (far - near) * reach ** 1.4
        tail = near + (far - near) * max(0.0, reach - 0.35) ** 1.4
        a = (CX + math.cos(angle) * tail, CY + math.sin(angle) * tail)
        b = (CX + math.cos(angle) * head, CY + math.sin(angle) * head)
        k = (0.35 + 0.65 * rng.random()) * fade * reach
        col = (int(c[2] * k), int(c[1] * k), int(c[0] * k))
        cv2.line(layer, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), col, 1 + (i % 3 == 0), cv2.LINE_AA)
    return layer


def phase1(t):
    base = np.zeros((H, W, 3), np.float32)
    base += np.array([10, 4, 2], np.float32) * (1 - DIST[..., None] / 1400).clip(0, 1) * smooth(t, 0, 1.2)
    rings = ring_layer(t)
    streaks = streak_layer(t)
    lit = cv2.add(rings, streaks)
    out = base + bloom(lit, [1.0, (3, 1.0), (9, 1.3), (22, 1.6)])
    return out


def flash(t):
    rise = smooth(t, FLASH_PEAK - 0.5, FLASH_PEAK)
    core_k = rise * (1 - smooth(t, FLASH_PEAK + 0.1, FLASH_PEAK + 0.75))
    halo_k = rise * (1 - smooth(t, FLASH_PEAK + 0.3, PHASE2 - 0.05))
    if halo_k <= 0 and core_k <= 0:
        return None
    grow = 70 + 1500 * smooth(t, FLASH_PEAK - 0.5, FLASH_PEAK + 0.9)
    core = np.exp(-((DIST / (grow * 0.32)) ** 2))[..., None]
    halo = np.exp(-((DIST / (grow * 1.1)) ** 2))[..., None]
    white = np.array([255, 245, 255], np.float32)
    tint = np.array([240, 40, 165], np.float32)
    return core * white * 1.4 * core_k + halo * tint * 0.9 * halo_k


import json

_LOGO = json.load(open(os.path.join(HERE, "logo.json")))
LOGO_PX = 560
_S = LOGO_PX / _LOGO["width"]
LOGO_PX_H = _LOGO["height"] * _S
_OX = CX - _LOGO["width"] * _S / 2
_OY = CY - _LOGO["height"] * _S / 2


def _facet_masks():
    masks = []
    for pts in _LOGO["shapes"]:
        p = np.array(pts, np.float32) * _S + np.array([_OX, _OY], np.float32)
        layer = np.zeros((H, W), np.uint8)
        cv2.fillPoly(layer, [np.round(p * 16).astype(np.int32).reshape(-1, 1, 2)], 255, cv2.LINE_AA, 4)
        masks.append(layer.astype(np.float32) / 255)
    return masks


FACETS = _facet_masks()
LOGO_MASK = np.clip(sum(FACETS), 0, 1)
_bx = (XX - _OX) / _S
_by = (YY - _OY) / _S
LOGO_COLOR = np.zeros((H, W, 3), np.float32)
for _m, _fit in zip(FACETS, _LOGO["fits"]):
    rgb = [c[0] + c[1] * _bx + c[2] * _by for c in _fit]
    LOGO_COLOR += np.stack([rgb[2], rgb[1], rgb[0]], -1).clip(0, 255) * _m[..., None]
LOGO_COLOR = LOGO_COLOR / np.maximum(LOGO_MASK, 1e-3)[..., None]
_dist_in = cv2.distanceTransform((LOGO_MASK > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
_soft = cv2.GaussianBlur(LOGO_MASK, (0, 0), 3.0)
_gy, _gx = np.gradient(_soft)
_n = np.sqrt(_gx ** 2 + _gy ** 2) + 1e-6
NX, NY = -_gx / _n, -_gy / _n
RIM = np.exp(-_dist_in / 3.5) * LOGO_MASK
LOGO_COORD = ((XX - CX) * 0.62 - (YY - CY) * 0.78) / 330.0
_HALO_SRC = cv2.resize(LOGO_MASK, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
HALO_A = cv2.resize(cv2.GaussianBlur(_HALO_SRC, (0, 0), 10), (W, H))
HALO_B = cv2.resize(cv2.GaussianBlur(_HALO_SRC, (0, 0), 34), (W, H))


def build_background():
<<<<<<< HEAD
    src = cv2.imread(os.path.join(HERE, _LOGO["src"]))
=======
    src = cv2.imread(_LOGO["src"])
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    gray_mask = (src.max(2) > 150).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(gray_mask)
    keep = np.zeros_like(gray_mask)
    for i in range(1, count):
        if stats[i][4] > 500:
            keep[labels == i] = 1
    region = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45)))
    clean = cv2.inpaint(src, region * 255, 9, cv2.INPAINT_TELEA)
    soft = cv2.GaussianBlur(clean, (0, 0), 6)
    feather = cv2.GaussianBlur(region.astype(np.float32), (0, 0), 5)[..., None]
    clean = (clean * (1 - feather) + soft * feather).astype(np.uint8)
    clean = cv2.fastNlMeansDenoisingColored(clean, None, 3, 3, 5, 15)
    matrix = np.array([[_S, 0, _OX - _LOGO["x0"] * _S], [0, _S, _OY - _LOGO["y0"] * _S]], np.float32)
    inv = cv2.invertAffineTransform(matrix)
    map_x = inv[0, 0] * XX + inv[0, 1] * YY + inv[0, 2]
    map_y = inv[1, 0] * XX + inv[1, 1] * YY + inv[1, 2]
    wide = cv2.remap(clean, map_x.astype(np.float32), map_y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    return wide.astype(np.float32)


BG_FINAL = build_background()
_shadow_src = np.roll(np.roll(LOGO_MASK, 15, axis=0), 8, axis=1)
SHADOW = np.clip(cv2.GaussianBlur(_shadow_src, (0, 0), 11) * 1.25, 0, 1)
BG_COORD = ((XX - CX) * 0.62 - (YY - CY) * 0.78) / 900.0

ANG = np.arctan2(YY - CY, XX - CX)
RAD = DIST

BEAMS = [
    (-38, 0.30, 1.9, 0.07, "violet", 1100),
    (-4, 0.55, 1.5, 0.012, "violet", 1300),
    (90, 1.25, 2.4, 0.30, "violet", 700),
    (-58, 1.70, 2.6, 0.09, "blue", 1100),
    (-20, 1.95, 2.8, 0.05, "magenta", 1200),
    (212, 2.45, 3.3, 0.016, "blue", 1400),
    (148, 2.60, 3.45, 0.016, "violet", 1400),
    (-142, 2.75, 3.6, 0.02, "magenta", 1300),
]
TONES = {
    "violet": np.array([240, 25, 160], np.float32),
    "blue": np.array([235, 55, 105], np.float32),
    "magenta": np.array([235, 40, 200], np.float32),
}


def beam_field(t2):
    hw, hh = W // 2, H // 2
    ang = ANG[::2, ::2]
    rad = RAD[::2, ::2]
    acc = np.zeros((hh, hw, 3), np.float32)
    for deg, t0, t1, half, tone, reach in BEAMS:
        env = smooth(t2, t0, t0 + 0.35) * (1 - smooth(t2, t1 - 0.5, t1))
        if env <= 0:
            continue
        sweep = math.radians(deg + 9 * (t2 - t0))
        d = np.angle(np.exp(1j * (ang - sweep)))
        edge = 0.012 + half * 0.1
        wedge = smooth(d + half, 0, edge * 3) * (1 - smooth(d - half, 0, edge * 3 + half * 0.8))
        fall = np.exp(-np.clip(rad - 150, 0, None) / reach) * smooth(rad, 120, 260)
        acc += (wedge * fall * env * (0.9 + 0.5 * half * 3))[..., None] * TONES[tone]
    return cv2.resize(acc, (W, H), interpolation=cv2.INTER_LINEAR)


def beam_light_on_logo(t2):
    lit = np.zeros((H, W), np.float32)
    for deg, t0, t1, half, tone, reach in BEAMS:
        env = smooth(t2, t0, t0 + 0.35) * (1 - smooth(t2, t1 - 0.5, t1))
        if env <= 0:
            continue
        a = math.radians(deg + 9 * (t2 - t0))
        lx, ly = -math.cos(a), -math.sin(a)
        facing = np.clip(NX * lx + NY * ly, 0, 1) ** 1.2
        lit += facing * env * (0.5 + 3 * half)
    return lit


def phase2(t2):
    out = np.zeros((H, W, 3), np.float32)
    out += beam_field(t2) * 0.85
    base = np.array([26, 14, 14], np.float32)
    sheen = 1 + 0.5 * np.clip(LOGO_COORD, -1, 1)[..., None]
    body = base * sheen
    rim_k = smooth(t2, 0.1, 0.9)
    rim_col = np.array([245, 90, 175], np.float32)
    lit = beam_light_on_logo(t2)
    body = body + (RIM * rim_k * 0.35 + RIM * np.clip(lit, 0, 2) * 0.9)[..., None] * rim_col
    ignite = np.zeros((H, W), np.float32)
    for i, m in enumerate(FACETS):
        order = [0, 1, 2][i]
        ignite += m * smooth(t2, 1.7 + 0.32 * order, 2.5 + 0.32 * order)
    sweep_pos = -1.3 + 2.8 * smooth(t2, 2.3, 3.7)
    band = np.exp(-((LOGO_COORD - sweep_pos) / 0.17) ** 2)
    hot = np.clip(ignite * 0.55 + band * 1.1 * smooth(t2, 2.2, 2.6) * (1 - smooth(t2, 3.6, 3.95)), 0, 1.4)
    whitehot = (0.85 * np.array([255, 240, 250], np.float32) * hot[..., None]) * LOGO_MASK[..., None]
    whiteness = smooth(t2, 2.6, 3.4) * (1 - smooth(t2, 3.5, 4.5))
    color_k = smooth(t2, 3.3, 4.5)
    face = body * (1 - ignite[..., None] * 0.7)
    face = face + whitehot * (0.55 + 0.45 * whiteness)
    face = face * (1 - color_k) + (LOGO_COLOR * (1 + 0.18 * band[..., None] * (1 - smooth(t2, 3.9, 4.6)))) * color_k
    glow_k = (0.20 * smooth(t2, 1.9, 3.2)) * (1 - 0.55 * smooth(t2, 3.6, 4.8))
    glow = (HALO_A[..., None] * np.array([240, 50, 165], np.float32) * 0.5 + HALO_B[..., None] * np.array([225, 25, 140], np.float32) * 0.55) * glow_k
    out = out + glow
    bg_pos = -1.2 + 2.6 * smooth(t2, 3.0, 4.9)
    bg_k = smooth(bg_pos - BG_COORD, 0.0, 0.7)[..., None] * smooth(t2, 3.0, 3.4)
    shade = 1 - 0.62 * SHADOW[..., None] * (1 - LOGO_MASK[..., None])
    bg_img = BG_FINAL * shade
    out = out * (1 - bg_k) + (out * 0.35 + bg_img) * bg_k
    m = LOGO_MASK[..., None]
    out = out * (1 - m) + face * m
    return out * smooth(t2, 0.0, 0.25)


def frame(t):
    if t < PHASE2:
        out = phase1(t) * (1 - smooth(t, PHASE2 - 0.45, PHASE2 - 0.05))
        f = flash(t)
        if f is not None:
            out = out + f
    else:
        out = phase2(t - PHASE2)
    out = out + NOISE
    return np.clip(out, 0, 255).astype(np.uint8)


def encode_chunk(args):
    index, start, count = args
    final = os.path.join(HERE, "chunks", f"c{index:03d}.mp4")
    temp = final.replace(".mp4", ".tmp.mp4")
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "15",
        "-g", "60", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", temp,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(start, start + count):
        proc.stdin.write(frame(i / FPS).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.replace(temp, final)
    return index


def stills(times):
    os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
    for t in times:
        cv2.imwrite(os.path.join(HERE, "stills", f"t{t:05.2f}.jpg"), cv2.resize(frame(t), (960, 540)), [cv2.IMWRITE_JPEG_QUALITY, 92])


def full(out_path):
    os.makedirs(os.path.join(HERE, "chunks"), exist_ok=True)
    total = int(round(TOTAL * FPS))
    size = 54
    jobs = [(i, i * size, min(size, total - i * size)) for i in range((total + size - 1) // size)]
    with Pool(2) as pool:
        pool.map(encode_chunk, jobs, chunksize=1)
    listing = os.path.join(HERE, "chunks", "list.txt")
    with open(listing, "w") as handle:
        for index, _, _ in jobs:
            handle.write(f"file 'c{index:03d}.mp4'\n")
    temp = out_path + ".tmp.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", "-movflags", "+faststart", temp])
    os.replace(temp, out_path)


if __name__ == "__main__":
    if sys.argv[1] == "stills":
        stills([float(x) for x in sys.argv[2:]])
    else:
        full(sys.argv[2])
