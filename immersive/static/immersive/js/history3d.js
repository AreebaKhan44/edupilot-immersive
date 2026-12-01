// history3d.js - real 3-D history scenes for teacher's guides / social studies: stone age camp, archaeology dig, Earth clock,
// Egypt, Mesopotamia, Greek temple, Roman Colosseum, Indus city, Great Wall, Mauryan stupa, and a dated timeline for everything else.
import { makeKit } from 'edupilot-kit';

export const HISTORY_TYPES = ['stoneage', 'archaeology', 'earthclock', 'egypt', 'mesopotamia', 'greek', 'roman', 'indus', 'china', 'mauryan', 'timeline'];

export function installHistory(ctx) {
  const kit = makeKit(ctx);
  const std = ctx.std;
  const { THREE, stage, anim, V, at, S, E, B, C, K: Cn, T, grp, put, line, arrow, pick, pickGroup, pulse, text, live, info, platform, frame,
          tween, loop, canvasTex, focusSet, calm } = kit;
  const TAU = Math.PI * 2, gold = '#ffd24a', white = '#ffffff';
  const SAND = 0xd9b779, STONE = 0xb8b2a4;
  const glassy = (w, h, d, color, op) => B(w, h, d, color, { transparent: true, opacity: op, depthWrite: false });
  // generic "tap a thing -> board explains it" helper: items = {key: [title, text]}
  function tapper(board, F) {
    return (key, obj, items, label, lx, ly, lz) => {
      pickGroup(obj, items[key][0], () => board.set(...items[key]));
      if (label !== false) text(items[key][0], 0.28, F.has(key) ? gold : white, lx, ly, lz);
      if (F.has(key)) pulse(obj);
    };
  }

  // ================================================================ STONE AGE (camp fire, cave, tools of stone -> metal)
  function stoneage(v) {
    platform(5.4, 0x3a2f24); const board = info(0, 4.7, 0, 5.4);
    const F = focusSet(v, { fire: /fire|flame|warm/, cave: /cave|paint/, hunt: /hunt|spear|bow|arrow|gather/, tools: /tool|axe|flint|stone|bronze|copper|iron|metal|needle/ });
    const I = {
      fire: ['Fire', 'Fire gave warmth, light and protection from animals. It was also used to cook food.'],
      cave: ['Cave painting', 'People painted animals on cave walls. These paintings tell us what they hunted and believed.'],
      hunt: ['Hunter-gatherers', 'Old Stone Age people hunted animals and gathered fruits, nuts and roots. They moved to follow food.'],
      axe: ['Hand axe (stone)', 'The earliest tool: a shaped stone used for cutting, digging and scraping.'],
      needle: ['Bone needle', 'Needles of bone were used to sew animal skins into clothes.'],
      copper: ['Copper axe', 'Metals came later. Copper was melted and shaped, but it is quite soft.'],
      bronze: ['Bronze sword', 'Bronze is copper mixed with tin. It is harder than copper, so it made better tools and weapons.'],
      iron: ['Iron plough', 'Iron is harder and cheaper than bronze. Iron ploughs helped farmers grow more food.'],
    };
    const cave = grp(at(new THREE.Mesh(new THREE.SphereGeometry(2.1, 32, 16, 0, TAU, 0, Math.PI / 2), std(0x6b6258, { roughness: 1, side: THREE.DoubleSide })), 0, 0, 0), at(B(1.2, 1.4, 0.2, 0x0a0805), 0, 0.7, 2.02));
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.0), new THREE.MeshBasicMaterial({ map: canvasTex(512, 340, (c, w, h) => { c.fillStyle = '#c9a779'; c.fillRect(0, 0, w, h); c.fillStyle = '#7a2e1a'; c.beginPath(); c.ellipse(190, 190, 90, 45, 0, 0, TAU); c.fill(); c.beginPath(); c.arc(285, 150, 30, 0, TAU); c.fill(); [[140, 235], [170, 235], [230, 235], [260, 235]].forEach(([x, y]) => c.fillRect(x, y, 10, 50)); c.strokeStyle = '#7a2e1a'; c.lineWidth = 8; c.beginPath(); c.moveTo(400, 250); c.lineTo(400, 120); c.moveTo(400, 140); c.lineTo(370, 100); c.moveTo(400, 140); c.lineTo(430, 100); c.stroke(); }) }));
    wall.position.set(0, 1.3, -1.7); cave.add(wall); put(cave, -2.6, 0, -0.8); pickGroup(cave, 'Cave', () => board.set(...I.cave)); if (F.has('cave')) pulse(cave);
    text('Cave painting', 0.28, F.has('cave') ? gold : white, -2.6, 2.6, -0.8);
    // fire
    const fire = grp(); [0, 1, 2].forEach((i) => { const l = C(0.07, 0.07, 0.9, 0x5a3a1c); l.rotation.z = Math.PI / 2; l.rotation.y = i * 1.05; l.position.y = 0.1; fire.add(l); });
    for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU; fire.add(at(S(0.15, 0x8a8478), Math.cos(a) * 0.65, 0.1, Math.sin(a) * 0.65)); }
    const flames = [at(Cn(0.28, 0.9, 0xff6a1a, { emissive: 0xff4a00, emissiveIntensity: 1.2 }), 0, 0.6, 0), at(Cn(0.18, 0.6, 0xffd24a, { emissive: 0xffc400, emissiveIntensity: 1.3 }), 0.05, 0.5, 0.05)]; flames.forEach((f) => fire.add(f));
    put(fire, 0.9, 0, 1.2); pickGroup(fire, 'Fire', () => board.set(...I.fire)); text('Fire', 0.3, F.has('fire') ? gold : white, 0.9, 1.7, 1.2); if (F.has('fire')) pulse(fire);
    loop((t) => flames.forEach((f, i) => { f.scale.set(1 + 0.12 * Math.sin(t * 9 + i), 1 + 0.2 * Math.sin(t * 7 + i * 2), 1); }));
    // hunter with spear
    const man = grp(at(C(0.15, 0.2, 0.8, 0xa86a3a), 0, 0.8, 0), at(S(0.17, 0xe0b48a), 0, 1.35, 0), at(C(0.02, 0.02, 2.0, 0x6b4a2a), 0.35, 1.0, 0), at(Cn(0.06, 0.25, 0x8a8478), 0.35, 2.1, 0), at(C(0.06, 0.06, 0.6, 0xe0b48a), -0.1, 0.25, 0), at(C(0.06, 0.06, 0.6, 0xe0b48a), 0.1, 0.25, 0));
    put(man, 3.3, 0, 0.2); pickGroup(man, 'Hunter', () => board.set(...I.hunt)); text('Hunter-gatherer', 0.28, F.has('hunt') ? gold : white, 3.3, 2.65, 0.2); if (F.has('hunt')) pulse(man);
    // tools: stone -> bone -> copper -> bronze -> iron (time runs left to right)
    const tools = [
      ['axe', grp(at(E(0.3, 0.1, 0.18, 0x8a8478), 0, 0.12, 0))], ['needle', grp(at(C(0.015, 0.015, 0.5, 0xeee6d0), 0, 0.2, 0))],
      ['copper', grp(at(B(0.45, 0.06, 0.3, 0xd9772e, { metalness: 0.7 }), 0, 0.1, 0), at(C(0.03, 0.03, 0.7, 0x6b4a2a), 0.5, 0.1, 0))],
      ['bronze', grp(at(B(0.8, 0.04, 0.12, 0xc9873a, { metalness: 0.8 }), 0, 0.1, 0), at(B(0.15, 0.06, 0.2, 0x6b4a2a), -0.45, 0.1, 0))],
      ['iron', grp(at(B(0.7, 0.05, 0.4, 0x5c6678, { metalness: 0.9 }), 0, 0.15, 0), at(C(0.03, 0.03, 0.8, 0x6b4a2a), 0.6, 0.5, 0))],
    ];
    tools.forEach(([k, g], i) => { const x = -2.6 + i * 1.35; put(at(B(1.1, 0.1, 0.8, 0x4a3a2a), x, 0.05, 3.0)); put(g, x, 0.1, 3.0); pickGroup(g, I[k][0], () => board.set(...I[k])); text(I[k][0].split(' (')[0], 0.24, F.has('tools') ? gold : white, x, 1.0, 3.0); });
    arrow(V(-3.2, 0.1, 3.9), V(3.2, 0.1, 3.9), 0x7fb0ff, 0.03); text('time →', 0.24, '#9fc2ff', 0, 0.35, 3.9);
    const f0 = ['fire', 'cave', 'hunt'].find((k) => F.has(k)); if (f0 && F.size < 3) board.set(...I[f0]); else board.set('The Stone Age', 'People lived in caves and camps, hunted, gathered food and used fire. Tap the objects. Below: tools get better with time.');
    frame(0, 4.2, 10.8, 0, 1.2, 0.6);
  }

  // ================================================================ ARCHAEOLOGY (dig layers: deeper = older)
  function archaeology(v) {
    platform(4.8, 0x4a3a2a); const board = info(0, 4.7, 0, 5.2);
    const L = [
      { n: 'Top soil', c: 0x5a4028, age: 'today', o: null },
      { n: 'Layer 2', c: 0x8a6a40, age: 'about 500 years ago', o: ['Glass bottle', 'Glass and clay show the people here had trade and skills.', () => at(C(0.14, 0.2, 0.5, 0x6fb7a4, { transparent: true, opacity: 0.8 }), 0, 0.25, 0)] },
      { n: 'Layer 3', c: 0xa88050, age: 'about 2000 years ago', o: ['Clay pot', 'A pot tells us what food people stored and how well they made things.', () => at(S(0.3, 0xc4663a), 0, 0.3, 0)] },
      { n: 'Layer 4', c: 0xc09a68, age: 'about 8000 years ago', o: ['Bones and tools', 'Bones and stone tools show what people ate and made.', () => grp(at(E(0.4, 0.06, 0.08, 0xeee6d0), 0, 0.1, 0), at(E(0.2, 0.08, 0.14, 0x8a8478), 0.3, 0.1, 0.2))] },
    ];
    const items = []; const H = 0.75;
    L.forEach((l, i) => {
      const y = (L.length - 1 - i) * H;
      const g = grp(at(B(3.4, H, 2.2, l.c, { roughness: 1 }), 0, 0, 0));
      if (l.o) { const o = l.o[2](); o.position.y = -0.2; g.add(o); }
      put(g, 0, y + H / 2, 0); items.push(g);
      pickGroup(g, `${l.n} (${l.age})`, () => dig(i)); text(`${l.n} · ${l.age}`, 0.26, white, 3.2, y + H / 2, 1.2);
    });
    const done = new Set();
    function dig(i) {
      if (i > 0 && !done.has(i - 1) && i - 1 > -1 && i - 1 !== 0 && false) return;
      if (done.has(i)) return; done.add(i);
      tween(0.8, (u) => { items[i].position.y += (-0.0); items[i].scale.y = 1 - u * 0.97; items[i].position.y = (L.length - 1 - i) * H + (H / 2) * (1 - u * 0.97); });
      const l = L[i]; if (l.o) board.set(`Found: ${l.o[0]}`, l.o[1]); else board.set('Digging', 'Archaeologists dig carefully, layer by layer. Each layer is older than the one above it.');
    }
    arrow(V(-2.4, 2.9, 0.5), V(-2.4, 0.2, 0.5), 0xffd24a, 0.05); text('older ↓', 0.28, gold, -2.4, 3.2, 0.5);
    board.set('Archaeology: detective work', 'Archaeologists dig layer by layer. The deeper the layer, the older the things in it. Tap a layer to dig it.');
    frame(0, 4.0, 10, 0, 1.4, 0);
  }

  // ================================================================ EARTH CLOCK (4.6 billion years squeezed into 24 hours)
  function earthclock(v) {
    platform(4.2, 0x1b2038); const board = info(0, 6.7, 0, 5.4);
    const EV = [
      ['Earth forms', 0, 'The Earth was born about 4,600 million years ago. On the clock this is midnight.', '#e5484d'],
      ['First life', 4 + 10 / 60, 'Tiny living things (green slime) appeared in the sea about 3,800 million years ago.', '#3fae5a'],
      ['Dinosaurs', 22 + 43 / 60, 'Dinosaurs lived from about 245 to 66 million years ago. On the clock they come very late in the evening.', '#f0aa49'],
      ['First humans', 23 + 59 / 60, 'The first human-like beings (hominids) appear in the last minute of the day.', '#7a5bf1'],
    ];
    const tex = canvasTex(1024, 1024, (c, w, h) => {
      c.fillStyle = '#f6f2e6'; c.beginPath(); c.arc(512, 512, 500, 0, TAU); c.fill();
      const arc = (a, b, col) => { c.fillStyle = col; c.beginPath(); c.moveTo(512, 512); c.arc(512, 512, 470, a / 24 * TAU - Math.PI / 2, b / 24 * TAU - Math.PI / 2); c.closePath(); c.fill(); };
      arc(0, 4.17, '#f3c3c3'); arc(4.17, 22.7, '#cfe8d2'); arc(22.7, 23.68, '#fbd9a8'); arc(23.68, 24, '#d7cdf7');
      c.strokeStyle = '#222'; c.lineWidth = 4; c.font = '700 48px Arial'; c.fillStyle = '#222'; c.textAlign = 'center'; c.textBaseline = 'middle';
      for (let i = 0; i < 24; i++) { const a = i / 24 * TAU - Math.PI / 2; c.beginPath(); c.moveTo(512 + Math.cos(a) * 440, 512 + Math.sin(a) * 440); c.lineTo(512 + Math.cos(a) * 470, 512 + Math.sin(a) * 470); c.stroke(); if (i % 3 === 0) c.fillText(String(i === 0 ? 24 : i), 512 + Math.cos(a) * 400, 512 + Math.sin(a) * 400); }
    });
    const face = new THREE.Mesh(new THREE.CircleGeometry(2.5, 64), new THREE.MeshBasicMaterial({ map: tex })); put(face, 0, 2.7, 0);
    pick(face, 'Earth clock: 24 hours = 4,600 million years', () => board.set('The Earth clock', 'Imagine all of Earth\'s history as ONE day of 24 hours. Humans arrive only in the last minute!'));
    const hand = grp(at(B(0.07, 1.9, 0.05, 0x222222), 0, 0.95, 0.03)); put(hand, 0, 2.7, 0.02);
    EV.forEach(([n, h, b, col]) => { const a = h / 24 * TAU; const x = Math.sin(a) * 2.85, y = 2.7 + Math.cos(a) * 2.85; const m = S(0.14, new THREE.Color(col).getHex(), { emissive: new THREE.Color(col).getHex(), emissiveIntensity: 0.6 }); put(m, Math.sin(a) * 2.55, 2.7 + Math.cos(a) * 2.55, 0.05); pick(m, n, () => { board.set(n, b, col); hand.rotation.z = -a; }); text(n, 0.26, col, x * 1.28, y + (Math.cos(a) * 0.2), 0.05); });
    loop((t) => { if (!calm()) hand.rotation.z = -((t * 0.25) % 1) * TAU; });
    board.set('The Earth clock', 'All of Earth\'s history squeezed into 24 hours. Tap the coloured dots: dinosaurs come late, humans in the last minute.');
    frame(0, 3.4, 12.5, 0, 3.0, 0);
  }

  // ================================================================ EGYPT
  function egypt(v) {
    platform(5.6, 0xc9a45c); const board = info(0, 5.4, 0, 5.4);
    const F = focusSet(v, { nile: /nile|river|flood|boat/, pyr: /pyramid|tomb|pharaoh|mummi|burial/, sphinx: /sphinx/, farm: /farm|crop|field|irrigat|papyrus|reed/ });
    const I = { nile: ['The Nile', 'Egypt is a desert. The Nile flooded every year and left rich black soil, so farmers could grow crops along its banks.'],
      pyr: ['Pyramid', 'Pyramids were tombs for pharaohs. Inside is a burial chamber with treasure. Tap the big pyramid to see inside.'],
      sphinx: ['Sphinx', 'The Sphinx has a lion\'s body and a human head. It guards the pyramids at Giza.'],
      farm: ['Farmland', 'Farmers grew wheat, barley and papyrus reeds next to the Nile. Papyrus was made into paper.'] };
    const tap = tapper(board, F);
    const nile = B(1.5, 0.2, 11, 0x2a7fd6, { transparent: true, opacity: 0.9 }); put(nile, -2.6, 0.1, 0); tap('nile', nile, I, true, -2.6, 0.6, 3.0);
    [-3.7, -1.5].forEach((x) => put(B(0.7, 0.14, 11, 0x4a8f3a), x, 0.07, 0)); const farm = grp(); for (let i = 0; i < 12; i++) farm.add(at(Cn(0.06, 0.5, 0x58c96f, undefined, 5), -4.0 + (i % 3) * 0.25, 0.3, -4 + i * 0.6)); put(farm); tap('farm', farm, I, true, -4.2, 1.0, 1.0);
    const pyr = (s, x, z) => { const g = grp(at(Cn(s, s * 1.2, 0xe3b449, undefined, 4), 0, s * 0.6, 0)); g.children[0].rotation.y = Math.PI / 4; put(g, x, 0, z); return g; };
    const big = pyr(1.7, 2.3, -1.2); big.children[0].material.transparent = true; big.children[0].material.opacity = 0.55; big.children[0].material.depthWrite = false;
    const chamber = grp(at(B(0.7, 0.45, 0.5, 0xffd24a, { emissive: 0xffa500, emissiveIntensity: 0.5 }), 0, 0.75, 0), at(T([V(0, 0.2, 1.1), V(0, 0.5, 0.5), V(0, 0.75, 0.1)], 0.07, 0x3a2f24, undefined, 12)));
    big.add(chamber); tap('pyr', big, I, true, 2.3, 2.9, -1.2);
    pickGroup(chamber, 'Burial chamber (treasure)', () => board.set('Burial chamber', 'The pharaoh\'s mummy was placed here with gold, food and furniture for the next life.'));
    pyr(1.2, 4.3, 0.2); pyr(0.9, 0.8, -2.4);
    const sph = grp(at(B(1.3, 0.5, 0.55, 0xdcc07a), 0, 0.25, 0), at(S(0.3, 0xdcc07a), -0.75, 0.7, 0), at(B(0.22, 0.4, 0.4, 0xdcc07a), -0.75, 0.35, 0)); put(sph, 1.0, 0, 2.0); tap('sphinx', sph, I, true, 1.0, 1.3, 2.0);
    const boat = grp(at(B(1.0, 0.18, 0.35, 0x8a5a2b), 0, 0, 0), at(C(0.03, 0.03, 1.1, 0x5a3a1c), 0, 0.6, 0), at(B(0.02, 0.7, 0.6, 0xf2f2f2), 0.05, 0.7, 0)); put(boat, -2.6, 0.28, 0); loop((t) => boat.position.z = Math.sin(t * 0.3) * 3.5);
    for (const [x, z] of [[3.8, 2.2], [-4.4, 3.0]]) put(grp(at(C(0.06, 0.09, 1.2, 0x7a5a2b), 0, 0.6, 0), at(Cn(0.5, 0.25, 0x3fae5a, undefined, 6), 0, 1.3, 0)), x, 0, z);
    board.set('Egypt and the Nile', 'Life in Egypt depended on the Nile. Tap the river, the farms, the pyramid and the Sphinx.');
    frame(0, 4.6, 12, 0, 1.2, 0);
  }

  // ================================================================ MESOPOTAMIA / FERTILE CRESCENT
  function mesopotamia(v) {
    platform(5.4, 0xb98a4e); const board = info(0, 5.2, 0, 5.4);
    const F = focusSet(v, { rivers: /tigris|euphrates|river|irrigat|crescent/, zig: /ziggurat|temple|babylon|city/, tablet: /cuneiform|writing|tablet|hammurabi|law/ });
    const I = { rivers: ['Tigris and Euphrates', 'The Fertile Crescent lies between two rivers. Their water and rich soil made farming possible, and the first cities grew here.'],
      zig: ['Ziggurat', 'A ziggurat was a huge stepped temple built of mud bricks in the middle of a Mesopotamian city.'],
      tablet: ['Clay tablet', 'Sumerians pressed wedge-shaped marks (cuneiform) into wet clay. It is one of the first kinds of writing.'] };
    const tap = tapper(board, F);
    const riverPts = (x) => [V(x, 0.12, -4.5), V(x + 0.6, 0.12, -1.5), V(x - 0.4, 0.12, 1.5), V(x + 0.3, 0.12, 4.5)];
    const r1 = T(riverPts(-4), 0.18, 0x2a7fd6, { emissive: 0x1a5fb0, emissiveIntensity: 0.3 }); const r2 = T(riverPts(4), 0.18, 0x2a7fd6, { emissive: 0x1a5fb0, emissiveIntensity: 0.3 }); put(r1); put(r2);
    pick(r1, 'Tigris', () => board.set(...I.rivers)); pick(r2, 'Euphrates', () => board.set(...I.rivers)); if (F.has('rivers')) { pulse(r1); pulse(r2); }
    text('Tigris', 0.3, white, -3.6, 0.6, 3.5); text('Euphrates', 0.3, white, 4.2, 0.6, 3.5);
    [-2.8, 2.8].forEach((x) => put(B(2.2, 0.08, 9, 0x4a8f3a), x, 0.04, 0));
    const zig = grp(at(B(3.0, 0.7, 3.0, 0xc9894a), 0, 0.35, 0), at(B(2.2, 0.7, 2.2, 0xd39a5c), 0, 1.05, 0), at(B(1.4, 0.7, 1.4, 0xdca96e), 0, 1.75, 0), at(B(0.7, 0.5, 0.7, 0x3a7fd6), 0, 2.35, 0));
    const stair = B(0.5, 0.06, 2.6, 0xe8c48a); stair.position.set(0, 0.7, 1.6); stair.rotation.x = -0.3; zig.add(stair); put(zig, 0, 0, 0); tap('zig', zig, I, true, 0, 3.1, 0);
    const tab = grp(at(B(0.9, 0.1, 0.65, 0xc4663a), 0, 0.05, 0)); for (let i = 0; i < 5; i++) tab.add(at(B(0.55 - (i % 2) * 0.1, 0.012, 0.03, 0x6a321a), 0, 0.11, -0.22 + i * 0.11)); tab.rotation.x = -0.4; put(tab, 0, 0.25, 3.3); tap('tablet', tab, I, true, 0, 1.0, 3.3);
    board.set('The Fertile Crescent', 'Between the Tigris and Euphrates the first cities, temples and writing began. Tap the rivers, the ziggurat and the tablet.');
    frame(0, 5.0, 11.5, 0, 1.2, 0);
  }

  // ================================================================ GREEK TEMPLE
  function greek(v) {
    platform(5.2, 0x4a5a3a); const board = info(0, 5.4, 0, 5.4);
    const F = focusSet(v, { col: /column|temple|parthenon|architect/, hill: /acropolis|athens|city|state|polis/, dem: /democra|assembly|vote|government|citizen/ });
    const I = { col: ['Columns', 'Greek temples had tall stone columns. Greek styles of building are still copied in many banks and museums today.'],
      hill: ['Acropolis', 'The Acropolis was a rocky hill above Athens. The most important temples were built on top.'],
      dem: ['Assembly (democracy)', 'In Athens citizens met to vote on laws. This idea, called democracy, means "rule by the people".'] };
    const tap = tapper(board, F);
    const hill = C(3.6, 4.2, 0.9, 0x8a7a5a, { roughness: 1 }); put(hill, 0, 0.45, 0); tap('hill', hill, I, true, 3.4, 0.9, 1.6);
    const temple = grp(at(B(4.4, 0.18, 2.6, 0xe9e3d3), 0, 0.09, 0), at(B(4.1, 0.18, 2.3, 0xf2ede0), 0, 0.27, 0));
    for (let i = 0; i < 8; i++) for (const z of [-0.9, 0.9]) temple.add(at(C(0.14, 0.17, 1.9, 0xf4efe2, undefined, 20), -1.75 + i * 0.5, 1.3, z));
    temple.add(at(B(4.1, 0.3, 2.3, 0xe9e3d3), 0, 2.4, 0)); const roof = new THREE.Mesh(new THREE.CylinderGeometry(1.25, 1.25, 4.2, 3, 1), std(0xe9e3d3)); roof.rotation.z = Math.PI / 2; roof.rotation.x = Math.PI / 2; roof.scale.set(1, 1, 0.38); roof.position.set(0, 2.85, 0); temple.add(roof);
    put(temple, 0, 0.9, 0); tap('col', temple, I, true, 0, 4.8, 0);
    const people = grp(); for (let i = 0; i < 6; i++) people.add(at(C(0.12, 0.16, 0.6, i % 2 ? 0xf2f2f2 : 0xd9c9a0), 0, 0.3, 0), at(S(0.13, 0xe0b48a), 0, 0.72, 0)), people.children.slice(-2).forEach((m) => { m.position.x = (i - 2.5) * 0.45; m.position.z = 0; });
    put(people, -3.2, 0.9, 2.3); tap('dem', people, I, true, -3.2, 1.9, 2.3);
    board.set('Ancient Greece', 'Greek temples stood on hills. Tap the columns, the hill (Acropolis) and the citizens who voted.');
    frame(0, 4.4, 12, 0, 1.8, 0);
  }

  // ================================================================ ROMAN (Colosseum + aqueduct)
  function roman(v) {
    platform(5.6, 0x5a5448); const board = info(0, 5.4, 0, 5.4);
    const F = focusSet(v, { col: /colosseum|gladiator|amusement|arena|games|chariot/, aq: /aqueduct|water|building|arch|road|engineer/, army: /legion|army|soldier|war|shield/ });
    const I = { col: ['Colosseum', 'The Colosseum held about 50,000 people. Gladiators fought here and crowds cheered.'],
      aq: ['Aqueduct', 'Roman engineers built stone arches to carry water into cities. The arch made their buildings very strong.'],
      army: ['Legionaries', 'Roman soldiers (legionaries) marched in tight groups with shields. Discipline helped Rome win its wars.'] };
    const tap = tapper(board, F);
    const col = grp(at(new THREE.Mesh(new THREE.CylinderGeometry(2.0, 2.2, 1.9, 40, 1, true), std(0xd2b48c, { side: THREE.DoubleSide })), 0, 0.95, 0), at(new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.3, 0.1, 40), std(0xc9a45c)), 0, 0.05, 0));
    for (let t = 0; t < 3; t++) for (let i = 0; i < 24; i++) { const a = (i / 24) * TAU; col.add(at(B(0.22, 0.36, 0.06, 0x2b2218), Math.cos(a) * 2.12, 0.35 + t * 0.6, Math.sin(a) * 2.12)); col.children[col.children.length - 1].rotation.y = -a + Math.PI / 2; }
    put(col, -2.0, 0, -1.0); tap('col', col, I, true, -2.0, 2.5, -1.0);
    const aq = grp();
    for (let i = 0; i < 6; i++) { aq.add(at(B(0.3, 1.2, 0.5, 0xd2b48c), i * 0.85, 0.6, 0)); if (i < 5) aq.add(at(new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.12, 8, 18, Math.PI), std(0xd2b48c)), i * 0.85 + 0.425, 1.2, 0)); }
    aq.add(at(B(4.7, 0.3, 0.55, 0xd2b48c), 2.12, 1.5, 0), at(B(4.6, 0.07, 0.3, 0x4aa8ff, { emissive: 0x2a7bd8, emissiveIntensity: 0.4 }), 2.12, 1.68, 0)); put(aq, 0.7, 0, 2.7); tap('aq', aq, I, true, 2.8, 2.3, 2.7);
    const army = grp(); for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) army.add(at(C(0.13, 0.15, 0.6, 0xb03030), c * 0.4, 0.3, r * 0.4), at(S(0.12, 0xe0b48a), c * 0.4, 0.72, r * 0.4), at(B(0.04, 0.4, 0.25, 0xc9a45c), c * 0.4 - 0.15, 0.35, r * 0.4));
    put(army, 2.0, 0, -1.6); tap('army', army, I, true, 2.7, 1.3, -1.6);
    board.set('Ancient Rome', 'Rome was famous for its arena, its engineers and its army. Tap the Colosseum, the aqueduct and the soldiers.');
    frame(0, 4.8, 12.4, 0, 1.2, 0);
  }

  // ================================================================ INDUS CITY
  function indus(v) {
    platform(5.4, 0x6a5a3a); const board = info(0, 5.0, 0, 5.4);
    const F = focusSet(v, { bath: /bath/, gran: /granary|grain|store|trade/, drain: /drain|sewer|sanitation|water|well/, house: /house|brick|street|grid|plan|city/, seal: /seal|writing|script|trade/ });
    const I = { bath: ['Great Bath', 'A large brick pool at Mohenjo-daro. It may have been used for religious washing.'],
      gran: ['Granary', 'A big store for grain. Rulers collected and kept food here.'],
      drain: ['Drains', 'Houses had bathrooms linked to covered brick drains under the streets. The city was very clean for its time.'],
      house: ['Brick houses', 'Houses were built of baked bricks of the same size, along straight streets laid out like a grid.'],
      seal: ['Stone seal', 'Small stone seals with animals and signs were used for trade. The Indus script is still not understood.'] };
    const tap = tapper(board, F);
    for (let r = 0; r < 4; r++) for (let c = 0; c < 5; c++) { if (r === 1 && c === 1) continue; const h = grp(at(B(1.0, 0.7 + ((r * 5 + c) % 3) * 0.2, 0.9, 0xc4663a ? 0xc07a4a : 0xc07a4a), 0, 0, 0)); h.children[0].position.y = 0.4; put(h, -3.2 + c * 1.55, 0, -3.0 + r * 1.55); tap('house', h, I, (r === 0 && c === 0), -3.2, 1.6, -3.0); }
    [-2.4, -0.85, 0.7, 2.25].forEach((x) => put(B(0.14, 0.04, 6.4, 0x4a3a22), x, 0.03, 0.0));
    const drains = grp(); [-2.4, 0.7].forEach((x) => drains.add(at(B(0.1, 0.06, 6.3, 0x2f2a22), x, 0.07, 0))); put(drains); tap('drain', drains, I, true, -2.6, 0.5, 3.4);
    const bath = grp(at(B(1.4, 0.3, 0.9, 0xc07a4a), 0, 0.15, 0), at(B(1.1, 0.32, 0.65, 0x2a7fd6, { transparent: true, opacity: 0.85 }), 0, 0.17, 0)); put(bath, -1.65, 0, -1.45); tap('bath', bath, I, true, -1.65, 0.95, -1.45);
    const gran = grp(at(B(1.2, 1.4, 0.9, 0xa8683a), 0, 0.7, 0), at(B(1.3, 0.12, 1.0, 0x5a3a1c), 0, 1.45, 0)); put(gran, 3.5, 0, -1.6); tap('gran', gran, I, true, 3.5, 2.0, -1.6);
    const seal = grp(at(B(0.5, 0.1, 0.5, 0xe8e0cf), 0, 0.05, 0), at(E(0.14, 0.03, 0.08, 0x6a4a2a), 0, 0.12, 0)); put(seal, 3.2, 0, 2.6); tap('seal', seal, I, true, 3.2, 0.8, 2.6);
    board.set('An Indus city', 'Mohenjo-daro had straight streets, brick houses and drains. Tap the Great Bath, granary, drains and the seal.');
    frame(0, 6.2, 11, 0, 0.6, 0);
  }

  // ================================================================ CHINA (Great Wall)
  function china(v) {
    platform(5.6, 0x3a5a3a); const board = info(0, 5.0, 0, 5.4);
    const F = focusSet(v, { wall: /wall|defen|north|invad/, army: /army|terracotta|qin|soldier|emperor/, silk: /silk|trade|road|silkworm/ });
    const I = { wall: ['Great Wall', 'Qin Shi Huang joined older walls into the Great Wall to keep out invaders from the north. Watchtowers sent smoke signals.'],
      army: ['Terracotta soldiers', 'The first emperor was buried with thousands of life-size clay soldiers to guard him in the next life.'],
      silk: ['Silk', 'Chinese farmers kept silkworms and wove silk. It was traded far to the west along the Silk Road.'] };
    const tap = tapper(board, F);
    const pts = [[-4.6, 0.3], [-3.2, 1.0], [-1.6, 1.5], [0, 1.1], [1.6, 1.8], [3.2, 1.4], [4.6, 2.0]];
    const wall = grp(); for (let i = 0; i < pts.length - 1; i++) { const [x1, y1] = pts[i], [x2, y2] = pts[i + 1]; const len = Math.hypot(x2 - x1, y2 - y1); const w = B(len, 0.6, 0.5, 0xb8aa8a); w.position.set((x1 + x2) / 2, (y1 + y2) / 2 + 0.3, -1.2); w.rotation.z = Math.atan2(y2 - y1, x2 - x1); wall.add(w); }
    pts.forEach(([x, y], i) => { if (i % 2 === 0) { wall.add(at(B(0.8, 1.0, 0.8, 0xa89a7a), x, y + 0.6, -1.2), at(B(0.95, 0.12, 0.95, 0x8a4a3a), x, y + 1.15, -1.2)); } });
    put(wall); tap('wall', wall, I, true, 0, 3.6, -1.2);
    put(grp(...[[-4.5, 0], [-2.0, 0.8], [1.0, 0.5], [3.8, 1.0]].map(([x, z]) => at(Cn(1.2, 1.0, 0x5a7a4a, { flatShading: true }, 6), x, 0.5, -3.3 + z))));
    const army = grp(); for (let r = 0; r < 3; r++) for (let c = 0; c < 6; c++) army.add(at(C(0.13, 0.17, 0.75, 0x9a8a6a), c * 0.42, 0.38, r * 0.5), at(S(0.13, 0xa89878), c * 0.42, 0.9, r * 0.5));
    put(army, -2.4, 0, 1.6); tap('army', army, I, true, -1.4, 1.5, 1.6);
    const silk = grp(at(B(1.1, 0.5, 0.7, 0xe5484d), 0, 0.25, 0), at(B(1.12, 0.1, 0.72, 0xffd24a), 0, 0.5, 0)); put(silk, 3.0, 0, 2.0); tap('silk', silk, I, true, 3.0, 1.1, 2.0);
    board.set('Early China', 'The Qin emperor united China and built the Great Wall. Tap the wall, the clay army and the silk.');
    frame(0, 4.4, 12, 0, 1.4, 0);
  }

  // ================================================================ MAURYAN (stupa + Asoka pillar)
  function mauryan(v) {
    platform(5.0, 0x5a5a3a); const board = info(0, 5.2, 0, 5.4);
    const F = focusSet(v, { stupa: /stupa|buddh|monk/, pillar: /pillar|edict|asoka|ashoka|lion/, wheel: /wheel|dharma|chakra|peace/ });
    const I = { stupa: ['Stupa', 'A stupa is a dome-shaped Buddhist monument. Asoka built many to honour the Buddha.'],
      pillar: ['Asoka\'s pillar', 'Asoka had his messages (edicts) carved on tall polished stone pillars so that everyone could read how to live kindly and justly.'],
      wheel: ['Wheel of the law', 'The wheel on top of the pillar stands for Dhamma, the law of goodness and peace that Asoka taught after the war at Kalinga.'] };
    const tap = tapper(board, F);
    const stupa = grp(at(C(1.9, 2.0, 0.3, 0xe2dccb), 0, 0.15, 0), new THREE.Mesh(new THREE.SphereGeometry(1.5, 40, 20, 0, TAU, 0, Math.PI / 2), std(0xf2eee2)), at(B(0.7, 0.4, 0.7, 0xd0c8b0), 0, 1.7, 0), at(C(0.03, 0.03, 1.0, 0x8a6a3a), 0, 2.3, 0), at(C(0.4, 0.4, 0.05, 0xd9b45c), 0, 2.6, 0));
    stupa.children[1].position.y = 0.3; put(stupa, -2.3, 0, 0); tap('stupa', stupa, I, true, -2.3, 3.3, 0);
    const pil = grp(at(C(0.22, 0.3, 3.4, 0xd8c8a0), 0, 1.7, 0), at(C(0.4, 0.3, 0.3, 0xc9b68a), 0, 3.5, 0), at(B(0.9, 0.12, 0.9, 0xc9b68a), 0, 3.7, 0));
    [[0.2, 0.2], [-0.2, 0.2], [0.2, -0.2], [-0.2, -0.2]].forEach(([x, z]) => pil.add(at(S(0.17, 0xd8c8a0), x, 4.05, z)));
    put(pil, 2.3, 0, 0); tap('pillar', pil, I, true, 2.3, 4.7, 0);
    const wheel = grp(at(new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.05, 8, 32), std(0x3a7fd6)), 0, 0, 0)); for (let i = 0; i < 12; i++) { const s = B(0.03, 0.5, 0.03, 0x3a7fd6); s.rotation.z = (i / 12) * Math.PI; wheel.add(s); }
    put(wheel, 2.3, 1.2, 1.4); wheel.rotation.y = 0; tap('wheel', wheel, I, true, 2.3, 1.95, 1.4); loop((t) => { wheel.rotation.z = t * 0.5; });
    board.set('The Mauryan empire', 'Asoka ruled with peace after a terrible war. Tap the stupa, the pillar and the wheel.');
    frame(0, 4.6, 12, 0, 1.8, 0);
  }

  // ================================================================ TIMELINE (dated events, or the steps of the story)
  function timeline(v, sc) {
    platform(5.6, 0x1b2038); const board = info(0, 4.6, 0, 5.6);
    const ev = (v.events || []).slice(0, 7);
    const steps = (sc && sc.key_points || []).filter(Boolean).slice(0, 5).map((t, i) => ({ label: `Step ${i + 1}`, text: t }));
    const dated = ev.length >= 2;
    const items = dated ? ev.map((e) => ({ year: e.year, label: e.label, text: e.text })) : steps.length ? steps : [{ label: 'Topic', text: (sc && sc.title) || 'History' }];
    const W = 8.4, y0 = 0.9;
    const bar = B(W + 0.6, 0.12, 0.3, 0x6da0ff, { emissive: 0x3a6ad8, emissiveIntensity: 0.5 }); put(bar, 0, y0, 0);
    let ys = [];
    if (dated) { const lo = items[0].year, hi = items[items.length - 1].year, span = Math.max(1, hi - lo); ys = items.map((e) => -W / 2 + ((e.year - lo) / span) * W); }
    else ys = items.map((_, i) => -W / 2 + (items.length === 1 ? W / 2 : (i / (items.length - 1)) * W));
    if (dated && items[0].year < 0 && items[items.length - 1].year > 0) { const lo = items[0].year, hi = items[items.length - 1].year, x0 = -W / 2 + ((0 - lo) / (hi - lo)) * W; put(B(0.06, 0.9, 0.06, 0xffd24a), x0, y0 + 0.4, 0); text('BC | AD', 0.26, gold, x0, y0 + 1.1, 0); }
    const marks = items.map((it, i) => {
      const m = S(0.2, 0xffd24a, { emissive: 0xffa500, emissiveIntensity: 0.5 }); put(m, ys[i], y0 + 0.2, 0); put(C(0.02, 0.02, 0.9, 0x9fc2ff), ys[i], y0 + 0.65, 0);
      const up = i % 2 === 0; text(it.label, 0.3, gold, ys[i], y0 + (up ? 1.55 : -0.55), 0);
      pick(m, it.label, () => { board.set(it.label, it.text); marks.forEach((o) => o.scale.setScalar(1)); m.scale.setScalar(1.4); }); return m;
    });
    const dot = S(0.12, 0xffffff, { emissive: 0xffffff, emissiveIntensity: 1 }); put(dot); loop((t) => { dot.position.set(-W / 2 + ((t * 0.12) % 1) * W, y0 + 0.2, 0.2); });
    arrow(V(-W / 2 - 0.4, y0 - 1.2, 0), V(W / 2 + 0.6, y0 - 1.2, 0), 0x7fb0ff, 0.03); text('time →', 0.26, '#9fc2ff', 0, y0 - 1.55, 0);
    board.set(dated ? 'Timeline' : 'The story step by step', dated ? 'Tap a date to read what happened. Dates before Christ (BC) count down towards AD.' : 'Tap each step to read it. The story moves from left to right.');
    marks[0] && frame(0, 2.6, 10.5, 0, 1.0, 0);
  }

  return { stoneage, archaeology, earthclock, egypt, mesopotamia, greek, roman, indus, china, mauryan, timeline };
}
