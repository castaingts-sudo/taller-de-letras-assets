"""Laca con maki-e de lunas doradas y hojas (Laban Golden Age Urushi).
Uso: tex_makie.py fondo.webp salida.webp [semilla]
fondo = textura de laca ya hecha (p. ej. tex_marmol negro/rojo); encima pone discos de oro con grieta,
hojas naranja/rojas y ramitas doradas. Cubre la vuelta (~44 mm) x 188.5 mm como las demás."""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

fondo, out = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(int(sys.argv[3]) if len(sys.argv) > 3 else 5)
PX = 16; CU, CV = 44.0, 188.5
W, H = int(CU * PX), int(CV * PX)
im = Image.open(fondo).convert('RGB').resize((W, H), Image.BICUBIC)
cap = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(cap)

def envolver(fn, x, *a):
    for dx in (-CU, 0, CU):
        fn(x + dx, *a)

def hoja(x, y, L, ang, col):
    pts = []
    for k in range(21):
        t = k / 20; w = math.sin(math.pi * t) * L * 0.32
        pts.append((t * L, w))
    pts += [(t * L, -w) for t, w in [(1 - k / 20, math.sin(math.pi * (1 - k / 20)) * L * 0.32) for k in range(21)]]
    ca, sa = math.cos(ang), math.sin(ang)
    dr.polygon([((x + px * ca - py * sa) * PX, (y + px * sa + py * ca) * PX) for px, py in pts], fill=col)

def luna(x, y, r):
    g = rng.uniform(0.85, 1.0)
    dr.ellipse([(x - r) * PX, (y - r) * PX, (x + r) * PX, (y + r) * PX], fill=(int(232 * g), int(168 * g), int(52 * g), 255))

for i in range(int(CV / 2.6)):            # hojas de otoño
    x, y = rng.uniform(0, CU), rng.uniform(0, CV)
    col = [(196, 70, 30, 235), (150, 40, 28, 230), (214, 110, 40, 235)][rng.integers(3)]
    envolver(hoja, x, y, rng.uniform(10, 18), rng.uniform(0, 2 * math.pi), col)
for i in range(int(CV / 17)):           # lunas doradas
    x, y = rng.uniform(0, CU), rng.uniform(4, CV - 4)
    envolver(luna, x, y, rng.uniform(5.0, 7.5))
for i in range(int(CV / 12)):           # ramitas
    x, y = rng.uniform(0, CU), rng.uniform(0, CV); a = rng.uniform(0, 2 * math.pi); L = rng.uniform(6, 14)
    for dx in (-CU, 0, CU):
        dr.line([((x + dx) * PX, y * PX), ((x + dx + L * math.cos(a)) * PX, (y + L * math.sin(a)) * PX)],
                fill=(205, 150, 60, 220), width=max(1, int(0.25 * PX)))

# grieta / textura de pan de oro dentro de lo dibujado
a = np.asarray(cap).astype(np.float32)
n = rng.random((H // 6 + 1, W // 6 + 1)).astype(np.float32)
n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.NEAREST), np.float32) / 255
a[..., :3] *= (0.8 + 0.35 * n[..., None])
cap = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
im.paste(cap, (0, 0), cap)
im.resize((1024, 2048), Image.LANCZOS).save(out, quality=90)
print('TEX_OK', out)
