// spatial.js - 3-D (HRTF) sound: a sound at a part of the model really seems to come from that side (best with headphones).
// Web Audio PannerNode with panningModel = 'HRTF'; the listener follows the camera. Narration (server voice <audio>) can be routed
// through the same panner so the voice seems to come from the part being talked about. Device voice (speechSynthesis) cannot be
// positioned by the browser - it stays centred.
export class Spatial {
  constructor(camera, THREE) {
    this.camera = camera; this.THREE = THREE; this.ctx = null; this.panner = null; this.enabled = true; this.pos = new THREE.Vector3(0, 1.2, 0);
    this._fwd = new THREE.Vector3(); this._up = new THREE.Vector3(); this.sources = new WeakMap();
  }
  ensure() {            // must be called from a click / key (browser rule)
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return true; }
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return false;
    this.ctx = new AC();
    this.panner = this._makePanner();
    return true;
  }
  _makePanner() {
    const p = this.ctx.createPanner();
    p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = 2; p.rolloffFactor = 0.7; p.maxDistance = 40;
    p.connect(this.ctx.destination); return p;
  }
  _set(param, v) { if (param.setValueAtTime) param.setValueAtTime(v, this.ctx.currentTime); else param.value = v; }
  at(v) { this.pos.copy(v); if (this.panner) this._place(this.panner, v); }
  _place(p, v) {
    if (p.positionX) { this._set(p.positionX, v.x); this._set(p.positionY, v.y); this._set(p.positionZ, v.z); } else p.setPosition(v.x, v.y, v.z);
  }
  /** call every frame: the listener = the camera */
  update() {
    if (!this.ctx) return; const L = this.ctx.listener, c = this.camera;
    c.getWorldDirection(this._fwd); this._up.set(0, 1, 0).applyQuaternion(c.quaternion);
    if (L.positionX) {
      this._set(L.positionX, c.position.x); this._set(L.positionY, c.position.y); this._set(L.positionZ, c.position.z);
      this._set(L.forwardX, this._fwd.x); this._set(L.forwardY, this._fwd.y); this._set(L.forwardZ, this._fwd.z);
      this._set(L.upX, this._up.x); this._set(L.upY, this._up.y); this._set(L.upZ, this._up.z);
    } else { L.setPosition(c.position.x, c.position.y, c.position.z); L.setOrientation(this._fwd.x, this._fwd.y, this._fwd.z, this._up.x, this._up.y, this._up.z); }
  }
  /** short tone at a 3-D position (tap on a part) */
  ping(v, freq = 520) {
    if (!this.enabled || !this.ensure()) return;
    const p = this._makePanner(); this._place(p, v);
    const o = this.ctx.createOscillator(), g = this.ctx.createGain(), t = this.ctx.currentTime;
    o.type = 'sine'; o.frequency.setValueAtTime(freq, t); o.frequency.exponentialRampToValueAtTime(freq * 1.5, t + 0.12);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.25, t + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.35);
    o.connect(g); g.connect(p); o.start(t); o.stop(t + 0.4);
    o.onended = () => { try { p.disconnect(); } catch { /* ignore */ } };
  }
  /** route a narration <audio> element through the HRTF panner (position = the part being talked about, set with at()) */
  attach(audio) {
    if (!this.enabled || !this.ensure() || this.ctx.state !== 'running') return false;      // otherwise play normally (never risk a silent voice)
    try {
      let src = this.sources.get(audio);
      if (!src) { src = this.ctx.createMediaElementSource(audio); this.sources.set(audio, src); }
      src.connect(this.panner); this._place(this.panner, this.pos); return true;
    } catch { return false; }
  }
}
