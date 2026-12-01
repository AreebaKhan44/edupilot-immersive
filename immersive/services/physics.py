"""Collision physics for the "Collisions" model.

Engine choice (the "Collision and physics" row of the design table):
  * PyBullet (Bullet: BVH broad phase + GJK/EPA narrow phase) when `pip install pybullet` is available - used automatically;
  * otherwise a small built-in engine (sphere-sphere, sphere-floor, sphere-wall impulses with restitution, semi-implicit Euler).
Both use a fixed time step, no randomness, so a replay is always identical for the same engine. The engine name is returned
so the lesson page can show it. Returns frames at `fps` as {body_id: [[x, y, z], ...]}.
"""
import math

BALLS = [  # id, radius, mass, start position, start velocity (x-y plane only)
    {"id": "ball_a", "r": 0.35, "m": 1.0, "p": (-2.8, 0.35, 0.0), "v": (3.2, 0.0, 0.0)},
    {"id": "ball_b", "r": 0.35, "m": 1.0, "p": (-0.2, 0.35, 0.0), "v": (0.0, 0.0, 0.0)},
    {"id": "ball_c", "r": 0.28, "m": 0.6, "p": (1.9, 1.9, 0.0), "v": (-0.6, 0.0, 0.0)},
]
FLOOR_Y, WALL_X, G, DT = 0.0, 3.4, 9.81, 1.0 / 240.0


def simulate(duration=8.0, fps=30, restitution=0.9, prefer_bullet=True):
    steps_per_frame = int(round(1.0 / DT / fps))
    n_frames = int(duration * fps) + 1
    if prefer_bullet:
        try:
            return _bullet(n_frames, steps_per_frame, restitution)
        except ImportError:
            pass
        except Exception:  # noqa: BLE001 - a broken pybullet install must not break the lesson
            pass
    return _builtin(n_frames, steps_per_frame, restitution)


# ------------------------------------------------------------------ PyBullet
def _bullet(n_frames, spf, e):
    import pybullet as p
    cid = p.connect(p.DIRECT)
    try:
        p.setGravity(0, -G, 0, physicsClientId=cid)
        p.setTimeStep(DT, physicsClientId=cid)
        p.setPhysicsEngineParameter(numSolverIterations=50, deterministicOverlappingPairs=1, physicsClientId=cid)
        floor = p.createMultiBody(0, p.createCollisionShape(p.GEOM_BOX, halfExtents=[10, 0.5, 5], physicsClientId=cid), basePosition=[0, FLOOR_Y - 0.5, 0], physicsClientId=cid)
        walls = [p.createMultiBody(0, p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.5, 3, 5], physicsClientId=cid), basePosition=[s * (WALL_X + 0.5), 2, 0], physicsClientId=cid) for s in (-1, 1)]
        for b in [floor] + walls:
            p.changeDynamics(b, -1, restitution=e, lateralFriction=0.0, physicsClientId=cid)
        bodies = []
        for b in BALLS:
            sh = p.createCollisionShape(p.GEOM_SPHERE, radius=b["r"], physicsClientId=cid)
            bid = p.createMultiBody(b["m"], sh, basePosition=list(b["p"]), physicsClientId=cid)
            p.changeDynamics(bid, -1, restitution=e, lateralFriction=0.0, linearDamping=0.0, angularDamping=0.0, physicsClientId=cid)
            p.resetBaseVelocity(bid, linearVelocity=list(b["v"]), physicsClientId=cid)
            bodies.append(bid)
        out = {b["id"]: [] for b in BALLS}
        for f in range(n_frames):
            for b, bid in zip(BALLS, bodies):
                pos = p.getBasePositionAndOrientation(bid, physicsClientId=cid)[0]
                out[b["id"]].append([round(pos[0], 4), round(pos[1], 4), round(0.0, 4)])     # motion is planar: z stays 0
            for _ in range(spf):
                p.stepSimulation(physicsClientId=cid)
        return out, "PyBullet (Bullet: BVH + GJK/EPA)"
    finally:
        p.disconnect(cid)


# ------------------------------------------------------------------ built-in engine
def _builtin(n_frames, spf, e):
    S = [{"id": b["id"], "r": b["r"], "m": b["m"], "x": b["p"][0], "y": b["p"][1], "vx": b["v"][0], "vy": b["v"][1]} for b in BALLS]
    out = {s["id"]: [] for s in S}
    for f in range(n_frames):
        for s in S:
            out[s["id"]].append([round(s["x"], 4), round(s["y"], 4), 0.0])
        for _ in range(spf):
            for s in S:                              # semi-implicit Euler: velocity first, then position
                s["vy"] -= G * DT
                s["x"] += s["vx"] * DT
                s["y"] += s["vy"] * DT
                if s["y"] < FLOOR_Y + s["r"]:         # floor
                    s["y"] = FLOOR_Y + s["r"]
                    if s["vy"] < 0:
                        s["vy"] = -e * s["vy"] if abs(s["vy"]) > 0.25 else 0.0
                for sign in (-1, 1):                  # walls
                    lim = sign * (WALL_X - s["r"])
                    if sign * (s["x"] - lim) > 0:
                        s["x"] = lim
                        if sign * s["vx"] > 0:
                            s["vx"] = -e * s["vx"]
            for i in range(len(S)):                   # sphere - sphere impulses
                for j in range(i + 1, len(S)):
                    a, b = S[i], S[j]
                    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
                    dist = math.hypot(dx, dy)
                    rr = a["r"] + b["r"]
                    if 1e-9 < dist < rr:
                        nx, ny = dx / dist, dy / dist
                        rel = (b["vx"] - a["vx"]) * nx + (b["vy"] - a["vy"]) * ny
                        inv = 1 / a["m"] + 1 / b["m"]
                        if rel < 0:
                            jimp = -(1 + e) * rel / inv
                            a["vx"] -= jimp * nx / a["m"]; a["vy"] -= jimp * ny / a["m"]
                            b["vx"] += jimp * nx / b["m"]; b["vy"] += jimp * ny / b["m"]
                        push = (rr - dist) / inv                     # separate overlapping bodies, heavier moves less
                        a["x"] -= nx * push / a["m"]; a["y"] -= ny * push / a["m"]
                        b["x"] += nx * push / b["m"]; b["y"] += ny * push / b["m"]
    return out, "built-in impulse engine (install pybullet to use Bullet)"
