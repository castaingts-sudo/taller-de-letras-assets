"""Tintas v2 (prueba): frasco Platinum 60cc con vidrio sólido, tinta en volumen, tapón estriado, etiquetas vectoriales.
Blender -b -P tinta_v2.py -- <pieza> <salida_base> [--samples N] [--solo-escena]
piezas: mixable_aqua | choukuro | classic_cassis | kit_mezclar"""
import bpy, bmesh, math, sys, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
PIEZA, OUTB = a[0], a[1]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 256
D = os.path.dirname(os.path.abspath(__file__)); TEX = D + '/tex/'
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
    va = nt.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (*lin(hexc), 1); va.inputs['Density'].default_value = dens
    nt.links.new(va.outputs[0], nt.nodes['Material Output'].inputs['Volume']); return m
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
    me = o.data; mf = m_carton(frente_png, name + '_frente'); mt = m_carton(tapa_png, name + '_tapa'); me.materials.append(mf); me.materials.append(mt)
    bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); f.material_index = 1 if ax == 2 else 0
        for lp in f.loops:
            c = lp.vert.co
            if ax == 1: u = (c.x / sx + 0.5) if n.y < 0 else (0.5 - c.x / sx); v = c.z / sz
            elif ax == 0: u = (c.y / sy + 0.5) if n.x > 0 else (0.5 - c.y / sy); v = c.z / sz
            else: u = c.x / sx + 0.5; v = c.y / sy + 0.5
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

# ---------- piezas ----------
if PIEZA == 'mixable_aqua':
    f = frasco('#22b8de', 0.022); etiqueta(f, TEX + 'mixable.png', TEX + 'mixable_oro.png', 40, 23.1, 24.0)
elif PIEZA == 'choukuro':
    f = frasco('#0b0b0c', 0.25); etiqueta(f, TEX + 'choukuro.png', TEX + 'choukuro_oro.png', 40, 23.1, 24.0)
elif PIEZA == 'classic_cassis':
    f = frasco('#8a2346', 0.06); etiqueta(f, TEX + 'classic_cassis.png', None, 34, 21.2, 23.5)
    objs = [o for o in sc.objects if o.type == 'MESH']; grupo(objs, (-30, -26, 0), 0)
    c = caja('caja', 66, 66, 82, TEX + 'caja_classic_cassis.png', TEX + 'caja_classic_cassis_tapa.png'); c.location = (24, 16, 0); c.rotation_euler = (0, 0, math.radians(-8))
elif PIEZA == 'kit_mezclar':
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
cd = bpy.data.cameras.new('cam'); cd.lens = 85; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
for dv in pr.devices: dv.use = (dv.type != 'CPU')
sc.cycles.device = 'GPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.adaptive_threshold = 0.01
sc.cycles.max_bounces = 24; sc.cycles.transmission_bounces = 20; sc.cycles.volume_bounces = 4; sc.cycles.glossy_bounces = 8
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
    el = math.radians(24 if PIEZA == 'kit_mezclar' else 13)
    size = max(E.z / 0.70, max(E.x, E.y) * 1.05 / (0.84 * 0.8))
    dist = size / 2 / math.tan(math.atan(18 / 85))
    tgt = Vector((C.x, C.y, C.z))
    cam.location = tgt + Vector((dist * math.cos(el) * math.sin(az), -dist * math.cos(el) * math.cos(az), dist * math.sin(el)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUTB}-{nombre}.png'; bpy.ops.render.render(write_still=True)
print('RENDER_OK', OUTB)
