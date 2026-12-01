"""Procedural 3-D models: nothing is stored as a model file, every model is built from parameters.

Three construction methods (the "best choice" column of the design table):
  * lathe(profile)      body of revolution  - fish body, bottle, bulb, resistor, mass, planet ...
  * sweep(path, radius) tube along a curve  - tail, vessels, spring coil, wires, antennae, legs ...
  * parametric(f(u,v))  any surface x,y,z = f(u,v) - fins, graph surfaces, grids, blades ...
Primitives are merged into named PARTS (what a student can tap: "Gill cover", "CPU die" ...). A model is a list of parts + a rig
(pivot / axis of every part that moves) so simulation.py can animate it in time (the 4th dimension).

Pure numpy. Optional: `trimesh` (pip install trimesh) lets `export_glb()` write a .glb for any model.
Conventions: Y is up, the model stands on y = 0, roughly 3-4 units wide, centred on x = z = 0.
"""
import base64
import math
from dataclasses import dataclass, field

import numpy as np

TAU = math.tau


# ====================================================================== mesh
def _normals(V, F, smooth=True):
    """Area-weighted vertex normals. smooth=True also welds vertices at the same place (lathe / sweep seams)."""
    N = np.zeros_like(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])      # length = 2 * triangle area
    for k in range(3):
        np.add.at(N, F[:, k], fn)
    if smooth:
        key = np.round(V * 1e4).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        acc = np.zeros((inv.max() + 1, 3))
        np.add.at(acc, inv, N)
        N = acc[inv]
    ln = np.linalg.norm(N, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1.0
    return N / ln


@dataclass
class Mesh:
    V: np.ndarray                     # (n,3) float
    F: np.ndarray                     # (m,3) int
    N: np.ndarray = field(default=None)

    @staticmethod
    def make(V, F, smooth=True):
        V = np.asarray(V, dtype=np.float64).reshape(-1, 3)
        F = np.asarray(F, dtype=np.int64).reshape(-1, 3)
        return Mesh(V, F, _normals(V, F, smooth))

    def copy(self):
        return Mesh(self.V.copy(), self.F.copy(), self.N.copy())

    def move(self, x=0.0, y=0.0, z=0.0):
        return Mesh(self.V + np.array([x, y, z]), self.F, self.N)

    def scaled(self, sx=1.0, sy=None, sz=None):
        sy = sx if sy is None else sy
        sz = sx if sz is None else sz
        s = np.array([sx, sy, sz])
        N = self.N / s
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        return Mesh(self.V * s, self.F, N)

    def rotated(self, axis, angle):
        R = rot_matrix(axis, angle)
        return Mesh(self.V @ R.T, self.F, self.N @ R.T)

    def flipped(self):
        return Mesh(self.V, self.F[:, ::-1].copy(), -self.N)

    @staticmethod
    def merge(*meshes):
        meshes = [m for m in meshes if m is not None]
        off, Vs, Fs, Ns = 0, [], [], []
        for m in meshes:
            Vs.append(m.V); Fs.append(m.F + off); Ns.append(m.N); off += len(m.V)
        return Mesh(np.vstack(Vs), np.vstack(Fs), np.vstack(Ns))

    def bounds(self):
        return self.V.min(axis=0), self.V.max(axis=0)


def rot_matrix(axis, angle):
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    c, s = math.cos(angle), math.sin(angle)
    x, y, z = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def _grid_faces(nu, nv):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    a = (i * nv + j).ravel(); b = ((i + 1) * nv + j).ravel(); c = ((i + 1) * nv + j + 1).ravel(); d = (i * nv + j + 1).ravel()
    return np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])


# ====================================================================== the three construction methods
def parametric(fn, u=(0, 1), v=(0, 1), nu=24, nv=24, smooth=True):
    """Surface x,y,z = fn(U,V) (vectorised: U, V are 2-D arrays, return a tuple (X,Y,Z)). Faces wind so normals point to +(du x dv)."""
    us = np.linspace(u[0], u[1], nu); vs = np.linspace(v[0], v[1], nv)
    U, Vv = np.meshgrid(us, vs, indexing="ij")
    X, Y, Z = fn(U, Vv)
    P = np.stack([np.broadcast_to(X, U.shape), np.broadcast_to(Y, U.shape), np.broadcast_to(Z, U.shape)], -1).reshape(-1, 3)
    return Mesh.make(P, _grid_faces(nu, nv), smooth)


def lathe(profile, segments=40, cap=True):
    """Body of revolution around the Y axis. profile = [(radius, y), ...] from bottom to top (radius 0 on the axis closes it)."""
    prof = np.asarray(profile, dtype=float)
    ph = np.linspace(0, TAU, segments + 1)
    R = prof[:, 0][:, None]; Y = prof[:, 1][:, None]
    X = R * np.cos(ph)[None, :]; Z = R * np.sin(ph)[None, :]
    P = np.stack([X, np.broadcast_to(Y, X.shape), Z], -1).reshape(-1, 3)
    m = Mesh.make(P, _grid_faces(len(prof), segments + 1))
    # faces wind so the normal points outwards for a profile that runs bottom -> top
    m = m.flipped() if _lathe_inward(prof) else m
    parts = [m]
    if cap:
        for idx in (0, len(prof) - 1):
            r, y = prof[idx]
            if r > 1e-6:
                parts.append(_disc(r, y, segments, up=(idx != 0)))
    return Mesh.merge(*parts)


def _lathe_inward(prof):
    mid = len(prof) // 2
    probe = lathe_probe(prof, mid)
    return probe


def lathe_probe(prof, i):
    """True when the grid winding of a lathe would point inwards (decided from the first quad's normal vs the radial direction)."""
    i = max(0, min(i, len(prof) - 2))
    r0, y0 = prof[i]; r1, y1 = prof[i + 1]
    # quad corners at phi=0 and phi=d
    d = 0.1
    a = np.array([r0, y0, 0.0]); b = np.array([r1, y1, 0.0]); c = np.array([r1 * math.cos(d), y1, r1 * math.sin(d)])
    n = np.cross(b - a, c - a)
    radial = np.array([1.0, 0.0, 0.0])
    # when r0 == r1 == 0 there is no side; fall back to "not inward"
    if abs(r0) + abs(r1) < 1e-9:
        return False
    # outward direction of the profile segment: rotate the segment tangent by -90 degrees in the (r,y) plane
    t = np.array([r1 - r0, y1 - y0])
    out = np.array([t[1], -t[0]])                 # points away from the axis for a bottom->top profile
    outward3 = np.array([out[0], out[1], 0.0])
    return float(np.dot(n, outward3)) < 0.0


def _disc(r, y, segments, up=True):
    ph = np.linspace(0, TAU, segments, endpoint=False)
    P = np.vstack([[0, y, 0], np.stack([r * np.cos(ph), np.full(segments, y), r * np.sin(ph)], 1)])
    F = np.array([[0, 1 + (k + 1) % segments, 1 + k] if up else [0, 1 + k, 1 + (k + 1) % segments] for k in range(segments)])
    return Mesh.make(P, F, smooth=False)


def catmull(points, samples=48, closed=False):
    """Smooth curve through the given points (uniform Catmull-Rom). Returns (samples, 3)."""
    P = np.asarray(points, dtype=float)
    if len(P) == 2:
        t = np.linspace(0, 1, samples)[:, None]
        return P[0] * (1 - t) + P[1] * t
    ext = np.vstack([P[-1], P, P[0]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    nseg = len(P) if closed else len(P) - 1
    ts = np.linspace(0, nseg, samples, endpoint=not closed)
    out = []
    for t in ts:
        i = min(int(t), nseg - 1); u = t - i
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)


def sweep(path, radius=0.1, sides=12, samples=40, closed=False, cap=True, through=True):
    """Tube along a curve. path = control points (smoothed with Catmull-Rom when through=True); radius = number or f(s), s in [0,1]."""
    C = catmull(path, samples, closed) if through else np.asarray(path, dtype=float)
    n = len(C)
    T = np.gradient(C, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    ref = np.array([0.0, 1.0, 0.0]) if abs(T[0][1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N0 = np.cross(T[0], ref); N0 /= np.linalg.norm(N0)
    Ns = [N0]
    for i in range(1, n):                    # parallel transport: no twisting along the tube
        v = Ns[-1] - np.dot(Ns[-1], T[i]) * T[i]
        nv = np.linalg.norm(v)
        Ns.append(v / nv if nv > 1e-9 else Ns[-1])
    Ns = np.array(Ns); Bs = np.cross(T, Ns)
    s = np.linspace(0, 1, n)
    r = np.array([radius(x) for x in s]) if callable(radius) else np.full(n, float(radius))
    th = np.linspace(0, TAU, sides + 1)
    P = (C[:, None, :] + r[:, None, None] * (np.cos(th)[None, :, None] * Ns[:, None, :] + np.sin(th)[None, :, None] * Bs[:, None, :])).reshape(-1, 3)
    m = Mesh.make(P, _grid_faces(n, sides + 1))
    # winding: make normals point away from the centre line
    mid = n // 2
    if np.dot(m.N[mid * (sides + 1)], (P[mid * (sides + 1)] - C[mid])) < 0:
        m = m.flipped()
    parts = [m]
    if cap and not closed:
        for idx, sign in ((0, -1), (n - 1, 1)):
            if r[idx] > 1e-6:
                ring = C[idx] + r[idx] * (np.cos(th[:-1])[:, None] * Ns[idx] + np.sin(th[:-1])[:, None] * Bs[idx])
                Pc = np.vstack([C[idx], ring]); k = sides
                F = np.array([[0, 1 + (j + 1) % k, 1 + j] for j in range(k)])
                c = Mesh.make(Pc, F, smooth=False)
                if np.dot(c.N[0], T[idx] * sign) < 0:
                    c = c.flipped()
                parts.append(c)
    return Mesh.merge(*parts)


# ---------------------------------------------------------------- handy shapes built from the three methods
def sphere(r=0.5, seg=28):
    return lathe([(0.0, -r)] + [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0.12, math.pi - 0.12, seg // 2)] + [(0.0, r)], seg, cap=False)


def ellipsoid(rx, ry, rz, seg=28):
    return sphere(1.0, seg).scaled(rx, ry, rz)


def box(w=1.0, h=1.0, d=1.0):
    x, y, z = w / 2, h / 2, d / 2
    faces = [((1, 0, 0), [(x, -y, -z), (x, y, -z), (x, y, z), (x, -y, z)]), ((-1, 0, 0), [(-x, -y, z), (-x, y, z), (-x, y, -z), (-x, -y, -z)]),
             ((0, 1, 0), [(-x, y, -z), (-x, y, z), (x, y, z), (x, y, -z)]), ((0, -1, 0), [(-x, -y, z), (-x, -y, -z), (x, -y, -z), (x, -y, z)]),
             ((0, 0, 1), [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]), ((0, 0, -1), [(x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)])]
    V, F = [], []
    for nrm, q in faces:
        o = len(V); V += q
        a, b, c = (np.array(q[1]) - q[0]), (np.array(q[2]) - q[0]), None
        tri = [[o, o + 1, o + 2], [o, o + 2, o + 3]]
        if np.dot(np.cross(a, b), nrm) < 0:
            tri = [[o, o + 2, o + 1], [o, o + 3, o + 2]]
        F += tri
    return Mesh.make(V, F, smooth=False)


def cylinder(r=0.5, h=1.0, seg=32):
    return lathe([(r, -h / 2), (r, h / 2)], seg, cap=True)


def cone(r=0.5, h=1.0, seg=32):
    return lathe([(r, -h / 2), (0.0, h / 2)], seg, cap=True)


def torus(R=1.0, r=0.25, seg=36, sides=16):
    return parametric(lambda u, v: ((R + r * np.cos(v)) * np.cos(u), r * np.sin(v), (R + r * np.cos(v)) * np.sin(u)), (0, TAU), (0, TAU), seg, sides)


def helix(radius=0.3, height=1.0, turns=6, wire=0.04, samples=160, sides=8):
    t = np.linspace(0, 1, samples)
    pts = np.stack([radius * np.cos(TAU * turns * t), height * t, radius * np.sin(TAU * turns * t)], 1)
    return sweep(pts, wire, sides, samples, through=False)


def fan_surface(p0, p1, tip0, tip1, bulge=0.15, nu=14, nv=10):
    """Thin fin: quad p0-p1 (root) -> tip0-tip1, bulging a little. Render double-sided."""
    p0, p1, tip0, tip1 = map(lambda a: np.asarray(a, float), (p0, p1, tip0, tip1))

    def f(u, v):                                  # u = along the root (0..1), v = root -> tip (0..1)
        base = p0 * (1 - u)[..., None] + p1 * u[..., None]
        tip = tip0 * (1 - u)[..., None] + tip1 * u[..., None]
        P = base * (1 - v)[..., None] + tip * v[..., None]
        P = P + np.array([0, 0, 1.0]) * (bulge * np.sin(math.pi * u) * np.sin(math.pi * v))[..., None]
        return P[..., 0], P[..., 1], P[..., 2]
    return parametric(f, (0, 1), (0, 1), nu, nv)


# ====================================================================== model container
@dataclass
class Part:
    id: str
    name: str
    mesh: Mesh
    color: str = "#cccccc"
    info: str = ""
    opacity: float = 1.0
    double: bool = False           # draw both sides (fins, sheets)
    metal: float = 0.0
    glow: float = 0.0              # base emissive intensity (0 = none)
    rig: dict = None               # {"pivot":[x,y,z], "axis":[x,y,z]} - how simulation tracks move this part
    pickable: bool = True


@dataclass
class Model:
    key: str
    title: str
    parts: list
    sim: str = ""                  # default simulation (simulation.SIMS key) shown with this model
    blurb: str = ""
    camera: tuple = (0.0, 2.2, 7.0)
    target: tuple = (0.0, 1.0, 0.0)

    def bounds(self):
        lo = np.min([p.mesh.V.min(axis=0) for p in self.parts], axis=0)
        hi = np.max([p.mesh.V.max(axis=0) for p in self.parts], axis=0)
        return lo, hi


def _b64(a, dtype):
    return base64.b64encode(np.ascontiguousarray(a, dtype=dtype).tobytes()).decode("ascii")


def to_json(model: Model):
    """JSON-ready dict. Geometry is packed as base64 float32 / uint16|uint32 so even detailed models stay small."""
    lo, hi = model.bounds()
    parts = []
    for p in model.parts:
        m = p.mesh
        idx_type = np.uint16 if len(m.V) < 65535 else np.uint32
        parts.append({"id": p.id, "name": p.name, "info": p.info, "color": p.color, "opacity": p.opacity, "double": p.double,
                      "metal": p.metal, "glow": p.glow, "rig": p.rig, "pickable": p.pickable, "nv": int(len(m.V)), "nt": int(len(m.F)),
                      "idx": "u16" if idx_type is np.uint16 else "u32",
                      "v": _b64(m.V, np.float32), "n": _b64(m.N, np.float32), "i": _b64(m.F, idx_type)})
    return {"key": model.key, "title": model.title, "sim": model.sim, "blurb": model.blurb, "camera": list(model.camera), "target": list(model.target),
            "bounds": [lo.round(4).tolist(), hi.round(4).tolist()], "parts": parts,
            "triangles": int(sum(len(p.mesh.F) for p in model.parts))}


def export_glb(model: Model):
    """Optional: bytes of a .glb for the model (needs `pip install trimesh`). Colours are kept; names are the part names."""
    import trimesh
    scene = trimesh.Scene()
    for p in model.parts:
        col = p.color.lstrip("#")
        rgba = [int(col[i:i + 2], 16) for i in (0, 2, 4)] + [int(255 * p.opacity)]
        tm = trimesh.Trimesh(vertices=p.mesh.V, faces=p.mesh.F, vertex_normals=p.mesh.N, process=False)
        tm.visual.face_colors = rgba
        scene.add_geometry(tm, node_name=p.name, geom_name=p.id)
    return scene.export(file_type="glb")


# ====================================================================== the model library
def _fin_x(x0, x1, y0, y1, height, sweep_back=0.0, z=0.0, up=1.0):
    """Fin standing on the body line between x0..x1, rising `height` (negative = hanging down)."""
    return fan_surface((x0, y0, z), (x1, y1, z), (x0 - sweep_back, y0 + up * height, z), (x1 - sweep_back * 0.2, y1 + up * height * 0.35, z), bulge=0.04)


def build_fish():
    """Body = lathe (profile along the length, laid on its side), tail + fins = parametric fans, gill cover/mouth = sweeps."""
    L = 3.0
    s = np.linspace(0, 1, 40)
    # radius along the body: blunt nose, fat belly at 35 %, thin tail stalk
    rad = lambda t: 0.62 * (np.sin(math.pi * min(max(t, 0.0), 1.0) ** 0.72) ** 0.8) * (1 - 0.35 * t) + 0.07 * (1 - t) ** 0.3 * 0.0 + 0.05
    prof = [(0.0, 0.0)] + [(float(rad(t)) * (0.0 if t in (0.0, 1.0) else 1.0) or 0.0, float(t * L)) for t in s[1:-1]] + [(0.0, L)]
    body = lathe(prof, 36, cap=False).scaled(1.0, 1.0, 0.55).rotated((0, 0, 1), -math.pi / 2)     # lathe axis Y -> fish length along +X ... then flip so head is +X
    body = body.rotated((0, 1, 0), math.pi).move(L / 2, 0, 0)                                      # head at +x
    cy = 1.25                                                                                      # swimming height above the platform
    body = body.move(0, cy, 0)
    h = L / 2                                                                                       # tail root at x=-h
    tail = Mesh.merge(fan_surface((-h + 0.05, cy + 0.04, 0), (-h + 0.05, cy - 0.04, 0), (-h - 0.85, cy + 0.75, 0), (-h - 0.85, cy - 0.75, 0), 0.05, 18, 12),
                      fan_surface((-h + 0.05, cy + 0.04, 0), (-h + 0.05, cy - 0.04, 0), (-h - 0.55, cy + 0.38, 0), (-h - 0.55, cy - 0.38, 0), 0.0, 10, 8))
    dorsal = fan_surface((0.55, cy + 0.5, 0), (-0.75, cy + 0.42, 0), (0.1, cy + 1.15, 0), (-0.85, cy + 0.9, 0), 0.04)
    anal = fan_surface((-0.55, cy - 0.34, 0), (-1.05, cy - 0.28, 0), (-0.75, cy - 0.78, 0), (-1.3, cy - 0.6, 0), 0.03)
    pel = fan_surface((0.35, cy - 0.5, 0.05), (0.0, cy - 0.5, 0.05), (0.15, cy - 0.95, 0.4), (-0.25, cy - 0.85, 0.4), 0.03)
    pel = Mesh.merge(pel, pel.scaled(1, 1, -1))
    pec = fan_surface((0.7, cy - 0.12, 0.33), (0.45, cy - 0.2, 0.33), (0.45, cy - 0.5, 0.95), (0.05, cy - 0.5, 0.95), 0.03)
    pec = Mesh.merge(pec, pec.scaled(1, 1, -1))
    gill = Mesh.merge(*[sweep([(0.95 + 0.04 * a, cy + 0.34, 0.31 - 0.06 * abs(a)), (0.88 + 0.05 * a, cy, 0.37 - 0.05 * abs(a)), (0.95 + 0.04 * a, cy - 0.38, 0.30)], 0.02, 6, 20) for a in (0,)])
    gill = Mesh.merge(gill, gill.scaled(1, 1, -1))
    eye = Mesh.merge(sphere(0.11, 14).move(1.28, cy + 0.17, 0.27), sphere(0.11, 14).move(1.28, cy + 0.17, -0.27))
    pupil = Mesh.merge(sphere(0.055, 10).move(1.355, cy + 0.17, 0.285), sphere(0.055, 10).move(1.355, cy + 0.17, -0.285))
    mouth = sweep([(1.49, cy - 0.04, 0.12), (1.52, cy - 0.07, 0.0), (1.49, cy - 0.04, -0.12)], 0.022, 6, 14)
    lateral = sweep([(1.0, cy + 0.03, 0.34), (0.2, cy + 0.07, 0.39), (-0.7, cy + 0.04, 0.27), (-1.25, cy, 0.11)], 0.018, 6, 30)
    lateral = Mesh.merge(lateral, lateral.scaled(1, 1, -1))
    parts = [
        Part("body", "Body (streamlined)", body, "#e8873a", "The fish's body is smooth and tapered, so water flows past it easily. This streamlined shape is how fish swim fast with little effort.", rig={"pivot": [0, cy, 0], "axis": [0, 1, 0]}),
        Part("scales", "Lateral line", lateral, "#ffe0a8", "The lateral line is a row of tiny sense cells along the fish's side. It feels water moving, so a fish can sense other fish and obstacles even in the dark.", rig={"pivot": [0, cy, 0], "axis": [0, 1, 0]}),
        Part("gill", "Gill cover", gill, "#c0392b", "Gills let a fish breathe underwater. Water passes over the gills and they take oxygen out of the water. The gill cover protects them.", rig={"pivot": [0, cy, 0], "axis": [0, 1, 0]}),
        Part("eye", "Eyes", eye, "#fff6e0", "Eyes on the sides of the head let the fish see a wide area around it, helping it spot food and danger.", rig={"pivot": [0, cy, 0], "axis": [0, 1, 0]}),
        Part("pupil", "Pupils", pupil, "#101820", "The pupil is the dark opening that lets light into the eye.", rig={"pivot": [0, cy, 0], "axis": [0, 1, 0]}),
        Part("mouth", "Mouth", mouth, "#7a2a1d", "The mouth takes in food. Many fish open and close it to pump water over their gills too.", rig={"pivot": [0, cy, 0], "axis": [0, 1, 0]}),
        Part("tail", "Tail fin (caudal)", tail, "#f4b247", "The tail fin pushes against the water. Each sweep to the side drives the fish forward. It is the fish's engine.", double=True, rig={"pivot": [-h + 0.05, cy, 0], "axis": [0, 1, 0]}),
        Part("dorsal", "Back fin (dorsal)", dorsal, "#f4a03a", "The dorsal fin on the back keeps the fish upright so it does not roll over.", double=True, rig={"pivot": [0.0, cy + 0.45, 0], "axis": [0, 0, 1]}),
        Part("anal", "Belly fin (anal)", anal, "#f4a03a", "The anal fin under the tail helps the fish keep steady while swimming.", double=True, rig={"pivot": [-0.8, cy - 0.3, 0], "axis": [0, 0, 1]}),
        Part("pelvic", "Pelvic fins", pel, "#f4b247", "Pelvic fins under the body help the fish go up and down and stop.", double=True, rig={"pivot": [0.1, cy - 0.5, 0], "axis": [1, 0, 0]}),
        Part("pectoral", "Side fins (pectoral)", pec, "#f7c25c", "Side fins work like paddles. They steer, brake and help the fish turn.", double=True, rig={"pivot": [0.55, cy - 0.16, 0], "axis": [1, 0, 0]}),
    ]
    return Model("fish", "Fish", parts, sim="swim", blurb="A fish is built for water: streamlined body, fins to steer, tail to push, gills to breathe.",
                 camera=(0.5, 2.4, 6.2), target=(0, cy, 0))


def build_ant():
    """Three body segments (lathe), six legs + antennae (sweeps). Tripod gait is animated by simulation 'walk'."""
    cy = 0.95
    head = ellipsoid(0.42, 0.36, 0.34).move(1.55, cy + 0.15, 0)
    thorax = lathe([(0.0, -0.75), (0.2, -0.6), (0.34, -0.2), (0.3, 0.3), (0.16, 0.65), (0.0, 0.78)], 28).rotated((0, 0, 1), -math.pi / 2).move(0.65, cy + 0.2, 0)
    petiole = ellipsoid(0.17, 0.14, 0.14).move(-0.02, cy + 0.12, 0)
    abdomen = lathe([(0.0, -0.95), (0.35, -0.7), (0.62, -0.2), (0.6, 0.35), (0.3, 0.8), (0.0, 0.98)], 32).rotated((0, 0, 1), -math.pi / 2).move(-1.0, cy + 0.12, 0)
    eyes = Mesh.merge(sphere(0.1, 12).move(1.7, cy + 0.32, 0.26), sphere(0.1, 12).move(1.7, cy + 0.32, -0.26))
    jaws = Mesh.merge(sweep([(1.88, cy + 0.02, 0.1), (2.05, cy - 0.02, 0.06), (2.07, cy - 0.04, 0.0)], 0.03, 6, 14), sweep([(1.88, cy + 0.02, -0.1), (2.05, cy - 0.02, -0.06), (2.07, cy - 0.04, 0.0)], 0.03, 6, 14))
    ant_l = sweep([(1.8, cy + 0.38, 0.14), (2.1, cy + 0.85, 0.3), (2.45, cy + 0.95, 0.5)], 0.022, 6, 24)
    ant_r = ant_l.scaled(1, 1, -1).flipped()
    ants = Mesh.merge(ant_l, ant_r)

    def leg(x0, side, spread, fwd):
        z = side
        hip = (x0, cy - 0.02, 0.22 * z)
        knee = (x0 + fwd * 0.2, cy + 0.55, 0.85 * z * spread)
        foot = (x0 + fwd * 0.55, 0.04, 1.35 * z * spread)
        return sweep([hip, knee, foot], 0.035, 6, 24)
    legs = {"front": (0.95, 1.0, 0.8), "mid": (0.62, 1.15, 0.0), "hind": (0.3, 1.0, -0.8)}
    parts = [
        Part("head", "Head", head, "#2b2118", "The head has the eyes, the antennae and the jaws (mandibles). The ant's brain is here.", rig={"pivot": [1.2, cy + 0.15, 0], "axis": [0, 1, 0]}),
        Part("eyes", "Compound eyes", eyes, "#0b0b0b", "Ants have compound eyes made of many tiny lenses. They see movement well but not fine detail.", rig={"pivot": [1.2, cy + 0.15, 0], "axis": [0, 1, 0]}),
        Part("jaws", "Mandibles (jaws)", jaws, "#6b4a2b", "Strong jaws carry food and baby ants, dig tunnels and fight enemies.", rig={"pivot": [1.2, cy + 0.15, 0], "axis": [0, 1, 0]}),
        Part("antennae", "Antennae", ants, "#3b2a1a", "Antennae are the ant's nose and fingers: they smell, touch and taste. Ants talk to each other by touching antennae.", rig={"pivot": [1.8, cy + 0.38, 0], "axis": [0, 1, 0]}),
        Part("thorax", "Thorax (middle)", thorax, "#3a2a1c", "The thorax is the middle part. All six legs are joined to it. It holds the muscles that move the legs.", metal=0.1),
        Part("petiole", "Waist (petiole)", petiole, "#4a3623", "The narrow waist lets the abdomen bend and swing freely."),
        Part("abdomen", "Abdomen (back)", abdomen, "#2b2118", "The abdomen holds the stomach and other organs for digesting food and breathing through tiny holes called spiracles.", metal=0.1),
    ]
    for gait, (x0, spread, fwd) in legs.items():
        for side, nm in ((1, "left"), (-1, "right")):
            tripod = 0 if (gait in ("front", "hind")) == (side == 1) else 1          # tripod gait: front-left, hind-left & mid-right move together
            parts.append(Part(f"leg_{gait}_{nm}", f"{gait.title()} {nm} leg", leg(x0, side, spread, fwd), "#5a402a",
                              "An ant has six legs, all joined to the thorax. Three legs always touch the ground while the other three step forward - a steady walk called the tripod gait.",
                              rig={"pivot": [x0, cy, 0.22 * side], "axis": [0, 0, 1], "group": tripod}))
    return Model("ant", "Ant", parts, sim="walk", blurb="An ant is an insect: three body parts (head, thorax, abdomen) and six legs.", camera=(0.6, 2.8, 6.4), target=(0.2, 0.8, 0))


def build_cpu():
    """A processor on its board: heat-spreader (lathe-free boxes), pin grid, heatsink fins, a fan (blades = parametric, hub = lathe), RAM and buses (sweeps)."""
    board = box(5.2, 0.14, 3.6).move(0, 0.07, 0)
    socket = box(1.7, 0.14, 1.7).move(0, 0.21, 0)
    spreader = box(1.35, 0.14, 1.35).move(0, 0.35, 0)
    die = box(0.7, 0.04, 0.7).move(0, 0.44, 0)
    pins = Mesh.merge(*[cylinder(0.025, 0.1, 6).move(-0.75 + 0.15 * i, 0.19, 0.82 + 0.0) for i in range(11)] +
                      [cylinder(0.025, 0.1, 6).move(-0.75 + 0.15 * i, 0.19, -0.82) for i in range(11)])
    fins = Mesh.merge(*[box(0.04, 0.8, 1.2).move(-0.54 + 0.12 * i, 0.9, 0) for i in range(10)])
    base_plate = box(1.4, 0.1, 1.4).move(0, 0.52, 0)
    hub = lathe([(0.0, 0.0), (0.22, 0.0), (0.22, 0.2), (0.12, 0.26), (0.0, 0.26)], 24)
    blades = Mesh.merge(*[fan_surface((0.2, 0.1, 0), (0.2, 0.2, 0), (0.62, 0.0, 0.3), (0.62, 0.34, 0.3), 0.0, 8, 6).rotated((0, 1, 0), k * TAU / 7) for k in range(7)])
    fan = Mesh.merge(hub, blades).move(0, 1.4, 0)
    ram = Mesh.merge(*[Mesh.merge(box(0.18, 0.12, 1.5), *[box(0.14, 0.03, 0.2).move(0, 0.075, -0.55 + 0.37 * k) for k in range(4)]).rotated((0, 1, 0), 0).move(-2.0 + 0.3 * i, 0.19, -0.1) for i in range(2)]).move(0, 0, 0)
    ram = ram.move(0.0, 0.18, 0)
    bus = sweep([(-0.85, 0.16, 0.1), (-1.5, 0.16, 0.1), (-1.6, 0.16, 0.9), (-2.1, 0.16, 1.2)], 0.035, 8, 40, through=False)
    bus_b = sweep([(-0.85, 0.16, -0.2), (-1.3, 0.16, -0.5), (-1.7, 0.16, -0.5)], 0.035, 8, 30, through=False)
    buses = Mesh.merge(bus, bus_b)
    gpu_slot = box(0.4, 0.12, 2.0).move(1.9, 0.2, 0.2)
    parts = [
        Part("board", "Motherboard", board, "#1d6b4a", "The motherboard is the big circuit board. Every part of the computer plugs into it and talks to the others through wires printed on it.", metal=0.2),
        Part("socket", "CPU socket", socket, "#d9d2c0", "The socket holds the processor and connects its pins to the motherboard."),
        Part("pins", "Contact pins", pins, "#e2b93b", "Tiny gold-coloured pins carry electrical signals between the CPU and the board.", metal=0.9),
        Part("spreader", "Heat spreader", spreader, "#b9c2cc", "The metal lid of the CPU spreads heat evenly so it can be carried away.", metal=0.8),
        Part("die", "CPU die (the brain)", die, "#3b4a5a", "Inside is the die: a tiny silicon chip with billions of switches called transistors. It does all the thinking: it follows instructions and does calculations.", metal=0.6, glow=0.0),
        Part("base_plate", "Heatsink base", base_plate, "#a8b0ba", "The heatsink base touches the CPU and soaks up its heat.", metal=0.8),
        Part("heatsink", "Heatsink fins", fins, "#c9d1da", "Thin metal fins give heat a large surface to escape from into the air.", metal=0.85),
        Part("fan", "Cooling fan", fan, "#2f3b4d", "The fan blows air across the fins to carry the heat away. A computer that gets too hot slows down or switches off.", double=True, rig={"pivot": [0, 1.4, 0], "axis": [0, 1, 0]}),
        Part("ram", "RAM (memory)", ram, "#2e8b57", "RAM is the computer's short-term memory. It holds the programs and data being used right now. When the power goes off, RAM forgets.", metal=0.3),
        Part("bus", "Data bus (wires)", buses, "#d4a017", "A bus is a set of wires that carries data between the CPU and memory. Watch the small packets of data travel along it.", metal=0.7),
        Part("slot", "Expansion slot", gpu_slot, "#222a35", "A slot where extra cards (graphics card, sound card) can be plugged in."),
    ]
    for i in range(3):
        parts.append(Part(f"packet_{i}", "Data packet", sphere(0.09, 12), "#ff6b6b", "A packet of data moving from memory to the CPU along the bus.", glow=0.9, rig={"pivot": [0, 0, 0], "axis": [0, 1, 0]}))
    return Model("cpu", "CPU and motherboard", parts, sim="cpu_run", blurb="The CPU is the brain of the computer; memory feeds it data and a fan keeps it cool.", camera=(1.2, 3.6, 5.6), target=(0, 0.5, 0))


def build_heart():
    """Ellipsoid chambers (lathe-based), vessels as sweeps. The contraction is driven by an ODE (RK45) in simulation 'heartbeat'."""
    rv = ellipsoid(0.72, 0.95, 0.62).rotated((0, 0, 1), 0.2).move(0.55, 1.35, 0.25)
    lv = ellipsoid(0.82, 1.15, 0.7).rotated((0, 0, 1), -0.18).move(-0.45, 1.3, -0.1)
    ra = ellipsoid(0.52, 0.5, 0.45).move(0.95, 2.35, 0.1)
    la = ellipsoid(0.5, 0.45, 0.42).move(-0.85, 2.38, -0.2)
    aorta = sweep([(-0.15, 2.0, 0.0), (-0.2, 2.9, 0.0), (0.2, 3.45, 0.05), (0.7, 3.2, 0.0), (0.85, 2.6, -0.2)], lambda s: 0.24 - 0.04 * s, 14, 50)
    pulm = sweep([(0.25, 2.0, 0.55), (0.1, 2.8, 0.55), (-0.5, 3.35, 0.45), (-1.3, 3.2, 0.3)], 0.19, 12, 40)
    vena = sweep([(1.1, 2.7, 0.05), (1.15, 3.4, 0.0), (1.1, 3.9, -0.05)], 0.2, 12, 20)
    vena_i = sweep([(1.0, 0.9, 0.1), (1.2, 0.2, 0.1)], 0.19, 12, 14)
    pv = Mesh.merge(sweep([(-1.2, 2.5, -0.3), (-1.8, 2.7, -0.5)], 0.11, 10, 12), sweep([(-1.15, 2.2, -0.2), (-1.8, 2.1, -0.1)], 0.11, 10, 12))
    coronary = sweep([(-0.2, 2.1, 0.5), (0.3, 1.5, 0.78), (0.1, 0.8, 0.75)], 0.04, 6, 30)
    piv = [0.0, 1.5, 0.0]
    parts = [
        Part("rv", "Right ventricle", rv, "#7a5aa6", "The right ventricle pumps blood that is low in oxygen to the lungs.", rig={"pivot": piv, "axis": [0, 1, 0], "kind": "ventricle"}),
        Part("lv", "Left ventricle", lv, "#c0392b", "The left ventricle has the thickest, strongest wall. It pumps blood rich in oxygen to the whole body.", rig={"pivot": piv, "axis": [0, 1, 0], "kind": "ventricle"}),
        Part("ra", "Right atrium", ra, "#6b86c4", "The right atrium receives blood from the body through the big veins and passes it to the right ventricle.", rig={"pivot": [0.95, 2.35, 0.1], "axis": [0, 1, 0], "kind": "atrium"}),
        Part("la", "Left atrium", la, "#e0675a", "The left atrium receives oxygen-rich blood from the lungs and passes it to the left ventricle.", rig={"pivot": [-0.85, 2.38, -0.2], "axis": [0, 1, 0], "kind": "atrium"}),
        Part("aorta", "Aorta", aorta, "#d94b3a", "The aorta is the largest artery. It carries oxygen-rich blood out of the heart to the body.", rig={"pivot": piv, "axis": [0, 1, 0], "kind": "artery"}),
        Part("pulmonary", "Pulmonary artery", pulm, "#5e78b6", "The pulmonary artery carries blood from the heart to the lungs to pick up oxygen.", rig={"pivot": piv, "axis": [0, 1, 0], "kind": "artery"}),
        Part("vena_cava_up", "Vena cava (upper)", vena, "#4d68a8", "The vena cava brings used blood from the body back to the heart.", rig={"pivot": piv, "axis": [0, 1, 0], "kind": "vein"}),
        Part("vena_cava_low", "Vena cava (lower)", vena_i, "#4d68a8", "The lower vena cava brings blood from the legs and belly.", rig={"pivot": piv, "axis": [0, 1, 0], "kind": "vein"}),
        Part("pulm_veins", "Pulmonary veins", pv, "#e0675a", "Pulmonary veins bring fresh, oxygen-rich blood from the lungs into the left atrium.", rig={"pivot": piv, "axis": [0, 1, 0], "kind": "vein"}),
        Part("coronary", "Coronary artery", coronary, "#f7b267", "Coronary arteries feed the heart muscle itself with blood.", rig={"pivot": piv, "axis": [0, 1, 0], "kind": "ventricle"}),
    ]
    return Model("heart", "Human heart", parts, sim="heartbeat", blurb="The heart is a double pump: the right side sends blood to the lungs, the left side sends it to the body.",
                 camera=(0.0, 2.6, 7.4), target=(0, 2.0, 0))


def build_pendulum():
    beam = box(2.4, 0.15, 0.4).move(0, 3.6, 0)
    stand = Mesh.merge(box(0.18, 3.6, 0.18).move(-1.1, 1.8, 0), box(0.18, 3.6, 0.18).move(1.1, 1.8, 0))
    L = 2.4
    rod = sweep([(0, 0, 0), (0, -L, 0)], 0.03, 8, 6, through=False).move(0, 3.55, 0)
    bob = sphere(0.32, 24).move(0, 3.55 - L, 0)
    pivot = [0, 3.55, 0]
    parts = [Part("stand", "Stand", Mesh.merge(beam, stand), "#6b7280", "The stand holds the pendulum at the pivot.", metal=0.4),
             Part("rod", "String", rod, "#e5e7eb", "The string keeps the bob moving along a circle. Its length decides how long one swing takes.", rig={"pivot": pivot, "axis": [0, 0, 1]}),
             Part("bob", "Bob (mass)", bob, "#ef4444", "The bob swings back and forth. It is fastest at the bottom and stops for a moment at each end.", metal=0.4, rig={"pivot": pivot, "axis": [0, 0, 1]})]
    return Model("pendulum", "Pendulum", parts, sim="pendulum", blurb="A pendulum swings with a regular rhythm: the time of one swing depends on its length, not on how heavy the bob is.", camera=(0, 2.6, 7), target=(0, 2.2, 0))


def build_spring_mass():
    ceiling = box(2.6, 0.2, 1.2).move(0, 4.1, 0)
    L = 2.2
    spring = helix(0.34, L, 9, 0.05, 220, 8).move(0, 4.0 - L, 0)
    mass = box(0.9, 0.6, 0.6).move(0, 4.0 - L - 0.3, 0)
    floor_marker = box(1.6, 0.04, 0.8).move(0, 1.2, 0)
    parts = [Part("ceiling", "Support", ceiling, "#6b7280", "The spring hangs from a fixed support.", metal=0.4),
             Part("spring", "Spring", spring, "#9ca3af", "A spring pulls back when it is stretched and pushes back when it is squashed. The farther it moves, the harder it pulls.", metal=0.9, rig={"pivot": [0, 4.0, 0], "axis": [0, 1, 0]}),
             Part("mass", "Mass", mass, "#3b82f6", "The mass bounces up and down. Energy swaps between movement and stretch of the spring.", metal=0.3, rig={"pivot": [0, 4.0, 0], "axis": [0, 1, 0]})]
    return Model("spring_mass", "Spring and mass", parts, sim="spring", blurb="A spring-mass system oscillates: the same motion repeats again and again.", camera=(0, 3.0, 7), target=(0, 2.7, 0))


def build_orbit():
    sun = sphere(0.6, 32)
    earth = sphere(0.2, 20)
    moon = sphere(0.07, 14)
    mars = sphere(0.15, 18)
    ring = torus(2.2, 0.012, 96, 6)
    ring2 = torus(3.4, 0.012, 96, 6)
    parts = [Part("sun", "Sun", sun.move(0, 0.9, 0), "#ffb703", "The Sun holds all the planets in orbit with its gravity.", glow=0.9),
             Part("orbit_earth", "Earth's path", ring.move(0, 0.9, 0), "#4da3ff", "The path a planet follows around the Sun is called an orbit.", opacity=0.35, pickable=False),
             Part("orbit_mars", "Mars's path", ring2.move(0, 0.9, 0), "#ff8a5c", "Planets farther from the Sun move more slowly.", opacity=0.35, pickable=False),
             Part("earth", "Earth", earth, "#2f80ed", "Earth takes one year to go once around the Sun.", rig={"pivot": [0, 0, 0], "axis": [0, 1, 0]}),
             Part("moon", "Moon", moon, "#d1d5db", "The Moon goes around the Earth while Earth goes around the Sun.", rig={"pivot": [0, 0, 0], "axis": [0, 1, 0]}),
             Part("mars", "Mars", mars, "#e5603c", "Mars is farther from the Sun, so its year is longer.", rig={"pivot": [0, 0, 0], "axis": [0, 1, 0]})]
    return Model("orbit", "Sun, Earth and Moon", parts, sim="orbit", blurb="Gravity keeps planets moving around the Sun in curved paths.", camera=(0, 6.5, 6.5), target=(0, 0.9, 0))


def build_rc_circuit():
    wire = Mesh.merge(sweep([(-2.0, 0.5, 0), (-2.0, 2.3, 0), (-1.2, 2.3, 0)], 0.04, 8, 20, through=False),
                      sweep([(-0.4, 2.3, 0), (1.0, 2.3, 0)], 0.04, 8, 6, through=False),
                      sweep([(1.8, 2.3, 0), (2.4, 2.3, 0), (2.4, 0.5, 0), (-2.0, 0.5, 0)], 0.04, 8, 20, through=False))
    battery = Mesh.merge(cylinder(0.3, 1.3, 24).rotated((0, 0, 1), math.pi / 2).move(-2.0, 1.4, 0).rotated((0, 0, 1), 0), box(0.0001, 0.0001, 0.0001))
    battery = cylinder(0.32, 1.2, 24).move(-2.0, 1.4, 0)
    resistor = Mesh.merge(cylinder(0.18, 1.0, 20).rotated((0, 0, 1), math.pi / 2).move(0.3, 2.3, 0))
    bands = Mesh.merge(*[cylinder(0.19, 0.08, 20).rotated((0, 0, 1), math.pi / 2).move(0.0 + 0.2 * k, 2.3, 0) for k in range(3)])
    plate1 = box(0.08, 0.9, 0.9).move(1.4, 2.3, 0)
    plate2 = box(0.08, 0.9, 0.9).move(1.6, 2.3, 0)
    fill = box(0.1, 0.8, 0.8).move(1.5, 2.3, 0)
    bulb_glass = lathe([(0.0, 0.0), (0.2, 0.05), (0.34, 0.3), (0.36, 0.6), (0.2, 0.88), (0.0, 0.95)], 24).move(2.4, 0.9, 0)
    bulb_base = cylinder(0.14, 0.3, 16).move(2.4, 0.75, 0)
    parts = [Part("wires", "Wires", wire, "#d4a017", "Wires carry the electric current around the circuit.", metal=0.9),
             Part("battery", "Battery", battery, "#2d6a4f", "The battery pushes the current round the circuit, like a pump pushes water.", metal=0.4),
             Part("resistor", "Resistor", resistor, "#d9b382", "A resistor makes it harder for current to flow. A bigger resistor means the capacitor charges more slowly.", metal=0.1),
             Part("bands", "Resistor bands", bands, "#8b3a1f", "The coloured bands tell the resistor's value."),
             Part("plate_a", "Capacitor plate", plate1, "#9aa5b1", "A capacitor stores electric charge on two metal plates.", metal=0.9),
             Part("plate_b", "Capacitor plate", plate2, "#9aa5b1", "The more charge on the plates, the higher the voltage across the capacitor.", metal=0.9),
             Part("charge", "Stored charge", fill, "#4da3ff", "This block grows as the capacitor charges and shrinks as it discharges.", opacity=0.75, rig={"pivot": [1.5, 1.85, 0], "axis": [0, 1, 0]}),
             Part("bulb", "Bulb", bulb_glass, "#ffe9a8", "The bulb glows when current flows. Watch how it fades as the capacitor charges.", opacity=0.9, glow=0.0, rig={"pivot": [2.4, 0.9, 0], "axis": [0, 1, 0]}),
             Part("bulb_base", "Bulb base", bulb_base, "#6b7280", "The metal base connects the bulb to the wires.", metal=0.8)]
    return Model("rc_circuit", "Charging a capacitor", parts, sim="rc", blurb="A capacitor charges through a resistor: fast at first, then slower and slower.", camera=(0.2, 2.2, 6.5), target=(0.2, 1.5, 0))


def build_coordinate_plane():
    """Cartesian plane for graphs: grid (thin boxes), axes (sweeps + cone arrow heads), a straight line y = m x + c (sweep), a moving point."""
    n = 5
    grid = Mesh.merge(*([box(2 * n, 0.012, 0.012).move(0, 0.006, k) for k in range(-n, n + 1) if k != 0] +
                        [box(0.012, 0.012, 2 * n).move(k, 0.006, 0) for k in range(-n, n + 1) if k != 0]))
    # maths convention: x to the right (+X), y up the page = away from the viewer (-Z) on the floor; lines and points stand on the plane
    xaxis = Mesh.merge(sweep([(-n - 0.3, 0.02, 0), (n + 0.3, 0.02, 0)], 0.03, 8, 4, through=False), cone(0.1, 0.3, 12).rotated((0, 0, 1), -math.pi / 2).move(n + 0.45, 0.02, 0))
    yaxis = Mesh.merge(sweep([(0, 0.02, n + 0.3), (0, 0.02, -n - 0.3)], 0.03, 8, 4, through=False), cone(0.1, 0.3, 12).rotated((1, 0, 0), -math.pi / 2).move(0, 0.02, -n - 0.45))
    sheet = box(2 * n, 0.02, 2 * n).move(0, -0.011, 0)
    m, c = 1.0, 1.0
    line = sweep([(-4.0, 0.06, -(m * -4.0 + c)), (4.0, 0.06, -(m * 4.0 + c))], 0.045, 10, 4, through=False)
    pts = Mesh.merge(*[sphere(0.12, 14).move(x, 0.12, -(m * x + c)) for x in (-3, 1)])
    marker = sphere(0.17, 16)
    ticks = Mesh.merge(*([box(0.02, 0.02, 0.18).move(k, 0.03, 0) for k in range(-n, n + 1) if k] + [box(0.18, 0.02, 0.02).move(0, 0.03, -k) for k in range(-n, n + 1) if k]))
    parts = [Part("sheet", "Coordinate plane", sheet, "#e8f0ff", "The Cartesian plane is a flat sheet with two number lines at right angles. Every point on it has an address (x, y).", opacity=0.55, pickable=True),
             Part("grid", "Grid", grid, "#9db4e8", "The grid lines are one unit apart, so you can read off a point's position.", pickable=False),
             Part("xaxis", "x-axis", xaxis, "#e5484d", "The x-axis is the horizontal number line. Positive numbers go to the right.", metal=0.1),
             Part("yaxis", "y-axis", yaxis, "#2f9e44", "The y-axis is the vertical number line. Positive numbers go up (away from you on this floor plan).", metal=0.1),
             Part("ticks", "Tick marks", ticks, "#334155", "Tick marks show the whole numbers on each axis.", pickable=False),
             Part("line", "Graph of y = mx + c", line, "#f59f00", "A linear function has a straight-line graph. m is the gradient (how steep it is) and c is where it crosses the y-axis.", rig={"pivot": [0.0, 0.06, -1.0], "axis": [0, 1, 0]}),
             Part("points", "Points on the line", pts, "#7c3aed", "Every point on the line has coordinates that fit the rule y = mx + c.", rig={"pivot": [0.0, 0.06, -1.0], "axis": [0, 1, 0]}),
             Part("marker", "Moving point (x, y)", marker, "#ef4444", "As x changes, y changes by the same rule. The point slides along the line.", glow=0.6, rig={"pivot": [0, 0, 0], "axis": [0, 1, 0]})]
    return Model("coordinate_plane", "Cartesian plane and linear graph", parts, sim="line_slope", blurb="A linear function draws a straight line: its gradient m tells how steep, c where it cuts the y-axis.", camera=(0.0, 8.5, 8.8), target=(0, 0, -0.5))


def build_collision_balls():
    floor = box(7, 0.2, 3.2).move(0, -0.1, 0)
    wall = box(0.2, 1.2, 3.2).move(-3.5, 0.5, 0)
    wall2 = box(0.2, 1.2, 3.2).move(3.5, 0.5, 0)
    parts = [Part("floor", "Floor", floor, "#8b98a9", "The floor stops the balls from falling through. Bouncing off it is a collision.", metal=0.1),
             Part("walls", "Walls", Mesh.merge(wall, wall2), "#64748b", "Walls make the balls bounce back."),
             Part("ball_a", "Red ball", sphere(0.35, 24), "#ef4444", "When two balls collide they push each other. Momentum is shared between them.", rig={"pivot": [0, 0, 0], "axis": [0, 1, 0]}),
             Part("ball_b", "Blue ball", sphere(0.35, 24), "#3b82f6", "A lighter ball bounces away faster after a collision.", rig={"pivot": [0, 0, 0], "axis": [0, 1, 0]}),
             Part("ball_c", "Green ball", sphere(0.28, 24), "#22c55e", "Every collision loses a little energy as heat and sound, so the bounces get smaller.", rig={"pivot": [0, 0, 0], "axis": [0, 1, 0]})]
    return Model("collision_balls", "Collisions", parts, sim="collide", blurb="Collisions: bodies push on each other, momentum is shared, bounces lose a little energy.", camera=(0, 2.8, 7.5), target=(0, 0.9, 0))


# key -> (builder, metadata used by topic matching). `words` are what a chapter about this model usually contains.
CATALOG = {
    "fish": {"build": build_fish, "subject": "science", "words": "fish fishes gills fins tail swim swimming water aquatic scales streamlined pond river sea ocean animal animals backbone vertebrate fin habitat"},
    "ant": {"build": build_ant, "subject": "science", "words": "ant ants insect insects antennae thorax abdomen six legs colony colonies queen worker three body parts head compound eyes mandibles tiny small animals"},
    "cpu": {"build": build_cpu, "subject": "computing", "words": "cpu processor motherboard heatsink fan ram memory bus transistor chip computer hardware brain circuit board cooling data instructions"},
    "heart": {"build": build_heart, "subject": "science", "words": "heart blood pump ventricle atrium aorta artery vein veins circulation circulatory pulse beat heartbeat oxygen lungs vessels"},
    "pendulum": {"build": build_pendulum, "subject": "science", "words": "pendulum swing swings oscillation oscillate period frequency bob string clock gravity back and forth"},
    "spring_mass": {"build": build_spring_mass, "subject": "science", "words": "spring springs stretch compress elastic hooke oscillate bounce mass vibration energy potential kinetic force extension"},
    "orbit": {"build": build_orbit, "subject": "science", "words": "orbit orbits sun earth moon gravity planet planets revolve revolution year satellite circular path"},
    "rc_circuit": {"build": build_rc_circuit, "subject": "science", "words": "capacitor resistor charge charging discharge battery bulb circuit current voltage electric electricity wire"},
    "coordinate_plane": {"build": build_coordinate_plane, "subject": "maths", "words": "cartesian coordinate coordinates plane axis axes origin ordered pair graph gradient slope intercept linear function straight line equation plot point x-axis y-axis"},
    "collision_balls": {"build": build_collision_balls, "subject": "science", "words": "collision collide collides bounce bounces momentum elastic impact ball balls force newton restitution"},
}

_CACHE = {}


def get_model(key):
    if key not in CATALOG:
        raise KeyError(key)
    if key not in _CACHE:
        _CACHE[key] = CATALOG[key]["build"]()
    return _CACHE[key]


def model_json(key):
    """Cached JSON dict of one model."""
    cache = _CACHE.setdefault("__json__", {})
    if key not in cache:
        cache[key] = to_json(get_model(key))
    return cache[key]


def catalog():
    """Small list for the UI / API: key, title, sim, subject. Builds each model once (a few ms each)."""
    out = []
    for k, meta in CATALOG.items():
        m = get_model(k)
        out.append({"key": k, "title": m.title, "sim": m.sim, "subject": meta["subject"], "blurb": m.blurb, "parts": [p.name for p in m.parts if p.pickable]})
    return out
