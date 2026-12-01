// bvh.js - bounding-volume hierarchy for fast click picking ("Object select karna: BVH raycasting").
// accelerate(mesh) replaces mesh.raycast with a BVH walk: O(log n) instead of testing every triangle.
// Same hit as three.js's own raycast (checked in tests), double-sided.
import * as THREE from 'three';

const LEAF = 8;

export class BVH {
  constructor(geometry) {
    const pos = geometry.attributes.position, index = geometry.index;
    this.pos = pos.array; this.stride = pos.itemSize;
    const nTri = index ? index.count / 3 : pos.count / 3;
    this.idx = index ? index.array : null;
    const tri = new Uint32Array(nTri).map((_, i) => i);
    const cent = new Float32Array(nTri * 3), bmin = new Float32Array(nTri * 3), bmax = new Float32Array(nTri * 3);
    for (let t = 0; t < nTri; t++) {
      const a = this._v(t, 0), b = this._v(t, 1), c = this._v(t, 2);
      for (let k = 0; k < 3; k++) {
        bmin[t * 3 + k] = Math.min(a[k], b[k], c[k]); bmax[t * 3 + k] = Math.max(a[k], b[k], c[k]);
        cent[t * 3 + k] = (bmin[t * 3 + k] + bmax[t * 3 + k]) / 2;
      }
    }
    this.nodes = [];        // {min:[3], max:[3], left, right, start, count}
    this.tri = tri;
    this._build(0, nTri, cent, bmin, bmax);
  }
  _v(t, corner) {
    const i = this.idx ? this.idx[t * 3 + corner] : t * 3 + corner, s = this.stride, p = this.pos;
    return [p[i * s], p[i * s + 1], p[i * s + 2]];
  }
  _build(start, end, cent, bmin, bmax) {
    const node = { min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity], left: -1, right: -1, start, count: end - start };
    const id = this.nodes.push(node) - 1;
    for (let i = start; i < end; i++) { const t = this.tri[i]; for (let k = 0; k < 3; k++) { node.min[k] = Math.min(node.min[k], bmin[t * 3 + k]); node.max[k] = Math.max(node.max[k], bmax[t * 3 + k]); } }
    if (end - start <= LEAF) return id;
    let axis = 0, ext = node.max[0] - node.min[0];
    for (let k = 1; k < 3; k++) if (node.max[k] - node.min[k] > ext) { ext = node.max[k] - node.min[k]; axis = k; }
    const part = Array.from(this.tri.subarray(start, end)).sort((a, b) => cent[a * 3 + axis] - cent[b * 3 + axis]);
    this.tri.set(part, start);
    const mid = (start + end) >> 1;
    node.left = this._build(start, mid, cent, bmin, bmax);
    node.right = this._build(mid, end, cent, bmin, bmax);
    node.count = 0;
    return id;
  }
  /** Closest hit of a ray given in the mesh's local space -> {t, face, point} | null */
  closest(ray, far = Infinity) {
    const o = ray.origin, d = ray.direction, inv = [1 / d.x, 1 / d.y, 1 / d.z];
    let best = far, bestFace = -1;
    const stack = [0];
    const hitBox = (n) => {
      let t0 = 0, t1 = best;
      const org = [o.x, o.y, o.z];
      for (let k = 0; k < 3; k++) {
        let a = (n.min[k] - org[k]) * inv[k], b = (n.max[k] - org[k]) * inv[k];
        if (a > b) { const x = a; a = b; b = x; }
        if (a > t0) t0 = a; if (b < t1) t1 = b;
        if (t0 > t1) return false;
      }
      return true;
    };
    while (stack.length) {
      const n = this.nodes[stack.pop()];
      if (!hitBox(n)) continue;
      if (n.left < 0) {
        for (let i = n.start; i < n.start + n.count; i++) {
          const tIdx = this.tri[i], t = this._tri(tIdx, o, d);
          if (t > 1e-9 && t < best) { best = t; bestFace = tIdx; }
        }
      } else { stack.push(n.left, n.right); }
    }
    if (bestFace < 0) return null;
    return { t: best, face: bestFace, point: new THREE.Vector3(o.x + d.x * best, o.y + d.y * best, o.z + d.z * best) };
  }
  _tri(t, o, d) {            // Moller-Trumbore, both sides
    const a = this._v(t, 0), b = this._v(t, 1), c = this._v(t, 2);
    const e1 = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], e2 = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const px = d.y * e2[2] - d.z * e2[1], py = d.z * e2[0] - d.x * e2[2], pz = d.x * e2[1] - d.y * e2[0];
    const det = e1[0] * px + e1[1] * py + e1[2] * pz;
    if (Math.abs(det) < 1e-12) return -1;
    const id = 1 / det, tx = o.x - a[0], ty = o.y - a[1], tz = o.z - a[2];
    const u = (tx * px + ty * py + tz * pz) * id; if (u < 0 || u > 1) return -1;
    const qx = ty * e1[2] - tz * e1[1], qy = tz * e1[0] - tx * e1[2], qz = tx * e1[1] - ty * e1[0];
    const v = (d.x * qx + d.y * qy + d.z * qz) * id; if (v < 0 || u + v > 1) return -1;
    return (e2[0] * qx + e2[1] * qy + e2[2] * qz) * id;
  }
}

const _inv = new THREE.Matrix4(), _ray = new THREE.Ray();
export function accelerate(mesh) {
  const bvh = new BVH(mesh.geometry);
  mesh.userData.bvh = bvh;
  mesh.raycast = function (raycaster, intersects) {
    if (!this.visible) return;
    _inv.copy(this.matrixWorld).invert();
    _ray.copy(raycaster.ray).applyMatrix4(_inv);
    const hit = bvh.closest(_ray);
    if (!hit) return;
    const point = hit.point.clone().applyMatrix4(this.matrixWorld);
    const distance = raycaster.ray.origin.distanceTo(point);
    if (distance < raycaster.near || distance > raycaster.far) return;
    intersects.push({ distance, point, object: this, faceIndex: hit.face });
  };
  return mesh;
}
