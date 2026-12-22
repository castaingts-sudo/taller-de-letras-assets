# Platinum #3776 Celluloid Chinkin (6afbceab9916ea11a21168f1) — modelo para el inicio del sitio.
# Blender 5.2 sin ventana:  Blender -b --factory-startup -P chinkin.py -- [--render vista] [--samples N]
# Contrato pens3d.js: 1 u = 1 mm, eje Z (= Y glTF), plumín hacia +Z, cerrada y centrada;
# nodos cap (clip y banda dentro), barrel, section, nib, feed, converter.
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Vector, Matrix
AQ = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda n, d, c=str: c(argv[argv.index(n) + 1]) if n in argv else d
bpy.ops.wm.read_factory_settings(use_empty=True)
U0 = (-17.5 + 122.0) / 2            # centro de la pluma cerrada (u del remate del capuchón -17.5 al final 122)
z = lambda u: U0 - u
SEG = 192
VREP = 88.0                         # la textura del celuloide repite cada 88 mm a lo largo

# ------------------------------------------------------------------ materiales
def principled(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; return m, nt, b
def img(path, cs='sRGB'):
    i = bpy.data.images.load(path); i.colorspace_settings.name = cs; return i
def metal(name, col, rough):
    m, nt, b = principled(name)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = rough
    return m
def resina(name, col, rough=0.3, coat=1.0):
    m, nt, b = principled(name)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.04
    return m
def con_textura(m, nt, b, color, orm=None):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(color); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if orm:
        o = nt.nodes.new('ShaderNodeTexImage'); o.image = img(orm, 'Non-Color')
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(o.outputs['Color'], sp.inputs[0])
        nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    return t

RHODIO = (0.80, 0.81, 0.83)
m_cel, nt, b = principled('celuloide_chinkin'); con_textura(m_cel, nt, b, AQ + '/chinkin_color.jpg', AQ + '/chinkin_orm.jpg')
b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.035
m_secc = resina('seccion_azul', (0.010, 0.022, 0.12), 0.22)
m_plata = metal('trim_plata', RHODIO, 0.08)
m_banda, nt, b = principled('banda_grabada'); con_textura(m_banda, nt, b, AQ + '/banda.jpg')
b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = 0.12
m_nib, nt, b = principled('plumin_rodio'); t = con_textura(m_nib, nt, b, AQ + '/plumin_rodio.png')
b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = 0.1
nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
m_feed = resina('alimentador_negro', (0.012, 0.012, 0.014), 0.45, 0.0)
m_tubo, nt, b = principled('convertidor_transparente')
b.inputs['Base Color'].default_value = (0.95, 0.96, 0.97, 1); b.inputs['Roughness'].default_value = 0.04
b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.49
m_tinta = resina('tinta_azul_negra_conv', (0.006, 0.010, 0.05), 0.1, 0.0)
m_int = metal('metal_interior', (0.72, 0.73, 0.75), 0.22)
m_sello = resina('sello_negro', (0.02, 0.02, 0.02), 0.5, 0.0)
m_dentro = resina('interior_oscuro', (0.01, 0.012, 0.03), 0.6, 0.0)

# ------------------------------------------------------------------ geometría
def lathe(name, prof, mats, seg=SEG, v_rep=VREP, parent=None, ang=30):
    """prof = [(u, r, imat)]; imat indexa mats para la cara que empieza en ese punto. UV: x = vuelta, y = u/v_rep."""
    n = len(prof)
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    rows = []
    for (u, r, _) in prof:
        rows.append([bm.verts.new((r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z(u))) for j in range(seg)])
    for i in range(n - 1):
        for j in range(seg):
            j2 = (j + 1) % seg
            try: f = bm.faces.new((rows[i][j], rows[i][j2], rows[i + 1][j2], rows[i + 1][j]))
            except ValueError: continue
            f.material_index = prof[i][2]; f.smooth = True
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                lp[uvl].uv = (jj / seg, -prof[ii][0] / v_rep)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for e in me.edges: pass
    bm = bmesh.new(); bm.from_mesh(me)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(ang): e.smooth = False
    bm.to_mesh(me); bm.free()
    if parent: ob.parent = parent
    return ob

def domo(u_ini, u_fin, r0, r_borde=0.0, k=10, plano=0.0):
    """casquete de u_ini (radio r0) a u_fin (punta); plano>0 aplana la punta."""
    out = []
    for i in range(1, k + 1):
        t = i / k; a = t * math.pi / 2
        out.append((u_ini + (u_fin - u_ini) * (math.sin(a) * (1 - plano) + plano * t), r0 * math.cos(a) * (1 - plano * 0.0) if t < 1 else 0.0))
    return out

def rosca(u0, u1, r_ext, r_int, paso=0.75):
    pts = []; u = u0
    while u < u1 - paso:
        pts += [(u, r_int), (u + paso * 0.2, r_ext), (u + paso * 0.5, r_ext), (u + paso * 0.7, r_int)]; u += paso
    return pts

# --- cuerpo (barrel): de la rosca (u 41) al final (u 122), hueco por dentro
# medidas: cerrada 139.5, capuchón Ø15.5, cuerpo Ø13.9 (ficha Platinum)
B = [(41.0, 6.0, 0), (41.0, 6.45, 0), (41.6, 6.6, 0), (44.0, 6.75, 0), (52.0, 6.9, 0), (62.0, 6.95, 0), (80.0, 6.8, 0), (96.0, 6.45, 0),
     (106.0, 6.0, 0), (112.0, 5.45, 0), (116.0, 4.85, 0)]
B += [(116.0 + 6.0 * math.sin(a), 4.85 * math.cos(a), 0) for a in np.linspace(0.12, math.pi / 2, 10)]
B = B[:1] + B[1:]
dentro_b = [(96.0, 0.0, 1), (96.0, 5.4, 1), (44.0, 5.85, 1), (41.0, 6.0, 1)]
barrel = lathe('barrel', dentro_b + B[1:], [m_cel, m_dentro])

# --- capuchón: banda grabada en la boca, celuloide, aro del clip y remate azul redondeado
dome = [(-12.5 - 5.0 * math.sin(a), 6.35 * math.cos(a) ** 0.85, 0) for a in np.linspace(math.pi / 2, 0.15, 12)]
cap_pts = dome + [(-12.5, 6.35, 0), (-9.6, 6.62, 2), (-9.6, 6.86, 2), (-8.6, 6.86, 2), (-8.6, 6.72, 0), (-2.0, 7.05, 0), (6.0, 7.35, 0),
           (18.0, 7.62, 0), (30.0, 7.72, 0), (38.9, 7.74, 1), (38.9, 7.86, 1), (44.5, 7.86, 2), (44.5, 6.95, 3)]
cap = lathe('cap', cap_pts + [(44.0, 6.95, 3), (-3.0, 6.5, 3), (-3.0, 0.0, 3)], [m_cel, m_banda, m_plata, m_dentro])
# la banda usa su propia textura: UV de la banda = vuelta x (u-37.2)/7.3
me = cap.data; uvl = me.uv_layers['UVMap']
for p in me.polygons:
    if p.material_index == 1:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co; u = U0 - v.z
            uvl.data[li].uv = (uvl.data[li].uv[0], 1 - (u - 38.9) / 5.6 if True else 0)

def cap_r(u):
    pts = sorted([(p[0], p[1]) for p in cap_pts if -9.6 <= p[0] <= 44.5 and p[2] == 0])
    us = [p[0] for p in pts]; rs = [p[1] for p in pts]
    return float(np.interp(u, us, rs))

# --- clip: barra pulida con lomo redondo y remate de bola, sale del aro de arriba
def clip():
    bm = bmesh.new(); NU = 70; NA = 20
    us = np.linspace(-9.4, 26.5, NU); rows = []
    for u in us:
        t = (u + 9.4) / 35.9
        w = 4.1 - 0.5 * t                                      # ancho
        th = 1.75
        gap = 0.35 if u > -6 else 0.35 * max(0, (u + 9.4) / 3.4)
        if u > 24.0: w *= math.sqrt(max(0.02, 1 - ((u - 24.0) / 2.6) ** 2)); th *= 0.75 + 0.25 * math.sqrt(max(0, 1 - ((u - 24.0) / 2.6) ** 2))
        rb = cap_r(min(u, 38.0)) + gap if u > -8.6 else 6.86 + 0.02
        ring = []
        for k in range(NA):
            a = 2 * math.pi * k / NA
            x = (w / 2) * math.cos(a); y = (th / 2) * math.sin(a) * (1.0 if math.sin(a) > 0 else 0.55)
            ring.append(bm.verts.new((x, rb + th / 2 + y, z(u))))
        rows.append(ring)
    for i in range(NU - 1):
        for k in range(NA):
            f = bm.faces.new((rows[i][k], rows[i][(k + 1) % NA], rows[i + 1][(k + 1) % NA], rows[i + 1][k])); f.smooth = True
    for r in (rows[0], rows[-1][::-1]):
        f = bm.faces.new(r); f.smooth = True
    me = bpy.data.meshes.new('clip'); bm.to_mesh(me); bm.free(); me.materials.append(m_plata)
    ob = bpy.data.objects.new('clip', me); bpy.context.scene.collection.objects.link(ob)
    return ob
cl = clip(); cl.parent = cap

# --- sección: aro de rodio al plumín, sección azul, aro, rosca azul
S = [(21.0, 4.6, 1), (21.0, 4.9, 1), (22.1, 4.92, 0), (22.7, 5.05, 0), (25.0, 4.95, 0), (28.0, 5.1, 0), (30.6, 5.35, 1), (30.6, 5.65, 1),
     (31.6, 5.65, 0), (31.6, 5.55, 0)]
S += [(u, r, 0) for u, r in rosca(31.8, 40.6, 5.95, 5.6)]
S += [(40.6, 5.95, 0), (41.0, 5.95, 0), (41.0, 3.6, 2), (34.0, 3.6, 2), (34.0, 0.0, 2)]
dentro_s = [(17.5, 3.9, 2)]
section = lathe('section', S, [m_secc, m_plata, m_dentro])

# --- plumín: lámina curva (arco alrededor del eje) con grabado y corazón calado
def plumin():
    tab = [(0, 0.25), (1.5, 0.8), (4, 1.6), (8, 2.6), (12, 3.4), (15, 3.9), (18, 4.3), (21, 4.55), (30, 4.55)]
    rn_t = [(0, 2.6), (4, 4.0), (8, 5.0), (12, 5.6), (21, 6.0), (30, 6.0)]
    cr_t = [(0, 0.75), (3, 1.35), (6, 1.95), (10, 2.6), (14, 3.1), (18, 3.45), (21, 3.6), (30, 3.6)]
    half = lambda u: float(np.interp(u, *zip(*tab))); rn = lambda u: float(np.interp(u, *zip(*rn_t))); cr = lambda u: float(np.interp(u, *zip(*cr_t)))
    us = np.concatenate([np.linspace(0, 6, 40), np.linspace(6.2, 30, 80)]); NX = 36; th = 0.32
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); top = []; bot = []
    for u in us:
        r = rn(u); w = half(u); phi = min(w / r, 1.45); yc = cr(u) - r      # centro del arco bajo el eje: corona a cr(u)
        rt, rb_ = [], []
        for k in range(NX + 1):
            p = -phi + 2 * phi * k / NX
            s = r * p
            rt.append((bm.verts.new((r * math.sin(p), yc + r * math.cos(p), z(u))), s, u))
            rb_.append((bm.verts.new(((r - th) * math.sin(p), yc + (r - th) * math.cos(p), z(u))), s, u))
        top.append(rt); bot.append(rb_)
    def quad(a, b, c, d, flip=False):
        vs = (a, b, c, d) if not flip else (d, c, b, a)
        f = bm.faces.new([v[0] for v in vs]); f.smooth = True
        for lp, v in zip(f.loops, vs): lp[uvl].uv = ((4.8 - v[1]) / 9.6, 1 - v[2] / 30.0)
        return f
    for i in range(len(us) - 1):
        for k in range(NX):
            quad(top[i][k], top[i + 1][k], top[i + 1][k + 1], top[i][k + 1])
            quad(bot[i][k], bot[i + 1][k], bot[i + 1][k + 1], bot[i][k + 1], flip=True)
        for k in (0, NX):
            quad(top[i][k], bot[i][k], bot[i + 1][k], top[i + 1][k], flip=(k == NX))
    for k in range(NX):
        quad(top[0][k], top[0][k + 1], bot[0][k + 1], bot[0][k], flip=False)
    me = bpy.data.meshes.new('nib'); bm.to_mesh(me); bm.free(); me.materials.append(m_nib)
    ob = bpy.data.objects.new('nib', me); bpy.context.scene.collection.objects.link(ob)
    return ob
nib = plumin()

# --- alimentador: ebonita negra con aletas finas por abajo
F = [(1.2, 0.0, 0), (1.2, 0.45, 0), (3.0, 1.2, 0), (6.0, 1.9, 0), (9.5, 2.35, 0)]
u = 9.8
while u < 20.0:
    F += [(u, 2.4, 0), (u + 0.18, 3.05, 0), (u + 0.42, 3.05, 0), (u + 0.6, 2.4, 0)]; u += 0.72
F += [(20.2, 2.5, 0), (20.6, 3.75, 0), (33.0, 3.75, 0), (33.0, 0.0, 0)]
feed = lathe('feed', F, [m_feed], seg=96)
cr_t = [(0, 0.75), (3, 1.35), (6, 1.95), (10, 2.6), (14, 3.1), (18, 3.45), (21, 3.6), (40, 3.6)]
for v in feed.data.vertices:          # lo de arriba queda bajo la cara interior del plumín (0.32 de lámina + 0.12 de aire)
    uu = U0 - v.co.z; lim = float(np.interp(uu, *zip(*cr_t))) - 0.44
    if v.co.y > lim: v.co.y = lim
bpy.context.view_layer.objects.active = feed

# --- convertidor Platinum: tubo transparente grueso, collarín y perilla de metal, émbolo y tinta
CONV_U0 = 34.0
conv = lathe('converter', [(CONV_U0 + 8.0, 3.05, 0), (CONV_U0 + 8.0, 3.55, 0), (CONV_U0 + 60.0, 3.55, 0), (CONV_U0 + 60.0, 2.85, 0),
                           (CONV_U0 + 8.0, 2.85, 0)], [m_tubo], seg=96)
lathe('conv_collarin', [(CONV_U0, 0.0, 0), (CONV_U0, 2.0, 0), (CONV_U0 + 0.6, 2.4, 0), (CONV_U0 + 4.0, 2.4, 0), (CONV_U0 + 4.0, 3.2, 0),
                        (CONV_U0 + 8.8, 3.2, 0), (CONV_U0 + 8.8, 3.75, 0), (CONV_U0 + 10.2, 3.75, 0), (CONV_U0 + 10.2, 2.9, 0)],
      [m_int], seg=96, parent=conv)
K = [(CONV_U0 + 59.4, 2.9, 0), (CONV_U0 + 59.4, 3.75, 0), (CONV_U0 + 61.0, 3.75, 0), (CONV_U0 + 61.0, 3.35, 0)]
uk = CONV_U0 + 61.0
while uk < CONV_U0 + 69.0:
    K += [(uk, 3.35, 0), (uk + 0.25, 3.6, 0), (uk + 0.55, 3.6, 0), (uk + 0.8, 3.35, 0)]; uk += 0.8
K += [(CONV_U0 + 69.2, 3.35, 0), (CONV_U0 + 70.0, 2.6, 0), (CONV_U0 + 70.0, 0.0, 0)]
lathe('conv_perilla', K, [m_int], seg=96, parent=conv)
lathe('conv_varilla', [(CONV_U0 + 30.0, 0.0, 0), (CONV_U0 + 30.0, 0.9, 0), (CONV_U0 + 60.0, 0.9, 0), (CONV_U0 + 60.0, 0.0, 0)], [m_int], seg=32, parent=conv)
lathe('conv_piston', [(CONV_U0 + 27.0, 0.0, 0), (CONV_U0 + 27.0, 2.8, 0), (CONV_U0 + 28.2, 2.86, 0), (CONV_U0 + 29.4, 2.8, 0), (CONV_U0 + 30.6, 2.86, 0),
                      (CONV_U0 + 31.0, 2.6, 0), (CONV_U0 + 31.0, 0.0, 0)], [m_sello], seg=64, parent=conv)
lathe('conv_tinta', [(CONV_U0 + 8.2, 0.0, 0), (CONV_U0 + 8.2, 2.8, 0), (CONV_U0 + 27.0, 2.8, 0), (CONV_U0 + 27.0, 0.0, 0)], [m_tinta], seg=64, parent=conv)

# ------------------------------------------------------------------ orígenes: cada nodo con su origen en su centro (el sitio los mueve en Y)
def origen_centro(ob):
    zs = [v.co.z for v in ob.data.vertices]; c = (max(zs) + min(zs)) / 2
    ob.data.transform(Matrix.Translation((0, 0, -c))); ob.location.z += c
    for ch in ob.children: ch.matrix_parent_inverse = Matrix.Identity(4); ch.location.z -= c
for ob in (barrel, section, nib, feed):
    origen_centro(ob)
# hijos con matriz limpia
for ch in list(cap.children) + list(conv.children): ch.matrix_parent_inverse = Matrix.Identity(4)

GLB = opt('--glb', AQ + '/platinum_3776_chinkin_portada.glb')
if '--sin-glb' not in argv:
    for o in bpy.data.objects: o.select_set(o.type == 'MESH')
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', use_selection=False, export_apply=True,
                              export_image_format='AUTO', export_yup=True, export_texcoords=True, export_normals=True,
                              export_materials='EXPORT', export_cameras=False, export_lights=False,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                              export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12)
    print('GLB', GLB, os.path.getsize(GLB))
bpy.ops.wm.save_as_mainfile(filepath=AQ + '/chinkin.blend', compress=True)
