"""Scripted drivers. Each brain sees both robots (pose, heading, opponent's profile) and returns wheel speeds plus a weapon
or lifter command. Behaviours come from the opponent's declared danger arcs, so a new robot needs no new code:

- every brain picks an attack bearing on the opponent that is furthest from its danger arcs (an undercutter's blade side,
  a spinner's front, a flipper's plate) and orbits outside the danger reach to get there before turning in;
- spinner: spins up first, then faces the target and drives through it (a vertical/horizontal spinner wants a square hit);
- lifter: drives its plate under the opponent and fires only when the opponent's centre of mass is over the plate and
  touching it; it also fires to self-right when upside down;
- pusher (wedges too): picks the arena hazard (open pit, unwalled edge) nearest the opponent, gets onto the far side of
  the opponent from it and drives through, so the shove ends in the pit;
- every brain keeps its own front edge on the platform (a driver does not drive itself into the pit).
After `patience` seconds without reaching a safe bearing, any brain charges anyway (real drivers get impatient too).
"""

from __future__ import annotations

import math

import numpy as np

from ..sim.engine import ARMATURE


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Brain:
    def __init__(self, me, opp, patience=4.0):
        self.me, self.opp, self.patience = me, opp, patience
        self.t_safe = 0.0
        self.state = "approach"
        self.fire_t = None
        self.sent = []  # (time, (left, right)) commands still inside the reaction delay, stick -1..1
        self.model = None  # drive model for the edge guard, built on the first step
        self.z_rest = 0.0

    # ---- geometry helpers ---------------------------------------------
    def _bearing_in_opp(self, sim):
        """Angle of my position seen from the opponent, in the opponent's frame (0 = its forward)."""
        mp, _, _ = sim.frame(self.me)
        op, oh, _ = sim.frame(self.opp)
        d = mp - op
        return wrap(math.atan2(d[1], d[0]) - oh), float(np.linalg.norm(d))

    def _danger(self, sim, bearing, dist):
        for c, half, reach in sim.profiles[self.opp].danger:
            if abs(wrap(bearing - c)) < half and dist < reach + 0.06:
                return True
        return False

    def _safe_bearing(self, sim):
        arcs = sim.profiles[self.opp].danger
        best, score = math.pi, -1
        for k in range(36):
            b = wrap(k * math.pi / 18)
            s = min((abs(wrap(b - c)) - h for c, h, _ in arcs), default=math.pi)
            if s > score:
                best, score = b, s
        return best

    def _steer(self, sim, target_xy, speed=1.0, reverse_ok=False):
        mp, mh, _ = sim.frame(self.me)
        # a real driver with reaction delay T steers where things WILL be: own heading + yaw rate * T, target + its v * T
        T = getattr(sim, "reaction_s", {}).get(self.me, 0.0)
        mh = mh + sim.yaw_rate(self.me) * T
        mp = mp + sim.vel_xy(self.me) * T
        if np.allclose(target_xy, sim.frame(self.opp)[0]):
            target_xy = np.asarray(target_xy) + sim.vel_xy(self.opp) * T
        d = np.asarray(target_xy) - mp
        want = self._way_round(sim, mp, math.atan2(d[1], d[0]), float(np.hypot(d[0], d[1])))
        err = wrap(want - mh)
        vmax = sim.profiles[self.me].drive_max
        if reverse_ok and abs(err) > 2.2:  # backing in is quicker than turning round
            err = wrap(err + math.pi)
            speed = -speed
        # gain sized against the delay: a rate plant behind T seconds of delay is stable only for kp < ~1/(K T); K = largest spin rate seen
        self._khat = min(25.0, max(6.0, getattr(self, "_khat", 10.0) * 0.9995, abs(sim.yaw_rate(self.me))))
        kp = max(0.15, min(1.5, 0.8 / (self._khat * (T + 0.08))))
        turn = max(-1.0, min(1.0, kp * err))
        fwd = speed * max(0.0, math.cos(err)) ** 2
        if self._inverted(sim):  # upside down the wheels roll the other way (the turn sense stays the same)
            fwd = -fwd
        return vmax * (fwd - turn), vmax * (fwd + turn)

    def _way_round(self, sim, mp, want, dist):
        """The bearing nearest to `want` that does not run into a drop on the way; when the opponent has me with my back to
        a drop (it only has to push), the bearing that gets me out from between them."""
        ar = getattr(sim, "arena", None)
        if ar is None:
            return want
        drops = self._drops(ar, sim.d.time + 0.5)
        x, y = float(mp[0]), float(mp[1])
        here = self._clear(drops, x, y)
        if here > 0.5:
            return want
        need = self._size(sim) + 0.02
        wall = ar.half - 0.5 * need
        op = sim.frame(self.opp)[0]
        back, gap = math.atan2(y - op[1], x - op[0]), math.hypot(x - op[0], y - op[1])

        def run(a, reach):
            """Least clearance along a bearing (from 4 cm out)."""
            c, s = math.cos(a), math.sin(a)
            return min(self._clear(drops, max(-wall, min(wall, x + c * r)) if abs(x) < wall else x + c * r,
                                   max(-wall, min(wall, y + s * r)) if abs(y) < wall else y + s * r)
                       for r in np.arange(0.04, max(reach, 0.05), 0.04))

        bearings = [k * math.pi / 12 for k in range(24)]
        if gap < 0.35 and min(self._clear(drops, x + math.cos(back) * r, y + math.sin(back) * r) for r in (0.05, 0.1, 0.15, 0.2)) < 0:
            def score(a):  # away from the drop, not through the opponent, not further along its push
                rel = wrap(a - back)
                return min(run(a, 0.25), here) + self._clear(drops, x + 0.2 * math.cos(a), y + 0.2 * math.sin(a)) \
                    - 0.25 * max(0.0, -math.cos(rel) - 0.5) - 0.25 * max(0.0, math.cos(rel))
            return max(bearings, key=score)
        reach = min(dist - 0.04, 0.35)
        floor = min(need, here - 0.005)
        if reach < 0.05 or run(want, reach) >= floor:
            return want
        ok = [a for a in bearings if run(a, reach) >= floor]
        return min(ok, key=lambda a: abs(wrap(a - want))) if ok else want

    def _size(self, sim):
        lo, hi = sim.robots[self.me].bounds()
        return 0.5 * float(max(hi[0] - lo[0], hi[1] - lo[1]))

    def _inverted(self, sim):
        return sim.frame(self.me)[2][2, 2] < 0

    def _orbit_point(self, sim, bearing, dist, safe):
        op, oh, _ = sim.frame(self.opp)
        r = max(0.14, sim.profiles[self.opp].danger[0][2] + 0.08) if sim.profiles[self.opp].danger else 0.14
        step = math.copysign(min(abs(wrap(safe - bearing)), 0.9), wrap(safe - bearing))
        a = oh + bearing + step
        return op + r * np.array([math.cos(a), math.sin(a)])

    def _touching(self, sim):
        return any((a.startswith(self.me + "/") and b.startswith(self.opp + "/")) or
                   (a.startswith(self.opp + "/") and b.startswith(self.me + "/")) for a, b, _ in sim.contacts())

    # ---- policy ---------------------------------------------------------
    def act(self, sim, t, dt):
        """What the brain wants (`plan`), with the wheel command passed through the edge guard: nothing drives unguarded."""
        out = self.plan(sim, t, dt)
        out["drive"] = self._edge_guard(sim, t, out["drive"])
        return out

    def plan(self, sim, t, dt):
        bearing, dist = self._bearing_in_opp(sim)
        safe = self._safe_bearing(sim)
        op, _, _ = sim.frame(self.opp)
        off = abs(wrap(bearing - safe))
        if self.state == "approach":
            self.t_safe += dt
            if off < 0.6 or self.t_safe > self.patience or not self._danger(sim, bearing, dist) and dist < 0.12:
                self.state = "attack"
        elif self.state == "attack":
            if dist > 0.3 and not self._touching(sim):
                self.state, self.t_safe = "approach", 0.0
        if self.state == "approach" and dist < 0.5:
            return {"drive": self._steer(sim, self._orbit_point(sim, bearing, dist, safe), 1.0)}
        return {"drive": self._steer(sim, op, 1.0)}

    # ---- edge guard -----------------------------------------------------
    # Model the guard predicts with: a rigid body on a left and a right tyre, each pushing with Coulomb friction along its slip.
    # Full stick spins the tyres far past the ground speed, so a robot goes on accelerating until its motors have turned them
    # round; that and the reaction delay are what carry it over an edge. GRIP and DRAG (m/s^2: tyres, and the chassis sliding on
    # the floor) are fitted to fight traces: over 0.24 s the median position error is 17 mm. STEP is the model's time step (s).
    GRIP, DRAG, SLIP, STEP = 7.0, 1.0, 0.15, 0.008
    STOP_GRIP = 5.0  # what the guard counts on for the final stop: worn or lifted tyres, a robot sliding on its back

    def _plant(self, sim):
        """Half track, tyres' distance ahead of the centre of mass, turning inertia / mass, rim acceleration at full stick
        without load, top rim speed, rim-referred wheel mass / robot mass, and the wheel joints: from the CAD and motor data."""
        model, prof = sim.robots[self.me], sim.profiles[self.me]
        fwd = np.array([*prof.forward, 0.0])
        lat = np.cross([0.0, 0.0, 1.0], fwd)
        com = sum(g.mass * g.com for g in model.groups) / model.mass
        lo, hi = model.bounds()
        rows, joints, m_rim = [], [], 0.0
        pl = sim.plant.get(self.me)
        for g in model.wheels:
            v = np.concatenate([p.verts for p in g.parts]) - g.pivot
            r = max(0.004, float(np.linalg.norm(v - np.outer(v @ g.axis, g.axis), axis=1).max()))
            mr = (ARMATURE + float(g.axis @ g.inertia @ g.axis)) / r ** 2
            if pl:
                mot = pl["motors"][g.name]
                force, top = mot.ke * min(mot.i_max, 8.0 / mot.r20) / r, 8.0 / mot.ke * r
            else:
                force, top = prof.drive_torque / r, prof.drive_max * r
            side = float(g.com @ lat)
            rows.append((abs(side - float(com @ lat)), float((g.com - com) @ fwd), force / mr, top))
            m_rim += mr
            sgn = 1.0 if np.cross(g.axis, [0.0, 0.0, 1.0]) @ fwd > 0 else -1.0
            joints.append((0 if side > 0 else 1, sgn * r, int(sim.m.joint(f"{self.me}/{g.name}_hinge").dofadr[0])))
        if not rows:
            return None
        b, ahead, acc, top = (float(v) for v in np.mean(rows, axis=0))
        k2 = float((hi[0] - lo[0]) ** 2 + (hi[1] - lo[1]) ** 2) / 12
        return max(b, 0.02), ahead, k2, acc, max(top, 0.1), max(m_rim / model.mass, 0.2), joints

    @staticmethod
    def _drops(ar, t):
        """Rectangles (x0, x1, y0, y1) a robot falls into: open pits, and outside the arena where the wall has a gap."""
        out = [(cx - hx, cx + hx, cy - hy, cy + hy) for cx, cy, hx, hy, _ in ar.open_pits(t)]
        h, far = ar.half, ar.half + 1.0
        for e, spans in ar.gaps.items():
            for a0, a1 in spans:
                out.append({"n": (a0, a1, h, far), "s": (a0, a1, -far, -h), "e": (h, far, a0, a1), "w": (-far, -h, a0, a1)}[e])
        return out

    @staticmethod
    def _clear(drops, x, y):
        """Distance from a point to the nearest drop (negative inside one)."""
        best = 9.0
        for x0, x1, y0, y1 in drops:
            dx, dy = max(x0 - x, x - x1), max(y0 - y, y - y1)
            best = min(best, math.hypot(dx, dy) if dx > 0 and dy > 0 else max(dx, dy))
        return best

    def _roll(self, s, left, right, lim, grip=GRIP):
        """One model step. s = [x, y, heading, vx, vy, yaw rate, left rim speed, right rim speed, air time left]; left / right:
        stick -1..1, positive along the heading."""
        x, y, h, vx, vy, w, ul, ur, air = s
        half, ahead, k2, acc, top, rim, _ = self.model
        dt = self.STEP
        c, si = math.cos(h), math.sin(h)
        vf, vl = vx * c + vy * si, vy * c - vx * si + w * ahead
        ax = al = aw = 0.0
        rims = []
        for u, stick, arm in ((ul, left, -half), (ur, right, half)):
            ground = vf + w * arm
            push = 0.0
            if air <= 0:
                slip = u - ground
                push = 0.5 * grip / max(math.hypot(slip, vl), self.SLIP)  # per m/s of slip
                ax += push * slip
                al -= push * vl
                aw += push * slip * arm
            k = 2 * push / rim
            rims.append((u + dt * (acc * (max(-1.0, min(1.0, stick)) - u / top) + k * ground)) / (1 + dt * k))  # implicit: stiff
        if air > 0:
            air -= dt  # thrown: no grip until it lands
        else:
            w += (aw + al * ahead) / k2 * dt
            vx, vy = vx + (ax * c - al * si) * dt, vy + (ax * si + al * c) * dt
            keep = max(0.0, 1.0 - self.DRAG * dt / max(math.hypot(vx, vy), 1e-6))
            vx, vy = vx * keep, vy * keep
        x, y, h = x + vx * dt, y + vy * dt, h + w * dt
        b, gaps = lim
        if abs(x) > b and not any(a0 < y < a1 for a0, a1 in gaps.get("e" if x > 0 else "w", ())):  # walls stop it, gaps do not
            x, vx = math.copysign(b, x), 0.0
        if abs(y) > b and not any(a0 < x < a1 for a0, a1 in gaps.get("n" if y > 0 else "s", ())):
            y, vy = math.copysign(b, y), 0.0
        return [x, y, h, vx, vy, w, rims[0], rims[1], air]

    def _edge_guard(self, sim, t, cmd):
        """Keep the robot off the drops. The driver knows which commands are still on their way (reaction delay), so the guard
        first rolls the robot forward through those, then tries the wanted command followed by a full stop. If that comes too
        close to a drop it takes the first gentler option that stays clear, or the one that ends furthest from the drop."""
        ar = getattr(sim, "arena", None)
        if ar is None:
            return cmd
        if self.model is None:
            self.model = self._plant(sim) or ()
            self.z_rest = float(sim.com(self.me)[2])
        if not self.model:
            return cmd
        vmax = sim.profiles[self.me].drive_max
        T = getattr(sim, "reaction_s", {}).get(self.me, 0.15)
        self.sent = [c for c in self.sent if c[0] > t - T - 0.004]
        # stick positions that would drive the robot along its heading; upside down each wheel pushes the other way, on the other side
        view = (lambda c: (-c[1], -c[0])) if self._inverted(sim) else (lambda c: c)  # its own inverse
        out = view(self._guarded(sim, ar, t, T, view, view((cmd[0] / vmax, cmd[1] / vmax))))
        self.sent.append((t, out))
        return vmax * out[0], vmax * out[1]

    def _guarded(self, sim, ar, t, T, view, want):
        size = self._size(sim)
        (x, y, z), v = (tuple(map(float, q)) for q in (sim.com(self.me), sim.vel(self.me)))
        drops = self._drops(ar, t + 0.5)
        need = size + 0.03
        top = math.hypot(v[0], v[1]) + self.GRIP * (T + 0.1)
        if not drops or self._clear(drops, x, y) - need > top * (T + 0.1) + top ** 2 / (2 * self.STOP_GRIP):
            return want  # nothing within reach
        hgt = max(0.0, z - self.z_rest - 0.02)
        air = (v[2] + math.sqrt(v[2] ** 2 + 2 * 9.81 * hgt)) / 9.81 if hgt > 0 else 0.0
        rims = [[], []]
        for side, r, dof in self.model[6]:
            rims[side].append(r * float(sim.d.qvel[dof]))
        rims = view(tuple(sum(q) / len(q) if q else 0.0 for q in rims))
        lim = (ar.half - 0.8 * size, ar.gaps)
        s = [x, y, sim.frame(self.me)[1], v[0], v[1], sim.yaw_rate(self.me), *rims, air]
        q, k = self.sent, 0
        for i in range(int(round(T / self.STEP))):  # commands already on their way
            while k + 1 < len(q) and q[k + 1][0] <= t - T + i * self.STEP:
                k += 1
            s = self._roll(s, *(view(q[k][1]) if q else (0.0, 0.0)), lim)
        fwd, turn = (want[0] + want[1]) / 2, (want[1] - want[0]) / 2
        best, pick = -99.0, (0.0, 0.0)
        for f, tn in ((fwd, turn), (0.4 * fwd, turn), (0.0, turn), (-1.0, 0.0), (1.0, 0.0), (-0.4, turn), (0.4, turn)):
            r, low = s, self._clear(drops, s[0], s[1])
            for i in range(60):
                if low < 0:  # gone; the later and the slower it goes over, the better the chance the model was too gloomy
                    low = -1.0 + 0.01 * i - 0.2 * math.hypot(r[3], r[4])
                    break
                if i < 5:
                    r = self._roll(r, f - tn, f + tn, lim)
                else:  # then stop as hard as it can
                    if math.hypot(r[3], r[4]) < 0.15:
                        break
                    brake = max(-1.0, min(1.0, -4.0 * (r[3] * math.cos(r[2]) + r[4] * math.sin(r[2]))))
                    r = self._roll(r, brake, brake, lim, self.STOP_GRIP)
                low = min(low, self._clear(drops, r[0], r[1]))
            if low >= need:
                return f - tn, f + tn
            score = low + (0.5 * self._clear(drops, r[0], r[1]) if low >= 0 else 0.0)
            if score > best:  # already too close: least bad way out
                best, pick = score, (f - tn, f + tn)
        return pick


class SpinnerBrain(Brain):
    def plan(self, sim, t, dt):
        out = super().plan(sim, t, dt)
        prof = sim.profiles[self.me]
        out["weapon"] = prof.weapon_omega
        if t < 0.6:  # spin up before engaging
            out["drive"] = (0.0, 0.0)
        if self.state == "attack":
            # drive THROUGH the opponent (forks/wedge get under it, the weapon follows); only back off to re-spin when
            # the weapon has really been stopped and we are not in contact
            w = abs(sim.weapon_omega(self.me))
            if w < 0.25 * abs(prof.weapon_omega) and not self._touching(sim):
                out["drive"] = tuple(-0.6 * v for v in self._steer(sim, sim.frame(self.opp)[0], 1.0))
        return out


class LifterBrain(Brain):
    def plan(self, sim, t, dt):
        out = super().plan(sim, t, dt)
        lf = sim.profiles[self.me].lifter
        if lf is None:  # servo lead cut: no flipper any more
            return out
        mp, mh, R = sim.frame(self.me)
        cmd = lf["down_rad"]
        inverted = R[2, 2] < -0.3
        if inverted:  # self-right
            cmd = lf["up_rad"]
        elif self.fire_t is not None and t - self.fire_t < 0.35:
            cmd = lf["up_rad"]
        elif self._over_plate(sim) and (self.fire_t is None or t - self.fire_t > 0.8):
            self.fire_t = t
            sim.events.append((t, "fire", self.me, lf["group"], 0))
            cmd = lf["up_rad"]
        out["lift"] = cmd
        return out

    def _over_plate(self, sim):
        op = sim.com(self.opp)
        mp, mh, R = sim.frame(self.me)
        rel = op[:2] - mp
        fwd = np.array([math.cos(mh), math.sin(mh)])
        along = float(rel @ fwd)
        side = abs(float(rel[0] * -fwd[1] + rel[1] * fwd[0]))
        touching = any(self.me + "/" in a and self.opp + "/" in b or self.opp + "/" in a and self.me + "/" in b
                       for a, b, _ in sim.contacts())
        return touching and 0.02 < along < 0.11 and side < 0.04


class PusherBrain(Brain):
    """Shove the opponent into the nearest pit / off the nearest open edge."""

    def plan(self, sim, t, dt):
        ar = getattr(sim, "arena", None)
        pts = ar.hazards(t) if ar is not None else []
        if not pts:
            return super().plan(sim, t, dt)
        op = sim.frame(self.opp)[0]
        mp = sim.frame(self.me)[0]
        hz = min(pts, key=lambda p: float(np.linalg.norm(p - op)))
        u = (hz - op) / (np.linalg.norm(hz - op) or 1.0)  # push direction
        to = op - mp
        dist = float(np.linalg.norm(to))
        cosang = float(to @ u) / (dist or 1.0)
        bearing, _ = self._bearing_in_opp(sim)
        if self._touching(sim) and cosang > 0.5 or cosang > 0.85:
            l, r = self._steer(sim, op, 1.0)  # lined up: drive through it towards the hazard
        else:
            # get behind it (side away from the hazard), going round it outside its danger reach
            back = op - 0.16 * u
            side = np.array([-u[1], u[0]])
            if float((mp - op) @ u) > -0.05:  # on the hazard side: swing wide round the opponent
                back = op + 0.18 * side * (1 if float((mp - op) @ side) >= 0 else -1) - 0.05 * u
            if self._danger(sim, bearing, dist) and dist < 0.2:
                back = mp + 0.1 * (mp - op) / (dist or 1.0) + 0.1 * side
            l, r = self._steer(sim, back, 1.0, reverse_ok=True)
        return {"drive": (l, r)}


BRAINS = {"spinner": SpinnerBrain, "lifter": LifterBrain, "pusher": PusherBrain, "flanker": Brain}


def make(strategy, me, opp):
    return BRAINS.get(strategy, Brain)(me, opp)
