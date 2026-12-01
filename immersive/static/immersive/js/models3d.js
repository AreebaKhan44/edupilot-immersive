// models3d.js - procedural 3-D models (fish, ant, CPU, heart, pendulum, spring, orbit, circuit, graph plane, collisions)
// generated on the server from parameters (lathe / sweep / parametric) and played in TIME (4th dimension) from a deterministic
// simulation. Tap a part -> name + explanation on the floating board, a 3-D (HRTF) sound from that part, and the tap is logged.
import { makeKit } from 'edupilot-kit';
import { accelerate } from 'edupilot-bvh';

export const MODEL_TYPES = ['model3d'];

const b64 = (s, Type) => { const bin = atob(s), u8 = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i); return new Type(u8.buffer); };

export function installModels(ctx) {
  const kit = makeKit(ctx);
  const { THREE, stage, anim, pickables, camera, controls, std } = ctx;
  const { platform, info, text, frame } = kit;
  const CFG = window.EDUPILOT || {};
  const spatial = ctx.spatial;
  const calm = () => !!(ctx.isCalm && ctx.isCalm());
  const lerp = (a, b, f) => a + (b - a) * f;

  function geometryOf(p) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(b64(p.v, Float32Array), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(b64(p.n, Float32Array), 3));
    g.setIndex(new THREE.BufferAttribute(b64(p.i, p.idx === 'u32' ? Uint32Array : Uint16Array), 1));
    g.computeBoundingSphere(); g.computeBoundingBox();
    return g;
  }

  async function getJSON(url) { const r = await fetch(url, { credentials: 'same-origin' }); if (!r.ok) throw new Error(url + ' ' + r.status); return r.json(); }

  function model3d(v, sc) {
    const key = v && v.model;
    if (!key) return ctx.fallback(v, sc);
    const token = ctx.token ? ctx.token() : 0;
    const alive = () => !ctx.token || ctx.token() === token;
    document.getElementById('sim4d')?.remove();
    platform(4.6);
    const board = info(-4.3, 3.4, 0, 4.4);
    board.set('Loading 3D model…', 'Building “' + key.replace('_', ' ') + '” from parameters.');
    camera.position.set(0, 2.4, 7); controls.target.set(0, 1.2, 0);

    getJSON(`${CFG.modelsBase}/${encodeURIComponent(key)}`).then((m) => {
      if (!alive()) return;
      const parts = new Map();                // id -> {holder, mesh, def, base}
      const root = new THREE.Group(); stage.add(root);
      const focus = (v.focus || []).join(' ').toLowerCase();
      m.parts.forEach((def) => {
        const geo = geometryOf(def);
        const mat = std(def.color, { roughness: def.metal ? 0.3 : 0.55, metalness: def.metal || 0.05, side: def.double ? THREE.DoubleSide : THREE.FrontSide,
                                    transparent: def.opacity < 1, opacity: def.opacity, depthWrite: def.opacity >= 1,
                                    emissive: def.glow ? def.color : 0x000000, emissiveIntensity: def.glow || 0 });
        const mesh = new THREE.Mesh(geo, mat);
        const pivot = (def.rig && def.rig.pivot) || [0, 0, 0];
        mesh.position.set(-pivot[0], -pivot[1], -pivot[2]);
        const holder = new THREE.Group(); holder.position.set(pivot[0], pivot[1], pivot[2]); holder.add(mesh); root.add(holder);
        const axis = new THREE.Vector3(...((def.rig && def.rig.axis) || [0, 1, 0])).normalize();
        const rec = { holder, mesh, def, pivot: new THREE.Vector3(...pivot), axis, baseGlow: def.glow || 0 };
        parts.set(def.id, rec);
        if (def.pickable) {
          accelerate(mesh);                                        // BVH raycast: fast click picking
          mesh.userData.name = def.name; mesh.userData.partId = def.id; mesh.userData.onClick = () => select(def.id);
          pickables.push(mesh);
        }
      });

      // ---- tap a part: highlight, explain, 3-D sound
      let sel = null;
      function select(id) {
        const r = parts.get(id); if (!r) return;
        if (sel && parts.get(sel)) { const o = parts.get(sel); o.mesh.material.emissive.set(o.def.glow ? o.def.color : 0x000000); o.mesh.material.emissiveIntensity = o.baseGlow; }
        sel = id;
        r.mesh.material.emissive.set(0xffd24a); r.mesh.material.emissiveIntensity = 0.55;
        board.set(r.def.name, r.def.info || '');
        const w = new THREE.Vector3();
        r.mesh.updateWorldMatrix(true, false);
        w.copy(r.mesh.geometry.boundingSphere.center).applyMatrix4(r.mesh.matrixWorld);
        if (spatial) { spatial.at(w); spatial.ping(w, 380 + (id.length * 37) % 400); }
        ctx.onPartSelected?.(r.def, w);
      }
      // words of the lesson make matching parts glow gently
      parts.forEach((r, id) => {
        const nm = (r.def.name + ' ' + id).toLowerCase().replace(/[()]/g, '');
        if (r.def.pickable && focus && nm.split(/[\s_]+/).some((w) => w.length > 3 && focus.includes(w.replace(/s$/, '')))) {
          r.mesh.material.emissive.set(0xffd24a); r.baseGlow = 0.28; r.mesh.material.emissiveIntensity = 0.28; r.mesh.userData.baseGlow = 0.28;
        }
      });
      board.set(m.title, v.summary || m.blurb || 'Tap any part to learn about it.');
      const lo = m.bounds[0], hi = m.bounds[1];
      board.spr.position.set(lo[0] - 2.4, hi[1] * 0.85 + 0.6, 0);
      camera.position.set(...m.camera); controls.target.set(...m.target);
      text(m.title, 0.42, '#ffd24a', 0, hi[1] + 0.9, 0);
      if (spatial) spatial.at(new THREE.Vector3(0, (lo[1] + hi[1]) / 2, 0));

      // ---- 4th dimension: simulation playback
      const simName = v.sim || m.sim;
      if (simName) loadSim(simName, parts, m, alive);
    }).catch((err) => { console.error('model failed', key, err); if (alive()) ctx.fallback(v, sc); });
  }

  function loadSim(name, parts, m, alive) {
    getJSON(`${CFG.simBase}${encodeURIComponent(name)}`).then((sim) => {
      if (!alive()) return;
      const root = parts.values().next().value.holder.parent;
      // trails
      const trails = (sim.paths || []).map((p) => {
        const pts = new Float32Array(p.points.length * 3); p.points.forEach((q, i) => { pts[i * 3] = q[0]; pts[i * 3 + 1] = q[1]; pts[i * 3 + 2] = q[2]; });
        const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pts, 3)); g.setDrawRange(0, 1);
        const line = new THREE.Line(g, new THREE.LineBasicMaterial({ color: p.color, transparent: true, opacity: 0.8 })); root.add(line); return { g, n: p.points.length };
      });
      // ---- control panel (DOM)
      const el = document.createElement('div'); el.id = 'sim4d';
      el.style.cssText = 'position:fixed;left:14px;bottom:14px;z-index:30;width:min(360px,92vw);background:rgba(8,20,45,.9);color:#eaf1ff;border:1px solid rgba(120,160,255,.5);border-radius:14px;padding:10px 12px;font:13px "Segoe UI",Arial,sans-serif;backdrop-filter:blur(6px)';
      el.innerHTML = `<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><b style="flex:1;min-width:120px">⏱ ${sim.title}</b>
        <button type="button" data-a="play" style="padding:4px 10px">⏸ Pause</button><button type="button" data-a="replay" style="padding:4px 10px">↺ Replay</button>
        <select data-a="speed" aria-label="Speed"><option value="0.25">0.25×</option><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option></select></div>
        <input type="range" data-a="seek" min="0" max="${sim.n - 1}" value="0" step="1" style="width:100%;margin:6px 0" aria-label="Time">
        <canvas data-a="plot" width="336" height="52" style="width:100%;height:52px;background:rgba(255,255,255,.05);border-radius:8px"></canvas>
        <div data-a="read" style="margin-top:4px;font-variant-numeric:tabular-nums"></div>
        <details style="margin-top:4px"><summary style="cursor:pointer">How does it work?</summary><div style="margin-top:4px">${sim.info}<br><small style="opacity:.75">Method: ${sim.method}. Same settings always give the same replay (id ${sim.checksum}).</small></div></details>`;
      document.body.appendChild(el);
      const $ = (a) => el.querySelector(`[data-a="${a}"]`);
      let time = 0, playing = !calm(), speed = 1, lastFrame = -1;
      $('play').textContent = playing ? '⏸ Pause' : '▶ Play';
      $('play').onclick = () => { playing = !playing; $('play').textContent = playing ? '⏸ Pause' : '▶ Play'; };
      $('replay').onclick = () => { time = 0; playing = true; $('play').textContent = '⏸ Pause'; };
      $('speed').onchange = (e) => { speed = parseFloat(e.target.value); };
      $('seek').oninput = (e) => { time = (+e.target.value) / sim.fps; playing = false; $('play').textContent = '▶ Play'; };
      const plot = $('plot').getContext('2d'), sc0 = sim.scalars[0];
      const drawPlot = (f) => {
        const W = 336, H = 52; plot.clearRect(0, 0, W, H); if (!sc0) return;
        const vals = sc0.values, lo = Math.min(...vals), hi = Math.max(...vals), span = (hi - lo) || 1;
        plot.strokeStyle = '#7fb0ff'; plot.lineWidth = 1.5; plot.beginPath();
        vals.forEach((q, i) => { const x = i / (vals.length - 1) * W, y = H - 4 - (q - lo) / span * (H - 8); i ? plot.lineTo(x, y) : plot.moveTo(x, y); }); plot.stroke();
        plot.strokeStyle = '#ffd24a'; const cx = f / (vals.length - 1) * W; plot.beginPath(); plot.moveTo(cx, 0); plot.lineTo(cx, H); plot.stroke();
        plot.fillStyle = '#cfe0ff'; plot.font = '11px sans-serif'; plot.fillText(sc0.label, 6, 12);
      };
      const q = new THREE.Quaternion();
      const apply = (fi, fr) => {                    // fi = frame index, fr = fraction to the next frame (smooth, no jumps)
        const j = Math.min(fi + 1, sim.n - 1);
        for (const [id, tr] of Object.entries(sim.tracks)) {
          const r = parts.get(id); if (!r) continue; const h = r.holder;
          if (tr.pos) { const a = tr.pos[fi], b = tr.pos[j]; h.position.set(r.pivot.x + lerp(a[0], b[0], fr), r.pivot.y + lerp(a[1], b[1], fr), r.pivot.z + lerp(a[2], b[2], fr)); }
          if (tr.rot) { h.quaternion.setFromAxisAngle(r.axis, lerp(tr.rot[fi], tr.rot[j], fr)); }
          if (tr.scale) { const a = tr.scale[fi], b = tr.scale[j]; const sa = Array.isArray(a) ? a : [a, a, a], sb = Array.isArray(b) ? b : [b, b, b]; h.scale.set(lerp(sa[0], sb[0], fr), lerp(sa[1], sb[1], fr), lerp(sa[2], sb[2], fr)); }
          if (tr.glow) { r.mesh.material.emissive.set(r.def.color); r.mesh.material.emissiveIntensity = lerp(tr.glow[fi], tr.glow[j], fr); }
        }
      };
      const show = (fi) => {
        if (fi === lastFrame) return; lastFrame = fi;
        trails.forEach((t) => t.g.setDrawRange(0, Math.min(fi + 1, t.n)));
        $('seek').value = fi; drawPlot(fi);
        $('read').textContent = sim.scalars.map((s) => `${s.label}: ${(+s.values[fi]).toFixed(2)} ${s.unit}`).join('   ');
      };
      apply(0, 0); show(0);
      anim.push((t, dt) => {
        if (playing) { time += dt * speed; if (time >= sim.duration) time -= sim.duration; }      // loops: replay is identical every time
        const f = time * sim.fps, fi = Math.min(Math.floor(f), sim.n - 1);
        apply(fi, f - fi); show(fi);
      });
    }).catch((err) => console.warn('simulation not available', name, err));
  }

  return { model3d };
}
