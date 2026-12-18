"""Corre en cualquier Mac con Blender 5.x y el repo taller-de-letras-assets clonado.
Uso:  python3 trabajo/render_lista.py trabajo/m1.txt [--samples 48]
Lee catalogo3d.json, y para cada penId de la lista renderiza en renders_tienda/:
  plumas: <id>-cerrada.webp y <id>-abierta.webp ; tintas/accesorios: <id>-frente.webp y <id>-tres_cuartos.webp
1920x2400, alfa, WebP calidad 90. Salta lo que ya existe. Log en trabajo/log_<lista>.txt"""
import json, os, subprocess, sys, time, tempfile, shutil
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lista = sys.argv[1]; S = sys.argv[sys.argv.index('--samples') + 1] if '--samples' in sys.argv else '48'
B = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
CWEBP = shutil.which('cwebp') or (os.path.exists('/opt/homebrew/bin/cwebp') and '/opt/homebrew/bin/cwebp')
CONV = ("import bpy,sys; a=sys.argv[sys.argv.index('--')+1:]; im=bpy.data.images.load(a[0]); s=bpy.context.scene.render.image_settings;"
        "s.file_format='WEBP'; s.color_mode='RGBA'; s.quality=90; im.save_render(a[1], scene=bpy.context.scene)")
cat = json.load(open(f'{R}/catalogo3d.json'))['piezas']
ids = [l.split()[0] for l in open(lista) if l.strip() and not l.startswith('#')]
SAL = 'renders_estudio' if os.environ.get('TDL_ESTUDIO') == '1' else 'renders_tienda'
os.makedirs(f'{R}/{SAL}', exist_ok=True)
log = open(f'{R}/trabajo/log_{os.path.basename(lista)[:-4]}.txt', 'a')
tmp = tempfile.mkdtemp()
for pid in ids:
    e = cat.get(pid)
    if not e: print('NO_EN_CATALOGO', pid, file=log, flush=True); continue
    obj = e['p'] == 'Objeto'
    nombres = ('frente', 'tres_cuartos') if obj else ('cerrada', 'capuchon', 'abierta', 'plumin')
    if all(os.path.exists(f'{R}/renders_tienda/{pid}-{k}.webp') for k in nombres): continue
    t0 = time.time(); glb = f'{R}/{e["m"]}'; base = f'{tmp}/{pid}'
    if obj:
        xj = '-'
        if e.get('x'):
            xj = f'{tmp}/{pid}_x.json'; json.dump({k: f'{R}/{v}' for k, v in e['x'].items()}, open(xj, 'w'))
        cmd = [B, '-b', '--factory-startup', '-P', f'{R}/trabajo/render_objeto.py', '--', glb, e.get('t', '-'), xj, base, '--samples', S]
    else:
        x = next(iter(e['x'].values())) if e.get('x') else None
        cmd = [B, '-b', '--factory-startup', '-P', f'{R}/trabajo/render_tienda.py', '--', glb, e.get('t', '-'),
               f'{R}/{x}' if x else '-', base, '--samples', S]
    r = subprocess.run(cmd, capture_output=True, text=True)
    ok = True
    for k in nombres:
        png = f'{base}-{k}.png'
        if os.path.exists(png):
            dst = f'{R}/{SAL}/{pid}-{k}.webp'
            if CWEBP: subprocess.run([CWEBP, '-quiet', '-q', '90', '-alpha_q', '100', png, '-o', dst])
            else: subprocess.run([B, '-b', '--factory-startup', '--python-expr', CONV, '--', png, dst], capture_output=True)
        else: ok = False
    print('OK' if ok else 'FALLO', pid, round(time.time() - t0), file=log, flush=True)
    if not ok: print(r.stdout[-1500:], r.stderr[-800:], file=log, flush=True)
shutil.rmtree(tmp, ignore_errors=True)
print('FIN', file=log, flush=True)
