"""Todas las etiquetas y cajas (19-dic), redibujadas en vector a 2048 px o más. Salida: tintas_v2/tex3/<nombre>.png (+ _oro.png)"""
import math, random, os, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import etiquetas_lib as L
from etiquetas_lib import F, texto_ancho, ruido_papel, moteado, guardar, logo_p, curva, espiral, orla_nouveau, BOD, CPP, TNR, AVN, AVC, MIN, GOT, DID
O = L.O; os.makedirs(O, exist_ok=True)
BL = (246, 240, 236)

# ---------- Mixable y Chou Kuro: los de la prueba aprobada ----------
L.etiqueta_oval('mixable', 'MIXABLE INK', 'COLOR INK 60cc', 'MADE IN JAPAN', BOD, cond=0.66, alto_t=0.25)
L.etiqueta_choukuro()

def oval_oro(n, fondo, oro, arriba, titulo, abajo, font=CPP, alto_t=0.2, cond=None, extra=None):
    """óvalo de color con lámina dorada (Carbon, Pigment)"""
    W, H = 4400, 2540
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); om = Image.new('L', (W, H), 0)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse((4, 4, W - 4, H - 4), fill=255)
    img.paste(ruido_papel(W, H, fondo, amp=4, seed=7), (0, 0), m)
    for tgt, k in ((img, (*oro, 255)), (om, 255)):
        dd = ImageDraw.Draw(tgt)
        dd.ellipse((W * 0.025, H * 0.045, W * 0.975, H * 0.955), outline=k, width=int(H * 0.016))
        dd.ellipse((W * 0.045, H * 0.08, W * 0.955, H * 0.92), outline=k, width=int(H * 0.006))
        dd.text((W * 0.5, H * 0.24), arriba, font=F(CPP, H * 0.07, 1), fill=k, anchor='mm')
        if cond: texto_ancho(tgt, (W * 0.5, H * 0.48), titulo, F(font, H * alto_t * 1.3, 1), k, ancho=W * cond, alto=H * alto_t)
        else: dd.text((W * 0.5, H * 0.48), titulo, font=F(font, H * alto_t, 1), fill=k, anchor='mm')
        if extra: dd.text((W * 0.5, H * 0.63), extra, font=F(MIN, H * 0.06, 1), fill=k, anchor='mm')
        dd.text((W * 0.5, H * 0.76), abajo, font=F(CPP, H * 0.075, 1), fill=k, anchor='mm')
    guardar(img, om, n)
oval_oro('carbon', (14, 13, 12), (205, 168, 92), 'PLATINUM', 'CARBON INK', 'BLACK  60cc', font=BOD, alto_t=0.2, cond=0.66, extra='カーボンインク')
PIG = {'blue': ((32, 70, 168), 'BLUE'), 'sepia': ((96, 64, 38), 'BRUN SEPIA'), 'rose': ((190, 44, 70), 'ROSE RED')}
for k, (c, nom) in PIG.items():
    oval_oro(f'pigment_{k}', c, (226, 196, 120), 'PLATINUM', 'PIGMENT INK', f'{nom}  60cc', font=TNR, alto_t=0.17)

def tinta_crema(n, color):
    W, H = 4400, 2540
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse((4, 4, W - 4, H - 4), fill=255)
    img.paste(ruido_papel(W, H, (240, 236, 226), amp=4, seed=9), (0, 0), m); d = ImageDraw.Draw(img); K = (20, 20, 22, 255)
    d.ellipse((W * 0.025, H * 0.045, W * 0.975, H * 0.955), outline=K, width=int(H * 0.018))
    d.ellipse((W * 0.05, H * 0.085, W * 0.95, H * 0.915), outline=K, width=int(H * 0.006))
    d.text((W * 0.5, H * 0.24), 'PLATINUM', font=F(CPP, H * 0.07, 1), fill=K, anchor='mm')
    d.text((W * 0.5, H * 0.48), 'INK', font=F(TNR, H * 0.26), fill=K, anchor='mm')
    d.text((W * 0.5, H * 0.73), f'{color}  60cc', font=F(TNR, H * 0.085), fill=K, anchor='mm')
    guardar(img, None, n)
for k, c in (('black', 'BLACK'), ('blueblack', 'BLUE BLACK'), ('red', 'RED')): tinta_crema(f'tinta_{k}', c)

# ---------- Classic Ink: misma orla, paleta de cada color ----------
CLA = {'cassis': ((232, 160, 170), (196, 84, 104), (150, 42, 64), (176, 62, 84), (110, 26, 44)),
       'citrus': ((230, 222, 150), (182, 170, 60), (104, 98, 26), (168, 158, 56), (96, 90, 24)),
       'forest': ((190, 214, 170), (98, 138, 78), (44, 74, 38), (92, 126, 70), (40, 64, 34)),
       'khaki': ((222, 200, 160), (156, 124, 84), (92, 66, 40), (150, 118, 80), (80, 58, 36)),
       'lavender': ((226, 176, 224), (170, 84, 166), (104, 36, 104), (156, 74, 152), (90, 30, 90)),
       'sepia': ((214, 200, 186), (124, 108, 96), (66, 54, 46), (116, 100, 88), (60, 50, 42))}
def classic(k, nombre, tinta_rgb):
    cl, me, os_, b1, b2 = CLA[k]
    W, H = 4400, 2750
    img = moteado(W, H, me, os_, 0.3, seed=11); d = ImageDraw.Draw(img)
    d.rounded_rectangle((W * 0.06, H * 0.08, W * 0.94, H * 0.92), radius=H * 0.08, fill=(*cl, 255))
    inner = moteado(int(W * 0.84), int(H * 0.78), cl, tuple(int((a + b) / 2) for a, b in zip(cl, me)), 0.22, seed=12)
    msk = Image.new('L', inner.size, 0); ImageDraw.Draw(msk).rounded_rectangle((0, 0, inner.width - 1, inner.height - 1), radius=H * 0.07, fill=255)
    img.paste(inner, (int(W * 0.08), int(H * 0.11)), msk)
    d.rounded_rectangle((W * 0.08, H * 0.11, W * 0.92, H * 0.89), radius=H * 0.07, outline=os_, width=18)
    for sx in (W * 0.08, W * 0.92):
        for sy in (H * 0.11, H * 0.89): d.ellipse((sx - 110, sy - 110, sx + 110, sy + 110), fill=(*os_, 255))
    logo_p(d, W * 0.33, H * 0.3, H * 0.1, os_); d.text((W * 0.55, H * 0.3), 'PLATINUM', font=F(AVN, H * 0.1, 1), fill=os_, anchor='mm')
    texto_ancho(img, (W * 0.5, H * 0.63), nombre, F(TNR, H * 0.25), (*os_, 255), ancho=W * 0.72, alto=H * 0.2)
    guardar(img, None, f'classic_{k}')
    W = H = 4400
    img = moteado(W, H, b1, b2, 0.35, seed=21); d = ImageDraw.Draw(img)
    px0, py0, px1, py1 = W * 0.2, H * 0.12, W * 0.8, H * 0.86
    d.rounded_rectangle((px0, py0, px1, py1), radius=W * 0.05, fill=(*BL, 255))
    pan = moteado(int(px1 - px0 - 70), int(py1 - py0 - 70), cl, tuple(int(a * 0.92) for a in cl), 0.18, seed=22)
    m = Image.new('L', pan.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, pan.width - 1, pan.height - 1), radius=W * 0.04, fill=255)
    img.paste(pan, (int(px0 + 35), int(py0 + 35)), m)
    orla_nouveau(d, W * 0.12, H * 0.1, W * 0.88, H * 0.9, (*BL, 255), 30)
    logo_p(d, W * 0.37, H * 0.22, H * 0.05, os_); d.text((W * 0.53, H * 0.22), 'PLATINUM', font=F(AVN, H * 0.05, 1), fill=os_, anchor='mm')
    d.text((W * 0.5, H * 0.26), 'FOR FOUNTAIN PENS', font=F(AVN, H * 0.018, 1), fill=os_, anchor='mm')
    texto_ancho(img, (W * 0.5, H * 0.35), 'CLASSIC', F(TNR, H * 0.12), (*os_, 255), ancho=W * 0.42, alto=H * 0.085)
    texto_ancho(img, (W * 0.5, H * 0.45), 'INK', F(TNR, H * 0.12), (*os_, 255), ancho=W * 0.2, alto=H * 0.085)
    cx, cy = W * 0.5, H * 0.6
    d.polygon([(cx - W * 0.13, cy + H * 0.07), (cx, cy - H * 0.08), (cx + W * 0.13, cy + H * 0.07)], fill=(*os_, 255))
    d.polygon([(cx - W * 0.07, cy + H * 0.07), (cx, cy - H * 0.01), (cx + W * 0.07, cy + H * 0.07)], fill=(*cl, 255))
    d.rectangle((W * 0.27, H * 0.7, W * 0.73, H * 0.79), fill=(*os_, 255))
    texto_ancho(img, (W * 0.5, H * 0.745), nombre, F(TNR, H * 0.07), (*BL, 255), ancho=W * 0.38, alto=H * 0.045)
    guardar(img, None, f'caja_classic_{k}')
    t = moteado(W, H, b1, b2, 0.35, seed=23); d = ImageDraw.Draw(t)
    d.rectangle((W * 0.25, H * 0.3, W * 0.75, H * 0.7), fill=(*BL, 255)); d.rectangle((W * 0.25, H * 0.3, W * 0.75, H * 0.7), outline=os_, width=22)
    rng = random.Random(4); pts = [(W * (0.3 + 0.4 * (i % 2)) + rng.uniform(-55, 55), H * (0.36 + 0.28 * i / 70)) for i in range(70)]
    d.line(pts, fill=(*tinta_rgb, 255), width=60, joint='curve')
    d.text((W * 0.5, H * 0.18), nombre, font=F(TNR, H * 0.06), fill=BL, anchor='mm')
    guardar(t, None, f'caja_classic_{k}_tapa')
TINTAS_CLA = {'cassis': (70, 20, 40), 'citrus': (90, 86, 20), 'forest': (30, 60, 36), 'khaki': (90, 80, 52), 'lavender': (70, 50, 100), 'sepia': (80, 56, 38)}
for k in CLA: classic(k, f'{k.upper()} BLACK', TINTAS_CLA[k])

# ---------- Pigment: caja de color con óvalo dorado ----------
def caja_pigment(k, c, nom):
    W, H = 3600, 4400
    img = ruido_papel(W, H, c, amp=5, seed=31); d = ImageDraw.Draw(img); G = (232, 204, 130, 255)
    d.rectangle((W * 0.05, H * 0.04, W * 0.95, H * 0.96), outline=G, width=14)
    logo_p(d, W * 0.33, H * 0.12, H * 0.035, G); d.text((W * 0.55, H * 0.12), 'PLATINUM', font=F(AVN, H * 0.04, 1), fill=G, anchor='mm')
    d.ellipse((W * 0.1, H * 0.3, W * 0.9, H * 0.52), outline=G, width=26); d.ellipse((W * 0.13, H * 0.315, W * 0.87, H * 0.505), outline=G, width=8)
    d.text((W * 0.5, H * 0.41), 'PIGMENT INK', font=F(TNR, H * 0.06), fill=G, anchor='mm')
    d.text((W * 0.5, H * 0.62), nom, font=F(TNR, H * 0.05), fill=BL, anchor='mm')
    d.text((W * 0.5, H * 0.7), '顔料インク', font=F(MIN, H * 0.04, 1), fill=BL, anchor='mm')
    d.text((W * 0.5, H * 0.84), '60cc', font=F(TNR, H * 0.06), fill=BL, anchor='mm')
    guardar(img, None, f'caja_pigment_{k}')
    t = ruido_papel(W, W, c, amp=5, seed=32); d = ImageDraw.Draw(t)
    d.rectangle((W * 0.05, W * 0.05, W * 0.95, W * 0.95), outline=G, width=14)
    d.text((W * 0.5, W * 0.45), 'PIGMENT INK', font=F(TNR, W * 0.09), fill=G, anchor='mm'); d.text((W * 0.5, W * 0.58), nom, font=F(TNR, W * 0.06), fill=BL, anchor='mm')
    guardar(t, None, f'caja_pigment_{k}_tapa')
for k, (c, nom) in PIG.items(): caja_pigment(k, c, nom)

# ---------- Laban Greek Mythology 50 ml ----------
GR = {'grey': ('ATHENA', 'GREY', (66, 68, 76)), 'purple': ('ZEUS', 'PURPLE', (112, 26, 70)), 'sky_blue': ('HERMES', 'SKY BLUE', (52, 168, 220)),
      'red': ('ARES', 'RED', (196, 28, 40)), 'navy_blue': ('ARTEMIS', 'NAVY BLUE', (24, 36, 78)), 'green': ('POSEIDON', 'GREEN', (52, 186, 176)),
      'orange': ('APOLLO', 'ORANGE', (240, 146, 36)), 'pink': ('APHRODITE', 'PINK', (232, 136, 158))}
CREMA = (244, 236, 214); DORADO = (214, 182, 112)
def meandro(d, x0, y, x1, h, fill, w):
    """greca griega"""
    paso = h * 1.4; x = x0
    while x + paso <= x1:
        pts = [(x, y + h), (x, y), (x + paso * 0.75, y), (x + paso * 0.75, y + h * 0.7), (x + paso * 0.3, y + h * 0.7), (x + paso * 0.3, y + h * 0.35), (x + paso * 0.5, y + h * 0.35)]
        d.line(pts, fill=fill, width=w); d.line([(x, y + h), (x + paso, y + h)], fill=fill, width=w); x += paso
def columna(d, cx, y0, y1, w, fill):
    d.rectangle((cx - w * 0.7, y0, cx + w * 0.7, y0 + w * 0.35), fill=fill); d.rectangle((cx - w * 0.55, y0 + w * 0.35, cx + w * 0.55, y0 + w * 0.6), fill=fill)
    d.rectangle((cx - w * 0.45, y0 + w * 0.6, cx + w * 0.45, y1 - w * 0.6), fill=fill)
    for k in range(-2, 3): d.line([(cx + k * w * 0.17, y0 + w * 0.7), (cx + k * w * 0.17, y1 - w * 0.7)], fill=(0, 0, 0, 60), width=max(2, int(w * 0.04)))
    d.rectangle((cx - w * 0.55, y1 - w * 0.6, cx + w * 0.55, y1 - w * 0.35), fill=fill); d.rectangle((cx - w * 0.7, y1 - w * 0.35, cx + w * 0.7, y1), fill=fill)
def laurel(d, cx, cy, r, fill, w):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=fill, width=w)
    for s in (1, -1):
        for k in range(7):
            a = math.radians(110 + 20 * k); px, py = cx + s * r * 1.35 * math.cos(a) * -1, cy + r * 1.35 * math.sin(a) * -1 + r * 0.2
            d.ellipse((px - r * 0.18, py - r * 0.09, px + r * 0.18, py + r * 0.09), fill=fill)
    d.text((cx, cy), 'L', font=F(DID, r * 1.3, 2), fill=fill, anchor='mm')
def greek(k):
    dios, col, c = GR[k]
    W, H = 3600, 3000
    img = ruido_papel(W, H, c, amp=4, seed=41); d = ImageDraw.Draw(img); G = (*DORADO, 255); om = Image.new('L', (W, H), 0); do = ImageDraw.Draw(om)
    for dd, f in ((d, G), (do, 255)):
        dd.rectangle((W * 0.03, H * 0.03, W * 0.97, H * 0.97), outline=f, width=10)
        meandro(dd, W * 0.06, H * 0.86, W * 0.94, H * 0.06, f, 14)
        laurel(dd, W * 0.5, H * 0.16, H * 0.07, f, 10)
    for x in (W * 0.16, W * 0.84): columna(d, x, H * 0.18, H * 0.8, W * 0.075, (*CREMA, 255))
    tc = (255, 255, 255, 255) if sum(c) < 500 else (40, 30, 20, 255)
    texto_ancho(img, (W * 0.5, H * 0.43), dios, F(DID, H * 0.16, 2), (*CREMA, 255), ancho=min(W * 0.56, W * 0.08 * len(dios)), alto=H * 0.13)
    d.text((W * 0.5, H * 0.58), col, font=F(DID, H * 0.07, 2), fill=CREMA, anchor='mm')
    d.text((W * 0.33, H * 0.76), '50ml', font=F(DID, H * 0.04, 2), fill=CREMA, anchor='mm'); d.text((W * 0.67, H * 0.76), '1.7oz', font=F(DID, H * 0.04, 2), fill=CREMA, anchor='mm')
    guardar(img, om, f'greek_{k}')
    # caja: placa con el nombre, columnas, laurel grande, plumín en línea dorada
    W, H = 3800, 4200
    img = ruido_papel(W, H, c, amp=4, seed=42); d = ImageDraw.Draw(img)
    d.rectangle((W * 0.3, H * 0.04, W * 0.7, H * 0.11), fill=(*CREMA, 255)); d.text((W * 0.5, H * 0.075), dios, font=F(DID, H * 0.045, 2), fill=c, anchor='mm')
    for x in (W * 0.12, W * 0.88): columna(d, x, H * 0.2, H * 0.9, W * 0.06, (*CREMA, 255))
    laurel(d, W * 0.5, H * 0.36, H * 0.08, G, 14)
    # plumín estilizado
    cx, cy, s = W * 0.5, H * 0.66, H * 0.2
    d.polygon([(cx, cy - s), (cx + s * 0.35, cy - s * 0.1), (cx + s * 0.28, cy + s * 0.5), (cx - s * 0.28, cy + s * 0.5), (cx - s * 0.35, cy - s * 0.1)], outline=G, width=14)
    d.line([(cx, cy - s * 0.95), (cx, cy + s * 0.05)], fill=G, width=10); d.ellipse((cx - s * 0.06, cy + s * 0.05, cx + s * 0.06, cy + s * 0.17), outline=G, width=10)
    meandro(d, W * 0.06, H * 0.93, W * 0.94, H * 0.04, G, 14)
    d.text((W * 0.5, H * 0.2), f'GREEK MYTHOLOGY  ·  {col}', font=F(DID, H * 0.03, 2), fill=CREMA, anchor='mm')
    d.text((W * 0.5, H * 0.87), 'LABAN', font=F(DID, H * 0.035, 2), fill=CREMA, anchor='mm')
    guardar(img, None, f'caja_greek_{k}')
    t = ruido_papel(W, W, c, amp=4, seed=43); d = ImageDraw.Draw(t); laurel(d, W * 0.5, W * 0.5, W * 0.12, G, 14)
    meandro(d, W * 0.06, W * 0.06, W * 0.94, W * 0.035, G, 12); meandro(d, W * 0.06, W * 0.9, W * 0.94, W * 0.035, G, 12)
    guardar(t, None, f'caja_greek_{k}_tapa')
for k in GR: greek(k)

# ---------- Cartuchos ----------
CART = {'black': ((34, 36, 34), 'BLACK'), 'blue_black': ((26, 62, 176), 'BLUE BLACK'), 'red': ((222, 32, 34), 'RED'),
        'light_blue': ((38, 140, 222), 'LIGHT BLUE'), 'green': ((40, 168, 88), 'GREEN'), 'violet': ((128, 70, 188), 'VIOLET'), 'pink': ((228, 56, 140), 'PINK')}
def caja10(k, c, nom, piezas='10', titulo='INK'):
    W, H = 3000, 4000
    img = ruido_papel(W, H, c, amp=3, seed=51); d = ImageDraw.Draw(img); Wt = (255, 255, 255, 255)
    rot = Image.new('RGBA', (int(W * 1.3), int(H * 0.5)), (0, 0, 0, 0)); dr = ImageDraw.Draw(rot)
    dr.text((rot.width * 0.5, rot.height * 0.18), 'CARTRIDGES', font=F(TNR, H * 0.06), fill=Wt, anchor='mm')
    texto_ancho(rot, (rot.width * 0.5, rot.height * 0.6), titulo, F(TNR, H * 0.3), Wt, ancho=rot.width * (0.5 if titulo == 'INK' else 0.6), alto=H * (0.24 if titulo == 'INK' else 0.15))
    rot = rot.rotate(28, resample=Image.BICUBIC, expand=True); img.alpha_composite(rot, (int(W * 0.5 - rot.width / 2), int(H * 0.36 - rot.height / 2)))
    d.text((W * 0.5, H * 0.62), nom, font=F(TNR, H * 0.06), fill=Wt, anchor='mm')
    d.text((W * 0.5, H * 0.69), '万年筆用カートリッジインク', font=F(GOT, H * 0.032), fill=Wt, anchor='mm')
    d.text((W * 0.22, H * 0.78), f'{piezas}本入り', font=F(GOT, H * 0.03), fill=Wt, anchor='mm')
    logo_p(d, W * 0.6, H * 0.9, H * 0.035, (255, 255, 255)); d.text((W * 0.78, H * 0.9), 'PLATINUM', font=F(AVN, H * 0.035, 1), fill=Wt, anchor='mm')
    d.text((W * 0.95, H * 0.1), 'より鮮やかに！滑らか書き味', font=F(GOT, H * 0.03), fill=Wt, anchor='rm')
    guardar(img, None, f'cart10_{k}')
def blister(k, c, nom):
    W, H = 2000, 4400
    img = Image.new('RGBA', (W, H), (*c, 255)); d = ImageDraw.Draw(img); Wt = (255, 255, 255, 255)
    d.ellipse((W * 0.44, H * 0.025, W * 0.56, H * 0.05), fill=(0, 0, 0, 0))   # perforación de colgar
    logo_p(d, W * 0.12, H * 0.07, H * 0.018, (255, 255, 255)); d.text((W * 0.2, H * 0.07), 'PLATINUM', font=F(AVN, H * 0.016, 1), fill=Wt, anchor='lm')
    d.text((W * 0.9, H * 0.07), '2本入', font=F(GOT, H * 0.016), fill=Wt, anchor='rm')
    d.text((W * 0.5, H * 0.115), 'CARTRIDGES', font=F(TNR, H * 0.034), fill=Wt, anchor='mm')
    texto_ancho(img, (W * 0.5, H * 0.2), 'INK', F(TNR, H * 0.12), Wt, ancho=W * 0.62, alto=H * 0.09)
    d.rectangle((W * 0.08, H * 0.27, W * 0.92, H * 0.34), fill=(18, 18, 20, 255))
    d.text((W * 0.3, H * 0.305), '万年筆用\nサインペン用', font=F(GOT, H * 0.016), fill=Wt, anchor='mm', align='center')
    d.rectangle((W * 0.62, H * 0.28, W * 0.9, H * 0.33), fill=(255, 255, 255, 255)); d.text((W * 0.76, H * 0.305), nom, font=F(AVC, H * 0.016, 1), fill=c, anchor='mm')
    d.rectangle((W * 0.08, H * 0.36, W * 0.92, H * 0.96), fill=(250, 250, 252, 255))   # cartón blanco detrás del blíster
    d.text((W * 0.5, H * 0.94), 'SPN-100A', font=F(AVN, H * 0.014, 1), fill=(120, 120, 130), anchor='mm')
    guardar(img, None, f'blister_{k}')
for k in ('black', 'blue_black', 'red'): caja10(k, *CART[k])
caja10('pigment_blue', (30, 70, 170), 'PIGMENT BLUE', titulo='PIGMENT'); caja10('carbon_black', (16, 16, 18), 'CARBON BLACK', piezas='4', titulo='CARBON')
for k in CART: blister(k, *CART[k])

# ---------- Kit de limpieza ----------
def kit_limpieza(n, sub):
    W, H = 4000, 2700
    img = Image.new('RGBA', (W, H), (250, 250, 250, 255)); d = ImageDraw.Draw(img); K = (18, 18, 20, 255)
    d.rectangle((0, H * 0.55, W, H), fill=K)
    d.text((W * 0.05, H * 0.1), 'FOUNTAIN PEN', font=F(TNR, H * 0.1), fill=K, anchor='lm'); d.text((W * 0.05, H * 0.22), 'INK CLEANER SET', font=F(TNR, H * 0.1), fill=K, anchor='lm')
    d.text((W * 0.05, H * 0.34), '万年筆インククリーナーセット', font=F(GOT, H * 0.06), fill=K, anchor='lm')
    d.text((W * 0.05, H * 0.45), sub, font=F(AVN, H * 0.045, 1), fill=(90, 90, 96), anchor='lm')
    # plumín y gotero
    cx, cy = W * 0.78, H * 0.3
    d.polygon([(cx, cy + H * 0.2), (cx - W * 0.06, cy - H * 0.05), (cx - W * 0.02, cy - H * 0.22), (cx + W * 0.02, cy - H * 0.22), (cx + W * 0.06, cy - H * 0.05)], outline=K, width=12)
    d.line([(cx, cy + H * 0.18), (cx, cy - H * 0.02)], fill=K, width=8)
    logo_p(d, W * 0.08, H * 0.82, H * 0.07, (255, 255, 255)); d.text((W * 0.14, H * 0.82), 'PLATINUM', font=F(AVN, H * 0.07, 1), fill='white', anchor='lm')
    d.text((W * 0.14, H * 0.9), 'SINCE 1919  JAPAN', font=F(AVN, H * 0.03, 1), fill=(200, 200, 200), anchor='lm')
    guardar(img, None, n)
kit_limpieza('kit_limpieza', 'For Platinum fountain pens'); kit_limpieza('kit_limpieza_eu', 'For European type fountain pens')
for f in ('caja_kit_frente', 'caja_kit_tapa', 'kit_solvente'):
    shutil.copy(f'{os.path.dirname(O)}/tex/{f}.png', f'{O}/{f}.png')
print('LISTO')
