"""Render de tienda de una pieza: Blender -b -P render_tienda.py -- <glb> <t|-> <x|-> <salida_base> [--samples N]
Aplica color y textura como el sitio (t tiñe materiales 'cuerpo*'/'tinta*'; 'metal:#hex:r' pone metalness 1;
x reemplaza el baseColor de 'cuerpo'). Saca <salida_base>-cerrada.png y -abierta.png (1920x2400, alfa)."""
import bpy, sys, math, mathutils, os
a = sys.argv[sys.argv.index('--') + 1:]
GLB, T, X, OUTB = a[0], a[1], a[2], a[3]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 160
SOLO = a[a.index('--solo') + 1] if '--solo' in a else None
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
objs = {o.name: o for o in bpy.data.objects}

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

metal = None; hexc = None
if T != '-':
    if T.startswith('metal:'):
        _, hexc, r = T.split(':'); metal = float(r)
    else:
        hexc = T
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b: continue
    if m.name.startswith('cuerpo') or m.name.startswith('tinta'):
        if X != '-' and m.name.startswith('cuerpo'):
            tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(X)
            for l in list(nt.links):
                if l.to_socket == b.inputs['Base Color']: nt.links.remove(l)
            nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
        elif hexc:
            col = lin(hexc)
            src = [l.from_socket for l in nt.links if l.to_socket == b.inputs['Base Color']]
            if src:
                mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
                mix.inputs['Factor'].default_value = 1.0; mix.inputs['B'].default_value = (*col, 1)
                nt.links.new(src[0], mix.inputs['A']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
            else:
                b.inputs['Base Color'].default_value = (*col, 1)
        if metal is None and m.name.startswith('cuerpo') and b.inputs['Metallic'].default_value < 0.5:
            # resina: menos velo especular para que el dibujo se lea como en la foto
            b.inputs['Coat Weight'].default_value = min(b.inputs['Coat Weight'].default_value, 0.45)
            b.inputs['Specular IOR Level'].default_value = 0.3
        if metal is not None:
            b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = metal
            b.inputs['Coat Weight'].default_value = 0.0
        else:
            b.inputs['Coat Weight'].default_value = max(b.inputs['Coat Weight'].default_value, 0.6)
            b.inputs['Coat Roughness'].default_value = 0.04
            b.inputs['Roughness'].default_value = min(b.inputs['Roughness'].default_value, 0.3)

# raíz: empty que contiene la pluma (glTF Y arriba -> Blender Z; plumín hacia +Z)
root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
tops = [o for o in bpy.data.objects if o.parent is None and o is not root]
for o in tops: o.parent = root
pieces = [o for o in bpy.data.objects if o.type == 'MESH']
def bbox(objs):
    vs = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    return (mathutils.Vector([min(v[i] for v in vs) for i in range(3)]), mathutils.Vector([max(v[i] for v in vs) for i in range(3)]))

# piso que recibe sombra
bpy.ops.mesh.primitive_plane_add(size=2000); floor = bpy.context.object; floor.is_shadow_catcher = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.82, 0.86, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.12
def area(name, loc, e, s, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = e; l.size = s; l.color = col
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = mathutils.Vector((0, 0, 0)) - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
area('key', (-160, -120, 260), 5.2e5, 140)
area('fill', (220, -60, 140), 1.6e5, 260, (0.95, 0.97, 1))
area('rim', (60, 240, 160), 2.4e5, 120)
area('top', (0, 0, 400), 0.25e5, 400)

cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 85; cam_d.sensor_width = 36
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for dv in prefs.devices: dv.use = (dv.type != 'CPU'); print('DEV', dv.name, dv.type, dv.use)
sc.cycles.device = 'GPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.adaptive_threshold = 0.04; sc.render.use_persistent_data = True; sc.cycles.denoising_use_gpu = True
sc.render.resolution_x = 1920; sc.render.resolution_y = 2400
sc.render.film_transparent = True
WEBP = '--webp' in a
if WEBP:
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 90
else:
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
EXT = '.webp' if WEBP else '.png'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'

cap = objs.get('cap')
# --blend <ruta>: en vez de renderizar, cada toma queda congelada como un cuadro (1, 2, 3...) de una .blend
# autocontenida que la cola de Macs renderiza sin scripts (vigilante: -b --disable-autoexec -a)
BLEND = a[a.index('--blend') + 1] if '--blend' in a else None
TOMAS = []
def toma(nombre):
    if not BLEND:
        sc.render.filepath = OUTB + '-' + nombre + EXT; bpy.ops.render.render(write_still=True); return
    bpy.context.view_layer.update(); k = len(TOMAS) + 1; dups = []
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o is not floor and not o.hide_render and not o.name.startswith('v')]:
        d = bpy.data.objects.new(f'v{k}_{o.name}', o.data); sc.collection.objects.link(d); d.matrix_world = o.matrix_world.copy()
        dups.append(d)
    cd = cam_d.copy(); co = bpy.data.objects.new(f'v{k}_cam', cd); sc.collection.objects.link(co); co.matrix_world = cam.matrix_world.copy()
    m = sc.timeline_markers.new(nombre, frame=k); m.camera = co
    TOMAS.append((nombre, dups))
def cerrar_blend():
    if not BLEND: return
    n = len(TOMAS)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o is not floor and not o.name.startswith('v'):
            o.hide_render = True; o.hide_viewport = True
    for k, (nombre, dups) in enumerate(TOMAS, 1):
        for d in dups:
            for f in range(1, n + 1):
                d.hide_render = (f != k); d.keyframe_insert('hide_render', frame=f)
            if d.animation_data and d.animation_data.action:
                for fc in getattr(d.animation_data.action, 'fcurves', []):
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    sc.frame_start = 1; sc.frame_end = n; sc.frame_set(1); sc.camera = TOMAS and sc.timeline_markers[0].camera or cam
    sc.render.use_persistent_data = False
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print('PACK', e)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    open(BLEND + '.tomas', 'w').write('\n'.join(t[0] for t in TOMAS))
    print('BLEND_OK', BLEND, n)
PHI = math.radians(52)   # pluma en diagonal: plumín abajo-izquierda

def pose(abierta):
    # tumbar la pluma: eje +Z (plumín) -> dirección en el piso
    root.rotation_euler = (0, 0, 0); root.location = (0, 0, 0)
    if cap:
        cap.matrix_parent_inverse.identity() if False else None
    bpy.context.view_layer.update()
    lo, hi = bbox(pieces)
    r = (hi.x - lo.x) / 2
    # rot: primero eje Z a -X (girar -90 sobre Y), luego girar en el piso
    root.rotation_euler = mathutils.Euler((0, math.radians(-90), 0)).to_matrix().to_4x4().to_euler()
    root.rotation_euler = (mathutils.Matrix.Rotation(PHI, 4, 'Z') @ mathutils.Matrix.Rotation(math.radians(-90), 4, 'Y') @ mathutils.Matrix.Rotation(math.radians(-90), 4, 'Z')).to_euler()
    bpy.context.view_layer.update()
    lo, hi = bbox(pieces)
    root.location = (-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)
    bpy.context.view_layer.update()

def encuadrar():
    lo, hi = bbox([p for p in pieces if not p.hide_render])
    c = (lo + hi) / 2
    size = max((hi.x - lo.x) / 0.8, (hi.y - lo.y) / 1.0) * 1.32
    dist = size / 36 * 85 * 1.0
    cam.location = (c.x, c.y - dist * 0.42, dist * 0.91)
    d = mathutils.Vector((c.x, c.y, c.z * 0.5)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def macro(objs_obj, ancho, centro=None):
    # acercamiento: centro en el objeto, encuadre de 'ancho' mm, cámara baja y de lado
    lo, hi = bbox(objs_obj); c = centro if centro is not None else (lo + hi) / 2
    dist = ancho / 36 * 85
    cam.location = (c.x + dist * 0.30, c.y - dist * 0.62, c.z + dist * 0.72)
    d = c - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def con_hijos(o):
    return [o] + [h for h in o.children_recursive if h.type == 'MESH']

pose(False)
encuadrar()
if SOLO == 'marca':
    obj = a[a.index('--objetivo') + 1] if '--objetivo' in a else 'aro'
    ancho = float(a[a.index('--ancho') + 1]) if '--ancho' in a else 60
    sc.render.resolution_x = 3000; sc.render.resolution_y = 1000
    if '--pelicula' in a:   # iridiscencia (nácar)
        for m in bpy.data.materials:
            if m.name.startswith('cuerpo') and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
                b = m.node_tree.nodes['Principled BSDF']; b.inputs['Thin Film Thickness'].default_value = float(a[a.index('--pelicula') + 1]); b.inputs['Thin Film IOR'].default_value = 1.6
    if '--trim' in a:       # color de herrajes
        th = lin(a[a.index('--trim') + 1])
        for m in bpy.data.materials:
            if m.name.startswith('trim') and m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
                m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*th, 1)
    if obj == 'nib' and cap:
        cap.hide_render = True
        for h in cap.children_recursive: h.hide_render = True
        tgt = con_hijos(objs['nib']) + ([objs['section']] if 'section' in objs else [])
        lo, hi = bbox(tgt); c = (lo + hi) / 2
    elif obj == 'tapa' and cap:      # remate del capuchón (moneda Kaweco)
        vs = [o.matrix_world @ v.co for o in con_hijos(cap) for v in o.data.vertices]
        lo_n, hi_n = bbox([objs['barrel']]); pn = (lo_n + hi_n) / 2
        far = max(vs, key=lambda v: (v - pn).length); dirv = (far - pn).normalized(); c = far - dirv * 6
        TAPA = dirv
    elif obj == 'aro' and cap:
        vs = [o.matrix_world @ v.co for o in con_hijos(cap) for v in o.data.vertices]
        nb = objs.get('nib'); lo_n, hi_n = bbox([nb]); pn = (lo_n + hi_n) / 2
        near = min(vs, key=lambda v: (v - pn).length); c = near
    else:
        lo, hi = bbox(pieces); c = (lo + hi) / 2
    dist = ancho / 36 * 85
    cam.location = (c.x + dist * 0.30, c.y - dist * 0.55, c.z + dist * 0.78)
    if obj == 'tapa' and cap:
        lado = mathutils.Vector((-TAPA.y, TAPA.x, 0)).normalized()
        cam.location = c + (TAPA * 0.62 + mathutils.Vector((0, 0, 0.62)) - lado * 0.35).normalized() * dist
    d = c - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam_d.shift_x = -0.30
    cam_d.dof.use_dof = True; cam_d.dof.focus_distance = (c - cam.location).length
    cam_d.dof.aperture_fstop = float(a[a.index('--fstop') + 1]) if '--fstop' in a else 2.8
    sc.render.filepath = OUTB + '-marca' + EXT; bpy.ops.render.render(write_still=True)
    print('RENDER_OK', OUTB); raise SystemExit
if SOLO in (None, 'cerrada'):
    toma('cerrada')
if SOLO in (None, 'capuchon') and cap:
    # punta del capuchón (lado contrario al plumín) con clip/aro
    vs = [o.matrix_world @ v.co for o in con_hijos(cap) for v in o.data.vertices]
    nb = objs.get('nib'); lo_n, hi_n = bbox([nb]) if nb else bbox(pieces); pn = (lo_n + hi_n) / 2
    far = max(vs, key=lambda v: (v - pn).length); dirv = (far - pn).normalized()
    macro(con_hijos(cap), 60, far - dirv * 22)
    toma('capuchon')
    encuadrar()
if SOLO in (None, 'abierta', 'plumin') and cap:
    # quitar el capuchón y ponerlo al lado, paralelo
    mw = cap.matrix_world.copy()
    cap.parent = None; cap.matrix_world = mw
    ax = (mw.to_3x3() @ mathutils.Vector((0, 1, 0))).normalized()   # eje del capuchón (glTF Y)
    side = mathutils.Vector((-ax.y, ax.x, 0)).normalized()
    if side.x - side.y < 0: side = -side
    lo, hi = bbox(pieces)
    rr = 0.0
    caplo, caphi = bbox([cap] + list(cap.children))
    rp = max(o.dimensions.x for o in pieces if o.name == 'barrel') / 2 if 'barrel' in objs else 7
    rc = max(cap.dimensions.x, cap.dimensions.z) / 2
    cap.location = cap.location + ax * 10 + side * (rp + rc + 7)
    bpy.context.view_layer.update()
    lo2, hi2 = bbox([cap] + list(cap.children))
    cap.location.z -= lo2.z
    bpy.context.view_layer.update()
    encuadrar()
    if SOLO in (None, 'abierta'):
        toma('abierta')
    nib = objs.get('nib')
    if nib and SOLO in (None, 'plumin'):
        cap.hide_render = True
        for h in cap.children_recursive: h.hide_render = True
        macro(con_hijos(nib) + ([objs['section']] if 'section' in objs else []), 48)
        toma('plumin')
cerrar_blend()
print('RENDER_OK', OUTB)
