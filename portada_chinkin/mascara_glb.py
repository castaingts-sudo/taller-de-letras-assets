# Pone el plumín en alphaMode MASK (corazón calado nítido, sin orden de transparencias) dentro del .glb
import json, struct, sys
p = sys.argv[1]; b = bytearray(open(p, 'rb').read())
n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); resto = b[20 + n:]
for m in J['materials']:
    if m['name'] == 'plumin_rodio': m['alphaMode'] = 'MASK'; m['alphaCutoff'] = 0.5
s = json.dumps(J, separators=(',', ':')).encode(); s += b' ' * ((4 - len(s) % 4) % 4)
out = bytearray(b[:12]) + struct.pack('<I', len(s)) + b'JSON' + s + resto
out[8:12] = struct.pack('<I', len(out)); open(p, 'wb').write(out); print('MASK', len(out))
