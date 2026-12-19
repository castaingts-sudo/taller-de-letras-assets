"""Etiquetas y cajas redibujadas en vector (PIL con supermuestreo), 2048 px o más. Salida: tintas_v2/tex/*.png
Cada etiqueta sale en dos archivos: <n>.png (color RGBA, alfa = forma) y <n>_oro.png (máscara de lámina dorada)."""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)); O = D + '/tex'; os.makedirs(O, exist_ok=True)
SUP = '/System/Library/Fonts/Supplemental/'
BOD = SUP + 'Bodoni 72.ttc'; DID = SUP + 'Didot.ttc'; CPP = SUP + 'Copperplate.ttc'; TNR = SUP + 'Times New Roman Bold.ttf'
AVN = '/System/Library/Fonts/Avenir Next.ttc'; AVC = '/System/Library/Fonts/Avenir Next Condensed.ttc'
MIN = '/System/Library/Fonts/ヒラギノ明朝 ProN.ttc'; GOT = '/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc'
S = 2  # supermuestreo
def F(p, s, i=0): return ImageFont.truetype(p, int(s), index=i)
def texto_ancho(img, xy, txt, font, fill, ancho=None, alto=None, anchor='mm'):
    """dibuja txt centrado en xy; si ancho, lo comprime/estira en X para que mida ancho (tipografía condensada)."""
    l, t, r, b = font.getbbox(txt); w, h = r - l, b - t
    tile = Image.new('L', (w + 8, h + 8), 0); ImageDraw.Draw(tile).text((4 - l, 4 - t), txt, font=font, fill=255)
    nw = int(ancho) if ancho else tile.width; nh = int(alto) if alto else tile.height
    tile = tile.resize((nw, nh), Image.LANCZOS)
    x, y = xy; x0 = int(x - nw / 2); y0 = int(y - nh / 2)
    col = Image.new('RGBA', tile.size, fill); img.paste(col, (x0, y0), tile)
    return (x0, y0, x0 + nw, y0 + nh)
def ruido_papel(w, h, base, amp=6, seed=1):
    rng = np.random.default_rng(seed); n = rng.normal(0, 1, (h // 4, w // 4)).astype(np.float32)
    n = np.asarray(Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) - 128
    a = np.zeros((h, w, 4), np.float32); a[..., :3] = np.array(base[:3], np.float32) + n[..., None] * amp / 40; a[..., 3] = 255
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
def moteado(w, h, c1, c2, dens=0.35, seed=3):
    """cartón moteado (caja Classic): manchas finas de dos tonos"""
    rng = np.random.default_rng(seed)
    n1 = rng.random((h // 3, w // 3)); n1 = np.asarray(Image.fromarray((n1 * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255
    n2 = rng.random((h, w))
    m = ((n1 > 0.5) & (n2 > 1 - dens)).astype(np.float32)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))) / 255
    a = np.array(c1, np.float32)[None, None, :] * (1 - m[..., None]) + np.array(c2, np.float32)[None, None, :] * m[..., None]
    return Image.fromarray(np.dstack([a, np.full((h, w), 255)]).clip(0, 255).astype(np.uint8), 'RGBA')
def guardar(img, oro, n):
    img = img.resize((img.width // S, img.height // S), Image.LANCZOS); img.save(f'{O}/{n}.png')
    if oro is not None: oro.resize(img.size, Image.LANCZOS).save(f'{O}/{n}_oro.png')
    print('OK', n, img.size)
def logo_p(d, cx, cy, s, fill):
    """marca Platinum: cuadro con P"""
    d.rounded_rectangle((cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), radius=s * 0.12, outline=fill, width=max(2, int(s * 0.1)))
    f = F(AVN, s * 0.8, 1); d.text((cx, cy + s * 0.02), 'P', font=f, fill=fill, anchor='mm')

# ---------- Mixable Ink: óvalo negro con lámina dorada ----------
def etiqueta_oval(n, titulo, sub1, sub2, font_t, cond=0.62, alto_t=0.33):
    W, H = 4400, 2540
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); oro = Image.new('L', (W, H), 0)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse((4, 4, W - 4, H - 4), fill=255)
    fondo = ruido_papel(W, H, (24, 20, 17), amp=5); img.paste(fondo, (0, 0), m)
    G = (214, 178, 104, 255); d = ImageDraw.Draw(img); do = ImageDraw.Draw(oro)
    for dd in (d, do):
        k = 255 if dd is do else G
        dd.ellipse((W * 0.03, H * 0.05, W * 0.97, H * 0.95), outline=k, width=int(H * 0.014))
        dd.ellipse((W * 0.05, H * 0.085, W * 0.95, H * 0.915), outline=k, width=int(H * 0.005))
    # PLATINUM arriba con marca
    for tgt, k in ((img, G), (oro, 255)):
        dd = ImageDraw.Draw(tgt); logo_p(dd, W * 0.405, H * 0.2, H * 0.07, k)
        dd.text((W * 0.52, H * 0.2), 'PLATINUM', font=F(AVN, H * 0.06, 1), fill=k, anchor='mm')
        texto_ancho(tgt, (W * 0.5, H * 0.47), titulo, F(font_t, H * alto_t * 1.25, 1), k if tgt is img else 255,
                    ancho=W * cond, alto=H * alto_t)
        dd.text((W * 0.5, H * 0.69), sub1, font=F(TNR, H * 0.05), fill=k, anchor='mm')
        dd.text((W * 0.5, H * 0.77), sub2, font=F(TNR, H * 0.045), fill=k, anchor='mm')
    guardar(img, oro, n)

etiqueta_oval('mixable', 'MIXABLE INK', 'COLOR INK 60cc', 'MADE IN JAPAN', BOD, cond=0.66, alto_t=0.25)

# ---------- Chou Kuro: óvalo negro, Copperplate dorado ----------
def etiqueta_choukuro():
    W, H = 4400, 2540
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); oro = Image.new('L', (W, H), 0)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).ellipse((4, 4, W - 4, H - 4), fill=255)
    img.paste(ruido_papel(W, H, (14, 13, 12), amp=4, seed=5), (0, 0), m)
    G = (205, 168, 92, 255)
    for tgt, k in ((img, G), (oro, 255)):
        dd = ImageDraw.Draw(tgt)
        dd.ellipse((W * 0.025, H * 0.045, W * 0.975, H * 0.955), outline=k, width=int(H * 0.016))
        dd.ellipse((W * 0.045, H * 0.08, W * 0.955, H * 0.92), outline=k, width=int(H * 0.006))
        dd.text((W * 0.5, H * 0.24), 'PLATINUM', font=F(CPP, H * 0.07, 1), fill=k, anchor='mm')
        dd.text((W * 0.5, H * 0.49), 'CHOU KURO', font=F(CPP, H * 0.21, 1), fill=k, anchor='mm')
        dd.text((W * 0.5, H * 0.74), 'BLACK  60cc', font=F(CPP, H * 0.075, 1), fill=k, anchor='mm')
    guardar(img, oro, 'choukuro')
etiqueta_choukuro()

# ---------- Classic Ink: etiqueta y caja rosa-vino moteadas con orla art nouveau ----------
VINO = (150, 42, 64); ROSA = (196, 84, 104); ROSA_C = (232, 160, 170); BLANCO = (246, 240, 236)
def curva(d, pts, fill, w):
    """Bezier cúbica por tramos (p0,c1,c2,p1,c1,c2,p2...)"""
    out = []
    for k in range(0, len(pts) - 3, 3):
        p0, c1, c2, p1 = pts[k:k + 4]
        for i in range(41):
            t = i / 40; u = 1 - t
            out.append((u ** 3 * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * p1[0],
                        u ** 3 * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * p1[1]))
    d.line(out, fill=fill, width=int(w), joint='curve')
def espiral(d, cx, cy, r0, vueltas, sentido, fill, w):
    pts = []
    for i in range(int(120 * vueltas)):
        t = i / 120 * 2 * math.pi; r = r0 * (1 - i / (120 * vueltas) * 0.85)
        pts.append((cx + sentido * r * math.cos(t), cy + r * math.sin(t)))
    d.line(pts, fill=fill, width=int(w), joint='curve')
def orla_nouveau(d, x0, y0, x1, y1, fill, w):
    """marco art nouveau: columnas con volutas y arco superior"""
    W, H = x1 - x0, y1 - y0
    for s in (1, -1):
        cx = (x0 + x1) / 2; bx = cx - s * W * 0.42
        curva(d, [(bx, y1), (bx - s * W * 0.06, y1 - H * 0.35), (bx + s * W * 0.04, y1 - H * 0.6), (bx - s * W * 0.02, y0 + H * 0.22),
                  (bx - s * W * 0.06, y0 + H * 0.05), (cx - s * W * 0.2, y0 - H * 0.02), (cx, y0 + H * 0.06)], fill, w)
        curva(d, [(bx + s * W * 0.06, y1 - H * 0.05), (bx + s * W * 0.0, y1 - H * 0.4), (bx + s * W * 0.1, y1 - H * 0.55), (bx + s * W * 0.05, y0 + H * 0.3)], fill, w * 0.6)
        espiral(d, bx - s * W * 0.01, y0 + H * 0.2, W * 0.05, 1.6, s, fill, w * 0.7)
        espiral(d, bx + s * W * 0.03, y1 - H * 0.12, W * 0.04, 1.4, -s, fill, w * 0.7)
        for k in range(3):   # hojas
            yy = y0 + H * (0.38 + 0.13 * k); xx = bx + s * W * 0.015
            d.ellipse((xx - W * 0.018, yy - H * 0.03, xx + W * 0.018, yy + H * 0.03), outline=fill, width=int(w * 0.5))
def etiqueta_classic(nombre, n):
    W, H = 4400, 2750
    img = moteado(W, H, ROSA, VINO, 0.3, seed=11); d = ImageDraw.Draw(img)
    d.rounded_rectangle((W * 0.06, H * 0.08, W * 0.94, H * 0.92), radius=H * 0.08, fill=(*ROSA_C, 255))
    inner = moteado(int(W * 0.84), int(H * 0.78), ROSA_C, (214, 120, 136), 0.22, seed=12)
    msk = Image.new('L', inner.size, 0); ImageDraw.Draw(msk).rounded_rectangle((0, 0, inner.width - 1, inner.height - 1), radius=H * 0.07, fill=255)
    img.paste(inner, (int(W * 0.08), int(H * 0.11)), msk)
    d.rounded_rectangle((W * 0.08, H * 0.11, W * 0.92, H * 0.89), radius=H * 0.07, outline=VINO, width=18)
    for sx in (W * 0.08, W * 0.92):   # esquinas recortadas tipo boleto
        for sy in (H * 0.11, H * 0.89): d.ellipse((sx - 110, sy - 110, sx + 110, sy + 110), fill=(*VINO, 255))
    logo_p(d, W * 0.33, H * 0.3, H * 0.1, VINO); d.text((W * 0.55, H * 0.3), 'PLATINUM', font=F(AVN, H * 0.1, 1), fill=VINO, anchor='mm')
    texto_ancho(img, (W * 0.5, H * 0.63), nombre, F(TNR, H * 0.25), (*VINO, 255), ancho=W * 0.7, alto=H * 0.2)
    guardar(img, None, n)
def caja_classic(nombre, n, tinta_rgb):
    W = H = 4400
    img = moteado(W, H, (176, 62, 84), (110, 26, 44), 0.35, seed=21); d = ImageDraw.Draw(img)
    # panel blanco central con orla
    px0, py0, px1, py1 = W * 0.2, H * 0.12, W * 0.8, H * 0.86
    d.rounded_rectangle((px0, py0, px1, py1), radius=W * 0.05, fill=(*BLANCO, 255))
    pan = moteado(int(px1 - px0 - 70), int(py1 - py0 - 70), (238, 196, 202), (220, 150, 162), 0.18, seed=22)
    m = Image.new('L', pan.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, pan.width - 1, pan.height - 1), radius=W * 0.04, fill=255)
    img.paste(pan, (int(px0 + 35), int(py0 + 35)), m)
    orla_nouveau(d, W * 0.12, H * 0.1, W * 0.88, H * 0.9, (*BLANCO, 255), 30)
    logo_p(d, W * 0.37, H * 0.22, H * 0.05, VINO); d.text((W * 0.53, H * 0.22), 'PLATINUM', font=F(AVN, H * 0.05, 1), fill=VINO, anchor='mm')
    d.text((W * 0.5, H * 0.26), 'FOR FOUNTAIN PENS', font=F(AVN, H * 0.018, 1), fill=VINO, anchor='mm')
    texto_ancho(img, (W * 0.5, H * 0.35), 'CLASSIC', F(TNR, H * 0.12), (*VINO, 255), ancho=W * 0.42, alto=H * 0.085)
    texto_ancho(img, (W * 0.5, H * 0.45), 'INK', F(TNR, H * 0.12), (*VINO, 255), ancho=W * 0.2, alto=H * 0.085)
    # emblema triangular
    cx, cy = W * 0.5, H * 0.6
    d.polygon([(cx - W * 0.13, cy + H * 0.07), (cx, cy - H * 0.08), (cx + W * 0.13, cy + H * 0.07)], fill=(*VINO, 255))
    d.polygon([(cx - W * 0.07, cy + H * 0.07), (cx, cy - H * 0.01), (cx + W * 0.07, cy + H * 0.07)], fill=(238, 196, 202, 255))
    d.rectangle((W * 0.27, H * 0.7, W * 0.73, H * 0.79), fill=(*VINO, 255))
    texto_ancho(img, (W * 0.5, H * 0.745), nombre, F(TNR, H * 0.07), (*BLANCO, 255), ancho=W * 0.38, alto=H * 0.045)
    guardar(img, None, n)
    # tapa: muestra de tinta (garabato) en ventana blanca
    t = moteado(W, H, (176, 62, 84), (110, 26, 44), 0.35, seed=23); d = ImageDraw.Draw(t)
    d.rectangle((W * 0.25, H * 0.3, W * 0.75, H * 0.7), fill=(*BLANCO, 255)); d.rectangle((W * 0.25, H * 0.3, W * 0.75, H * 0.7), outline=VINO, width=22)
    rng = random.Random(4); pts = []
    for i in range(70):
        x = W * (0.3 + 0.4 * (i % 2)) + rng.uniform(-55, 55); y = H * (0.36 + 0.28 * i / 70); pts.append((x, y))
    d.line(pts, fill=(*tinta_rgb, 255), width=60, joint='curve')
    d.text((W * 0.5, H * 0.18), nombre, font=F(TNR, H * 0.06), fill=BLANCO, anchor='mm')
    guardar(t, None, n + '_tapa')
etiqueta_classic('CASSIS BLACK', 'classic_cassis')
caja_classic('CASSIS BLACK', 'caja_classic_cassis', (70, 20, 40))

# ---------- Kit Mixable: caja azul cielo con ola blanca ----------
def caja_kit():
    W, H = 5000, 2700
    a = np.zeros((H, W, 4), np.float32); yy = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([132, 184, 232]), np.array([94, 150, 214])
    a[..., :3] = top * (1 - yy[..., None]) + bot * yy[..., None]; a[..., 3] = 255
    img = Image.fromarray(a.astype(np.uint8), 'RGBA'); d = ImageDraw.Draw(img)
    for k in range(5):   # olas blancas
        pts = [(x, H * (0.18 + 0.035 * k) + math.sin(x / W * 2 * math.pi * 1.2 + k * 0.6) * H * 0.04) for x in range(0, W + 1, 10)]
        d.line(pts, fill=(255, 255, 255, 200 - k * 30), width=18 - 2 * k)
    d.text((W * 0.5, H * 0.46), 'インク色が変えられます', font=F(MIN, H * 0.1, 1), fill='white', anchor='mm')
    texto_ancho(img, (W * 0.5, H * 0.64), 'MIXABLE INK', F(TNR, H * 0.14), (255, 255, 255, 255), ancho=W * 0.42, alto=H * 0.1)
    d.text((W * 0.5, H * 0.78), 'PLATINUM  万年筆インク調色キット', font=F(MIN, H * 0.045, 1), fill='white', anchor='mm')
    guardar(img, None, 'caja_kit_frente')
    t = Image.fromarray(a[:, :, :].astype(np.uint8), 'RGBA').resize((W, int(W * 0.8))); d = ImageDraw.Draw(t)
    Wt, Ht = t.size
    for k in range(4):
        pts = [(x, Ht * (0.55 + 0.04 * k) + math.sin(x / Wt * 2 * math.pi + k) * Ht * 0.12) for x in range(0, Wt + 1, 10)]
        d.line(pts, fill=(255, 255, 255, 230 - k * 40), width=44 - 8 * k)
    d.text((Wt * 0.3, Ht * 0.25), 'MIXABLE INK', font=F(TNR, Ht * 0.08), fill='white', anchor='mm')
    logo_p(d, Wt * 0.08, Ht * 0.1, Ht * 0.05, (255, 255, 255)); d.text((Wt * 0.17, Ht * 0.1), 'PLATINUM', font=F(AVN, Ht * 0.04, 1), fill='white', anchor='mm')
    d.text((Wt * 0.72, Ht * 0.18), '万年筆インク調色キット', font=F(MIN, Ht * 0.05, 1), fill='white', anchor='mm')
    guardar(t, None, 'caja_kit_tapa')
    # etiqueta del frasco solvente
    W2, H2 = 2400, 1200; e = Image.new('RGBA', (W2, H2), (52, 104, 190, 255)); d = ImageDraw.Draw(e)
    d.text((W2 * 0.5, H2 * 0.35), 'INK SOLVENT', font=F(AVN, H2 * 0.18, 1), fill='white', anchor='mm')
    d.text((W2 * 0.5, H2 * 0.62), 'インク調色用 溶剤 20ml', font=F(GOT, H2 * 0.1), fill='white', anchor='mm')
    d.text((W2 * 0.5, H2 * 0.82), 'PLATINUM', font=F(AVN, H2 * 0.08, 1), fill='white', anchor='mm')
    guardar(e, None, 'kit_solvente')
caja_kit()
