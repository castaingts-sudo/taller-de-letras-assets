"""Render de tienda de un objeto de pie (tinta/accesorio): -- <glb> <t|-> <x_json|-> <salida_base> [--samples N]
Saca <base>-frente.png y <base>-tres_cuartos.png, 1920x2400 con alfa."""
import bpy, sys, math, mathutils, json
a = sys.argv[sys.argv.index('--') + 1:]
GLB, T, X, OUTB = a[0], a[1], a[2], a[3]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 96
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
xs = json.loads(open(X).read()) if X != '-' else {}
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b: continue
    base = m.name.split('.')[0]
    if base in xs:
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(xs[base])
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    elif T != '-' and (base.startswith('tinta') or base.startswith('cuerpo')):
        hx = T.split(':')[1] if T.startswith('metal:') else T
        col = lin(hx)
        b.inputs['Base Color'].default_value = (*col, 1)
        if base.startswith('tinta'):
            # tinta dentro del vidrio: volumen de color (se ve oscura y saturada como en la foto)
            b.inputs['Transmission Weight'].default_value = 0.0
            b.inputs['Roughness'].default_value = 0.08
    if base == 'vidrio':
        b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.02
pieces = [o for o in bpy.data.objects if o.type == 'MESH']
def bbox(objs):
    vs = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    return (mathutils.Vector([min(v[i] for v in vs) for i in range(3)]), mathutils.Vector([max(v[i] for v in vs) for i in range(3)]))
bpy.ops.mesh.primitive_plane_add(size=3000); floor = bpy.context.object; floor.is_shadow_catcher = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.82, 0.86, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.5
def area(name, loc, e, s):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = e; l.size = s
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = mathutils.Vector((0, 0, 30)) - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
area('key', (-180, -200, 220), 5.0e5, 200); area('fill', (220, -160, 120), 2.0e5, 240)
area('rim', (60, 260, 200), 3.5e5, 160); area('top', (0, 0, 420), 1.2e5, 400)
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 85; cam_d.sensor_width = 36
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for dv in prefs.devices: dv.use = (dv.type != 'CPU')
sc.cycles.device = 'GPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.adaptive_threshold = 0.02
sc.cycles.max_bounces = 16; sc.cycles.transmission_bounces = 12
sc.render.resolution_x = 1920; sc.render.resolution_y = 2400; sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'
lo, hi = bbox(pieces); c = (lo + hi) / 2; ext = hi - lo
for nombre, az in (('frente', 0.0), ('tres_cuartos', math.radians(35))):
    size = max(max(ext.x, ext.y) / 0.62, ext.z / 0.72)
    dist = size / 36 * 85 * 0.92
    el = math.radians(16)
    cam.location = (c.x + dist * math.cos(el) * math.sin(az), c.y - dist * math.cos(el) * math.cos(az), c.z + dist * math.sin(el))
    d = mathutils.Vector((c.x, c.y, c.z)) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUTB}-{nombre}.png'; bpy.ops.render.render(write_still=True)
print('RENDER_OK', OUTB)
