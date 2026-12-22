# Render de revisión: pluma abierta y capuchón sobre piel oscura, vista cenital como la foto oficial.
import bpy, math, sys, os
from mathutils import Vector, Matrix
AQ = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SAL = argv[0]; SAMPLES = int(argv[1]) if len(argv) > 1 else 96; VISTA = argv[2] if len(argv) > 2 else 'foto'
bpy.ops.wm.open_mainfile(filepath=AQ + '/chinkin.blend')
sc = bpy.context.scene
O = bpy.data.objects
def grupo(nombre, obs):
    e = O.new(nombre, None); sc.collection.objects.link(e)
    for o in obs:
        mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
    return e
pl = grupo('pluma', [O['barrel'], O['section'], O['nib'], O['feed'], O['converter']])
cp = grupo('capu', [O['cap']])
# eje local Z -> dirección en el piso; local +Y (lomo del plumín / clip) -> hacia la cámara (+Z)
def pose(e, ang, loc, giro=0.0):
    d = Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0))
    up = Vector((0, 0, 1)); x = up.cross(d).normalized()
    R = Matrix((x, up, d)).transposed().to_4x4() @ Matrix.Rotation(math.radians(giro), 4, 'Z')
    R.translation = Vector(loc); e.matrix_world = R
if VISTA == 'nib':
    pose(pl, 0, (0, 0, 7.2), 0); pose(cp, 0, (0, 400, 7.9), 0)
    cam = bpy.data.cameras.new('cam'); cam.lens = 100; co = O.new('cam', cam); sc.collection.objects.link(co)
    co.location = (45, -70, 60); sc.camera = co
    tr = co.constraints.new('TRACK_TO'); tg = O.new('tg', None); sc.collection.objects.link(tg); tg.location = (52, 0, 7); tr.target = tg
    tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, 0))
    m = bpy.data.materials.new('piel'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.012, 0.012, 0.013, 1)
    bpy.context.object.data.materials.append(m)
elif VISTA == 'arriba':
    pose(pl, 0, (0, 0, 7.2), 0); pose(cp, 0, (0, 400, 7.9), 0)
    cam = bpy.data.cameras.new('cam'); cam.lens = 100; co = O.new('cam', cam); sc.collection.objects.link(co)
    co.location = (40, 0, 160); sc.camera = co
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, 0))
    m = bpy.data.materials.new('piel'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.012, 0.012, 0.013, 1)
    bpy.context.object.data.materials.append(m)
elif VISTA == 'cap':
    pose(cp, 0, (0, 0, 7.9), 0); pose(pl, 0, (0, 400, 7.2), 0)
    cam = bpy.data.cameras.new('cam'); cam.lens = 80; co = O.new('cam', cam); sc.collection.objects.link(co)
    co.location = (10, -110, 90); sc.camera = co
    tr = co.constraints.new('TRACK_TO'); tg = O.new('tg', None); sc.collection.objects.link(tg); tg.location = (5, 0, 7); tr.target = tg
    tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, 0))
    m = bpy.data.materials.new('piel'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.012, 0.012, 0.013, 1)
    bpy.context.object.data.materials.append(m)
elif VISTA == 'foto':
    pose(pl, 52, (18, -8, 7.2), 0); pose(cp, 22, (-38, 12, 7.9), 0)
    O['cap'].location.z = O['cap'].location.z  # el capuchón queda donde estaba relativo a su grupo
    # el capuchón está a la altura de la pluma cerrada: lo bajamos hacia la izquierda en su propio eje
    cp.matrix_world.translation += Vector((-math.cos(math.radians(22)), -math.sin(math.radians(22)), 0)) * 20
    cam = bpy.data.cameras.new('cam'); cam.lens = 100; co = O.new('cam', cam); sc.collection.objects.link(co)
    co.location = (0, 0, 380); co.rotation_euler = (0, 0, 0); sc.camera = co; cam.sensor_width = 36
    # piso de piel oscura
    bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, 0)); piso = bpy.context.object
    m = bpy.data.materials.new('piel'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.012, 0.012, 0.013, 1); b.inputs['Roughness'].default_value = 0.55
    nz = nt.nodes.new('ShaderNodeTexVoronoi'); nz.inputs['Scale'].default_value = 0.9
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
    nt.links.new(nz.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    piso.data.materials.append(m)
else:   # 'tres': pluma cerrada en tres cuartos, fondo del sitio
    pose(cp, 30, (0, 0, 8), 0); pose(pl, 30, (0, 0, 8), 0)
    cam = bpy.data.cameras.new('cam'); cam.lens = 70; co = O.new('cam', cam); sc.collection.objects.link(co)
    co.location = (60, -260, 150); sc.camera = co
    tr = co.constraints.new('TRACK_TO'); tg = O.new('tg', None); sc.collection.objects.link(tg); tr.target = tg
    tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.2, 0.205, 0.22, 1)
def area(nombre, loc, size, energia):
    L = bpy.data.lights.new(nombre, 'AREA'); L.size = size; L.energy = energia
    o = O.new(nombre, L); sc.collection.objects.link(o); o.location = loc
    d = (Vector((0, 0, 0)) - Vector(loc)).normalized(); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
area('arriba', (-150, 250, 420), 380, 9.0e5)
area('der', (380, -120, 180), 220, 2.5e5)
area('izq', (-380, -200, 120), 160, 0.8e5)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.device = 'GPU'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
except Exception as e: print('gpu', e)
sc.cycles.transmission_bounces = 12; sc.cycles.max_bounces = 16
sc.render.resolution_x = sc.render.resolution_y = 1500
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = SAL; sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('RENDER_OK', SAL)
