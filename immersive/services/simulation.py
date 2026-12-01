"""Time simulation (the 4th dimension): how a procedural model changes while the lesson plays.

Integrators (the "Time par chalne wali simulation" row of the design table):
  velocity_verlet / leapfrog   orbits, particles, springs - symplectic, energy stays steady for a long time
  semi_implicit_euler          simple motion (pendulum, oscillating fins and legs)
  rk45                         smooth biology / circuits (heart cell model, capacitor, CPU temperature)
                               scipy.integrate.solve_ivp when scipy is installed, otherwise a fixed-step RK4
All use a FIXED time step and no random numbers, so the same parameters always give the same frames (replay is identical,
`checksum` proves it). The result is a plain dict the 3-D viewer plays back:

  {"name", "title", "fps", "n", "duration", "method", "info", "checksum",
   "tracks":  {part_id: {"pos": [[x,y,z]..], "rot": [angle..], "scale": [s | [sx,sy,sz]..], "glow": [0..1..]}},
   "paths":   [{"id", "color", "points": [[x,y,z]..]}],           # trails drawn while time advances
   "scalars": [{"id", "label", "unit", "values": [...]}]}          # numbers shown as a small live graph / read-out
pos = offset added to the part's position (absolute for parts whose mesh sits at the origin), rot = radians about the part's
rig axis through its rig pivot, scale = about its rig pivot, glow = emissive strength.
"""
import hashlib
import json
import math

import numpy as np

TAU = math.tau
FPS = 30


# ====================================================================== integrators
def velocity_verlet(acc, x, v, dt, steps, every=1):
    """x'' = acc(x). Returns lists of x and v sampled every `every` steps (including step 0). x, v are numpy arrays."""
    x = np.array(x, float); v = np.array(v, float)
    xs, vs = [x.copy()], [v.copy()]
    a = acc(x)
    for i in range(1, steps + 1):
        x = x + v * dt + 0.5 * a * dt * dt
        a2 = acc(x)
        v = v + 0.5 * (a + a2) * dt
        a = a2
        if i % every == 0:
            xs.append(x.copy()); vs.append(v.copy())
    return xs, vs


def leapfrog(acc, x, v, dt, steps, every=1, drag=0.0):
    """Kick-drift-kick leapfrog. `drag` is a small linear damping applied to the velocity half-kicks."""
    x = np.array(x, float); v = np.array(v, float)
    xs, vs = [x.copy()], [v.copy()]
    for i in range(1, steps + 1):
        v = (v + 0.5 * dt * acc(x)) * (1 - 0.5 * drag * dt)
        x = x + dt * v
        v = (v + 0.5 * dt * acc(x)) * (1 - 0.5 * drag * dt)
        if i % every == 0:
            xs.append(x.copy()); vs.append(v.copy())
    return xs, vs


def semi_implicit_euler(acc, x, v, dt, steps, every=1):
    """Symplectic Euler: v first, then x with the NEW v. acc(x, v, t) may depend on all three."""
    x = np.array(x, float); v = np.array(v, float)
    xs, vs = [x.copy()], [v.copy()]
    for i in range(1, steps + 1):
        v = v + acc(x, v, (i - 1) * dt) * dt
        x = x + v * dt
        if i % every == 0:
            xs.append(x.copy()); vs.append(v.copy())
    return xs, vs


def rk45(fun, y0, t_eval, rtol=1e-8, atol=1e-10, max_step=None):
    """y' = fun(t, y). Returns an array (len(t_eval), len(y0)). Dormand-Prince via scipy; own RK4 (small fixed step) as fallback."""
    t_eval = np.asarray(t_eval, float)
    try:
        from scipy.integrate import solve_ivp
        kw = {"max_step": max_step} if max_step else {}
        sol = solve_ivp(fun, (t_eval[0], t_eval[-1]), np.asarray(y0, float), method="RK45", t_eval=t_eval, rtol=rtol, atol=atol, **kw)
        if sol.success and sol.y.shape[1] == len(t_eval):
            return sol.y.T
    except ImportError:
        pass
    y = np.array(y0, float); out = [y.copy()]
    for a, b in zip(t_eval[:-1], t_eval[1:]):
        n = max(1, int(math.ceil((b - a) / (max_step or 0.01))))
        h = (b - a) / n; t = a
        for _ in range(n):
            k1 = np.asarray(fun(t, y)); k2 = np.asarray(fun(t + h / 2, y + h / 2 * k1))
            k3 = np.asarray(fun(t + h / 2, y + h / 2 * k2)); k4 = np.asarray(fun(t + h, y + h * k3))
            y = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4); t += h
        out.append(y.copy())
    return np.array(out)


# ====================================================================== helpers
def _r(a, nd=4):
    return np.round(np.asarray(a, float), nd).tolist()


def _frames(duration, fps=FPS):
    n = int(round(duration * fps)) + 1
    return n, np.arange(n) / fps


def _result(name, title, duration, method, info, tracks, scalars, paths=None, fps=FPS, extra=None):
    out = {"name": name, "title": title, "fps": fps, "n": int(round(duration * fps)) + 1, "duration": duration, "method": method, "info": info,
           "tracks": tracks, "scalars": scalars, "paths": paths or []}
    if extra:
        out.update(extra)
    out["checksum"] = hashlib.sha1(json.dumps([tracks, scalars, out["paths"]], sort_keys=True).encode()).hexdigest()[:16]
    return out


def _oscillator(freq, amp, phase, duration, dt=1 / 480):
    """Harmonic motion x'' = -w^2 x by semi-implicit Euler; sampled at FPS. Returns (x, v) arrays."""
    w = TAU * freq
    steps = int(round(duration / dt))
    every = int(round(1 / dt / FPS))
    xs, vs = semi_implicit_euler(lambda x, v, t: -w * w * x, [amp * math.cos(phase)], [-amp * w * math.sin(phase)], dt, steps, every)
    n = int(round(duration * FPS)) + 1
    return np.array(xs)[:n, 0], np.array(vs)[:n, 0]


# ====================================================================== scenarios
def sim_swim(p):
    """Fish: tail is a driven damped oscillator (semi-implicit Euler); fins flutter; body bobs gently."""
    dur = float(p.get("duration", 8.0)); f = float(p.get("beat_hz", 1.4))
    dt = 1 / 480; steps = int(round(dur / dt)); every = int(round(1 / dt / FPS)); w0 = TAU * f
    drive = lambda t: 0.9 * w0 * w0 * math.sin(w0 * t)
    xs, vs = semi_implicit_euler(lambda x, v, t: -(w0 * 1.0) ** 2 * x - 0.35 * w0 * v + drive(t), [0.0], [0.0], dt, steps, every)
    tail = np.array(xs)[:, 0]; tail = tail / max(abs(tail).max(), 1e-9) * 0.5          # +-0.5 rad = about 29 degrees
    n, t = _frames(dur)
    tail = tail[:n]
    pec, _ = _oscillator(f * 0.5, 0.35, 0.0, dur); pel, _ = _oscillator(f * 0.7, 0.2, 1.0, dur); dor, _ = _oscillator(f, 0.06, 0.6, dur)
    bob = 0.05 * np.sin(TAU * f * 0.5 * t)
    off = [[0.0, y, 0.0] for y in _r(bob)]
    tracks = {pid: {"pos": off} for pid in ("body", "scales", "gill", "eye", "pupil", "mouth", "dorsal", "anal", "pelvic", "pectoral", "tail")}
    tracks["tail"]["rot"] = _r(tail); tracks["pectoral"]["rot"] = _r(pec); tracks["pelvic"]["rot"] = _r(pel); tracks["dorsal"]["rot"] = _r(dor)
    tracks["anal"]["rot"] = _r(-dor)
    return _result("swim", "A fish swimming", dur, "semi-implicit Euler (driven damped oscillator)",
                   "Each sweep of the tail pushes the water back, so the fish is pushed forward. The side fins flap to steer and balance.",
                   tracks, [{"id": "tail", "label": "Tail angle", "unit": "rad", "values": _r(tail)}])


def sim_walk(p):
    """Ant: tripod gait. Group 0 and group 1 legs swing in opposite phase; a leg lifts while it swings forward."""
    dur = float(p.get("duration", 8.0)); f = float(p.get("step_hz", 1.6))
    n, t = _frames(dur)
    tracks = {}
    for pid in ("head", "eyes", "jaws", "antennae", "thorax", "petiole", "abdomen"):
        tracks[pid] = {"pos": [[0.0, y, 0.0] for y in _r(0.025 * np.sin(TAU * f * 2 * t))]}
    swing = {}
    for g, ph in ((0, 0.0), (1, math.pi)):
        x, v = _oscillator(f, 0.38, ph, dur)
        swing[g] = (x, np.maximum(0.0, v) / (0.38 * TAU * f) * 0.14)       # lift only while the leg moves forward
    body_bob = tracks["thorax"]["pos"]
    for gait in ("front", "mid", "hind"):
        for side in ("left", "right"):
            g = 0 if (gait in ("front", "hind")) == (side == "left") else 1
            sgn = 1.0 if side == "left" else -1.0
            x, lift = swing[g]
            mid_k = {"front": 1.0, "mid": 0.4, "hind": -1.0}[gait]
            tracks[f"leg_{gait}_{side}"] = {"rot": _r(x * sgn * (0.6 + 0.4 * abs(mid_k))), "pos": [[0.0, h + b[1], 0.0] for h, b in zip(_r(lift), body_bob)]}
    aw, _ = _oscillator(f * 2.3, 0.35, 0.0, dur)
    tracks["antennae"]["rot"] = _r(aw)
    hw, _ = _oscillator(f, 0.05, 1.0, dur)
    for pid in ("head", "eyes", "jaws"):
        tracks[pid]["rot"] = _r(hw)
    return _result("walk", "An ant walking", dur, "semi-implicit Euler (oscillating legs)",
                   "Tripod gait: three legs touch the ground (front-left, middle-right, hind-left) while the other three step forward. This keeps the ant steady.",
                   tracks, [{"id": "step", "label": "Leg swing", "unit": "rad", "values": _r(swing[0][0])}])


def sim_cpu_run(p):
    """CPU: fan speed, spin angle and die temperature solved together with RK45; data packets travel along the bus."""
    dur = float(p.get("duration", 10.0))
    n, t = _frames(dur)
    w_target, alpha = 40.0, 0.9                                     # rad/s (visual speed) and spin-up rate
    Ta, C = 30.0, 6.0

    def load(tt):                                                   # CPU work: busy, idle, busy
        return 55.0 if (tt < 4.5 or tt > 7.5) else 12.0

    def f(tt, y):
        w, th, T = y
        return [alpha * (w_target * (0.25 + 0.75 * min(1.0, max(0.0, (T - 32) / 40))) - w), w, (load(tt) - (0.8 + 0.06 * w) * (T - Ta)) / C]

    # integrate each load phase separately (the load switches abruptly, RK45 should not step across the jump)
    ys = [np.array([0.0, 0.0, Ta])]
    for i in range(1, n):
        seg = rk45(f, ys[-1], [t[i - 1], t[i]], rtol=1e-7, atol=1e-9, max_step=0.05)
        ys.append(seg[-1])
    ys = np.array(ys)
    path = np.array([(-2.05, 0.38, -0.1), (-1.5, 0.3, 0.1), (-0.9, 0.3, 0.1), (-0.5, 0.5, 0.02), (0.0, 0.5, 0.0)])
    seglen = np.linalg.norm(np.diff(path, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seglen)]); total = cum[-1]
    tracks = {"fan": {"rot": _r(ys[:, 1] % TAU)}}
    arrivals = np.zeros(n)
    for k in range(3):
        s = 0.0; pos = []
        for i in range(n):
            tt = t[i]
            if i:
                s += 0.55 * (0.5 + 0.5 * (1 if load(tt) > 30 else 0.3)) * (1 / FPS) * total / 1.0
            u = ((s / total) + k / 3.0) % 1.0 * total
            j = min(np.searchsorted(cum, u, side="right") - 1, len(seglen) - 1)
            q = path[j] + (path[j + 1] - path[j]) * ((u - cum[j]) / max(seglen[j], 1e-9))
            pos.append(q)
            if u > total * 0.93:
                arrivals[i] = max(arrivals[i], 1.0)
        tracks[f"packet_{k}"] = {"pos": _r(pos), "glow": _r(np.full(n, 0.9))}
    tracks["die"] = {"glow": _r(np.clip(0.05 + (ys[:, 2] - Ta) / 80 + 0.2 * arrivals, 0, 1))}
    return _result("cpu_run", "A computer at work", dur, "RK45 (fan + temperature ODEs) and kinematic data packets",
                   "When the CPU works hard it gets hot, so the fan speeds up. When the work stops, the temperature falls and the fan slows down.",
                   tracks, [{"id": "temp", "label": "CPU temperature", "unit": "°C", "values": _r(ys[:, 2], 2)},
                            {"id": "fan", "label": "Fan speed", "unit": "rad/s", "values": _r(ys[:, 0], 2)}])


def sim_heartbeat(p):
    """Heart: FitzHugh-Nagumo excitable cell model (RK45) drives contraction. Time is scaled so one beat takes 60/bpm seconds.
    Atria contract slightly BEFORE the ventricles (the delay is the real pacing order)."""
    bpm = float(p.get("bpm", 72)); dur = float(p.get("duration", 8.0))
    a, b, eps, I = 0.7, 0.8, 0.08, 0.5
    fn = lambda tau, y: [y[0] - y[0] ** 3 / 3 - y[1] + I, eps * (y[0] + a - b * y[1])]
    long_t = np.arange(0, 700, 0.05)
    L = rk45(fn, [-1.0, -0.5], long_t, rtol=1e-9, atol=1e-11, max_step=0.05)
    v = L[:, 0]
    up = [i for i in range(len(v) - 1) if long_t[i] > 250 and v[i] < 0.0 <= v[i + 1]]
    T_model = float(np.mean(np.diff(long_t[up])))
    tau0 = float(long_t[up[0]])
    period = 60.0 / bpm; k = T_model / period; delay = 0.14
    n, t = _frames(dur)
    tau = tau0 + (np.arange(n) * 1.0 / FPS + delay) * k
    full = rk45(fn, L[up[0]], np.concatenate([[tau0], tau[1:]]) if False else tau0 + (np.arange(n) / FPS + delay) * k, rtol=1e-9, atol=1e-11, max_step=0.05)
    vv = full[:, 0]
    lo, hi = float(v[long_t > 250].min()), float(v[long_t > 250].max())
    act = np.clip((vv - lo) / (hi - lo), 0, 1)                       # 0 resting .. 1 fully active
    # ventricle follows the atrium with the delay: shift by `delay` seconds
    sh = int(round(delay * FPS))
    vent = np.concatenate([np.full(sh, act[0]), act[:-sh]]) if sh else act
    tracks = {}
    for pid, kind in (("rv", "ventricle"), ("lv", "ventricle"), ("coronary", "ventricle")):
        tracks[pid] = {"scale": _r(1 - 0.11 * vent)}
    for pid in ("ra", "la"):
        tracks[pid] = {"scale": _r(1 - 0.14 * act)}
    pulse = np.concatenate([np.full(sh * 2, vent[0]), vent[:-sh * 2]]) if sh else vent
    for pid in ("aorta", "pulmonary"):
        tracks[pid] = {"scale": [[1 + 0.05 * q, 1 + 0.05 * q, 1 + 0.05 * q] for q in _r(pulse)]}
    return _result("heartbeat", "The heart beating", dur, "RK45 (FitzHugh-Nagumo cell model, time-scaled)",
                   f"About {bpm:.0f} beats a minute. First the atria squeeze and fill the ventricles, then the ventricles squeeze and push blood out. The graph is a simplified electrical signal, not a real ECG.",
                   tracks, [{"id": "vent", "label": "Ventricle squeeze", "unit": "%", "values": _r(vent * 100, 1)},
                            {"id": "atrium", "label": "Atrium squeeze", "unit": "%", "values": _r(act * 100, 1)}], extra={"bpm": bpm})


def sim_pendulum(p):
    dur = float(p.get("duration", 10.0)); th0 = float(p.get("angle", 0.9)); L = 2.4; g = 9.81
    dt = 1 / 960; steps = int(round(dur / dt)); every = int(round(1 / dt / FPS))
    xs, vs = semi_implicit_euler(lambda x, v, t: -g / L * np.sin(x), [th0], [0.0], dt, steps, every)
    th = np.array(xs)[:, 0]; om = np.array(vs)[:, 0]
    n, t = _frames(dur)
    th, om = th[:n], om[:n]
    ke = 0.5 * (L * om) ** 2; pe = g * L * (1 - np.cos(th)); E = ke + pe
    pivot = np.array([0, 3.55, 0.0])
    bob = np.stack([pivot[0] + L * np.sin(th), pivot[1] - L * np.cos(th), np.zeros(n)], 1)
    tracks = {"rod": {"rot": _r(th)}, "bob": {"rot": _r(th)}}
    period = 2 * math.pi * math.sqrt(L / g)
    return _result("pendulum", "A swinging pendulum", dur, "semi-implicit Euler",
                   f"One swing takes about {period:.1f} s for this length. It is fastest at the bottom (kinetic energy highest) and stops for a moment at each end (potential energy highest).",
                   tracks, [{"id": "ke", "label": "Kinetic energy", "unit": "J/kg", "values": _r(ke, 3)}, {"id": "pe", "label": "Potential energy", "unit": "J/kg", "values": _r(pe, 3)},
                            {"id": "e", "label": "Total energy", "unit": "J/kg", "values": _r(E, 3)}],
                   paths=[{"id": "bob", "color": "#ffb4a2", "points": _r(bob)}])


def sim_spring(p):
    dur = float(p.get("duration", 10.0)); k, m, d0, drag = 14.0, 1.0, float(p.get("pull", 0.7)), float(p.get("drag", 0.08)); L = 2.2
    dt = 1 / 960; steps = int(round(dur / dt)); every = int(round(1 / dt / FPS))
    xs, vs = leapfrog(lambda x: -k / m * x, [d0], [0.0], dt, steps, every, drag=drag)
    d = np.array(xs)[:, 0]; v = np.array(vs)[:, 0]
    n, t = _frames(dur); d, v = d[:n], v[:n]
    ke = 0.5 * m * v ** 2; pe = 0.5 * k * d ** 2
    tracks = {"spring": {"scale": [[1.0, 1.0 + q / L, 1.0] for q in _r(d)]}, "mass": {"pos": [[0.0, -q, 0.0] for q in _r(d)]}}
    return _result("spring", "A spring and a mass", dur, "leapfrog (kick-drift-kick) with light damping",
                   f"The mass moves up and down with a steady rhythm (one bounce takes {TAU / math.sqrt(k / m):.1f} s). Energy swaps between movement and the stretch of the spring; air drag slowly takes a little away.",
                   tracks, [{"id": "d", "label": "Stretch", "unit": "m", "values": _r(d, 3)}, {"id": "ke", "label": "Kinetic energy", "unit": "J", "values": _r(ke, 3)},
                            {"id": "pe", "label": "Spring energy", "unit": "J", "values": _r(pe, 3)}])


def sim_orbit(p):
    """Velocity Verlet for Earth, Mars and the Moon around a fixed Sun (GM = 1). Energy error is shown to prove the integrator is steady."""
    dur = float(p.get("duration", 24.0)); GM = 1.0; gE = 0.03; gMars = 0.004
    r_e, r_m, r_moon = 2.2, 3.4, 0.2
    ve = math.sqrt(GM / r_e); vm = math.sqrt(GM / r_m); vmoon = math.sqrt(gE / r_moon)
    x0 = np.array([[r_e, 0.0], [r_m, 0.0], [r_e + r_moon, 0.0]])
    v0 = np.array([[0.0, ve], [0.0, vm], [0.0, ve + vmoon]])

    def acc(x):
        a = np.zeros_like(x)
        for i in range(3):
            r = x[i]; a[i] -= GM * r / (np.linalg.norm(r) ** 3)
        d = x[2] - x[0]; a[2] -= gE * d / (np.linalg.norm(d) ** 3)        # the Moon feels Earth's pull as well as the Sun's
        return a
    every = 16; dt = 1.0 / (FPS * every)                          # 16 steps per frame: frames line up exactly with the time step
    steps = int(round(dur / dt))
    xs, vs = velocity_verlet(acc, x0, v0, dt, steps, every)
    X = np.array(xs); Vv = np.array(vs)
    n, t = _frames(dur); X, Vv = X[:n], Vv[:n]
    def kepler_energy(x, v, i):                         # specific energy of a planet in the Sun's field: constant for the true motion
        return 0.5 * np.dot(v[i], v[i]) - GM / np.linalg.norm(x[i])
    E = np.array([kepler_energy(X[i], Vv[i], 0) for i in range(n)]); drift = (E - E[0]) / abs(E[0])
    cy = 0.9
    tracks = {}
    for idx, pid in enumerate(("earth", "mars", "moon")):
        tracks[pid] = {"pos": [[x, cy, z] for x, z in _r(X[:, idx, :])]}
    paths = [{"id": "earth", "color": "#7fb6ff", "points": tracks["earth"]["pos"]}, {"id": "moon", "color": "#e5e7eb", "points": tracks["moon"]["pos"]}]
    return _result("orbit", "Planets in orbit", dur, "velocity Verlet",
                   "Gravity pulls each planet toward the Sun, but its sideways speed keeps it from falling in, so it goes round and round. The Moon does the same around the Earth.",
                   tracks, [{"id": "drift", "label": "Earth orbit energy error (tiny = good)", "unit": "%", "values": _r(drift * 100, 5)}], paths=paths)


def sim_rc(p):
    """Capacitor charging through a resistor (RK45), then discharging. Bulb brightness follows the current."""
    dur = float(p.get("duration", 10.0)); Vs, R, C = 5.0, 1.0, 1.0
    n, t = _frames(dur); sw = dur / 2
    ch = [i for i in range(n) if t[i] <= sw]; dc = [i for i in range(n) if t[i] >= sw]
    a = rk45(lambda tt, y: [(Vs - y[0]) / (R * C)], [0.0], t[ch])[:, 0]
    b = rk45(lambda tt, y: [-y[0] / (R * C)], [a[-1]], t[dc])[:, 0]
    V = np.concatenate([a, b[1:]]) if len(dc) and ch[-1] == dc[0] else np.concatenate([a, b])
    V = V[:n]
    I = np.concatenate([(Vs - a) / R, -(b[1:]) / R])[:n] if ch[-1] == dc[0] else np.concatenate([(Vs - a) / R, -b / R])[:n]
    tracks = {"charge": {"scale": [[1.0, max(0.02, q / Vs), 1.0] for q in _r(V)]}, "bulb": {"glow": _r(np.clip(np.abs(I) / (Vs / R), 0, 1))}}
    return _result("rc", "Charging and discharging", dur, "RK45",
                   "First the battery charges the capacitor: the current starts big and gets smaller as the capacitor fills, so the bulb fades. Then the battery is removed and the capacitor discharges through the bulb.",
                   tracks, [{"id": "v", "label": "Capacitor voltage", "unit": "V", "values": _r(V, 3)}, {"id": "i", "label": "Current", "unit": "A", "values": _r(I, 3)}])


def sim_collide(p):
    from . import physics
    dur = float(p.get("duration", 8.0)); e = float(p.get("restitution", 0.9))
    frames, engine = physics.simulate(dur, FPS, e, prefer_bullet=p.get("engine", "auto") != "builtin")
    n, t = _frames(dur)
    tracks = {k: {"pos": v[:n]} for k, v in frames.items()}
    speed = [float(sum(math.hypot(frames[k][i][0] - frames[k][max(i - 1, 0)][0], frames[k][i][1] - frames[k][max(i - 1, 0)][1]) * FPS for k in frames)) for i in range(n)]
    return _result("collide", "Colliding balls", dur, engine, "When balls collide they push on each other and share their momentum. Each bounce loses a little energy, so the balls slowly settle.",
                   tracks, [{"id": "speed", "label": "Total speed", "unit": "m/s", "values": _r(speed, 3)}], extra={"engine": engine})


def sim_line_slope(p):
    """Graph of y = mx + c: the gradient m swings between negative and positive (harmonic motion, semi-implicit Euler);
    a point slides along the line so students see x, y and the rule y = mx + c together."""
    dur = float(p.get("duration", 12.0)); c = 1.0
    n, t = _frames(dur)
    dm, _ = _oscillator(1 / 8.0, 1.6, 0.0, dur)                  # m between -0.6 and 2.6 around m0 = 1
    m = 1.0 + dm
    dx, _ = _oscillator(1 / 5.0, 2.6, math.pi / 2, dur)           # x slides between about -2.6 and 2.6
    rot = np.arctan(m) - math.pi / 4
    y = m * dx + c
    marker = [[x, 0.14, -yy] for x, yy in zip(_r(dx), _r(y))]
    tracks = {"line": {"rot": _r(rot)}, "points": {"rot": _r(rot)}, "marker": {"pos": marker}}
    return _result("line_slope", "Gradient of a straight line", dur, "semi-implicit Euler (harmonic motion of m and x)",
                   "The line is y = mx + c with c = 1. When m is bigger the line is steeper, when m is negative it slopes down. The red point (x, y) always stays on the line.",
                   tracks, [{"id": "m", "label": "Gradient m", "unit": "", "values": _r(m, 3)}, {"id": "x", "label": "x", "unit": "", "values": _r(dx, 3)}, {"id": "y", "label": "y = mx + c", "unit": "", "values": _r(y, 3)}])


SIMS = {"swim": sim_swim, "walk": sim_walk, "cpu_run": sim_cpu_run, "heartbeat": sim_heartbeat, "pendulum": sim_pendulum, "spring": sim_spring,
        "orbit": sim_orbit, "rc": sim_rc, "collide": sim_collide, "line_slope": sim_line_slope}
_CACHE = {}


def run(name, params=None):
    """Cached, deterministic. Unknown parameters are ignored; numeric ones are clamped to safe ranges."""
    if name not in SIMS:
        raise KeyError(name)
    params = dict(params or {})
    key = name + json.dumps(params, sort_keys=True)
    if key not in _CACHE:
        if "duration" in params:
            params["duration"] = min(30.0, max(2.0, float(params["duration"])))
        _CACHE[key] = SIMS[name](params)
    return _CACHE[key]
