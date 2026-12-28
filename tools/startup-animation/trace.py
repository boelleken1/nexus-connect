<<<<<<< HEAD
import os
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
import json
import cv2
import numpy as np

<<<<<<< HEAD
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo-source.jpg")
=======
SRC = "/mnt/user-data/attachments/9f5400b3-a96e-5746-b090-9c68f21ae1a2/7c2ade12-image.jpg"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
UP = 8

img = cv2.imread(SRC)
rgb = img[..., ::-1].astype(np.float32)
mx = rgb.max(2)
hard = (mx > 150).astype(np.uint8)
count, labels, stats, _ = cv2.connectedComponentsWithStats(hard)
keep = np.zeros_like(hard)
for i in range(1, count):
    if stats[i][4] > 500:
        keep[labels == i] = 1
region = cv2.dilate(keep, np.ones((7, 7), np.uint8))
alpha = np.clip((mx - 105.0) / 60.0, 0, 1) * region
x, y, w, h = cv2.boundingRect((alpha > 0.02).astype(np.uint8))
pad = 4
x0, y0, x1, y1 = x - pad, y - pad, x + w + pad, y + h + pad
a = alpha[y0:y1, x0:x1]
c = rgb[y0:y1, x0:x1]
big = cv2.resize(a, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
mask = (big > 0.5).astype(np.uint8)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
shapes = []
for contour in contours:
    if cv2.contourArea(contour) < 400 * UP * UP:
        continue
    approx = cv2.approxPolyDP(contour, 0.012 * cv2.arcLength(contour, True), True)
    pts = (approx.reshape(-1, 2).astype(np.float32) + 0.5) / UP - 0.5
    shapes.append(pts)
shapes.sort(key=lambda p: p[:, 0].mean())

recon = np.zeros(a.shape, np.float32)
fits = []
for pts in shapes:
    layer = np.zeros(a.shape, np.uint8)
    cv2.fillPoly(layer, [np.round(pts * 16).astype(np.int32).reshape(-1, 1, 2)], 255, cv2.LINE_AA, 4)
    cover = layer.astype(np.float32) / 255
    recon = np.maximum(recon, cover)
    inner = cv2.erode((cover > 0.99).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    ys, xs = np.nonzero(inner)
    design = np.stack([np.ones_like(xs), xs, ys], 1).astype(np.float64)
    coef = []
    for ch in range(3):
        sol, *_ = np.linalg.lstsq(design, c[ys, xs, ch].astype(np.float64), rcond=None)
        coef.append(sol.tolist())
    fits.append(coef)

inter = np.minimum(recon, a).sum()
union = np.maximum(recon, a).sum()
print("shapes", len(shapes), [len(p) for p in shapes], "iou", round(float(inter / union), 4), "size", a.shape[1], a.shape[0])
for pts in shapes:
    print(np.round(pts, 1).tolist())
print("fits", [[[round(v, 3) for v in ch] for ch in f] for f in fits])
<<<<<<< HEAD
json.dump({"x0": int(x0), "y0": int(y0), "src": "logo-source.jpg", "width": a.shape[1], "height": a.shape[0], "shapes": [p.tolist() for p in shapes], "fits": fits}, open("logo.json", "w"))
=======
json.dump({"x0": int(x0), "y0": int(y0), "src": SRC, "width": a.shape[1], "height": a.shape[0], "shapes": [p.tolist() for p in shapes], "fits": fits}, open("logo.json", "w"))
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
