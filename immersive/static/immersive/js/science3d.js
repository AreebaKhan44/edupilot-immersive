// science3d.js - real 3-D science scenes for primary books: plants, seed growth, Moon phases, day/night & seasons,
// water cycle, states of matter, food chain, light & shadow, magnets, animal groups, parts of a computer.
// Every scene: stands on a platform, every part has a name, tap a part -> the floating board explains it,
// the words of the lesson (visual.focus) make the matching parts glow.
import { makeKit } from 'edupilot-kit';

export const SCIENCE_TYPES = ['plant', 'germination', 'moon', 'earthsun', 'watercycle', 'matter', 'foodchain', 'light', 'magnet', 'animals', 'computer'];

export function installScience(ctx) {
  const kit = makeKit(ctx);
  const std = ctx.std;
  const { THREE, stage, anim, pickables, V, at, S, E, B, C, K: Cn, T, grp, put, line, arrow, pick, pickGroup, glow, pulse, text, live,
          info, canvasSprite, platform, frame, tween, loop, canvasTex, focusSet, calm } = kit;
  const TAU = Math.PI * 2;
  const rnd = (a, b) => a + Math.random() * (b - a);
  const glass = (w, h, d, color, op) => B(w, h, d, color, { transparent: true, opacity: op, roughness: 0.2, depthWrite: false });
  const edgesOf = (m, color = 0xffffff, op = 0.5) => { m.add(new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry), new THREE.LineBasicMaterial({ color, transparent: true, opacity: op }))); return m; };
  const gold = '#ffd24a', white = '#ffffff';

  // ================================================================ 1. PLANT (parts and what each part does)
  const PLANT = {
    root: ['Roots', 'Roots hold the plant in the soil and take in water and minerals from the ground.'],
    stem: ['Stem', 'The stem holds the plant up. It carries water and food to every part of the plant.'],
    leaf: ['Leaves', 'Leaves make food for the plant from sunlight, air and water. This is called photosynthesis.'],
    flower: ['Flower', 'The flower makes seeds. Its bright petals attract bees and butterflies.'],
    fruit: ['Fruit', 'The fruit grows from the flower. It protects the seeds inside it.'],
    seed: ['Seeds', 'A new plant can grow from a seed when it gets water, air and warmth.'],
    sun: ['Sunlight', 'Plants need sunlight. The leaves catch it to make food.'],
    water: ['Water', 'Roots take in water. It travels up the stem to the leaves.'],
  };
  function plant(v) {
    platform(4.3);
    const F = focusSet(v, { root: /root/, stem: /stem|trunk/, leaf: /leaf|leaves|photosynth/, flower: /flower|petal|sepal/, fruit: /fruit/, seed: /seed/, sun: /sun|photosynth|light/, water: /water|rain/ });
    const board = info(-0.3, 5.5, 0, 4.4);
    const parts = {}; let sel = null;
    const showPart = (key) => { if (sel) glow(parts[sel], false); sel = key; if (parts[key]) glow(parts[key], true, 0x66ccff, 0.5); board.set(...PLANT[key]); };
    const reg = (key, g, lx, ly, lz) => { parts[key] = g; pickGroup(g, PLANT[key][0], () => showPart(key)); text(PLANT[key][0], 0.3, F.has(key) ? gold : white, lx, ly, lz); if (F.has(key)) pulse(g); return g; };
    // soil block you can see through, so the roots show
    put(B(3.0, 0.9, 1.5, 0x6b4423, { transparent: true, opacity: 0.55, roughness: 1, depthWrite: false }), 0, 0.45, 0);
    const root = grp(T([V(0, 0.9, 0), V(0, 0.55, 0), V(0.05, 0.12, 0)], 0.06, 0xf1e3b8));
    [[-1.0, 0.45, 0.1], [1.0, 0.45, -0.1], [-0.7, 0.28, 0.2], [0.75, 0.25, 0.15], [-0.45, 0.2, -0.2]].forEach(([x, y, z]) => root.add(T([V(0, 0.78, 0), V(x * 0.5, (0.78 + y) / 2, z * 0.5), V(x, y, z)], 0.035, 0xf1e3b8)));
    put(root); reg('root', root, 1.9, 0.3, 0.95);
    const stem = grp(T([V(0, 0.9, 0), V(0.06, 1.7, 0), V(-0.05, 2.5, 0), V(0, 3.1, 0)], 0.09, 0x3fae5a)); put(stem); reg('stem', stem, -0.8, 1.2, 0.4);
    const leaves = grp();
    [[0.55, 1.5, 0.45], [-0.55, 1.95, -0.45], [0.55, 2.4, 0.45], [-0.5, 2.8, -0.4]].forEach(([x, y, r]) => { const l = E(0.55, 0.06, 0.28, 0x4cc062); l.position.set(x, y, 0); l.rotation.z = r; leaves.add(l); });
    put(leaves); reg('leaf', leaves, -1.45, 2.3, 0.3);
    const flower = grp(); for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU; const p = E(0.27, 0.11, 0.05, 0xff6fa5); p.position.set(Math.cos(a) * 0.3, Math.sin(a) * 0.3, 0); p.rotation.z = a; flower.add(p); }
    flower.add(at(S(0.17, 0xffc400), 0, 0, 0.04)); put(flower, 0, 3.3, 0.05); reg('flower', flower, 0, 3.85, 0.1);
    const fruit = grp(T([V(0.05, 2.0, 0), V(0.5, 2.15, 0.05), V(0.85, 2.0, 0.05)], 0.035, 0x3fae5a), at(S(0.24, 0xe5484d), 0.85, 1.78, 0.05), at(Cn(0.08, 0.1, 0x3fae5a), 0.85, 2.04, 0.05));
    put(fruit); reg('fruit', fruit, 1.6, 2.6, 0.2);
    // a cut fruit lying on the ground: the seeds are inside
    const half = new THREE.Mesh(new THREE.SphereGeometry(0.36, 24, 16, 0, TAU, 0, Math.PI / 2), std(0xe5484d)); half.rotation.x = -Math.PI / 2;
    const cut = grp(half, at(new THREE.Mesh(new THREE.CircleGeometry(0.355, 24), std(0xfff0c8)), 0, 0, 0.002));
    [[-0.12, 0.1], [0.1, 0.12], [0, -0.08], [-0.15, -0.1], [0.16, -0.06]].forEach(([x, y]) => cut.add(at(E(0.045, 0.07, 0.02, 0x5a3418), x, y, 0.02)));
    put(cut, 3.1, 0.38, 0.5); reg('seed', cut, 3.1, 1.0, 0.5);
    // sun + sunlight
    const sun = grp(at(S(0.45, 0xffd24a, { emissive: 0xffb300, emissiveIntensity: 1.2 }), 0, 0, 0), arrow(V(0.3, -0.3, 0), V(1.9, -1.2, 0), 0xffd24a, 0.04), arrow(V(0.1, -0.45, 0.1), V(1.4, -2.0, 0.1), 0xffd24a, 0.04));
    put(sun, -3.2, 4.2, -0.3); parts.sun = sun;
    pickGroup(sun, 'Sunlight', () => showPart('sun')); text('Sunlight', 0.3, F.has('sun') ? gold : white, -3.2, 4.95, -0.3);
    // water travelling from the roots up to the leaves
    const path = new THREE.CatmullRomCurve3([V(-1.2, 0.55, 0.1), V(-0.3, 0.5, 0), V(0, 0.9, 0), V(0.05, 1.8, 0), V(0, 2.6, 0), V(0.5, 2.4, 0.2)]);
    const drops = []; for (let i = 0; i < 7; i++) { const d = S(0.07, 0x4aa8ff, { emissive: 0x2a7bd8, emissiveIntensity: 0.8 }); put(d); drops.push(d); pick(d, 'Water', () => showPart('water')); }
    parts.water = grp(...drops.map(() => null));
    loop((t) => drops.forEach((d, i) => d.position.copy(path.getPoint(((t * 0.12 + i / drops.length) % 1)))));
    text('Water', 0.3, F.has('water') ? gold : white, -1.7, 0.95, 0.5);
    const first = ['root', 'stem', 'leaf', 'flower', 'fruit', 'seed', 'sun', 'water'].find((k) => F.has(k));
    if (first && F.size < 4) showPart(first); else board.set('Parts of a plant', 'Tap a part to see what it does. Water moves up from the roots to the leaves.');
    frame(0, 2.7, 9.0, 0, 2.1, 0);
  }

  // ================================================================ 2. GERMINATION (seed -> seedling -> plant)
  function germination(v) {
    platform(5.2);
    const board = info(0, 4.9, 0, 5.0);
    const names = ['1  Seed', '2  Germination', '3  Seedling', '4  Young plant'];
    const msg = [
      ['Seed', 'A seed holds a tiny new plant and its food store. It waits for water, air and warmth.'],
      ['Germination', 'The seed takes in water and swells. The first root grows down into the soil.'],
      ['Seedling', 'A shoot grows up towards the light and the first tiny leaves open.'],
      ['Young plant', 'The plant now has roots, a stem and leaves. It makes its own food in sunlight.'],
    ];
    const X = [-3.5, -1.15, 1.15, 3.5], rings = [], stages = [];
    const green = 0x4cc062, rootC = 0xf1e3b8;
    X.forEach((x, i) => {
      const g = grp(); g.add(at(glass(1.7, 1.2, 1.0, 0x6b4423, 0.5), 0, 0.6, 0));
      g.add(at(E(0.17, 0.11, 0.1, 0xb07a3b), 0, 0.7, 0));
      if (i >= 1) g.add(T([V(0.12, 0.7, 0), V(0.2, 0.5, 0), V(0.18, i === 1 ? 0.28 : 0.1, 0)], 0.035, rootC));
      if (i === 2) { g.add(T([V(-0.1, 0.75, 0), V(-0.1, 1.25, 0), V(-0.05, 1.6, 0)], 0.04, green)); g.add(at(E(0.17, 0.04, 0.09, green), -0.2, 1.62, 0), at(E(0.17, 0.04, 0.09, green), 0.1, 1.62, 0)); }
      if (i === 3) { g.add(T([V(0, 1.2, 0), V(0.05, 1.8, 0), V(0, 2.3, 0)], 0.06, green)); [[0.4, 1.7, 0.4], [-0.4, 2.0, -0.4], [0.35, 2.3, 0.4], [-0.3, 2.45, -0.3]].forEach(([a, b, r]) => { const l = E(0.34, 0.05, 0.17, green); l.position.set(a, b, 0); l.rotation.z = r; g.add(l); }); g.add(T([V(0.05, 1.2, 0), V(0.0, 0.8, 0), V(0.05, 0.3, 0)], 0.05, rootC)); }
      put(g, x, 0, 0); stages.push(g);
      pickGroup(g, names[i].replace(/^\d+\s+/, ''), () => choose(i, true));
      text(names[i], 0.3, white, x, 3.0, 0);
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.98, 0.03, 8, 48), new THREE.MeshBasicMaterial({ color: 0xffd24a })); ring.rotation.x = Math.PI / 2; put(ring, x, 0.03, 0); ring.visible = false; rings.push(ring);
      if (i < 3) arrow(V(x + 1.0, 1.0, 0), V(X[i + 1] - 1.0, 1.0, 0), 0x7fb0ff, 0.04);
    });
    let cur = 0, auto = true;
    function choose(i, byUser) { cur = i; if (byUser) auto = false; rings.forEach((r, k) => { r.visible = k === i; }); board.set(...msg[i]); tween(0.5, (u) => stages[i].scale.setScalar(1 + 0.08 * Math.sin(u * Math.PI))); }
    const need = [['💧 Water', 'A seed needs water to wake up and swell.', -1.6], ['🌬 Air', 'A seed needs air to breathe.', 0], ['☀ Warmth', 'A seed needs warmth to start growing.', 1.6]];
    need.forEach(([t, b, x]) => { const s = text(t, 0.34, gold, x, 0.45, 2.6); pick(s, t.slice(2), () => board.set(t.slice(2), b)); });
    const words = (v.focus || []).join(' ').toLowerCase(); choose(/seedling/.test(words) ? 2 : /germinat/.test(words) ? 1 : 0, false);
    let tick = 0; loop((t) => { if (auto && !calm()) { const i = Math.floor(t / 2.8) % 4; if (i !== tick) { tick = i; choose(i, false); } } });
    frame(0, 3.2, 10.5, 0, 1.4, 0);
  }

  // ================================================================ 3. MOON (phases, reflected sunlight)
  const PHASES = ['New Moon', 'Waxing crescent', 'First quarter', 'Waxing gibbous', 'Full Moon', 'Waning gibbous', 'Last quarter', 'Waning crescent'];
  function moon(v) {
    const CY = 1.6, R = 2.6, SUNX = -5.4;
    const board = info(1.6, 5.1, -1.2, 5.2);
    const sun = S(1.0, 0xffd24a, { emissive: 0xffb300, emissiveIntensity: 1.3 }); put(sun, SUNX, CY, 0);
    pick(sun, 'Sun', () => board.set('The Sun', 'The Sun is a star. It makes its own light, so it is luminous. The Moon only reflects it.'));
    text('Sun (makes its own light)', 0.3, white, SUNX, CY + 1.5, 0);
    const earthTex = canvasTex(512, 256, (c, w, h) => { c.fillStyle = '#2f7fe0'; c.fillRect(0, 0, w, h); c.fillStyle = '#3fae5a'; [[110, 90, 70, 45], [230, 150, 50, 60], [380, 80, 80, 40], [420, 170, 45, 30], [60, 170, 40, 30]].forEach(([x, y, a, b]) => { c.beginPath(); c.ellipse(x, y, a, b, 0.4, 0, TAU); c.fill(); }); c.fillStyle = '#fff'; c.fillRect(0, 0, w, 14); c.fillRect(0, h - 14, w, 14); });
    const earth = S(0.8, 0xffffff, { map: earthTex }); put(earth, 0, CY, 0);
    pick(earth, 'Earth', () => board.set('Earth', 'The Moon goes around the Earth once in about one month. Half of the Moon is always lit by the Sun.'));
    const nightD = new THREE.Mesh(new THREE.SphereGeometry(0.805, 32, 16, 0, TAU, 0, Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x000814, transparent: true, opacity: 0.6 })); nightD.rotation.z = -Math.PI / 2; put(nightD, 0, CY, 0);
    text('Earth', 0.3, white, 0, CY - 1.15, 0);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(R, 0.012, 8, 128), new THREE.MeshBasicMaterial({ color: 0x6da0ff, transparent: true, opacity: 0.6 })); ring.rotation.x = Math.PI / 2; put(ring, 0, CY, 0);
    // the Moon: dark ball + a bright half that always faces the Sun
    const mg = new THREE.Group(); mg.add(S(0.34, 0x3a4060, { roughness: 1 }));
    const lit = new THREE.Mesh(new THREE.SphereGeometry(0.345, 32, 16, 0, TAU, 0, Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xf4f1dd })); lit.rotation.z = Math.PI / 2; mg.add(lit); put(mg, R, CY, 0);
    pickGroup(mg, 'Moon', () => { auto = !auto; board.set('The Moon', 'The Moon has no light of its own. It shines because it reflects sunlight. Tap a marker to see each phase.'); });
    const moonLabel = text('Moon', 0.3, white, R, CY + 0.7, 0);
    const beam = line([V(SUNX, CY, 0), V(R, CY, 0)], 0xffd24a, 0.55); stage.add(beam);
    const beamE = line([V(SUNX, CY, 0), V(-0.8, CY, 0)], 0xffd24a, 0.35); stage.add(beamE);
    // what we see from Earth
    const disc = canvasSprite(256, 2.2, 5.0, 3.0, -1.0); text('Moon as seen from Earth', 0.26, white, 5.0, 4.3, -1.0);
    const name = live(0.34, gold, 5.0, 1.65, -1.0);
    let th = Math.PI * 1.3, auto = true, target = null;
    const markers = PHASES.map((nm, i) => { const a = Math.PI + i * (Math.PI / 4); const m = S(0.12, 0x9fc2ff, { emissive: 0x4a74d8, emissiveIntensity: 0.7 }); put(m, Math.cos(a) * R, CY, -Math.sin(a) * R); pick(m, nm, () => { target = a; auto = false; }); const l = text(nm, 0.24, '#bcd0ff', Math.cos(a) * (R + 0.95), CY + 0.1, -Math.sin(a) * (R + 0.95)); return m; });
    function draw() {
      const c = disc.c, cx = 128, r = 100, k = Math.cos(th), waxing = Math.sin(th) < 0;
      c.clearRect(0, 0, 256, 256); c.fillStyle = '#12182e'; c.beginPath(); c.arc(cx, cx, r + 8, 0, TAU); c.fill();
      c.fillStyle = '#1b2038'; c.beginPath(); c.arc(cx, cx, r, 0, TAU); c.fill();
      c.save(); if (!waxing) { c.translate(256, 0); c.scale(-1, 1); }
      c.fillStyle = '#f4f1dd'; c.beginPath(); c.arc(cx, cx, r, -Math.PI / 2, Math.PI / 2); c.closePath(); c.fill();
      c.beginPath(); c.ellipse(cx, cx, r * Math.abs(k), r, 0, k < 0 ? -Math.PI / 2 : Math.PI / 2, k < 0 ? Math.PI / 2 : Math.PI * 1.5); c.closePath(); c.fillStyle = k < 0 ? '#1b2038' : '#f4f1dd'; c.fill();
      c.restore(); c.strokeStyle = '#7fa6ff'; c.lineWidth = 3; c.beginPath(); c.arc(cx, cx, r, 0, TAU); c.stroke(); disc.refresh();
      const frac = (1 + k) / 2, ix = Math.round((((th - Math.PI) / (Math.PI / 4)) % 8 + 8) % 8) % 8;
      name.set(`${PHASES[ix]} · ${Math.round(frac * 100)}% lit`);
    }
    function place() { const x = Math.cos(th) * R, z = -Math.sin(th) * R; mg.position.set(x, CY, z); moonLabel.position.set(x, CY + 0.7, z); beam.geometry.setFromPoints([V(SUNX, CY, 0), V(x, CY, z)]); draw(); }
    const words = (v.focus || []).join(' ').toLowerCase();
    if (/full/.test(words)) th = TAU; else if (/new/.test(words)) th = Math.PI; else if (/crescent/.test(words)) th = Math.PI * 1.25;
    place(); board.set('Moon & light', 'The Moon has no light of its own: it reflects the Sun. We see a different lit part each night. Tap a marker!');
    loop((t, dt) => { if (target !== null) { let d = ((target - th + Math.PI * 3) % TAU) - Math.PI; th += Math.sign(d) * Math.min(Math.abs(d), dt * 2.2); if (Math.abs(d) < 0.01) target = null; place(); } else if (auto && !calm()) { th += dt * 0.35; place(); } });
    frame(0, 7.6, 9.6, -1.4, 1.6, 0);
  }

  // ================================================================ 4. EARTH & SUN (day and night, seasons)
  const earthMap = () => canvasTex(512, 256, (c, w, h) => { c.fillStyle = '#2f7fe0'; c.fillRect(0, 0, w, h); c.fillStyle = '#3fae5a'; [[110, 90, 70, 45], [230, 150, 50, 60], [380, 80, 80, 40], [440, 170, 45, 30], [60, 170, 40, 30], [300, 60, 40, 22]].forEach(([x, y, a, b]) => { c.beginPath(); c.ellipse(x, y, a, b, 0.4, 0, TAU); c.fill(); }); c.fillStyle = '#fff'; c.fillRect(0, 0, w, 16); c.fillRect(0, h - 16, w, 16); });
  function earthsun(v) {
    const CY = 1.7, board = info(1.8, 4.9, -1.0, 5.2);
    const words = (v.focus || []).join(' ').toLowerCase();
    let mode = /season|revolv|orbit|year/.test(words) ? 'seasons' : 'daynight';
    const toggle = live(0.3, gold, 3.4, 0.5, 2.6); pick(toggle.spr, 'Switch view', () => { mode = mode === 'daynight' ? 'seasons' : 'daynight'; rebuild(); });
    const c0 = stage.children.length, p0 = pickables.length, a0 = anim.length;     // everything after this point is rebuilt on a switch
    const mkSun = () => S(1.0, 0xffd24a, { emissive: 0xffb300, emissiveIntensity: 1.3 });
    function rebuild() {
      anim.length = a0; pickables.length = p0;
      while (stage.children.length > c0) { const o = stage.children[stage.children.length - 1]; stage.remove(o); o.traverse?.((c) => { c.geometry?.dispose(); c.material?.map?.dispose?.(); c.material?.dispose?.(); }); }
      toggle.set(mode === 'daynight' ? '🔄 Show the seasons' : '🔄 Show day & night');
      (mode === 'daynight' ? dayNight : seasons)();
    }
    function mkEarth(r) {
      const g = new THREE.Group(), tilt = new THREE.Group(); tilt.rotation.z = THREE.MathUtils.degToRad(23.5);
      const e = S(r, 0xffffff, { map: earthMap() }); tilt.add(e, line([V(0, -r * 1.5, 0), V(0, r * 1.5, 0)], 0xffffff, 0.85)); g.add(tilt); return { g, e };
    }
    function night(r, dir) {
      const d = new THREE.Mesh(new THREE.SphereGeometry(r * 1.01, 32, 16, 0, TAU, 0, Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x000814, transparent: true, opacity: 0.6 }));
      d.quaternion.setFromUnitVectors(V(0, 1, 0), dir); return d;
    }
    function dayNight() {
      const sun = mkSun(); put(sun, -6.8, CY, 0); text('Sun', 0.3, white, -6.8, CY + 1.4, 0);
      pick(sun, 'Sun', () => board.set('The Sun', 'The Sun lights one half of the Earth. It is day on that half and night on the other half.'));
      const { g, e } = mkEarth(1.1); put(g, 0, CY, 0); put(night(1.1, V(1, 0, 0)), 0, CY, 0);
      const pin = grp(at(Cn(0.07, 0.28, 0xe5484d), 0, 0.14, 0), at(S(0.08, 0xe5484d), 0, 0.3, 0)); const lat = 0.55, lon = 0.9;
      const nrm = V(Math.cos(lat) * Math.cos(lon), Math.sin(lat), Math.cos(lat) * Math.sin(lon));
      pin.position.copy(nrm.clone().multiplyScalar(1.08)); pin.quaternion.setFromUnitVectors(V(0, 1, 0), nrm); e.add(pin);
      pickGroup(pin, 'You live here', () => board.set('Where you live', 'The Earth spins once in 24 hours. When your place turns towards the Sun it is day; when it turns away it is night.'));
      pick(e, 'Earth', () => board.set('Earth spins (rotation)', 'The Earth spins on its axis once every 24 hours. This gives us day and night. The Sun seems to rise in the east.'));
      const state = live(0.4, gold, 0, CY + 1.9, 0), wp = V(), ep = V();
      loop((t) => { e.rotation.y = t * 0.55; e.updateWorldMatrix(true, false); pin.getWorldPosition(wp); g.getWorldPosition(ep); state.set(wp.x - ep.x < 0 ? '☀ Day where you live' : '🌙 Night where you live'); });
      arrow(V(-5.4, CY, 0), V(-1.5, CY, 0), 0xffd24a, 0.04); text('Sunlight', 0.26, '#ffe38a', -3.5, CY + 0.4, 0);
      board.set('Day and night', 'The Earth spins (rotates) like a top. The red pin shows your place: watch it go from day to night.');
      frame(0, 4.2, 10.8, -1.5, CY, 0);
    }
    function seasons() {
      const SR = 3.6, sun = mkSun(); put(sun, 0, CY, 0); text('Sun', 0.3, white, 0, CY + 1.4, 0);
      pick(sun, 'Sun', () => board.set('The Sun', 'The Earth goes once around the Sun in one year. It stays tilted the same way all the time.'));
      const ring = new THREE.Mesh(new THREE.TorusGeometry(SR, 0.012, 8, 128), new THREE.MeshBasicMaterial({ color: 0x6da0ff, transparent: true, opacity: 0.6 })); ring.rotation.x = Math.PI / 2; put(ring, 0, CY, 0);
      const SEA = [['June', 'Summer in the north', 'The northern half leans towards the Sun: long, hot days. In the south it is winter.', 0],
        ['September', 'Autumn in the north', 'Neither half leans towards the Sun. Days and nights are about equal.', Math.PI / 2],
        ['December', 'Winter in the north', 'The northern half leans away from the Sun: short, cold days. In the south it is summer.', Math.PI],
        ['March', 'Spring in the north', 'Neither half leans towards the Sun. Days and nights are about equal.', Math.PI * 1.5]];
      SEA.forEach(([m, s2, b2, a]) => {
        const { g, e } = mkEarth(0.55), pos = V(Math.cos(a) * SR, CY, Math.sin(a) * SR); put(g, pos.x, pos.y, pos.z); put(night(0.55, pos.clone().normalize()), pos.x, pos.y, pos.z);
        pick(e, `${m}: ${s2}`, () => board.set(`${m}: ${s2}`, b2)); text(m, 0.28, white, pos.x, CY - 0.95, pos.z); text(s2, 0.22, gold, pos.x, CY - 1.3, pos.z);
      });
      const d = S(0.1, 0xffe066, { emissive: 0xffcc33, emissiveIntensity: 1.5 }); put(d); loop((t) => d.position.set(Math.cos(t * 0.3) * SR, CY, Math.sin(t * 0.3) * SR));
      board.set('Seasons', 'The Earth goes around the Sun once a year while tilted. Tap each Earth to see the season.');
      frame(0, 6.4, 10.4, 0.6, CY, 0);
    }
    rebuild();
  }

  // ================================================================ 5. WATER CYCLE
  function watercycle(v) {
    platform(5.4); const board = info(0.4, 5.6, 0, 5.2);
    const F = focusSet(v, { evap: /evapor|vapou?r|heat|sun/, cond: /condens|cloud/, prec: /precip|rain|snow|hail/, coll: /collect|river|sea|ocean|lake|stream/ });
    const STEP = { evap: ['1  Evaporation', 'The Sun heats the sea. Water turns into invisible water vapour and rises.'], cond: ['2  Condensation', 'High up it is cold. The vapour cools and turns into tiny drops that make clouds.'],
      prec: ['3  Precipitation', 'The drops in the cloud get heavy and fall as rain, snow or hail.'], coll: ['4  Collection', 'Water runs down the mountain in rivers and flows back to the sea. Then it begins again.'] };
    put(B(3.8, 0.5, 3.4, 0x2a7fd6, { transparent: true, opacity: 0.85 }), 2.7, 0.25, 0); text('Sea', 0.3, white, 3.0, 0.9, 1.4);
    put(B(4.4, 0.4, 3.4, 0x4a8f3a), -2.3, 0.2, 0);
    const mtn = grp(at(Cn(1.7, 2.6, 0x8a8f98, { flatShading: true }, 7), 0, 1.3, 0), at(Cn(0.55, 0.8, 0xffffff, { flatShading: true }, 7), 0, 2.5, 0)); put(mtn, -3.3, 0.4, 0);
    pick(mtn.children[0], 'Mountain', () => board.set('Mountain', 'Rain and snow fall on the mountain. The water runs down in streams and rivers.'));
    const river = T([V(-2.9, 1.4, 0.7), V(-2.3, 0.75, 0.9), V(-1.0, 0.48, 0.8), V(0.8, 0.46, 0.7)], 0.09, 0x4aa8ff, { emissive: 0x2a7bd8, emissiveIntensity: 0.4 }); put(river);
    const rpath = new THREE.CatmullRomCurve3([V(-2.9, 1.4, 0.7), V(-2.3, 0.75, 0.9), V(-1.0, 0.5, 0.8), V(1.2, 0.55, 0.7)]);
    const cloud = grp(); [[0, 0, 0.7], [0.7, -0.1, 0.55], [-0.7, -0.1, 0.55], [0.3, 0.3, 0.5], [-0.3, 0.3, 0.45]].forEach(([x, y, r]) => cloud.add(at(S(r, 0xf2f6ff, { roughness: 1 }), x, y, 0))); put(cloud, -2.2, 4.0, 0);
    pickGroup(cloud, 'Cloud', () => pickStep('cond'));
    const sun = S(0.55, 0xffd24a, { emissive: 0xffb300, emissiveIntensity: 1.3 }); put(sun, 4.2, 4.4, -0.5); pick(sun, 'Sun', () => pickStep('evap'));
    const mk = (n, c) => { const a = []; for (let i = 0; i < n; i++) { const d = S(0.07, c, { emissive: c, emissiveIntensity: 0.5 }); put(d); a.push(d); } return a; };
    const vap = mk(9, 0xcfe6ff), rain = mk(12, 0x4aa8ff), rv = mk(8, 0x4aa8ff); const off = (i, n) => (i / n);
    loop((t) => {
      vap.forEach((d, i) => { const u = (t * 0.16 + off(i, vap.length)) % 1, x0 = 2.2 + (i % 3) * 0.7; d.position.set(x0 + (-2.2 - x0 + 0.4) * u * u, 0.6 + 3.3 * u, ((i * 37) % 5 - 2) * 0.25); d.scale.setScalar(0.6 + 0.8 * u); });
      rain.forEach((d, i) => { const u = (t * 0.55 + off(i, rain.length)) % 1; d.position.set(-2.9 + (i % 4) * 0.45, 3.6 - 2.1 * u, ((i * 53) % 5 - 2) * 0.22); });
      rv.forEach((d, i) => d.position.copy(rpath.getPoint((t * 0.1 + off(i, rv.length)) % 1)));
    });
    const lab = {}; const step = (key, x, y, z) => { lab[key] = text(STEP[key][0], 0.32, F.has(key) ? gold : white, x, y, z); pick(lab[key], STEP[key][0].slice(3), () => pickStep(key)); };
    step('evap', 2.4, 2.6, 1.2); step('cond', -2.2, 5.1, 0.6); step('prec', -0.9, 3.0, 1.0); step('coll', 0.0, 1.3, 1.4);
    function pickStep(k) { board.set(...STEP[k].map((s, i) => (i ? s : s.slice(3)))); }
    const f = ['evap', 'cond', 'prec', 'coll'].find((k) => F.has(k)); if (f) pickStep(f); else board.set('The water cycle', 'Water keeps moving: up, into clouds, down as rain, and back to the sea. Tap a name to learn each step.');
    frame(0, 3.6, 12, 0, 2.3, 0);
  }

  // ================================================================ 6. STATES OF MATTER (solid, liquid, gas)
  function matter(v) {
    platform(4.3); const board = info(0, 5.2, 0, 5.0);
    const MSG = [['Solid · ice', 'Particles are packed tightly and only wobble in place. A solid keeps its own shape.'], ['Liquid · water', 'Particles are close but slide past each other. A liquid takes the shape of its container.'], ['Gas · steam', 'Particles are far apart and zoom about in every direction. A gas fills the whole container.']];
    const COL = [new THREE.Color(0xa8d8ff), new THREE.Color(0x3b9ae1), new THREE.Color(0xe3e9f5)];
    const box = glass(1.8, 2.0, 1.4, 0xbfe0ff, 0.12); edgesOf(box, 0xffffff, 0.7); put(box, 0, 1.1, 0);
    const parts = [];
    for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) for (let k = 0; k < 3; k++) {
      const m = S(0.11, 0xa8d8ff, { roughness: 0.3 }); const home = V(-0.63 + i * 0.42, 0.34 + j * 0.42, -0.42 + k * 0.42); m.position.copy(home).add(V(0, 0.1, 0)); stage.add(m);
      parts.push({ m, home, vel: V(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).normalize(), ph: Math.random() * 6 }); pick(m, 'Particle', () => board.set(...MSG[st]));
    }
    let st = 0; const live1 = live(0.4, gold, 0, 3.55, 0), col = new THREE.Color();
    function setState(n, how) { st = Math.max(0, Math.min(2, n)); live1.set(MSG[st][0]); board.set(how ? how : MSG[st][0], MSG[st][1]); }
    const flame = grp(at(Cn(0.35, 0.8, 0xff7a1a, { emissive: 0xff5a00, emissiveIntensity: 1 }), 0, 0.4, 0), at(Cn(0.2, 0.5, 0xffd24a, { emissive: 0xffc400, emissiveIntensity: 1 }), 0, 0.3, 0.05), at(C(0.5, 0.55, 0.2, 0x555b6e), 0, -0.05, 0));
    put(flame, 3.0, 0.2, 0.9); pickGroup(flame, 'Heat it', () => setState(st + 1, st === 0 ? 'Melting' : st === 1 ? 'Boiling (evaporating)' : 'Hot gas')); text('🔥 Heat', 0.34, '#ffb06a', 3.0, 1.45, 0.9);
    const ice = grp(at(B(0.7, 0.7, 0.7, 0xbfe6ff, { transparent: true, opacity: 0.7 }), 0, 0.35, 0), at(B(0.45, 0.45, 0.45, 0xe6f6ff, { transparent: true, opacity: 0.8 }), 0.1, 0.8, 0.1));
    put(ice, -3.0, 0.1, 0.9); pickGroup(ice, 'Cool it', () => setState(st - 1, st === 2 ? 'Condensing' : st === 1 ? 'Freezing' : 'Very cold')); text('❄ Cool', 0.34, '#8fd0ff', -3.0, 1.45, 0.9);
    const words = (v.focus || []).join(' ').toLowerCase(); setState(/\bgas|steam|vapou?r/.test(words) && !/solid/.test(words) ? 2 : /liquid|water/.test(words) && !/solid/.test(words) ? 1 : 0);
    loop((t, dt) => {
      dt = Math.min(dt, 0.05); const spd = [0, 0.7, 2.0][st]; col.lerp(COL[st], 0.08);
      parts.forEach((p) => {
        p.m.material.color.copy(col);
        if (st === 0) { const q = p.home.clone().add(V(Math.sin(t * 22 + p.ph) * 0.012, Math.cos(t * 19 + p.ph) * 0.012, 0)); p.m.position.lerp(q, Math.min(1, dt * 5)); return; }
        const top = st === 1 ? 1.15 : 1.9, pos = p.m.position; pos.addScaledVector(p.vel, spd * dt);
        if (Math.abs(pos.x) > 0.74) { p.vel.x *= -1; pos.x = Math.sign(pos.x) * 0.74; } if (Math.abs(pos.z) > 0.54) { p.vel.z *= -1; pos.z = Math.sign(pos.z) * 0.54; }
        if (pos.y > top) { p.vel.y = -Math.abs(p.vel.y); pos.y = top; } if (pos.y < 0.2) { p.vel.y = Math.abs(p.vel.y); pos.y = 0.2; }
        if (st === 1 && Math.random() < dt * 2) p.vel.add(V(rnd(-0.6, 0.6), rnd(-0.6, 0.6), rnd(-0.6, 0.6))).normalize();
      });
    });
    frame(0, 3.0, 9.4, 0, 1.6, 0);
  }

  // ================================================================ 7. FOOD CHAIN (energy flows sun -> plant -> animal -> animal)
  function foodchain(v) {
    platform(5.4); const board = info(0, 4.7, 0, 5.4);
    const F = focusSet(v, { sun: /sun/, grass: /grass|plant|producer/, rabbit: /rabbit|herbivore|primary/, fox: /fox|carnivore|predator|secondary/ });
    const grass = grp(); for (let i = 0; i < 28; i++) { const a = rnd(0, TAU), r = Math.sqrt(Math.random()) * 1.0; grass.add(at(Cn(0.05, rnd(0.4, 0.85), i % 2 ? 0x3fae5a : 0x58c96f, undefined, 5), Math.cos(a) * r, 0.3, Math.sin(a) * r * 0.7)); }
    grass.add(at(C(1.1, 1.15, 0.08, 0x2f7a3e), 0, 0.04, 0));
    const rabbit = grp(at(E(0.55, 0.38, 0.38, 0xd8c7b0), 0, 0.55, 0), at(S(0.27, 0xd8c7b0), -0.52, 0.82, 0), at(E(0.07, 0.3, 0.05, 0xd8c7b0), -0.5, 1.2, 0.1), at(E(0.07, 0.3, 0.05, 0xd8c7b0), -0.5, 1.2, -0.1), at(S(0.13, 0xffffff), 0.55, 0.6, 0), at(S(0.04, 0x111111), -0.72, 0.9, 0.14), at(S(0.04, 0x111111), -0.72, 0.9, -0.14), at(S(0.05, 0xff8aa0), -0.8, 0.8, 0));
    const fox = grp(at(E(0.85, 0.38, 0.34, 0xe8731f), 0, 0.65, 0), at(S(0.3, 0xe8731f), -0.85, 0.9, 0), at(Cn(0.13, 0.4, 0x2a2018), -1.2, 0.85, 0), at(Cn(0.1, 0.3, 0xe8731f), -0.82, 1.22, 0.14), at(Cn(0.1, 0.3, 0xe8731f), -0.82, 1.22, -0.14), at(E(0.6, 0.17, 0.17, 0xe8731f), 1.05, 0.75, 0), at(S(0.17, 0xffffff), 1.55, 0.82, 0), at(S(0.04, 0x111111), -1.0, 1.0, 0.16), at(S(0.04, 0x111111), -1.0, 1.0, -0.16));
    fox.children[5].rotation.z = 0; fox.children[2].rotation.z = Math.PI / 2; [[-0.5, 0.2], [0.5, 0.2]].forEach(([x, z]) => { fox.add(at(C(0.06, 0.06, 0.4, 0x3b2a22), x, 0.2, z), at(C(0.06, 0.06, 0.4, 0x3b2a22), x, 0.2, -z)); });
    [[-0.3, 0.2], [0.3, 0.2]].forEach(([x, z]) => rabbit.add(at(C(0.05, 0.05, 0.3, 0xbfae98), x, 0.15, z), at(C(0.05, 0.05, 0.3, 0xbfae98), x, 0.15, -z)));
    const sun = S(0.7, 0xffd24a, { emissive: 0xffb300, emissiveIntensity: 1.3 }); put(sun, -4.2, 4.0, 0);
    const X = [-3.2, 0.2, 3.6]; put(grass, X[0], 0, 0); put(rabbit, X[1], 0, 0); put(fox, X[2] - 0.2, 0, 0);
    const DATA = {
      sun: ['The Sun', 'The Sun gives the energy that every food chain starts with.'],
      grass: ['Grass · Producer', 'Plants make their own food using sunlight. They are called producers.'],
      rabbit: ['Rabbit · Herbivore', 'The rabbit eats plants only. It is a consumer: it cannot make its own food.'],
      fox: ['Fox · Carnivore', 'The fox eats other animals such as the rabbit. Carnivores are meat eaters.'],
    };
    const items = { sun, grass, rabbit, fox };
    Object.entries(items).forEach(([k, o]) => { const m = k === 'sun' ? o : o; pickGroup(m.isMesh ? grp() : m, DATA[k][0], () => board.set(...DATA[k])); if (m.isMesh) pick(m, DATA[k][0], () => board.set(...DATA[k])); if (F.has(k)) pulse(o); });
    text('Sun', 0.3, white, -4.2, 5.0, 0); text('Grass', 0.32, F.has('grass') ? gold : white, X[0], 1.75, 0); text('Producer', 0.24, '#9fe0a8', X[0], 1.4, 0);
    text('Rabbit', 0.32, F.has('rabbit') ? gold : white, X[1], 1.9, 0); text('Herbivore', 0.24, '#9fe0a8', X[1], 1.55, 0);
    text('Fox', 0.32, F.has('fox') ? gold : white, X[2], 1.9, 0); text('Carnivore', 0.24, '#ff9f9f', X[2], 1.55, 0);
    const P = [V(-4.0, 3.5, 0), V(X[0], 1.3, 0), V(X[1] - 0.2, 1.0, 0), V(X[2] - 0.6, 1.0, 0)];
    arrow(P[0], P[1], 0xffd24a, 0.05); arrow(V(X[0] + 1.2, 1.0, 0), V(X[1] - 1.1, 1.0, 0), 0x7fb0ff, 0.05); arrow(V(X[1] + 1.0, 1.0, 0), V(X[2] - 1.7, 1.0, 0), 0x7fb0ff, 0.05);
    const orb = S(0.14, 0xffe066, { emissive: 0xffcc33, emissiveIntensity: 1.6 }); put(orb); const path = new THREE.CatmullRomCurve3([P[0], V(X[0], 1.25, 0), V(X[1] - 0.2, 1.1, 0), V(X[2] - 0.6, 1.1, 0)], false, 'catmullrom', 0.1);
    loop((t) => orb.position.copy(path.getPoint((t * 0.12) % 1)));
    const first = ['sun', 'grass', 'rabbit', 'fox'].find((k) => F.has(k)); if (first && F.size < 3) board.set(...DATA[first]); else board.set('A food chain', 'The arrows show how food energy moves: Sun → grass → rabbit → fox. Tap each living thing.');
    frame(0, 3.4, 11.4, 0, 1.6, 0);
  }

  // ================================================================ 8. LIGHT & SHADOW (opaque / translucent / transparent)
  function light(v) {
    platform(5.4); const board = info(0, 4.5, 0, 5.2);
    const SCREEN = 3.8, TORCH = -3.9; let on = true;
    const torch = grp(at(C(0.2, 0.2, 1.0, 0x3b4a6b), 0, 0, 0), at(C(0.42, 0.2, 0.4, 0x6b7fa8), 0.65, 0, 0)); torch.children.forEach((c) => { c.rotation.z = -Math.PI / 2; }); torch.children[1].position.x = 0.65; torch.children[0].position.x = -0.1;
    const bulb = S(0.25, 0xfff3b0, { emissive: 0xffe066, emissiveIntensity: 1.4 }); bulb.position.set(0.88, 0, 0); torch.add(bulb); put(torch, TORCH, 0.9, 0); put(C(0.12, 0.2, 0.7, 0x3b4a6b), TORCH, 0.35, 0);
    pickGroup(torch, 'Torch · tap to switch on / off', () => { on = !on; bulb.material.emissiveIntensity = on ? 1.4 : 0; apply(); board.set(on ? 'Light is on' : 'Light is off', on ? 'The torch makes its own light, so it is a luminous object. Light travels in straight lines.' : 'No light, no shadow. Tap the torch to switch it on again.'); });
    text('Torch (a source of light)', 0.28, white, TORCH, 2.2, 0);
    put(B(0.1, 2.8, 3.4, 0xf4f6fb, { roughness: 0.9 }), SCREEN, 1.4, 0); text('Screen', 0.3, white, SCREEN, 3.1, 0);
    const sh = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 1.6), new THREE.MeshBasicMaterial({ color: 0x0a1020, transparent: true, opacity: 0, depthWrite: false })); sh.rotation.y = -Math.PI / 2; put(sh, SCREEN - 0.06, 0.9, 0);
    text('Shadow', 0.28, '#9fb4ff', SCREEN - 0.4, 0.15, 1.8);
    const bm = () => new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.7, 1, 32, 1, true), new THREE.MeshBasicMaterial({ color: 0xffe9a0, transparent: true, opacity: 0.22, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
    const b1 = bm(), b2 = bm(); stage.add(b1, b2); const X0 = TORCH + 0.95;
    function setBeam(m, xa, xb, ra, rb, op) {            // a see-through cone from x=xa (radius ra) to x=xb (radius rb)
      m.geometry.dispose(); m.geometry = new THREE.CylinderGeometry(ra, rb, 1, 32, 1, true);
      m.scale.set(1, Math.abs(xb - xa), 1); m.position.set((xa + xb) / 2, 0.9, 0); m.rotation.z = Math.PI / 2; m.material.opacity = op; m.visible = op > 0.005;
    }
    const OBJ = [
      { n: 'Glass', kind: 'Transparent', op: 0.15, sh: 0.0, build: () => glass(0.18, 1.4, 1.2, 0x9fd8ff, 0.3), msg: 'Transparent: almost all the light passes through, so there is hardly any shadow. You can see clearly through it.', x: -1.4 },
      { n: 'Frosted glass', kind: 'Translucent', op: 0.09, sh: 0.3, build: () => glass(0.18, 1.4, 1.2, 0xffffff, 0.6), msg: 'Translucent: some light passes through but you cannot see clearly. It makes a faint, soft shadow.', x: 0, },
      { n: 'Wooden board', kind: 'Opaque', op: 0.0, sh: 0.88, build: () => B(0.18, 1.4, 1.2, 0x9a6a3a, { roughness: 0.8 }), msg: 'Opaque: it blocks all the light, so it makes a dark shadow. Light cannot bend round it.', x: 1.4 },
    ];
    let active = null; const meshes = OBJ.map((o) => { const m = o.build(); put(m, o.x, 0.7, 2.3); pick(m, `${o.n} (${o.kind})`, () => choose(o)); text(`${o.n}`, 0.26, white, o.x, 1.65, 2.3); text(o.kind, 0.24, gold, o.x, 1.35, 2.3); return m; });
    function apply() {
      if (!on) { b1.visible = b2.visible = false; sh.material.opacity = 0; return; }
      if (!active) { setBeam(b1, X0, SCREEN, 0.3, 1.3, 0.22); b2.visible = false; sh.material.opacity = 0; return; }
      setBeam(b1, X0, 0, 0.3, 0.7, 0.22); setBeam(b2, 0, SCREEN, 0.7, 1.3, active.op); sh.material.opacity = active.sh;
    }
    function choose(o) {
      meshes.forEach((m, i) => tween(0.7, (u) => { const isMe = OBJ[i] === o; m.position.x = THREE.MathUtils.lerp(m.position.x, isMe ? 0 : OBJ[i].x, u); m.position.z = THREE.MathUtils.lerp(m.position.z, isMe ? 0 : 2.3, u); }));
      active = o; apply(); board.set(`${o.n} · ${o.kind}`, o.msg);
    }
    board.set('Light and shadow', 'Light travels in straight lines. Tap glass, frosted glass or the board to put it in the beam and see its shadow.');
    const words = (v.focus || []).join(' ').toLowerCase(); apply();
    const pre = /transparent/.test(words) ? 0 : /translucent/.test(words) ? 1 : /opaque|shadow/.test(words) ? 2 : -1; if (pre >= 0) choose(OBJ[pre]);
    frame(0, 3.2, 11.2, 0, 1.4, 0);
  }

  // ================================================================ 9. MAGNET (attract / repel, field)
  function magnet(v) {
    platform(5.2); const board = info(0, 5.0, 0, 5.2);
    const N = grp(at(B(1.2, 0.4, 0.6, 0xe5484d), 0.6, 0, 0)), Sx = grp(at(B(1.2, 0.4, 0.6, 0x2b6cb0), -0.6, 0, 0));
    const mag = grp(N, Sx); put(mag, 0, 0.3, 0); pickGroup(mag, 'Bar magnet', () => board.set('Bar magnet', 'A magnet has two poles: North (red) and South (blue). The pull is strongest at the poles.'));
    text('N', 0.45, '#ffffff', 1.0, 0.75, 0.32); text('S', 0.45, '#ffffff', -1.0, 0.75, 0.32);
    const fieldC = 0xffd24a;
    for (let k = 1; k <= 4; k++) for (const sg of [1, -1]) {
      const a = 1.3 + k * 0.45, b = 0.55 * k, pts = []; for (let i = 0; i <= 48; i++) { const s = (i / 48) * Math.PI; pts.push(V(Math.cos(s) * a, 0.2, sg * Math.sin(s) * b)); } stage.add(line(pts, fieldC, 0.35));
      for (let i = 3; i < 48; i += 5) { const p = pts[i], q = pts[i + 1]; const f = B(0.2, 0.02, 0.025, 0x1c2233); f.position.set(p.x, 0.17, p.z); f.rotation.y = -Math.atan2(q.z - p.z, q.x - p.x); stage.add(f); }
    }
    text('Magnetic field (iron filings)', 0.26, '#ffe38a', 0, 0.2, -3.6);
    const IT = [
      { n: 'Iron nail', mag: true, x: -3.6, build: () => grp(at(C(0.04, 0.04, 0.7, 0xaab2c2, { metalness: 0.8 }), 0, 0, 0), at(C(0.1, 0.1, 0.04, 0xaab2c2, { metalness: 0.8 }), 0, 0.37, 0)) },
      { n: 'Paper clip', mag: true, x: -1.2, build: () => grp(T([V(-0.25, 0, 0), V(0.25, 0, 0), V(0.25, 0.12, 0), V(-0.15, 0.12, 0), V(-0.15, -0.1, 0), V(0.3, -0.1, 0)], 0.02, 0xc4ccd8, { metalness: 0.8 })) },
      { n: 'Eraser', mag: false, x: 1.2, build: () => grp(at(B(0.6, 0.2, 0.3, 0xff8aa0), 0, 0, 0), at(B(0.3, 0.205, 0.31, 0x4a74d8), 0.15, 0, 0)) },
      { n: 'Wooden pencil', mag: false, x: 3.6, build: () => grp(at(C(0.05, 0.05, 0.8, 0xf2c14e, undefined, 6), 0, 0, 0), at(Cn(0.05, 0.14, 0xe6c9a0), 0, 0.47, 0)) },
    ];
    const done = new Set();
    IT.forEach((it) => {
      const g = it.build(); g.rotation.z = Math.PI / 2; put(g, it.x, 0.1, 2.6); pickGroup(g, it.n, () => {
        if (done.has(it.n)) return; done.add(it.n); const x0 = g.position.x, z0 = g.position.z;
        if (it.mag) { const tx = x0 < 0 ? -1.45 : 1.45; tween(1.0, (u) => g.position.set(x0 + (tx - x0) * u, 0.3, z0 + (0.2 - z0) * u)); board.set(`${it.n} ✔`, 'Attracted! Iron and steel things are magnetic: the magnet pulls them.'); }
        else { tween(0.5, (u) => { g.position.x = x0 + Math.sin(u * Math.PI * 6) * 0.08; }); board.set(`${it.n} ✘`, 'Not attracted. Wood, plastic and rubber are not magnetic.'); }
      }); text(it.n, 0.26, white, it.x, 1.0, 2.6);
    });
    board.set('Magnets', 'Tap each object on the table. A magnet attracts iron and steel, but not wood or plastic.');
    frame(0, 4.8, 8.8, 0, 0.5, 0.8);
  }

  // ================================================================ 9. ANIMALS (mammal, bird, fish, reptile, insect: what makes each group)
  function animals(v) {
    platform(6.2); const board = info(0, 4.9, 0, 6.0);
    const F = focusSet(v, {
      mammal: /mammal|\bcows?\b|\bdogs?\b|\bcats?\b|horse|goat|sheep|rabbit|elephant|lion|tiger|\bmilk\b|\bfur\b|\bhair\b|pet\b|domestic|farm|wild/,
      bird: /\bbirds?\b|\bhens?\b|parrot|eagle|sparrow|crow|feather|\bwings?\b|\beggs?\b|beak|\bfly|flies/,
      fish: /\bfish|\bgills?\b|\bswim|\bfins?\b|\bscales?\b|aquatic/,
      reptile: /reptile|snake|lizard|crocodile|turtle|tortoise|creep|crawl/,
      insect: /insect|butterfl|\bbees?\b|\bants?\b|six legs|antenna|caterpillar|spider|beetle/,
    });
    const leg = (x, z, h, col, r = 0.07) => at(C(r, r, h, col), x, h / 2, z);
    // --- cow (mammal)
    const cow = grp(at(B(1.5, 0.75, 0.7, 0xf4f1ea), 0, 0.95, 0), at(B(0.5, 0.45, 0.4, 0x5b3a29), 0.1, 1.05, 0.36), at(B(0.45, 0.4, 0.4, 0x5b3a29), -0.4, 1.0, -0.36),
      at(B(0.5, 0.5, 0.5, 0xf4f1ea), -0.95, 1.2, 0), at(B(0.22, 0.2, 0.52, 0xf2a7a7), -1.22, 1.08, 0), at(Cn(0.06, 0.28, 0xfff2c4), -0.95, 1.6, 0.18), at(Cn(0.06, 0.28, 0xfff2c4), -0.95, 1.6, -0.18),
      at(S(0.04, 0x111111), -1.18, 1.3, 0.14), at(S(0.04, 0x111111), -1.18, 1.3, -0.14), at(C(0.03, 0.03, 0.7, 0x3b2a22), 0.8, 0.95, 0),
      leg(-0.55, 0.25, 0.6, 0xe8e2d4, 0.09), leg(-0.55, -0.25, 0.6, 0xe8e2d4, 0.09), leg(0.55, 0.25, 0.6, 0xe8e2d4, 0.09), leg(0.55, -0.25, 0.6, 0xe8e2d4, 0.09));
    // --- hen (bird)
    const hen = grp(at(E(0.5, 0.42, 0.36, 0xc2622d), 0, 0.85, 0), at(S(0.22, 0xc2622d), -0.42, 1.28, 0), at(Cn(0.07, 0.2, 0xffc933), -0.68, 1.26, 0), at(S(0.07, 0xe5252a), -0.4, 1.52, 0),
      at(E(0.28, 0.2, 0.06, 0x8c3f18), 0.05, 0.9, 0.34), at(E(0.28, 0.2, 0.06, 0x8c3f18), 0.05, 0.9, -0.34), at(Cn(0.2, 0.5, 0x7a3515), 0.5, 1.05, 0), at(S(0.035, 0x111111), -0.55, 1.34, 0.17),
      leg(-0.08, 0.1, 0.5, 0xffb300, 0.03), leg(-0.08, -0.1, 0.5, 0xffb300, 0.03));
    hen.children[6].rotation.z = -Math.PI / 2.4;
    // --- fish in a glass tank (fish)
    const fish = grp(at(glass(1.7, 1.2, 1.0, 0x7ec8ff, 0.28), 0, 0.7, 0), at(B(1.7, 0.08, 1.0, 0xd9b779), 0, 0.14, 0));
    const f1 = grp(at(E(0.38, 0.2, 0.12, 0xff8a1f), 0, 0, 0), at(Cn(0.17, 0.3, 0xff6a00), 0.4, 0, 0), at(S(0.035, 0x111111), -0.22, 0.05, 0.1), at(E(0.1, 0.1, 0.02, 0xffd08a), 0, -0.1, 0.1));
    f1.children[1].rotation.z = Math.PI / 2; f1.position.set(0, 0.75, 0); fish.add(f1);
    loop((t) => { f1.position.x = Math.sin(t * 0.8) * 0.5; f1.rotation.y = Math.cos(t * 0.8) > 0 ? 0 : Math.PI; f1.position.y = 0.75 + Math.sin(t * 2) * 0.06; });
    // --- snake (reptile)
    const snakePts = []; for (let i = 0; i <= 16; i++) snakePts.push(V(-0.9 + i * 0.12, 0.1, Math.sin(i * 0.9) * 0.3));
    const snake = grp(at(T(snakePts, 0.09, 0x4caf50, undefined, 40), 0, 0, 0), at(S(0.13, 0x3d9142), 1.0, 0.14, Math.sin(16 * 0.9) * 0.3), at(S(0.03, 0x111111), 1.08, 0.2, Math.sin(16 * 0.9) * 0.3 + 0.07));
    // --- butterfly (insect)
    const wingL = grp(at(E(0.38, 0.03, 0.3, 0xff7ac8), 0, 0, 0.3)), wingR = grp(at(E(0.38, 0.03, 0.3, 0xff7ac8), 0, 0, -0.3));
    const fly = grp(at(C(0.05, 0.05, 0.55, 0x3a2a20), 0, 0, 0), at(S(0.08, 0x3a2a20), 0.3, 0, 0), wingL, wingR);
    fly.children[0].rotation.z = Math.PI / 2;
    loop((t) => { const a = Math.sin(t * 9) * 0.7; wingL.rotation.x = a; wingR.rotation.x = -a; fly.position.y = 1.2 + Math.sin(t * 1.5) * 0.12; });

    const X = [-4.6, -2.3, 0, 2.3, 4.5];
    put(cow, X[0] + 0.1, 0, 0.2); put(hen, X[1], 0, 0.2); put(fish, X[2], 0, 0.2); put(snake, X[3] - 0.3, 0, 0.2); put(fly, X[4], 1.2, 0.2);
    const DATA = {
      mammal: ['Cow · Mammal', 'Mammals have hair or fur, give birth to babies and feed them milk. Cows, dogs, cats and elephants are mammals.'],
      bird: ['Hen · Bird', 'Birds have feathers, wings and a beak, and they lay eggs. Most birds can fly.'],
      fish: ['Fish', 'Fish live in water. They breathe with gills, swim with fins and have scales on their body.'],
      reptile: ['Snake · Reptile', 'Reptiles have dry scaly skin and lay eggs. Snakes, lizards, turtles and crocodiles are reptiles.'],
      insect: ['Butterfly · Insect', 'Insects have six legs and three body parts. Many have wings and two feelers (antennae).'],
    };
    const items = { mammal: cow, bird: hen, fish, reptile: snake, insect: fly };
    Object.entries(items).forEach(([k, o]) => { pickGroup(o, DATA[k][0], () => board.set(...DATA[k])); if (F.has(k)) pulse(o); });
    text('Cow', 0.34, F.has('mammal') ? gold : white, X[0], 2.1, 0.2); text('Mammal', 0.24, '#9fe0a8', X[0], 1.78, 0.2);
    text('Hen', 0.34, F.has('bird') ? gold : white, X[1], 2.0, 0.2); text('Bird', 0.24, '#9fe0a8', X[1], 1.68, 0.2);
    text('Fish', 0.34, F.has('fish') ? gold : white, X[2], 1.75, 0.2); text('Swims', 0.24, '#9fe0a8', X[2], 1.43, 0.2);
    text('Snake', 0.34, F.has('reptile') ? gold : white, X[3], 1.0, 0.2); text('Reptile', 0.24, '#9fe0a8', X[3], 0.7, 0.2);
    text('Butterfly', 0.32, F.has('insect') ? gold : white, X[4], 2.1, 0.2); text('Insect', 0.24, '#9fe0a8', X[4], 1.78, 0.2);
    const first = Object.keys(items).find((k) => F.has(k));
    if (first && F.size < 3) board.set(...DATA[first]); else board.set('Animals around us', 'Animals are grouped by how they look and live. Tap each animal to meet its group.');
    frame(0, 3.4, 12.2, 0, 1.4, 0);
  }

  // ================================================================ 10. COMPUTER (input -> processing -> output)
  function computer(v) {
    platform(6.0, 0x1b3a6b); const board = info(0, 4.9, 0, 6.0);
    const F = focusSet(v, {
      monitor: /monitor|screen|display|\bvdu\b|\boutput\b/, keyboard: /keyboard|\bkeys?\b|typing|\btype\b|\binput\b/, mouse: /\bmouse\b|click|pointer|cursor/,
      cpu: /\bcpu\b|processor|system unit|\bram\b|memory|process|\bbrain\b|hardware/, speaker: /speaker|sound|audio|headphone/, printer: /printer|print|hard copy|paper/,
    });
    const desk = at(B(9.4, 0.22, 4.6, 0x8a6a45), 0, 0.0, 0.2); put(desk, 0, 0.0, 0.2);
    const monitor = grp(at(B(2.0, 1.3, 0.14, 0x1f2430), 0, 1.35, 0), at(B(1.82, 1.12, 0.02, 0x2d7bff, { emissive: 0x2d7bff, emissiveIntensity: 0.45 }), 0, 1.35, 0.08),
      at(C(0.12, 0.12, 0.45, 0x1f2430), 0, 0.5, -0.05), at(C(0.5, 0.55, 0.06, 0x1f2430), 0, 0.28, -0.05), at(B(1.1, 0.12, 0.02, 0xbfe0ff), 0, 1.5, 0.09), at(B(0.8, 0.12, 0.02, 0xbfe0ff), -0.15, 1.28, 0.09));
    const kb = grp(at(B(2.3, 0.12, 0.8, 0x2b3142), 0, 0.06, 0)); for (let r = 0; r < 4; r++) for (let c = 0; c < 11; c++) kb.add(at(B(0.15, 0.05, 0.15, 0xdfe6f5), -0.95 + c * 0.19, 0.14, -0.27 + r * 0.18));
    const mouse = grp(at(E(0.2, 0.12, 0.3, 0xdfe6f5), 0, 0.12, 0), at(B(0.02, 0.01, 0.12, 0x2b3142), 0, 0.24, -0.1), at(C(0.015, 0.015, 0.8, 0x2b3142), 0, 0.03, -0.55));
    mouse.children[2].rotation.x = Math.PI / 2;
    const cpu = grp(at(B(1.0, 1.7, 1.1, 0x3a4256), 0, 0.85, 0), at(S(0.07, 0x38e07b, { emissive: 0x38e07b, emissiveIntensity: 1 }), 0.3, 1.45, 0.56), at(B(0.7, 0.05, 0.02, 0x151922), 0, 1.15, 0.56), at(B(0.7, 0.05, 0.02, 0x151922), 0, 1.0, 0.56), at(C(0.17, 0.17, 0.02, 0x7d8aa8), 0, 0.5, 0.56));
    cpu.children[4].rotation.x = Math.PI / 2;
    const speaker = grp(at(B(0.6, 1.0, 0.5, 0x2b3142), 0, 0.5, 0), at(C(0.2, 0.2, 0.03, 0x111111), 0, 0.35, 0.26), at(C(0.1, 0.1, 0.03, 0x111111), 0, 0.78, 0.26));
    speaker.children[1].rotation.x = Math.PI / 2; speaker.children[2].rotation.x = Math.PI / 2;
    const printer = grp(at(B(1.5, 0.5, 1.0, 0xdfe3ee), 0, 0.25, 0), at(B(1.0, 0.04, 0.6, 0xffffff), 0, 0.62, -0.1), at(B(1.0, 0.03, 0.5, 0xffffff), 0, 0.45, 0.6), at(B(0.5, 0.05, 0.02, 0x2b3142), 0.3, 0.3, 0.51));
    printer.children[1].rotation.x = -0.3;
    put(monitor, 0, 0.11, -1.1); put(kb, -0.2, 0.11, 1.0); put(mouse, 1.7, 0.11, 1.0); put(cpu, -3.5, 0.11, -0.6); put(speaker, 2.6, 0.11, -1.5); put(printer, 3.6, 0.11, 0.6);
    const DATA = {
      monitor: ['Monitor · Output device', 'The monitor shows us pictures, words and videos. A device that shows results is an output device.'],
      keyboard: ['Keyboard · Input device', 'We press the keys to type letters and numbers into the computer. A device that sends in information is an input device.'],
      mouse: ['Mouse · Input device', 'We move the mouse to move the pointer on the screen and click to choose things.'],
      cpu: ['CPU · The computer\'s brain', 'The CPU (system unit) works out everything the computer does. It takes the input, thinks, and sends the output.'],
      speaker: ['Speaker · Output device', 'Speakers play sound, music and voices.'],
      printer: ['Printer · Output device', 'A printer puts words and pictures on paper. This printed paper is called a hard copy.'],
    };
    const items = { monitor, keyboard: kb, mouse, cpu, speaker, printer };
    Object.entries(items).forEach(([k, o]) => { pickGroup(o, DATA[k][0], () => board.set(...DATA[k])); if (F.has(k)) pulse(o); });
    const tag = (t, sub, col, k, x, y, z) => { text(t, 0.3, F.has(k) ? gold : white, x, y, z); text(sub, 0.22, col, x, y - 0.3, z); };
    tag('Monitor', 'OUTPUT', '#ff9f9f', 'monitor', 0, 2.55, -1.1); tag('Keyboard', 'INPUT', '#9fe0a8', 'keyboard', -0.2, 0.75, 1.0); tag('Mouse', 'INPUT', '#9fe0a8', 'mouse', 1.7, 0.75, 1.0);
    tag('CPU', 'PROCESS', '#9fc4ff', 'cpu', -3.5, 2.45, -0.6); tag('Speaker', 'OUTPUT', '#ff9f9f', 'speaker', 2.6, 1.75, -1.5); tag('Printer', 'OUTPUT', '#ff9f9f', 'printer', 3.6, 1.35, 0.6);
    const first = Object.keys(items).find((k) => F.has(k));
    if (first && F.size < 3) board.set(...DATA[first]); else board.set('Parts of a computer', 'Input devices send information in, the CPU processes it, and output devices show the result. Tap each part.');
    frame(0, 3.6, 11.5, 0, 1.2, 0);
  }

  return { plant, germination, moon, earthsun, watercycle, matter, foodchain, light, magnet, animals, computer };
}
