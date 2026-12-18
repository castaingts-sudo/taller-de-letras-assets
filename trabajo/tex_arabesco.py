"""Resina con arabescos metálicos (p. ej. Platinum #3776 Chinkin: azul con enredaderas plateadas).
Uso: tex_arabesco.py salida.webp '#fondo' '#linea' [semilla]
La textura cubre la vuelta (U, ~44 mm) x 188.5 mm (V) como las demás del proyecto."""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out, fondo, linea = sys.argv[1], sys.argv[2], sys.argv[3]
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
DENS = float(sys.argv[5]) if len(sys.argv) > 5 else 60.0   # mm² por tallo (más = menos líneas)
ANCHO = float(sys.argv[6]) if len(sys.argv) > 6 else 0.36  # mm
rng = np.random.default_rng(seed)
PX = 20                      # px por mm al dibujar
CU, CV = 44.0, 188.5
W, H = int(CU * PX), int(CV * PX)
hx = lambda h: tuple(int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))

# fondo con nubes suaves
base = np.array(hx(fondo), np.float32)
n = rng.random((H // 160 + 2, W // 160 + 2)).astype(np.float32)
nub = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
img = np.clip(base[None, None] * (0.8 + 0.4 * nub[..., None]), 0, 255).astype(np.uint8)
im = Image.fromarray(img)
dr = ImageDraw.Draw(im)
col = hx(linea)
lw = max(2, int(ANCHO * PX))

def tallo(x, y, ang, largo, nivel):
    pts = [(x, y)]
    curv = rng.uniform(-0.09, 0.09)
    for k in range(int(largo / 0.5)):
        ang += curv + rng.normal(0, 0.03)
        x += math.cos(ang) * 0.5; y += math.sin(ang) * 0.5
        pts.append((x, y))
        if nivel < 2 and rng.random() < 0.05:
            tallo(x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.2), largo * 0.45, nivel + 1)
    # remate en espiral
    r0 = rng.uniform(1.2, 2.4); s = rng.choice([-1, 1])
    for k in range(30):
        ang += s * 0.32; r = r0 * (1 - k / 34)
        x += math.cos(ang) * r * 0.32; y += math.sin(ang) * r * 0.32
        pts.append((x, y))
    for dx in (-CU, 0, CU):
        dr.line([((px + dx) * PX, py * PX) for px, py in pts], fill=col, width=lw if nivel == 0 else max(2, lw - 2), joint='curve')

for i in range(int(CV * CU / DENS)):
    tallo(rng.uniform(0, CU), rng.uniform(-5, CV), rng.uniform(0, 2 * math.pi), rng.uniform(10, 18), 0)

im = im.filter(ImageFilter.GaussianBlur(0.6)).resize((1024, 2048), Image.LANCZOS)
im.save(out, quality=90)
print('TEX_OK', out)
