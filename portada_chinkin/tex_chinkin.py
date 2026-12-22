"""Textura Chinkin (Platinum #3776 Celluloid Chinkin): celuloide azul marino jaspeado con enredaderas de
plata grabada (tallos con espirales y hojitas en forma de coma). Teja sin costura en ambos sentidos:
ancho = vuelta del cuerpo (43.7 mm, Ø13.9), alto = 88 mm.  Salidas: color (2048x4096) y ORM (1024x2048)."""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]
rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 7)
CU, CV = 43.7, 88.0
SS = 2                                   # sobremuestreo para orillas limpias
W, H = 2048 * SS, 4096 * SS
PXU, PXV = W / CU, H / CV                # px por mm (casi iguales: 93.7 / 93.1)

def ruido(nx, ny, oct=5, p=0.55):
    """fbm periódico: suma de rejillas aleatorias interpoladas (periódicas)."""
    acc = np.zeros((H // 8, W // 8), np.float32); amp = 1.0; tot = 0
    for o in range(oct):
        gx, gy = nx * 2 ** o, ny * 2 ** o
        g = rng.random((gy, gx)).astype(np.float32)
        g = np.concatenate([g, g[:1]], 0); g = np.concatenate([g, g[:, :1]], 1)
        im = Image.fromarray(g).resize((W // 8, H // 8), Image.BICUBIC)
        acc += amp * np.asarray(im); tot += amp; amp *= p
    return acc / tot

# --- celuloide: azul marino con jaspe (vetas más claras y fondo casi negro-azul)
n1 = ruido(3, 6); n2 = ruido(6, 12, 4, 0.6)
v = np.clip((n1 - 0.5) * 2.4 + 0.5, 0, 1)
veta = np.clip(1 - np.abs(n2 - 0.5) * 9, 0, 1) ** 2            # filamentos claros del jaspe
osc = np.array([6, 12, 46], np.float32); med = np.array([20, 38, 98], np.float32); cla = np.array([52, 78, 138], np.float32)
col = osc + (med - osc) * v[..., None]
col = col + (cla - col) * (0.55 * veta * v)[..., None]
base = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)

# --- enredaderas en una máscara (blanco = plata)
mask = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mask)

def poly(pts, ancho):
    for dx in (-W, 0, W):
        for dy in (-H, 0, H):
            q = [(x * PXU + dx, y * PXV + dy) for x, y in pts]
            if max(p[0] for p in q) < -50 or min(p[0] for p in q) > W + 50 or max(p[1] for p in q) < -50 or min(p[1] for p in q) > H + 50: continue
            if ancho is None: d.polygon(q, fill=255)
            else: d.line(q, fill=255, width=max(1, int(ancho * PXU)), joint='curve')

def hoja(x, y, ang, L, A):
    """coma: punta aguda hacia ang, cuerpo redondo cerca del tallo, curvada."""
    pts = []; cv = rng.choice([-1, 1]) * rng.uniform(0.5, 1.1)
    for k in range(13):
        t = k / 12; w = A * math.sin(math.pi * t ** 1.5) ** 0.8
        a = ang + cv * t
        cx, cy = x + math.cos(a) * L * t, y + math.sin(a) * L * t
        pts.append((cx + math.cos(a + math.pi / 2) * w, cy + math.sin(a + math.pi / 2) * w))
    for k in range(12, -1, -1):
        t = k / 12; w = A * math.sin(math.pi * t ** 1.5) ** 0.8
        a = ang + cv * t
        cx, cy = x + math.cos(a) * L * t, y + math.sin(a) * L * t
        pts.append((cx - math.cos(a + math.pi / 2) * w * 0.55, cy - math.sin(a + math.pi / 2) * w * 0.55))
    poly(pts, None)

def tallo(x, y, ang, largo, nivel):
    pts = [(x, y)]; curv = rng.uniform(-0.12, 0.12); lado = 1
    paso = 0.35 * K; sig_hoja = rng.uniform(1.0, 2.0)
    for k in range(int(largo / paso)):
        ang += curv + rng.normal(0, 0.05)
        if rng.random() < 0.04: curv = -curv
        x += math.cos(ang) * paso; y += math.sin(ang) * paso; pts.append((x, y))
        sig_hoja -= paso
        if sig_hoja <= 0:
            lado = -lado; sig_hoja = rng.uniform(0.9, 1.7) * K
            hoja(x, y, ang + lado * rng.uniform(0.7, 1.3), rng.uniform(1.3, 2.3) * K, rng.uniform(0.38, 0.6) * K)
        if nivel < 1 and rng.random() < 0.02:
            tallo(x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.1), largo * rng.uniform(0.3, 0.5), nivel + 1)
    # remate en espiral (no todos)
    if rng.random() > 0.45: poly(pts, (0.15 if nivel == 0 else 0.12) * K); return
    r0 = rng.uniform(0.6, 1.3) * K; s = rng.choice([-1, 1])
    for k in range(34):
        ang += s * 0.30; r = r0 * (1 - k / 38)
        x += math.cos(ang) * r * 0.3; y += math.sin(ang) * r * 0.3; pts.append((x, y))
    poly(pts, (0.15 if nivel == 0 else 0.12) * K)

K = 1.15
CEL = 6.0 * K
for gy in range(int(CV / CEL)):
    for gx in range(int(CU / CEL * 1.0)):
        a0 = rng.choice([1, -1]) * math.pi / 2 + rng.normal(0, 0.6)      # mayormente a lo largo de la pluma
        tallo((gx + rng.random()) * CU / int(CU / CEL), (gy + rng.random()) * CV / int(CV / CEL), a0, rng.uniform(8, 12) * K, 0)
for i in range(int(CU * CV / 70 / K / K)):          # hojitas sueltas entre las ramas, como en la pieza
    hoja(rng.uniform(0, CU), rng.uniform(0, CV), rng.uniform(0, 2 * math.pi), rng.uniform(0.9, 1.6) * K, rng.uniform(0.3, 0.45) * K)

m = np.asarray(mask.filter(ImageFilter.GaussianBlur(0.8 * SS))).astype(np.float32) / 255
# plata grabada: gris claro con variación y una orilla más oscura (corte del grabado)
var = np.asarray(Image.fromarray((ruido(12, 24, 3) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
plata = (178 + 55 * var)[..., None] * np.array([0.96, 1.0, 1.07])[None, None]
orilla = np.clip(m * (1 - m) * 4, 0, 1)
B = np.asarray(base).astype(np.float32)
B = B * (1 - 0.35 * orilla[..., None])
C = B * (1 - m[..., None]) + plata * m[..., None]
Image.fromarray(np.clip(C, 0, 255).astype(np.uint8)).resize((2048, 4096), Image.LANCZOS).save(OUT + '/chinkin_color.jpg', quality=88, optimize=True)
# ORM (glTF): R oclusión=1, G aspereza (resina 0.28 bajo laca / plata 0.32), B metal
mm = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((1024, 2048), Image.LANCZOS)).astype(np.float32) / 255
orm = np.stack([np.full_like(mm, 255), (0.30 + 0.14 * mm) * 255, mm * 255], -1)
Image.fromarray(orm.astype(np.uint8)).save(OUT + '/chinkin_orm.jpg', quality=90)
print('TEX_OK')
