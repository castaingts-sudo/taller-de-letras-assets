"""Texturas del plumín 14K rodiado (grabado #3776 / P / 14K / B, corazón calado) y de la banda del capuchón."""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]
F = lambda s: ImageFont.truetype('/System/Library/Fonts/HelveticaNeue.ttc', s)
# ---------------- plumín: x = longitud de arco (-4.8..4.8 mm), y = u (0 punta .. 27 mm)
PX = 64; SW, SL = 9.6, 30.0
W, H = int(SW * PX), int(SL * PX)
SS = 2
im = Image.new('RGBA', (W * SS, H * SS), (206, 209, 213, 255)); d = ImageDraw.Draw(im)
P = lambda x, y: ((x + SW / 2) * PX * SS, y * PX * SS)
gris = (92, 95, 102, 255)
def mitad(u):   # media anchura (arco) del plumín en u — igual que en el modelo
    tab = [(0, 0.25), (1.5, 0.8), (4, 1.6), (8, 2.6), (12, 3.4), (15, 3.9), (18, 4.3), (21, 4.55), (30, 4.55)]
    for (a, wa), (b, wb) in zip(tab, tab[1:]):
        if a <= u <= b: return wa + (wb - wa) * (u - a) / (b - a)
    return tab[-1][1]
# líneas grabadas paralelas a la orilla (como el #3776)
for lado in (-1, 1):
    pts = [P(lado * (mitad(u) - 0.42), u) for u in np.linspace(3.8, 20.4, 60)]
    d.line(pts, fill=gris, width=int(0.07 * PX * SS))
    pts = [P(lado * (mitad(u) - 0.62), u) for u in np.linspace(5.0, 20.4, 60)]
    d.line(pts, fill=gris, width=int(0.05 * PX * SS))
# ranura de la punta al corazón
d.line([P(0, 0), P(0, 6.65)], fill=(40, 40, 44, 255), width=int(0.07 * PX * SS))
# corazón calado (alfa 0)
def corazon(cx, cy, s):
    pts = []
    for t in np.linspace(0, 2 * math.pi, 120):
        x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append(P(cx + x * s / 32, cy + y * s / 32))
    return pts
d.polygon(corazon(0, 7.2, 1.25), fill=(0, 0, 0, 0))
# textos grabados
def texto(s, u, tam, arco=0.0):
    f = F(int(tam * PX * SS)); bb = d.textbbox((0, 0), s, font=f); w = bb[2] - bb[0]
    if not arco:
        d.text((P(0, u)[0] - w / 2, P(0, u)[1] - (bb[3] - bb[1]) / 2 - bb[1]), s, font=f, fill=gris); return
    # en arco: letra por letra
    ws = [d.textbbox((0, 0), c, font=f)[2] for c in s]; tot = sum(ws); x0 = -tot / 2
    for c, wc in zip(s, ws):
        xc = (x0 + wc / 2) / (PX * SS); a = xc / arco
        L = Image.new('RGBA', (int(wc * 2), int(tam * PX * SS * 2)), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
        dl.text((wc / 2, tam * PX * SS * 0.25), c, font=f, fill=gris)
        L = L.rotate(-math.degrees(a), resample=Image.BICUBIC, center=(wc, tam * PX * SS))
        cx, cy = P(arco * math.sin(a), u - arco * (1 - math.cos(a)))
        im.alpha_composite(L, (int(cx - wc), int(cy - tam * PX * SS)))
        x0 += wc
texto('#3776', 10.6, 0.95, arco=4.6)
# logo P en un círculo
cx, cy = P(0, 13.0); r = 0.72 * PX * SS
d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=gris, width=int(0.08 * PX * SS))
texto('P', 13.0, 1.0)
texto('14K', 15.0, 0.8); texto('B', 16.5, 0.72)
im = im.resize((W, H), Image.LANCZOS)
im.save(OUT + '/plumin_rodio.png', optimize=True)
# ---------------- banda del capuchón: vuelta 49.3 mm x 7.4 mm
PXB = 44; BW, BH = 49.3, 5.6
b = Image.new('RGB', (int(BW * PXB) * SS, int(BH * PXB) * SS), (200, 203, 207)); db = ImageDraw.Draw(b)
for y in (0.55, BH - 0.55):
    db.line([(0, y * PXB * SS), (BW * PXB * SS, y * PXB * SS)], fill=(110, 113, 120), width=int(0.08 * PXB * SS))
f = F(int(1.25 * PXB * SS))
x = 2.0 * PXB * SS
for s in ('PLATINUM', '#3776', 'CELLULOID CHINKIN', 'JAPAN'):
    bb = db.textbbox((0, 0), s, font=f)
    db.text((x, (BH / 2) * PXB * SS - (bb[3] - bb[1]) / 2 - bb[1]), s, font=f, fill=(118, 121, 128))
    x += (bb[2] - bb[0]) + 6.5 * PXB * SS
b = b.resize((int(BW * PXB), int(BH * PXB)), Image.LANCZOS)
b.save(OUT + '/banda.jpg', quality=90)
print('PIEZAS_OK', im.size, b.size)
