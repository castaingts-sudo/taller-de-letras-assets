"""Resina marmoleada con paleta a mano: tex_marmol.py salida.webp '#hex:peso,...' [escala] [semilla]"""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
out, pal = sys.argv[1], sys.argv[2]
esc = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 3)
cols, pes = [], []
for t in pal.split(','):
    h, w = t.split(':'); h = h.lstrip('#'); cols.append([int(h[i:i+2], 16)/255 for i in (0, 2, 4)]); pes.append(float(w))
cols = np.array(cols); pes = np.array(pes)/sum(pes)
W, H = 512, 1024
def ruido(s):
    g = gaussian_filter(rng.standard_normal((H, W)), (s*2.0*esc, s*esc), mode='wrap'); return (g-g.mean())/g.std()
yy, xx = np.mgrid[0:H, 0:W].astype(float)
f = ruido(10)
for k in range(3):   # deformación de dominio: vetas que se doblan como resina mezclada
    dx, dy = ruido(18)*22*esc, ruido(18)*44*esc
    f = map_coordinates(f, [(yy+dy) % H, (xx+dx) % W], order=1, mode='wrap')
f += 0.35*ruido(4)
r = np.argsort(np.argsort(f.ravel())).reshape(H, W)/f.size     # rango 0..1 → reparto por pesos
cum = np.cumsum(pes); img = np.zeros((H, W, 3))
lo = 0.0
for i, c in enumerate(cols):
    hi = cum[i]; m = 1/(1+np.exp(-(r-lo)/0.012)) - 1/(1+np.exp(-(r-hi)/0.012)) if i < len(cols)-1 else 1/(1+np.exp(-(r-lo)/0.012))
    if i == 0: m = 1 - 1/(1+np.exp(-(r-hi)/0.012))
    img += m[..., None]*c; lo = hi
img *= (0.93+0.07*ruido(2)[..., None].clip(-2, 2)/2)
img = gaussian_filter(img, (0.8, 0.8, 0))
Image.fromarray((np.clip(img, 0, 1)*255).astype(np.uint8)).resize((1024, 2048), Image.BICUBIC).save(out, quality=92)
print('TEX_OK', out)
