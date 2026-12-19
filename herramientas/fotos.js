// Generador de renders_web (copia de taller-de-letras-3d/web/index.html, 19-dic-2026).
// Se carga en una página con <canvas id="c"> de 960x1200 CSS (DPR 2) e importmap three@0.171.0.
// window.fotos(e) con e = entrada de catalogo3d.json ({m, t, p, x}) devuelve dataURLs por vista:
//   plumas: cerrada, capuchon, abierta, escribe, plumin;  objetos (p === 'Objeto'): frente, tres_cuartos.
// window.LOOP = {n, amp} solo se usa para los videos de prueba (loops/).
import * as THREE from "three";
import { PenStage, loadGLBPen } from "./src/pens3d.js";
const stage = new PenStage(document.getElementById('c'), { viewer: true, quality: 2 });
stage.render = () => [];
window.RIM_ON = true; window.RIM_I = 3;
window.__stage = stage;
// Igual que Pen3DViewer.applyModel con la entrada del catálogo 3D; mismo motor, luces y materiales del sitio
// Mismo motor, luces, entorno y materiales que la portada (PenStage + loadGLBPen del sitio).
// Encuadre: el de los renders de tienda de Blender (pluma tumbada a 52°, cámara 85 mm a 25° de la vertical);
// toda la escena se gira junto con la cámara para que quede donde la portada pone su cámara (eje +z).
const V3 = THREE.Vector3, M4 = THREE.Matrix4;
const PHI = THREE.MathUtils.degToRad(52);
const outer = new THREE.Group(), inner = new THREE.Group(); inner.rotation.x = -Math.PI / 2; outer.add(inner);
stage.scene.add(outer);
const cam = stage.camera; cam.fov = 2 * Math.atan(18 / 85) * 180 / Math.PI; cam.aspect = 0.8; cam.near = 5; cam.far = 5000; cam.updateProjectionMatrix();
function bboxInner(objs) {   // caja exacta en coords Blender (vértice por vértice: la caja de mundo girada se infla)
  inner.updateMatrixWorld(true); const inv = new M4().copy(inner.matrixWorld).invert(), b = new THREE.Box3(), v = new V3(), m = new M4();
  for (const o0 of objs) o0.traverse((o) => { if (!o.isMesh || !o.visible) return; let vis = true; o.traverseAncestors(a => { if (!a.visible) vis = false; }); if (!vis) return;
    m.copy(inv).multiply(o.matrixWorld); const pa = o.geometry.attributes.position; for (let i = 0; i < pa.count; i++) b.expandByPoint(v.fromBufferAttribute(pa, i).applyMatrix4(m)); });
  return b; }
function ver(pos, tgt) {   // pos/tgt en coordenadas Blender (dentro de inner)
  const up = new V3(0, 0, 1);
  const look = new M4().lookAt(pos, tgt, up); const camB = new M4().makeTranslation(pos.x, pos.y, pos.z).multiply(look);
  inner.updateMatrix(); const camW = new M4().copy(inner.matrix).multiply(camB);
  outer.matrixAutoUpdate = false; outer.matrix.copy(camW).invert(); outer.updateMatrixWorld(true);
  cam.position.set(0, 0, 0); cam.quaternion.identity(); cam.updateMatrixWorld(true);
  if (cam.view && cam.view.enabled) cam.clearViewOffset(); rim.visible = rim2.visible = false;
  if (window.UNIFORME) {   // encuadre uniforme: pluma centrada, su diagonal en pantalla = FRAC de la diagonal del cuadro
    const cv0 = stage.renderer.domElement, W = cv0.width, H = cv0.height, v = new V3();
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    window.UNIFORME.forEach((o0) => o0.traverse((o) => { if (!o.isMesh || !o.visible || o.parent === sombras) return; let vis = true; o.traverseAncestors(q => { if (!q.visible) vis = false; }); if (!vis) return;
      const pa = o.geometry.attributes.position; for (let i = 0; i < pa.count; i++) { v.fromBufferAttribute(pa, i).applyMatrix4(o.matrixWorld).project(cam);
        const px = (v.x + 1) / 2 * W, py = (1 - v.y) / 2 * H; x0 = Math.min(x0, px); x1 = Math.max(x1, px); y0 = Math.min(y0, py); y1 = Math.max(y1, py); } }));
    const s = window.FIT ? window.FIT / Math.max((x1 - x0) / W, (y1 - y0) / H) : (window.FRAC || 0.78) * Math.hypot(W, H) / Math.hypot(x1 - x0, y1 - y0), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    cam.setViewOffset(W, H, cx - W / (2 * s), cy - H / (2 * s), W / s, H / s);
  }
  if (window.ESCRIBE) {   // vista escribe: punta del plumín fija en (20% ancho, 80% alto); largo ~85% de la diagonal sin salirse
    const cv0 = stage.renderer.domElement, W = cv0.width, H = cv0.height; inner.updateMatrixWorld(true);
    const pr = (p) => { const q = p.clone().applyMatrix4(inner.matrixWorld).project(cam); return [(q.x + 1) / 2 * W, (1 - q.y) / 2 * H]; };
    const [tx, ty] = pr(window.ESCRIBE.tip), [ex, ey] = pr(window.ESCRIBE.end);
    const L0 = Math.hypot(ex - tx, ey - ty), dx = (ex - tx) / L0, dy = (ey - ty) / L0;
    const TX = 0.2 * W, TY = 0.8 * H, m = 0.06 * W;
    let L = 0.85 * Math.hypot(W, H);
    if (dx > 0) L = Math.min(L, (W - m - TX) / dx); if (dy < 0) L = Math.min(L, (TY - m) / -dy);
    window.ESCRIBE.L = L / Math.hypot(W, H);
    const s = L / L0;
    cam.setViewOffset(W, H, tx - TX / s, ty - TY / s, W / s, H / s);
  }
  if (window.RIM) { rim.visible = rim2.visible = true; rim.intensity = rim2.intensity = window.RIM_I; }
  stage.renderer.render(stage.scene, cam);
  if (window.VIDRIO_OFF) {}
  if (!window.VIDRIO) return stage.renderer.domElement.toDataURL('image/png');
  // vidrio: el refractado de three necesita algo detrás. Color con fondo azul noche (el de la tienda), alfa del cuadro sin fondo
  const cv = stage.renderer.domElement, w = cv.width, h = cv.height;
  const a = document.createElement('canvas'); a.width = w; a.height = h; a.getContext('2d').drawImage(cv, 0, 0);
  stage.scene.background = new THREE.Color(window.VIDRIO); stage.renderer.render(stage.scene, cam); stage.scene.background = null;
  const b = document.createElement('canvas'); b.width = w; b.height = h; const bx = b.getContext('2d'); bx.drawImage(cv, 0, 0);
  const A = a.getContext('2d').getImageData(0, 0, w, h), B = bx.getImageData(0, 0, w, h);
  for (let i = 3; i < B.data.length; i += 4) B.data[i] = A.data[i];
  bx.putImageData(B, 0, 0); return b.toDataURL('image/png');
}

// Sombra de contacto: un plano en el piso con degradado suave (MeshBasic, no recibe ni da luz)
let sombraTex = null;
function texSombra() {
  if (sombraTex) return sombraTex;
  const c = document.createElement('canvas'); c.width = 512; c.height = 128; const x = c.getContext('2d');
  const img = x.createImageData(512, 128);
  for (let j = 0; j < 128; j++) for (let i = 0; i < 512; i++) {
    const u = Math.abs(i - 255.5) / 256, v = Math.abs(j - 63.5) / 64;
    const fu = Math.min(1, Math.max(0, (1 - u) / 0.12)), fv = Math.exp(-v * v * 4.5);
    const a = fu * fv; const k = (j * 512 + i) * 4; img.data[k + 3] = Math.round(255 * a);
  }
  x.putImageData(img, 0, 0); sombraTex = new THREE.CanvasTexture(c); return sombraTex;
}
const sombras = new THREE.Group(); inner.add(sombras);
// luz de contorno (rim): desde atrás y arriba de la pluma hacia la cámara; solo en cerrada/abierta
const rim = new THREE.DirectionalLight(0xdfe6ff, 1.0); rim.position.set(-1.6, 1.2, -0.6); rim.target.position.set(0, 0, 0);
rim.visible = false; stage.scene.add(rim); stage.scene.add(rim.target);
const rim2 = new THREE.DirectionalLight(0xdfe6ff, 1.0); rim2.position.set(1.6, 1.2, -0.6); rim2.visible = false; stage.scene.add(rim2);
function sombra(objs, ax, fuerza) {   // ax: eje largo en el piso (coords Blender)
  inner.updateMatrixWorld(true); const inv = new M4().copy(inner.matrixWorld).invert(), m = new M4(), v = new V3();
  const sd = new V3(-ax.y, ax.x, 0); let t0 = 1e9, t1 = -1e9, s0 = 1e9, s1 = -1e9, zmin = 1e9;
  for (const o0 of objs) o0.traverse((o) => { if (!o.isMesh || !o.visible || o.parent === sombras) return; let vis = true; o.traverseAncestors(a => { if (!a.visible) vis = false; }); if (!vis) return;
    m.copy(inv).multiply(o.matrixWorld); const pa = o.geometry.attributes.position;
    for (let i = 0; i < pa.count; i += 2) { v.fromBufferAttribute(pa, i).applyMatrix4(m); const t = v.dot(ax), q = v.dot(sd); t0 = Math.min(t0, t); t1 = Math.max(t1, t); s0 = Math.min(s0, q); s1 = Math.max(s1, q); zmin = Math.min(zmin, v.z); } });
  const L = (t1 - t0) * 1.04, W = Math.max(6, (s1 - s0)) * 1.6;
  const pl = new THREE.Mesh(new THREE.PlaneGeometry(L, W), new THREE.MeshBasicMaterial({ map: texSombra(), color: '#000000', transparent: true, opacity: fuerza ?? 0.55, depthWrite: false, toneMapped: false }));
  const ct = ax.clone().multiplyScalar((t0 + t1) / 2).add(sd.clone().multiplyScalar((s0 + s1) / 2));
  pl.position.set(ct.x + 0.06 * W, ct.y - 0.10 * W, zmin + 0.05); pl.rotation.z = Math.atan2(ax.y, ax.x); pl.renderOrder = -1;
  sombras.add(pl);
}
function sinSombras() { while (sombras.children.length) { const o = sombras.children[0]; o.geometry.dispose(); o.material.dispose(); sombras.remove(o); } }
window.fotos = async (e) => {
  const tex = e.x ? Object.fromEntries(Object.entries(e.x).map(([k, v]) => [k, './repo/' + v])) : null;
  const pen = await loadGLBPen(e.m, e.t || null, { url: './repo/' + e.m, pose: e.p, tex });
  for (const ch of [...inner.children]) if (ch !== sombras) inner.remove(ch);
  sinSombras();
  outer.matrix.identity(); outer.updateMatrixWorld(true);
  pen.setProgress(0);
  const root = pen.root; inner.add(root);
  if (e.p === 'Objeto') {
    root.position.set(0, 0, 0); root.quaternion.setFromRotationMatrix(new M4().makeRotationX(Math.PI / 2)); root.scale.set(1, 1, 1);
    const b0 = bboxInner([root]); root.position.set(-(b0.min.x + b0.max.x) / 2, -(b0.min.y + b0.max.y) / 2, -b0.min.z);
    const bb = bboxInner([root]), c = bb.getCenter(new V3()), ex = bb.getSize(new V3());
    const ax0 = ex.x >= ex.y ? new V3(1, 0, 0) : new V3(0, 1, 0); sombra([root], ax0, 0.5);
    const out = {};
    for (const [nombre, az] of [['frente', 0], ['tres_cuartos', THREE.MathUtils.degToRad(35)]]) {
      const size = Math.max(Math.max(ex.x, ex.y) / 0.62, ex.z / 0.72), dist = size / 36 * 85 * 0.92, el = THREE.MathUtils.degToRad(e.m.includes('set_caligrafia') ? 42 : 16);
      window.UNIFORME = [root]; window.FIT = 0.74; window.RIM = window.RIM_ON;
      out[nombre] = ver(new V3(c.x + dist * Math.cos(el) * Math.sin(az), c.y - dist * Math.cos(el) * Math.cos(az), c.z + dist * Math.sin(el)), c);
      window.UNIFORME = null; window.FIT = null; window.RIM = false;
    }
    return out;
  }
  // glTF (+y plumín) -> Blender (+z) y luego Rz(PHI)·Ry(-90)·Rz(-90), igual que render_tienda.py
  const C = new M4().makeRotationX(Math.PI / 2);
  const R = new M4().makeRotationZ(PHI).multiply(new M4().makeRotationY(-Math.PI / 2)).multiply(new M4().makeRotationZ(-Math.PI / 2)).multiply(C).multiply(new M4().makeRotationY(+(window.ROLL ?? 0)));
  root.position.set(0, 0, 0); root.quaternion.setFromRotationMatrix(R); root.scale.set(1, 1, 1);
  // vista cerrada: girar la pluma sobre su eje para que el logo/grabado quede de frente a la cámara
  let logo = null; root.traverse((o) => { if (!logo && o.isMesh && /logo|marca|grabado|letras/i.test(o.name)) logo = o; });
  let roll = 0;
  if (logo) {
    const dirCam = new V3(0, -0.42, 0.91).normalize(); let best = -1e9;
    for (let k = 0; k < 24; k++) {
      const a = k * Math.PI / 12; root.quaternion.setFromRotationMatrix(new M4().copy(R).multiply(new M4().makeRotationY(a)));
      const lc = bboxInner([logo]).getCenter(new V3()), pc = bboxInner([root]).getCenter(new V3());
      const ax1 = new V3(0, 1, 0).applyMatrix4(new M4().extractRotation(R)).normalize(); const dd = lc.sub(pc); dd.addScaledVector(ax1, -dd.dot(ax1)); const sc = dd.normalize().dot(dirCam); if (sc > best) { best = sc; roll = a; }
    }
  }
  const Rc = new M4().copy(R).multiply(new M4().makeRotationY(roll));
  root.quaternion.setFromRotationMatrix(Rc);
  const b = bboxInner([root]); root.position.set(-(b.min.x + b.max.x) / 2, -(b.min.y + b.max.y) / 2, -b.min.z);
  const axP = new V3(0, 1, 0).applyMatrix4(new M4().extractRotation(R)).setZ(0).normalize();
  const encuadrar = () => { const bb = bboxInner([root]), c = bb.getCenter(new V3());
    const size = Math.max((bb.max.x - bb.min.x) / 0.8, (bb.max.y - bb.min.y) / 1.0) * 1.32, dist = size / 36 * 85;
    return ver(new V3(c.x, c.y - dist * 0.42, dist * 0.91), new V3(c.x, c.y, c.z * 0.5)); };
  const macro = (objs, ancho, centro) => { const bb = bboxInner(objs), c = centro || bb.getCenter(new V3()), d = ancho / 36 * 85;
    return ver(new V3(c.x + d * 0.30, c.y - d * 0.62, c.z + d * 0.72), c); };
  const P = pen.parts, out = {};
  sombra([root], axP); window.UNIFORME = [root]; window.RIM = window.RIM_ON; out.cerrada = encuadrar();
  if (window.LOOP) {   // ciclo de la vista cerrada: misma cámara, luz y sombra; la pluma oscila sobre su eje
    const N = window.LOOP.n, A = window.LOOP.amp;
    for (let i = 0; i < N; i++) { const th = A * Math.sin(2 * Math.PI * i / N);
      root.quaternion.setFromRotationMatrix(new M4().copy(Rc).multiply(new M4().makeRotationY(th))); root.updateMatrixWorld(true);
      stage.renderer.render(stage.scene, cam); out['loop' + String(i).padStart(3, '0')] = stage.renderer.domElement.toDataURL('image/png'); }
    window.UNIFORME = null; window.RIM = false; sinSombras(); return out;
  } window.UNIFORME = null; window.RIM = false; sinSombras();
  // resto de vistas con el giro original (plumín hacia arriba)
  if (roll) { root.quaternion.setFromRotationMatrix(R); const b2 = bboxInner([root]); root.position.set(-(b2.min.x + b2.max.x) / 2, -(b2.min.y + b2.max.y) / 2, -b2.min.z); }
  const capO = P.cap && P.cap.group, nibO = P.nib && P.nib.group;
  if (capO) {
    const pn = bboxInner([nibO || root]).getCenter(new V3());
    inner.updateMatrixWorld(true); const inv = new M4().copy(inner.matrixWorld).invert(); let far = null, fd = -1; const v = new V3();
    capO.traverse((o) => { if (!o.isMesh) return; const pa = o.geometry.attributes.position; for (let i = 0; i < pa.count; i += 3) { v.fromBufferAttribute(pa, i).applyMatrix4(o.matrixWorld).applyMatrix4(inv); const d = v.distanceTo(pn); if (d > fd) { fd = d; far = v.clone(); } } });
    const dir = far.clone().sub(pn).normalize();
    sombra([root], axP); out.capuchon = macro([capO], 60, far.clone().addScaledVector(dir, -22)); sinSombras();
    inner.updateMatrixWorld(true); const inv2 = new M4().copy(inner.matrixWorld).invert();
    const rel = new M4().copy(inv2).multiply(capO.matrixWorld);
    const ax = new V3(0, 1, 0).applyMatrix4(new M4().extractRotation(R)).setZ(0).normalize();
    let side = new V3(-ax.y, ax.x, 0).normalize(); if (side.x < 0) side.negate();
    const SIGNO = +(window.SIGNO || 1); side.multiplyScalar(SIGNO);
    const bar = P.barrel ? bboxInner([P.barrel.group]) : null; const rp = bar ? Math.min(bar.max.z - bar.min.z, 20) / 2 : 7;
    const cb = bboxInner([capO]); const rc = Math.min(cb.max.z - cb.min.z, 24) / 2;
    const off = side.clone().multiplyScalar(rp + rc + 7);
    const pB = capO.getWorldPosition(new V3()).applyMatrix4(inv2).add(off); pB.z -= cb.min.z;
    const pW = pB.clone().applyMatrix4(inner.matrixWorld); capO.parent.worldToLocal(pW); const c0 = bboxInner([capO]).getCenter(new V3()); capO.position.copy(pW); capO.updateMatrixWorld(true); window.__dbg = [ax.toArray(), side.toArray(), off.toArray(), c0.toArray(), bboxInner([capO]).getCenter(new V3()).toArray(), bboxInner([root]).getCenter(new V3()).toArray()];
    capO.updateMatrixWorld(true); const resto = [root].filter(Boolean); capO.visible = false; sombra(resto, axP); capO.visible = true; sombra([capO], axP); window.UNIFORME = [root]; window.RIM = window.RIM_ON; out.abierta = encuadrar(); window.UNIFORME = null; window.RIM = false; sinSombras();
    { // vista escribe (animación de Marcas): sin capuchón y sin sombra
      capO.visible = false;
      if (nibO) {   // girar la pluma para que el plumín mire a la cámara (se ve la ranura al escribir)
        const dirCam = new V3(0, -0.42, 0.91).normalize(); let best = -1e9, rb = 0;
        for (let k = 0; k < 24; k++) { const a = k * Math.PI / 12; root.quaternion.setFromRotationMatrix(new M4().copy(R).multiply(new M4().makeRotationY(a)));
          const nc = bboxInner([nibO]).getCenter(new V3()), pc = bboxInner([root]).getCenter(new V3()); const ax1 = new V3(0, 1, 0).applyMatrix4(new M4().extractRotation(R)).normalize();
          const dd = nc.sub(pc); dd.addScaledVector(ax1, -dd.dot(ax1)); const sc = dd.normalize().dot(dirCam); if (sc > best) { best = sc; rb = a; } }
        root.quaternion.setFromRotationMatrix(new M4().copy(R).multiply(new M4().makeRotationY(rb + (window.ESC_OFF ?? 0.6))));
      }
      inner.updateMatrixWorld(true); const invE = new M4().copy(inner.matrixWorld).invert();
      const ax3 = new V3(0, 1, 0).applyMatrix4(new M4().extractRotation(R)).normalize(); let tip = null, end = null, dmax = -1e9, dmin = 1e9; const v = new V3();
      root.traverse((o) => { if (!o.isMesh) return; let vis = true; o.traverseAncestors(q => { if (!q.visible) vis = false; }); if (!vis || !o.visible) return;
        const pa = o.geometry.attributes.position; for (let i = 0; i < pa.count; i++) { v.fromBufferAttribute(pa, i).applyMatrix4(o.matrixWorld).applyMatrix4(invE); const d = v.dot(ax3); if (d > dmax) { dmax = d; tip = v.clone(); } if (d < dmin) { dmin = d; end = v.clone(); } } });
      const c = tip.clone().add(end).multiplyScalar(0.5); end = c.clone().addScaledVector(ax3, -(dmax - dmin) / 2); end.z = c.z;
      window.ESCRIBE = { tip, end }; window.RIM = window.RIM_ON; out.escribe = encuadrar(); window.__escribe = window.ESCRIBE.L; window.ESCRIBE = null; window.RIM = false; capO.visible = true; root.quaternion.setFromRotationMatrix(R);
    }
    if (nibO) { capO.visible = false; sombra([root], axP); out.plumin = macro([nibO].concat(P.section ? [P.section.group] : []), 48); sinSombras(); capO.visible = true; }
  }
  if (!capO) { sinSombras(); }
  return out;
};
window.listo = true;
