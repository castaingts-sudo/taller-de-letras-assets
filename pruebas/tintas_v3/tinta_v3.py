"""Tintas v3 (todas, 19-dic; spec en specs.json): frasco Platinum 60cc con vidrio sólido, tinta en volumen, tapón estriado, etiquetas vectoriales.
Blender -b -P tinta_v2.py -- <pieza> <salida_base> [--samples N] [--solo-escena]
piezas: mixable_aqua | choukuro | classic_cassis | kit_mezclar"""
import bpy, bmesh, math, sys, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
PIEZA, OUTB = a[0], a[1]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 256
D = os.path.dirname(os.path.abspath(__file__)); TEX = D + '/tex3/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.unit_settings.scale_length = 0.001

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
def nodos(m):
    m.use_nodes = True; nt = m.node_tree; return nt, nt.nodes['Principled BSDF']
def m_vidrio():
    m = bpy.data.materials.new('vidrio'); nt, b = nodos(m)
    b.inputs['Base Color'].default_value = (0.96, 0.985, 0.975, 1); b.inputs['Roughness'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.5; return m
def m_tinta(hexc, dens):
    m = bpy.data.materials.new('tinta'); nt, b = nodos(m)
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.34
    # tinta real: el colorante absorbe y además dispersa un poco de luz con su color (así se ve el color y no negro)
    pv = nt.nodes.new('ShaderNodeVolumePrincipled'); c = lin(hexc)
    sc_ = float(os.environ.get('TDL_SCAT', '1.0'))
    pv.inputs['Color'].default_value = (*[min(1, x * 1.6 + 0.02) for x in c], 1); pv.inputs['Density'].default_value = dens * sc_
    pv.inputs['Absorption Color'].default_value = (*c, 1)
    va = nt.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (*c, 1); va.inputs['Density'].default_value = dens
    ad = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(pv.outputs[0], ad.inputs[0]); nt.links.new(va.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], nt.nodes['Material Output'].inputs['Volume']); return m
def m_plastico(c, r, coat=0.0, name='plastico'):
    m = bpy.data.materials.new(name); nt, b = nodos(m)
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.04; return m
def m_hdpe():   # frasco blanco esmerilado translúcido del kit
    m = bpy.data.materials.new('hdpe'); nt, b = nodos(m)
    b.inputs['Base Color'].default_value = (0.92, 0.93, 0.94, 1); b.inputs['Roughness'].default_value = 0.38
    b.inputs['Subsurface Weight'].default_value = 1.0; b.inputs['Subsurface Radius'].default_value = (3.0, 3.2, 3.6)
    b.inputs['Subsurface Scale'].default_value = 1.0; return m
def m_imagen(name, png, oro_png=None, rough=0.5, alfa=True, bump=0.0):
    """papel impreso; con máscara de oro: lámina metálica en relieve"""
    m = bpy.data.materials.new(name); nt, b = nodos(m); L = nt.links
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(png); tx.interpolation = 'Cubic'
    tx.extension = 'CLIP'
    L.new(tx.outputs['Color'], b.inputs['Base Color'])
    if alfa: L.new(tx.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = rough
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 4
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.04 + bump; bp.inputs['Distance'].default_value = 0.02
    L.new(nz.outputs['Fac'], bp.inputs['Height'])
    if oro_png:
        to = nt.nodes.new('ShaderNodeTexImage'); to.image = bpy.data.images.load(oro_png); to.image.colorspace_settings.name = 'Non-Color'
        to.interpolation = 'Cubic'; to.extension = 'CLIP'
        L.new(to.outputs['Color'], b.inputs['Metallic'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough; mr.inputs['To Max'].default_value = 0.22
        L.new(to.outputs['Color'], mr.inputs['Value']); L.new(mr.outputs['Result'], b.inputs['Roughness'])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'ADD'; L.new(to.outputs['Color'], mx.inputs[0]); L.new(nz.outputs['Fac'], mx.inputs[1])
        mx2 = nt.nodes.new('ShaderNodeMath'); mx2.operation = 'MULTIPLY'; mx2.inputs[1].default_value = 1.0
        L.new(mx.outputs[0], mx2.inputs[0]); L.new(mx2.outputs[0], bp.inputs['Height']); bp.inputs['Strength'].default_value = 0.35
    L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
def m_carton(png, name):
    m = m_imagen(name, png, rough=0.62, alfa=False, bump=0.08); return m

def anillo(bm, z, A, B, n, seg):
    out = []
    for i in range(seg):
        t = 2 * math.pi * i / seg; c, s = math.cos(t), math.sin(t)
        out.append(bm.verts.new((A * math.copysign(abs(c) ** (2 / n), c), B * math.copysign(abs(s) ** (2 / n), s), z)))
    return out
def solido_perfil(name, prof, mat, seg=192, tapar=(True, True)):
    """prof: [(z, A, B, n)] recorrido continuo (exterior hacia arriba y luego interior hacia abajo); tapa los extremos"""
    bm = bmesh.new(); rs = [anillo(bm, z, A, B, n, seg) for (z, A, B, n) in prof]
    for k in range(len(rs) - 1):
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new([rs[k][i], rs[k][j], rs[k + 1][j], rs[k + 1][i]])
    if tapar[0]: bm.faces.new(rs[0][::-1])
    if tapar[1]: bm.faces.new(rs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); return o

# ---------- frasco Platinum 60cc (Mixable / Classic / Chou Kuro: mismo frasco) ----------
EXT = [(0, 25.6, 22.0, 3.0), (0.4, 27.0, 23.4, 3.0), (1.4, 28.6, 24.8, 3.1), (3.5, 29.9, 26.0, 3.2), (9, 30.8, 26.9, 3.2), (19, 31.0, 27.0, 3.2),
       (27, 30.5, 26.6, 3.1), (33, 29.2, 25.6, 3.0), (38, 26.6, 23.6, 2.8), (41.8, 22.6, 20.6, 2.5), (44.6, 18.6, 17.6, 2.2),
       (46.4, 15.9, 15.6, 2.0), (47.3, 14.6, 14.6, 2.0), (53.6, 14.6, 14.6, 2.0), (54.4, 14.1, 14.1, 2.0)]
INT = [(54.4, 11.7, 11.7, 2.0), (53.7, 11.1, 11.1, 2.0), (47.2, 11.1, 11.1, 2.0), (45.2, 14.0, 13.6, 2.2), (42.3, 18.8, 17.2, 2.5),
       (38.6, 22.8, 20.4, 2.8), (33.2, 25.8, 22.6, 3.0), (27, 27.2, 23.6, 3.1), (18, 27.8, 24.0, 3.2), (11.5, 27.3, 23.5, 3.2),
       (9.4, 26.0, 22.4, 3.1), (8.4, 23.6, 20.0, 3.0)]
def interp(perfil, z):
    p = sorted(perfil)
    for (z0, a0, b0, n0), (z1, a1, b1, n1) in zip(p, p[1:]):
        if z0 <= z <= z1:
            t = (z - z0) / max(z1 - z0, 1e-6); return a0 + (a1 - a0) * t, b0 + (b1 - b0) * t, n0 + (n1 - n0) * t
    return p[-1][1:]
def frasco(hexc, dens, nivel=44.0, tapon=True):
    v = solido_perfil('frasco', EXT + INT, m_vidrio())
    # roscas del cuello (dos hilos de vidrio)
    bm = bmesh.new(); seg = 256
    for h in range(2):
        prof = []
        for i in range(seg * 1 + 1):
            t = i / seg; ang = 2 * math.pi * t + h * math.pi; z = 49.0 + 3.4 * t
            prof.append((ang, z))
        rings = []
        for ang, z in prof:
            c, s = math.cos(ang), math.sin(ang)
            rings.append([bm.verts.new(((14.6 + dr) * c, (14.6 + dr) * s, z + dz)) for dr, dz in ((-0.2, -0.5), (0.75, -0.25), (0.75, 0.25), (-0.2, 0.5))])
        for k in range(len(rings) - 1):
            for q in range(4):
                bm.faces.new([rings[k][q], rings[k][(q + 1) % 4], rings[k + 1][(q + 1) % 4], rings[k + 1][q]])
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new('rosca'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    r = bpy.data.objects.new('rosca', me); sc.collection.objects.link(r); me.materials.append(v.data.materials[0])
    # tinta: llena la cavidad (0.12 mm de holgura) hasta el nivel, con menisco
    zs = [z for z in (8.52, 9.4, 11.5, 14, 18, 22, 27, 31, 33.2, 36, 38.6, 40.5, 42.3) if z < nivel - 0.4] + [nivel - 0.4]
    prof = []
    for z in zs:
        A, B, n = interp(INT, z); prof.append((z, A - 0.12, B - 0.12, n))
    A, B, n = interp(INT, nivel + 0.7); prof.append((nivel + 0.7, A - 0.12, B - 0.12, n))
    A, B, n = interp(INT, nivel); prof.append((nivel, A - 1.6, B - 1.6, n))
    t = solido_perfil('tinta', prof, m_tinta(hexc, dens))
    if tapon: tapa_estriada()
    return v
def tapa_estriada():
    bm = bmesh.new(); seg = 720; N = 90
    prof = [(53.3, 16.2, 0), (53.7, 17.3, 0), (54.6, 17.6, 1), (69.4, 17.6, 1), (70.3, 17.2, 0), (70.95, 16.3, 0), (71.25, 14.8, 0), (71.35, 12.0, 0)]
    rs = []
    for z, R, rib in prof:
        ring = []
        for i in range(seg):
            th = 2 * math.pi * i / seg; rr = R - rib * 0.34 * (0.5 - 0.5 * math.cos(N * th)) ** 0.6
            ring.append(bm.verts.new((rr * math.cos(th), rr * math.sin(th), z)))
        rs.append(ring)
    for k in range(len(rs) - 1):
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new([rs[k][i], rs[k][j], rs[k + 1][j], rs[k + 1][i]])
    c0 = bm.verts.new((0, 0, 53.3)); c1 = bm.verts.new((0, 0, 71.2))   # techo apenas cóncavo
    for i in range(seg):
        j = (i + 1) % seg; bm.faces.new([rs[0][j], rs[0][i], c0]); bm.faces.new([rs[-1][i], rs[-1][j], c1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('tapa'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(50))
    o = bpy.data.objects.new('tapa', me); sc.collection.objects.link(o)
    me.materials.append(m_plastico((0.008, 0.008, 0.009), 0.16, coat=0.7, name='tapa_negra')); return o
def etiqueta(frasco_obj, png, oro, w, h, zc, nombre='etiqueta', rough=0.55):
    """plano subdividido envuelto sobre el frente del vidrio (curvatura real), separado 0.08 mm"""
    bpy.ops.mesh.primitive_plane_add(size=1); e = bpy.context.object; e.name = nombre
    e.scale = (w, h, 1); e.rotation_euler = (math.radians(90), 0, 0); e.location = (0, -40, zc)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=48); bpy.ops.object.mode_set(mode='OBJECT')
    sw = e.modifiers.new('sw', 'SHRINKWRAP'); sw.target = frasco_obj; sw.wrap_method = 'PROJECT'; sw.use_project_y = True
    sw.use_negative_direction = False; sw.use_positive_direction = True; sw.offset = 0.08
    so = e.modifiers.new('so', 'SOLIDIFY'); so.thickness = 0.06
    e.data.materials.append(m_imagen(nombre, png, oro, rough=rough))
    for p in e.data.polygons: p.use_smooth = True
    return e
def caja(name, sx, sy, sz, frente_png, tapa_png, r=0.9):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name
    o.scale = (sx, sy, sz); o.location = (0, 0, sz / 2); bpy.ops.object.transform_apply(scale=True, location=True)
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = r; bv.segments = 4; bpy.ops.object.modifier_apply(modifier='bv')
    me = o.data; mf = m_carton(frente_png, name + '_frente'); me.materials.append(mf)
    me.materials.append(m_carton(tapa_png, name + '_tapa') if tapa_png else mf)
    bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); f.material_index = 1 if ax == 2 else 0
        for lp in f.loops:
            c = lp.vert.co
            if ax == 1: u = (c.x / sx + 0.5) if n.y < 0 else (0.5 - c.x / sx); v = c.z / sz
            elif ax == 0: u = (c.y / sy + 0.5) if n.x > 0 else (0.5 - c.y / sy); v = c.z / sz
            elif tapa_png: u = c.x / sx + 0.5; v = c.y / sy + 0.5
            else: u, v = 0.03, 0.97   # sin tapa: color de la orilla del frente
            lp[uv].uv = (u, v)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40)); return o
def lathe(name, prof, mat, seg=128):
    bm = bmesh.new(); rs = [[bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)] for z, r in prof]
    for k in range(len(rs) - 1):
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new([rs[k][i], rs[k][j], rs[k + 1][j], rs[k + 1][i]])
    c0 = bm.verts.new((0, 0, prof[0][0])); c1 = bm.verts.new((0, 0, prof[-1][0]))
    for i in range(seg):
        j = (i + 1) % seg; bm.faces.new([rs[0][j], rs[0][i], c0]); bm.faces.new([rs[-1][i], rs[-1][j], c1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); return o
def grupo(objs, loc, rotz=0):
    em = bpy.data.objects.new('g', None); sc.collection.objects.link(em)
    for o in objs: o.parent = em
    em.location = loc; em.rotation_euler = (0, 0, math.radians(rotz)); return em

# ---------- piezas (v3: todas las tintas y accesorios; spec en specs.json) ----------
import json
SP = json.load(open(D + '/specs.json'))[PIEZA]; TIPO = SP['tipo']; EL = SP.get('el', 13)
def dens_de(hexc):
    c = lin(hexc); L = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    return min(0.3, float(os.environ.get('TDL_DK', '0.006')) / max(L, 0.004) ** 0.8)
def m_metal(c, r, name):
    m = bpy.data.materials.new(name); nt, b = nodos(m)
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = r; return m
ORO = lambda: m_metal((0.95, 0.74, 0.42), 0.12, 'oro'); PLATA = lambda: m_metal((0.93, 0.93, 0.95), 0.1, 'plata')
NEGRO = lambda: m_plastico((0.008, 0.008, 0.009), 0.16, coat=0.7, name='negro')
def m_claro(name='claro', r=0.06, ior=1.49):
    m = m_plastico((0.97, 0.98, 0.99), max(r, float(os.environ.get('TDL_CLARO_R', '0.06'))), name=name); m.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1.0
    m.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = ior; return m
def lathe2(name, prof, mat, seg=128):
    """como lathe pero admite radio 0 en los extremos sin caras duplicadas"""
    return lathe(name, [(z, max(r, 0.001)) for z, r in prof], mat, seg)
def solido_caja(name, w, d, z0, z1, n, mat, wall=None, base=None, seg=192):
    """caja de vidrio grueso con sección superelíptica; wall/base: grosor (cavidad abierta arriba si wall)"""
    ext = [(z0, w / 2 - 0.8, d / 2 - 0.8, n), (z0 + 0.6, w / 2 - 0.1, d / 2 - 0.1, n), (z0 + 1.6, w / 2, d / 2, n), (z1 - 1.6, w / 2, d / 2, n), (z1 - 0.5, w / 2 - 0.3, d / 2 - 0.3, n), (z1, w / 2 - 1.2, d / 2 - 1.2, n)]
    return solido_perfil(name, ext, mat, seg=seg)

def frasco60_pieza():
    f = frasco(SP['ink'], dens_de(SP['ink']))
    lw, lh, lz = SP.get('lab', (40, 23.1, 24.0))
    etiqueta(f, TEX + SP['label'] + '.png', (TEX + SP['label'] + '_oro.png') if os.path.exists(TEX + SP['label'] + '_oro.png') else None, lw, lh, lz)
    if SP.get('caja'):
        objs = [o for o in sc.objects if o.type == 'MESH']; grupo(objs, (-30, -26, 0), 0)
        c = caja('caja', 66, 66, 82, TEX + SP['caja'] + '.png', TEX + SP['caja'] + '_tapa.png'); c.location = (24, 16, 0); c.rotation_euler = (0, 0, math.radians(-8))

GEXT = [(0, 22.4, 22.4, 7), (0.5, 23.6, 23.6, 7), (1.6, 24.0, 24.0, 7), (46.4, 24.0, 24.0, 7), (48.6, 22.8, 22.8, 7), (50, 19.0, 19.0, 7),
        (50.6, 11.2, 11.2, 2), (56.0, 11.2, 11.2, 2), (56.4, 10.8, 10.8, 2)]
GINT = [(56.4, 8.6, 8.6, 2), (55.8, 8.2, 8.2, 2), (50.4, 8.2, 8.2, 2), (47.0, 17.5, 17.5, 6), (45.0, 19.6, 19.6, 6.5), (10.0, 19.6, 19.6, 6.5), (9.0, 18.4, 18.4, 6)]
def greek_pieza():
    hexc = SP['ink']
    v = solido_perfil('frasco', GEXT + GINT, m_vidrio())
    nivel = 38.0
    prof = [(9.12, 18.28, 18.28, 6), (10.1, 19.48, 19.48, 6.5), (nivel - 0.5, 19.48, 19.48, 6.5), (nivel, 18.0, 18.0, 6.5)]
    solido_perfil('tinta', prof, m_tinta(hexc, dens_de(hexc)))
    # tapón cuadrado de cristal acrílico grueso con núcleo negro y medalla dorada
    t = solido_perfil('tapa', [(56.8, 12.5, 12.5, 6), (57.3, 13.6, 13.6, 6), (58.2, 14.0, 14.0, 6), (75.2, 14.0, 14.0, 6), (76.0, 13.5, 13.5, 6), (76.3, 12.4, 12.4, 6)], m_vidrio())
    solido_perfil('tapa_nucleo', [(57.0, 10.0, 10.0, 5), (72.5, 10.0, 10.0, 5), (73.0, 9.4, 9.4, 5)], NEGRO())
    med = lathe2('medalla', [(76.3, 0), (76.3, 6.0), (76.6, 6.0), (76.7, 0)], ORO(), seg=96)
    if SP.get('label'):
        etiqueta(v, TEX + SP['label'] + '.png', TEX + SP['label'] + '_oro.png', 36, 30, 27.0)
    if SP.get('caja'):
        objs = [o for o in sc.objects if o.type == 'MESH']; grupo(objs, (-28, -26, 0), 0)
        c = caja('caja', 58, 58, 64, TEX + SP['caja'] + '.png', TEX + SP['caja'] + '_tapa.png'); c.location = (26, 16, 0); c.rotation_euler = (0, 0, math.radians(-8))

def cartucho(name, hexc, lleno=1.0):
    o = lathe2(name, [(0, 0), (0, 3.0), (0.8, 3.5), (58, 3.5), (61, 2.9), (63.5, 2.6), (64, 0)], m_claro('cartucho', 0.12, ior=1.08), seg=64)
    ink = lathe2(name + '_tinta', [(1.0, 0), (1.0, 2.95), (1.0 + 54 * lleno, 2.95), (1.0 + 54 * lleno, 0)], m_tinta(hexc, min(0.3, dens_de(hexc) * 3)), seg=48)
    ink.parent = o; return o
def cart10_pieza():
    c = caja('caja', 58, 14, 78, TEX + SP['caja'] + '.png', None, r=0.5); c.rotation_euler = (0, 0, math.radians(4))
    for i in range(2):   # dos cartuchos acostados al frente
        o = cartucho(f'cart_{i}', SP['ink']); o.rotation_euler = (0, math.radians(90), math.radians(-14 + 10 * i)); o.location = (-22 + 6 * i, -22 - 8 * i, 3.5)
def blister_pieza():
    c = caja('carton', 50, 1.0, 110, TEX + SP['caja'] + '.png', None, r=0.2)
    burbuja = solido_perfil('burbuja', [(4.6, 14.5, 3.0, 4), (5.0, 15.5, 4.2, 4), (68.0, 15.5, 4.2, 4), (68.4, 14.5, 3.0, 4), (68.1, 14.2, 2.7, 4), (67.7, 15.2, 3.9, 4), (5.3, 15.2, 3.9, 4), (4.9, 14.2, 2.7, 4)], m_claro('blister', 0.02, ior=1.04), seg=128)
    burbuja.location = (0, -3.6, 0)
    if os.environ.get('TDL_SINB'): burbuja.hide_render = True
    for i in range(2):
        o = cartucho(f'cart_{i}', SP['ink']); o.location = (-6.5 + 13 * i, -4.0, 5.5)
    for o in [o for o in sc.objects if o.type == 'MESH' and o.parent is None]:
        pass
    em = grupo([o for o in sc.objects if o.type == 'MESH' and o.parent is None], (0, 0, 0)); em.rotation_euler = (math.radians(-6), 0, 0)
def caja_sola_pieza():
    sx, sy, sz = SP['dims']; c = caja('caja', sx, sy, sz, TEX + SP['caja'] + '.png', None, r=0.7); c.rotation_euler = (0, 0, math.radians(-6))
def portaplumas_pieza():
    base = solido_perfil('base', [(0, 42, 42, 3), (0.6, 45.4, 45.4, 3), (2, 46, 46, 3), (11, 46, 46, 3), (15, 43, 43, 3), (17, 38, 38, 3), (17.2, 1, 1, 3)], NEGRO())
    placa = solido_perfil('placa', [(17.0, 19.6, 16.6, 8), (17.4, 20, 17, 8), (17.9, 20, 17, 8), (18.1, 19.4, 16.4, 8)], ORO())
    lathe2('eje', [(17, 0), (17, 4.6), (26, 4.6), (26.6, 5.4), (28.5, 5.4), (29, 0)], ORO(), seg=96)
    emb = lathe2('embudo', [(27, 0), (27, 5.0), (40, 6.0), (70, 8.0), (72, 8.2), (72.4, 7.4), (72.4, 0)], NEGRO(), seg=128)
    hueco = lathe2('hueco', [(50, 0), (50, 6.6), (72.6, 7.4), (72.6, 0)], m_plastico((0, 0, 0), 0.5, name='hueco'), seg=96)
    g = grupo([emb, hueco], (0, 0, 0)); g.rotation_euler = (math.radians(-22), 0, 0); g.location = (0, 0, 2)
def convertidor_pieza():
    m = ORO() if SP['metal'] == 'oro' else PLATA()
    lathe2('cuerpo', [(0, 0), (0, 3.6), (8, 3.6), (8.5, 3.9), (44, 3.9), (44.5, 3.6), (52, 3.6), (52, 0)], m_claro(), seg=96)
    lathe2('piston', [(12, 0), (12, 3.3), (15, 3.3), (15, 1.3), (44, 1.3), (44, 0)], m_plastico((0.02, 0.02, 0.022), 0.3, name='piston'), seg=64)
    lathe2('embolo', [(44, 0), (44, 3.0), (66, 3.0), (66.4, 2.4), (66.5, 0)], m, seg=96)
    lathe2('anillo', [(44, 0), (44, 4.05), (52, 4.05), (52, 0)], m, seg=96)
def convertidor_laban_pieza():
    deluxe = SP.get('deluxe'); N = NEGRO(); P = PLATA(); C = m_claro()
    lathe2('boquilla', [(0, 0), (0, 2.6), (6, 2.9), (7, 3.6), (9, 3.6), (9, 0)], N if deluxe else C, seg=96)
    lathe2('tubo', [(9, 0), (9, 4.1), (50, 4.1), (50, 0)], C, seg=96)
    lathe2('piston', [(14, 0), (14, 3.6), (17, 3.6), (17, 1.6), (50, 1.6), (50, 0)], N if deluxe else P, seg=64)
    lathe2('banda', [(50, 0), (50, 4.4), (58, 4.4), (58, 0)], P, seg=96)
    if deluxe:
        prof = [(58, 0), (58, 4.2)]
        for k in range(10):
            y = 59 + k * 1.6; prof += [(y, 4.2), (y + 0.4, 3.8), (y + 1.2, 3.8), (y + 1.6, 4.2)]
        prof += [(75, 4.0), (75.6, 3.2), (75.8, 0)]; lathe2('perilla', prof, N, seg=96)
    else:
        prof = [(58, 0), (58, 3.4), (59, 3.4)]
        for k in range(14):
            y = 59 + k * 1.0; prof += [(y + 0.5, 3.8), (y + 1.0, 3.4)]
        prof += [(74, 3.4), (74.5, 2.6), (74.7, 0)]; lathe2('perilla', prof, P, seg=96)
def tintero_pieza():
    ext = [(0, 29.2, 29.2, 9), (0.6, 30.6, 30.6, 9), (1.8, 31, 31, 9), (50.2, 31, 31, 9), (51.4, 30.2, 30.2, 9), (52, 28, 28, 9), (52, 15.6, 15.6, 2)]
    inn = [(52, 15.4, 15.4, 2), (12, 15.4, 15.4, 2), (10.6, 14.0, 14.0, 2), (10.4, 0.5, 0.5, 2)]
    vt = m_vidrio(); vt.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = float(os.environ.get('TDL_IOR_T', '1.33'))
    solido_perfil('frasco', ext + inn, vt, seg=256)
    tc_ = SP.get('ink', '#4a90d8')
    lathe2('tinta', [(10.7, 0), (10.7, 13.9), (12.0, 15.28), (30.0, 15.28), (30.4, 14.0), (30.5, 0)], m_tinta(tc_, dens_de(tc_) * 4), seg=128)
    P = PLATA()
    lathe2('cuello', [(51.5, 15.6), (51.5, 19.5), (55.5, 19.5), (56, 18.8), (56, 15.6)], P, seg=128)
    lathe2('tapa', [(56, 0), (56, 18.5), (57.5, 18.8), (60, 17.5), (63, 14.0), (65.5, 9.5), (66.5, 8.6), (67, 7.2),
                   (71, 7.2), (71.6, 7.8), (74.5, 7.8), (75, 6.8), (75.3, 0)], P, seg=128)
    lathe2('aro_tapa', [(70.2, 0), (70.2, 7.35), (71.4, 7.35), (71.4, 0)], NEGRO(), seg=96)
{'frasco60': frasco60_pieza, 'greek': greek_pieza, 'cart10': cart10_pieza, 'blister': blister_pieza, 'caja_sola': caja_sola_pieza,
 'portaplumas': portaplumas_pieza, 'convertidor': convertidor_pieza, 'convertidor_laban': convertidor_laban_pieza, 'tintero': tintero_pieza}.get(TIPO, lambda: None)()
if SP.get('incl'):
    _o = [o for o in sc.objects if o.type == 'MESH' and o.parent is None]
    _g = grupo(_o, (0, 0, 0)); _g.rotation_euler = (0, math.radians(SP['incl']), 0)
    bpy.context.view_layer.update()
    _z = min((o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' for c in o.bound_box); _g.location.z -= _z
if TIPO == 'kit_mezclar':
    PIEZA = 'kit_mezclar'
if TIPO == 'kit_mezclar':
    c = caja('caja', 104, 64, 56, TEX + 'caja_kit_frente.png', TEX + 'caja_kit_tapa.png', r=0.7); c.location = (-34, 18, 0); c.rotation_euler = (0, 0, math.radians(6))
    hd = m_hdpe()
    for i, (x, y) in enumerate(((40, 2), (70, 14))):
        b = lathe(f'frasquito_{i}', [(0, 10.5), (0.6, 12.2), (2, 12.8), (30, 12.8), (33.5, 10.8), (35, 8.0), (36, 7.6), (41, 7.6)], hd)
        t = lathe(f'tapita_{i}', [(39.5, 9.6), (40, 10.2), (52, 10.2), (52.8, 9.4), (53.1, 0.0)], hd)
        ob = [b, t]
        if i == 0:   # etiqueta azul del solvente
            bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=12.9, depth=16, location=(0, 0, 15)); e = bpy.context.object
            me = e.data; bm = bmesh.new(); bm.from_mesh(me)
            for fc in [fc for fc in bm.faces if abs(fc.normal.z) > 0.5 or fc.calc_center_median().y > 2]: bm.faces.remove(fc)
            uvl = bm.loops.layers.uv.verify()
            for fc in bm.faces:
                for lp in fc.loops:
                    c3 = lp.vert.co; lp[uvl].uv = (0.5 + c3.x / 25.0, (c3.z + 8) / 16)
            bm.to_mesh(me); bm.free(); e.data.materials.append(m_imagen('solvente', TEX + 'kit_solvente.png', rough=0.35, alfa=False))
            for p in e.data.polygons: p.use_smooth = True
            ob.append(e)
        grupo(ob, (x - 34, y - 28, 0))
    vid = m_plastico((0.97, 0.98, 0.99), 0.05, name='pipeta'); vid.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1.0
    for i in range(2):   # pipetas acostadas al frente
        p = lathe(f'pipeta_{i}', [(0, 0.3), (1, 1.0), (40, 2.2), (44, 4.2), (52, 4.6), (58, 4.0), (60, 2.5), (60.5, 0.0)], vid, seg=48)
        p.rotation_euler = (0, math.radians(90), math.radians(-12 - 6 * i)); p.location = (6 + 8 * i, -46 - 10 * i, 4.8)

# ---------- escena: luz de estudio cálida sobre azul noche, como las plumas ----------
objs = [o for o in sc.objects if o.type == 'MESH']
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
vs = [o.matrix_world @ Vector(c) for o in objs for c in o.evaluated_get(deps).bound_box]
lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)]); C = (lo + hi) / 2; E = hi - lo
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, lo.z)); piso = bpy.context.object; piso.is_shadow_catcher = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (*lin('#161c36'), 1); bg.inputs[1].default_value = 1.0
# reflejos y lo que se ve a través del vidrio: estudio suave (techo claro, horizonte medio, piso oscuro); la cámara sigue viendo el azul noche
wn = w.node_tree; WL = wn.links
ENV = float(os.environ.get('TDL_ENV', '1.0'))
lp = wn.nodes.new('ShaderNodeLightPath'); tcw = wn.nodes.new('ShaderNodeTexCoord'); sep = wn.nodes.new('ShaderNodeSeparateXYZ')
WL.new(tcw.outputs['Generated'], sep.inputs[0])
ramp = wn.nodes.new('ShaderNodeValToRGB'); rr = ramp.color_ramp
rr.elements[0].position = 0.0; rr.elements[0].color = (0.09, 0.09, 0.11, 1); rr.elements[1].position = 1.0; rr.elements[1].color = (0.95, 0.9, 0.84, 1)
e2 = rr.elements.new(0.5); e2.color = (0.22, 0.22, 0.25, 1); e3 = rr.elements.new(0.62); e3.color = (0.55, 0.53, 0.52, 1)
mr = wn.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
WL.new(sep.outputs['Z'], mr.inputs['Value']); WL.new(mr.outputs['Result'], ramp.inputs['Fac'])
bg2 = wn.nodes.new('ShaderNodeBackground'); bg2.inputs[1].default_value = ENV; WL.new(ramp.outputs['Color'], bg2.inputs['Color'])
mx = wn.nodes.new('ShaderNodeMixShader'); WL.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); WL.new(bg2.outputs[0], mx.inputs[1]); WL.new(bg.outputs[0], mx.inputs[2])
WL.new(mx.outputs[0], wn.nodes['World Output'].inputs['Surface'])
def area(name, loc, e, sx, sy, color=(1, 1, 1), mira=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = e; l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.color = color
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = (mira or C) - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o
R = max(E) * 2.2
area('key', C + Vector((-1.0, -1.2, 1.1)) * R, 9.0e5 * (R / 300) ** 2, R * 0.9, R * 0.9, (1.0, 0.9, 0.78))
area('fill', C + Vector((1.3, -1.0, 0.35)) * R, 2.4e5 * (R / 300) ** 2, R * 1.2, R * 1.2, (0.86, 0.9, 1.0))
area('franja_i', C + Vector((-0.9, 0.7, 0.25)) * R, 3.6e5 * (R / 300) ** 2, R * 0.12, R * 1.1, (0.9, 0.93, 1.0))   # filos del vidrio
area('franja_d', C + Vector((0.9, 0.7, 0.25)) * R, 3.6e5 * (R / 300) ** 2, R * 0.12, R * 1.1, (0.9, 0.93, 1.0))
area('top', C + Vector((0, 0.15, 1.6)) * R, 2.2e5 * (R / 300) ** 2, R * 1.2, R * 0.5, (1.0, 0.95, 0.88))
area('fondo', C + Vector((0, 1.4, 0.1)) * R, 1.6e5 * (R / 300) ** 2, R * 0.9, R * 0.6, (1.0, 0.92, 0.8))   # brillo a través del vidrio y la tinta
# tarjeta luminosa detrás (no la ve la cámara, sí se ve a través del vidrio): la tinta brilla con su color en bordes y menisco
bpy.ops.mesh.primitive_plane_add(size=1); card = bpy.context.object; card.name = 'tarjeta_fondo'
card.scale = (max(E.x, E.y) * 2.6, E.z * 2.2, 1); card.rotation_euler = (math.radians(90), 0, 0)
card.location = (C.x, C.y + max(E.x, E.y) * 1.6, lo.z + E.z * 0.55)
cm = bpy.data.materials.new('card'); cm.use_nodes = True; cn = cm.node_tree
em = cn.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = float(os.environ.get('TDL_CARD', '2.2')); em.inputs['Color'].default_value = (1.0, 0.93, 0.84, 1)
gr = cn.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; mp = cn.nodes.new('ShaderNodeMapping'); tc = cn.nodes.new('ShaderNodeTexCoord')
mp.inputs['Location'].default_value = (0.5, 0.5, 0); cn.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
mp.inputs['Location'].default_value = (-0.0, -0.0, 0)
mt = cn.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'
cn.links.new(em.outputs[0], cn.nodes['Material Output'].inputs['Surface']); card.data.materials.append(cm)
card.visible_camera = False; card.visible_shadow = False; card.visible_diffuse = False
cd = bpy.data.cameras.new('cam'); cd.lens = 85; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
for dv in pr.devices: dv.use = (dv.type != 'CPU')
sc.cycles.device = 'GPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.adaptive_threshold = 0.01
sc.cycles.max_bounces = 24; sc.cycles.transmission_bounces = 20; sc.cycles.volume_bounces = 4; sc.cycles.glossy_bounces = 8
if TIPO == 'tintero':   # el cristal grueso refleja el piso en sombra: que vea el estudio claro en su lugar
    piso.visible_glossy = False; piso.visible_transmission = False
    rr.elements[0].color = (0.2, 0.2, 0.23, 1); e2.color = (0.3, 0.3, 0.33, 1)
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.cycles.blur_glossy = 0.6
sc.render.resolution_x = 1920; sc.render.resolution_y = 2400; sc.render.film_transparent = True
sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
sc.view_settings.exposure = 0.15
if '--solo-escena' in a:
    bpy.ops.wm.save_as_mainfile(filepath=OUTB + '.blend'); sys.exit(0)
for nombre, az in (('frente', 0.0), ('tres_cuartos', math.radians(30))):
    el = math.radians(EL)
    FR = SP.get('frac', 0.70); size = max(E.z / FR, max(E.x, E.y) * 1.05 / (0.84 * 0.8) * (0.70 / FR))
    dist = size / 2 / math.tan(math.atan(18 / 85))
    tgt = Vector((C.x, C.y, C.z))
    cam.location = tgt + Vector((dist * math.cos(el) * math.sin(az), -dist * math.cos(el) * math.cos(az), dist * math.sin(el)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUTB}-{nombre}.png'; bpy.ops.render.render(write_still=True)
print('RENDER_OK', OUTB)
