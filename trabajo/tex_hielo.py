"""Textura de placas (resina en bloques tipo Taroko): uso tex_hielo.py salida.webp '#hex:peso,#hex:peso,...' [placa_mm] [semilla]"""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
out, pal = sys.argv[1], sys.argv[2]
mm = float(sys.argv[3]) if len(sys.argv) > 3 else 3.7
rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 11)
cols = []; pes = []
for t in pal.split(','):
    h, w = t.split(':'); h = h.lstrip('#'); cols.append([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); pes.append(float(w))
cols = np.array(cols); pes = np.array(pes) / sum(pes)
W, H = 1024, 2048; Umm, Vmm = 37.7, 188.5
n = int(Umm * Vmm / mm ** 2)
pts = np.c_[rng.random(n) * Umm, rng.random(n) * Vmm]
P = np.vstack([pts, pts + [Umm, 0], pts - [Umm, 0]]); idx = np.r_[np.arange(n), np.arange(n), np.arange(n)]
yy, xx = np.mgrid[0:H, 0:W]; X = xx / W * Umm; Y = yy / H * Vmm
def campo(sig, amp):
    g = gaussian_filter(rng.standard_normal((H // 8, W // 8)), sig, mode='wrap')
    g = np.asarray(Image.fromarray(((g - g.min()) / np.ptp(g) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.
    return (g - 0.5) * 2 * amp
X = (X + campo(4, mm * 0.45)) % Umm; Y = Y + campo(4, mm * 0.45)
d, k = cKDTree(P).query(np.c_[X.ravel(), Y.ravel()], k=2)
d1 = d[:, 0].reshape(H, W); d2 = d[:, 1].reshape(H, W); cell = idx[k[:, 0]].reshape(H, W)
# color por placa; placas vecinas tienden a agruparse (ruido grande decide la familia de color)
big = gaussian_filter(rng.standard_normal((48, 12)), 1.2, mode='wrap'); big = (big - big.min()) / np.ptp(big)
cx = (pts[:, 0] / Umm * 12).astype(int) % 12; cy = np.clip((pts[:, 1] / Vmm * 48).astype(int), 0, 47)
u = np.clip(0.55 * rng.random(n) + 0.45 * big[cy, cx], 0, 0.9999)
cum = np.cumsum(pes); ci = np.searchsorted(cum, u)
cell2 = idx[k[:, 1]].reshape(H, W)
var = 0.9 + 0.2 * rng.random(n)
c1 = cols[ci][cell] * var[cell][..., None]; c2 = cols[ci][cell2] * var[cell2][..., None]
t = np.clip((d2 - d1) / (mm * 0.35), 0, 1)[..., None]; t = 0.5 + 0.5 * (t * t * (3 - 2 * t))
img = c1 * t + c2 * (1 - t)
edge = np.clip((d2 - d1) / 0.25, 0, 1)[..., None]
img = img * (0.9 + 0.1 * edge)
img = gaussian_filter(img, (2.2, 2.2, 0))
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(out, quality=92)
print('TEX_OK', out)
