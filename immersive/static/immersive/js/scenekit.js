// scenekit.js - small toolbox shared by the science and history 3-D scenes (same style as maths3d.js).
// viewer.js hands in everything it owns (THREE, stage, anim, pickables, label, std, camera, controls).
// Rules every scene follows: objects stand on a platform, nothing floats without a reason, every part is named when
// tapped, a floating info board explains the tapped part, motion is skipped when "reduce motion" is on.
export function makeKit(ctx) {
  const { THREE, stage, anim, pickables, label, std, camera, controls } = ctx;
  const calm = () => !!(ctx.isCalm && ctx.isCalm());
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

  // ---------- shapes (returned, not added: build a group, then put() it) ----------
  const at = (m, x = 0, y = 0, z = 0) => { m.position.set(x, y, z); return m; };
  const S = (r, color, o) => new THREE.Mesh(new THREE.SphereGeometry(r, 32, 20), std(color, o));
  const E = (rx, ry, rz, color, o) => { const m = S(1, color, o); m.scale.set(rx, ry, rz); return m; };
  const B = (w, h, d, color, o) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), std(color, o));
  const C = (rt, rb, h, color, o, seg = 24) => new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), std(color, o));
  const K = (r, h, color, o, seg = 24) => new THREE.Mesh(new THREE.ConeGeometry(r, h, seg), std(color, o));
  const T = (pts, r, color, o, seg = 24) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), seg, r, 8, false), std(color, o));
  const grp = (...kids) => { const g = new THREE.Group(); kids.forEach((k) => k && g.add(k)); return g; };
  const put = (o, x = 0, y = 0, z = 0) => { o.position.set(x, y, z); stage.add(o); return o; };
  const line = (pts, color = 0x6da0ff, op = 0.6) => new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color, transparent: true, opacity: op }));
  function arrow(from, to, color = 0x7fb0ff, r = 0.05) {       // shaft + head from one point to another
    const d = to.clone().sub(from), len = d.length(), g = new THREE.Group();
    const shaft = C(r, r, Math.max(0.05, len - 0.3), color, { emissive: color, emissiveIntensity: 0.5 }); shaft.position.y = (len - 0.3) / 2;
    const head = K(r * 3, 0.3, color, { emissive: color, emissiveIntensity: 0.6 }); head.position.y = len - 0.15;
    g.add(shaft, head); g.position.copy(from); g.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); stage.add(g); return g;
  }

  // ---------- naming, tapping, highlighting ----------
  function pick(m, name, onClick) { m.userData.name = name; if (onClick) m.userData.onClick = onClick; pickables.push(m); return m; }
  function pickGroup(g, name, onClick) { g.traverse((c) => { if (c.isMesh) pick(c, name, onClick); }); return g; }
  function glow(o, on, color = 0xffd24a, k = 0.9) {
    o.traverse((c) => { if (c.isMesh && c.material && c.material.emissive) { c.material.emissive.set(on ? color : (c.userData.baseEmissive ?? 0x000000)); c.material.emissiveIntensity = on ? k : (c.userData.baseK ?? 0); } });
  }
  function pulse(o, color = 0xffd24a) {                        // gentle glow so the student sees which part the scene is talking about
    glow(o, true, color, 0.55);
    if (calm()) return;
    anim.push((t) => { const k = 0.35 + 0.35 * Math.sin(t * 3); o.traverse((c) => { if (c.isMesh && c.material && c.material.emissive) c.material.emissiveIntensity = k; }); });
  }
  const text = (t, size, color, x, y, z) => { const s = label(t, size, color); s.position.set(x, y, z); stage.add(s); return s; };
  function live(size, color, x, y, z) {
    const spr = label(' ', size, color); spr.position.set(x, y, z); stage.add(spr);
    return { spr, set(t) { const n = label(t, size, color); spr.material.map.dispose(); spr.material.map = n.material.map; spr.scale.copy(n.scale); n.material.dispose(); } };
  }

  // ---------- floating info board: title + a few lines, redrawn on every tap ----------
  function wrapLines(c, t, maxW) {
    const out = []; let cur = '';
    String(t || '').split(/\s+/).forEach((w) => { const n = cur ? cur + ' ' + w : w; if (c.measureText(n).width > maxW && cur) { out.push(cur); cur = w; } else cur = n; });
    if (cur) out.push(cur); return out;
  }
  function info(x, y, z, w = 4.6) {
    const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 400; const c = cv.getContext('2d');
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const spr = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false })); spr.renderOrder = 12;
    spr.scale.set(w, w * 400 / 1024, 1); spr.position.set(x, y, z); stage.add(spr);
    return { spr, set(title, body, color = '#ffd24a') {
      c.clearRect(0, 0, 1024, 400); c.fillStyle = 'rgba(8,20,45,.86)'; c.beginPath(); c.roundRect(4, 4, 1016, 392, 34); c.fill();
      c.lineWidth = 5; c.strokeStyle = 'rgba(120,160,255,.7)'; c.stroke();
      c.textBaseline = 'top'; c.fillStyle = color; c.font = '700 54px "Segoe UI",Arial,sans-serif'; c.fillText(title, 36, 26);
      c.fillStyle = '#eaf1ff'; c.font = '38px "Segoe UI",Arial,sans-serif';
      wrapLines(c, body, 950).slice(0, 6).forEach((ln, i) => c.fillText(ln, 36, 104 + i * 48));
      tex.needsUpdate = true;
    } };
  }
  // a small 2-D picture drawn on a canvas and shown as a sprite (e.g. "what we see from Earth")
  function canvasSprite(px, size, x, y, z) {
    const cv = document.createElement('canvas'); cv.width = cv.height = px; const c = cv.getContext('2d');
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
    const spr = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false })); spr.renderOrder = 11;
    spr.scale.set(size, size, 1); spr.position.set(x, y, z); stage.add(spr);
    return { spr, c, px, refresh() { tex.needsUpdate = true; } };
  }

  // ---------- ground ----------
  function platform(r, color = 0x14305f, h = 0.16) {
    const g = new THREE.Group();
    g.add(C(r, r * 1.04, h, color, { roughness: 0.7 }, 72));
    const rim = new THREE.Mesh(new THREE.TorusGeometry(r * 1.02, 0.025, 8, 96), new THREE.MeshBasicMaterial({ color: 0x5f8fe6, transparent: true, opacity: 0.8 }));
    rim.rotation.x = Math.PI / 2; rim.position.y = h / 2; g.add(rim); g.position.y = -h / 2; stage.add(g); return g;
  }
  function shadow(x, z, r, y = 0.012) {
    const s = new THREE.Mesh(new THREE.CircleGeometry(r, 32), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.28, depthWrite: false }));
    s.rotation.x = -Math.PI / 2; s.position.set(x, y, z); stage.add(s); return s;
  }
  const frame = (px, py, pz, tx, ty, tz) => { camera.position.set(px, py, pz); controls.target.set(tx, ty, tz); };

  // ---------- motion ----------
  function tween(dur, fn, done) {          // fn(u) with u = 0..1; jumps to the end when "reduce motion" is on
    if (calm()) { fn(1); if (done) done(); return; }
    let el = 0, over = false;
    const f = (t, dt) => {
      if (over) return; el += dt; const u = Math.min(1, el / dur); fn(u * u * (3 - 2 * u));
      if (u >= 1) { over = true; setTimeout(() => { const i = anim.indexOf(f); if (i >= 0) anim.splice(i, 1); }, 0); if (done) done(); }
    };
    anim.push(f);
  }
  const loop = (fn) => { if (!calm()) anim.push(fn); else fn(0.6, 0); };     // ambient motion: one still frame when reduce-motion is on
  const along = (curve, u) => curve.getPoint(((u % 1) + 1) % 1);

  // ---------- canvas textures ----------
  function canvasTex(w, h, draw) {
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h);
    const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
  }
  // which of the scene's own words (visual.focus) belong to a part: [['root', /root/], ...] -> Set of part keys
  function focusSet(v, table) {
    const words = (v && v.focus || []).join(' | ').toLowerCase(), set = new Set();
    Object.entries(table).forEach(([k, rx]) => { if (rx.test(words)) set.add(k); });
    return set;
  }
  return { THREE, stage, anim, pickables, calm, V, at, S, E, B, C, K, T, grp, put, line, arrow, pick, pickGroup, glow, pulse, text, live,
           info, canvasSprite, platform, shadow, frame, tween, loop, along, canvasTex, focusSet };
}
