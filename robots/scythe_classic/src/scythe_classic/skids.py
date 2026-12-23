"""Two low-friction skids: the front support for each way up. UNTESTED.

2WD with the wheels behind the sweep and the weapon motor ahead of the axle puts the CoM ahead of the wheels, so the
front needs a third contact. Nothing fixed may cross the bar plane inside the sweep, so:
  foot  - turned POM cap on the M5 shaft end under the bar, on the axis (it spins with the bar; at r = FOOT_R the
          rubbing torque is tiny). Upright front contact; sets BAR_Z0 exactly (floor -> foot -> bar underside).
  dome  - turned POM button screwed to the top panel over the weapon axis. Inverted front contact; keeps the
          (now overhead) bar plane BAR_Z0 + ... clear of the floor and the top panel off it.
Adversarial intent: both are on the axis, so a hit cannot lever them off; a lost foot drops the bar onto the floor
(risk listed in BRIEF.md) - the foot is captured by the shaft nut, not glued.
"""
import build123d as bd

from . import params as P

DOME_H = P.MIN_GROUND_CLR + P.SKID_H   # mm proud of the top panel


def _z_cyl(r, h):
    return bd.Cylinder(r, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


ARM_CLR_FLOOR = 0.5    # mm: arm underside above the floor: within 0.6 mm it counts as a floor contact (arch.com_support), like a skid
ARM_CLR_BAR = 1.1      # mm: arm top under the bar underside (kin.rub_gap wants 1.0 mm for a weapon)
ARM_W = 10.0           # mm strip width = puck diameter; bar-bolt driver path (x 5.65 .. 9.35 at PCD 15) stays clear
ARM_RISER_Y = (-58.0, -46.0)   # mm: behind the bar sweep (rearmost sweep y = axis - r = -42.5); sits on the pod floor underside
BEARING_OD_R = 4.0     # mm MR85 outer radius (bearing seat in the puck)
BEARING_W = 2.5        # mm MR85 width
SHAFT_R = P.SHAFT_D / 2
ARM_FILLET_R = 1.6     # mm concave strip-to-riser corner: printed parts need >= 1 mm inside radius
GEOM_TOL = 1e-3        # mm edge-selection tolerance
PILOT_R = 0.85         # mm M2 thread-forming pilot radius (1.7 drill, as tub.PILOT_R)
PILOT_OVERRUN = 0.1    # mm the pilot runs past the riser top so the cut is clean


ARM_W_BODY = 24.0      # mm: width of the stiff part of the strip (the arch.fork_stiffness check bends it sideways: I = t w^3 / 12)
ARM_NECK_Y = (5.5, 11.5)   # mm from the axis line: where the strip narrows to the puck width (the bar-bolt driver path)
ARM_SCREWS = ((0.0, -56.0), (0.0, -52.0), (0.0, -48.0))   # mm xy: the four riser screws (M2)
ARM_SCREW_L = 8.0      # mm M2x8 arm screws (make_spec fasteners)
RISER_W = 16.0         # mm riser width (two M2 screws 10 mm apart)


def foot():
    """Skid arm (kind structure, FDM PA-CF, world frame): a 2.8 mm strip along the centre line from the pod floor underside
    (a riser behind the bar sweep) forward UNDER the whole sweep disc to a round puck on the weapon axis. The bar passes over it
    with a 1.1 mm gap; the puck's bore holds the MR85 bearing whose inner race rides the 5 mm weapon shaft. This is the only
    way a static part can reach the axis below the bar: it comes in under the sweep, not through it. The body is 28 mm wide
    because a hit loads it sideways (stiffness goes with width cubed) and narrows to the puck so the bar-bolt driver path
    (x 5.65 .. 9.35 beside the axis) stays clear."""
    z0, z1 = ARM_CLR_FLOOR, P.BAR_Z0 - ARM_CLR_BAR
    y0, y1 = ARM_RISER_Y[0], P.WPN_AXIS_Y
    hw, hn = ARM_W_BODY / 2, ARM_W / 2
    ya, yb = P.WPN_AXIS_Y - ARM_NECK_Y[1], P.WPN_AXIS_Y - ARM_NECK_Y[0]
    pts = [(-hw, y0), (hw, y0), (hw, ya), (hn, yb), (hn, y1), (-hn, y1), (-hn, yb), (-hw, ya)]
    strip = bd.Pos(0, 0, z0) * bd.extrude(bd.Polygon(*pts, align=None), z1 - z0)
    puck = bd.Pos(0, P.WPN_AXIS_Y, z0) * _z_cyl(ARM_W / 2, z1 - z0)
    riser = bd.Pos(0, sum(ARM_RISER_Y) / 2, z0) * bd.Box(RISER_W, ARM_RISER_Y[1] - ARM_RISER_Y[0], P.tub_floor_z() - z0,
                                                       align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    arm = strip + puck + riser
    r_fil = ARM_FILLET_R
    cx = sum(ARM_RISER_Y) / 2
    edges = [e for e in arm.edges() if abs(e.center().Z - z1) < GEOM_TOL and ARM_RISER_Y[0] - GEOM_TOL <= e.center().Y <= ARM_RISER_Y[1] + GEOM_TOL
             and abs(e.center().X) <= RISER_W / 2 + GEOM_TOL and e.length < RISER_W + GEOM_TOL]
    if edges:
        arm = bd.fillet(edges, r_fil)
    bore = bd.Pos(0, P.WPN_AXIS_Y, z0 - 1) * _z_cyl(BEARING_OD_R, z1 - z0 + 2)
    top = P.tub_floor_z()
    depth = ARM_SCREW_L - P.TUB_FLOOR_T + 0.5   # M2x8 through the floor, the rest threads into the riser
    for sx, sy in ARM_SCREWS:   # M2 thread-forming pilots in the riser
        bore += bd.Pos(sx, sy, top - depth) * _z_cyl(PILOT_R, depth + PILOT_OVERRUN)   # 1.7 pilot, as tub.PILOT_R
    return arm - bore


def bearing():
    """World frame: MR85 5 x 8 x 2.5 (robot.catalog.BEARINGS 'mr85'), centred in the arm's puck bore."""
    z0, z1 = ARM_CLR_FLOOR, P.BAR_Z0 - ARM_CLR_BAR
    z = z0 + (z1 - z0 - BEARING_W) / 2
    return bd.Pos(0, P.WPN_AXIS_Y, z) * (_z_cyl(BEARING_OD_R, BEARING_W) - _z_cyl(SHAFT_R, BEARING_W))


MOTOR_STATOR_BELOW = 3.7   # mm: the GR1507 stator body reaches this far below its catalogue origin (probe weapon_motor_stator, z min)


def shaft_top_z():
    """Shaft top: 4 mm into the stator span (the motor's own bearings carry the shaft over that span)."""
    return P.wpn_motor_z() - MOTOR_STATOR_BELOW + 4.0


SHAFT_OUT = 12.0       # mm the motor's shaft stands out of the bell (GR1507 drawing: 12 mm)
THREAD_PITCH = 0.8     # mm M5 coarse pitch
THREAD_ROOT_W = 0.4    # mm width of each turned root groove (a ring stands for the helix)
THREAD_DEPTH = 0.4     # mm groove depth
THREAD_N = 10          # grooves: 10 x 0.8 + 0.4 = 8.4 mm of thread (drawing: 8 mm, +0.5 / -0.2)


def shaft_bottom_z():
    """Shaft tip: SHAFT_OUT below the bell's output face (the hub's top is the bell's bottom)."""
    return P.bar_top_z() + P.HUB_GAP + P.HUB_H - SHAFT_OUT


def shaft():
    """World frame: the 5 mm weapon shaft on the axis, from SHAFT_OUT below the bell, up through the bearing, the bar bore, the hub
    and the bell into the stator bore (the motor's own shaft extended: motor-as-hub on the top side). Its lower 8 mm are threaded
    (modelled as turned root grooves every pitch, so the bar's hub clamps on a real M5 thread)."""
    z0 = shaft_bottom_z()
    rod = bd.Pos(0, P.WPN_AXIS_Y, z0) * _z_cyl(SHAFT_R, shaft_top_z() - z0)
    for k in range(THREAD_N):
        zg = z0 + THREAD_ROOT_W + k * THREAD_PITCH
        rod -= bd.Pos(0, P.WPN_AXIS_Y, zg) * (_z_cyl(SHAFT_R + 0.5, THREAD_ROOT_W) - _z_cyl(SHAFT_R - THREAD_DEPTH, THREAD_ROOT_W))
    return rod


PIN_TIP_GAP = 0.1      # mm the lock pin's tip stops short of the tub floor's top face (electronics sit above)
DOME_STEM_R = 1.45     # mm: the dome's stem plugs into a 3 mm hole in the top panel (snap; no screw, the axis is the shaft's)


def dome():
    """Turned POM button on the top panel over the weapon axis (inverted front contact), plugged into a 3 mm panel hole."""
    button = _z_cyl(P.SKID_D / 2, DOME_H)
    stem = bd.Pos(0, 0, -P.TOP_PANEL_T) * _z_cyl(DOME_STEM_R, P.TOP_PANEL_T)
    return bd.Pos(0, P.WPN_AXIS_Y, P.TUB_TOP_Z) * (button + stem)


def lock_pin():
    """Rule 5f lock: a steel pin pushed up through the bar's lock hole and through the tub floor (removable, tethered; pulled
    before a fight). It hangs LOCK_PIN_OUT below the bar to be gripped and stays off the arena floor. It sits off the axis, so the hub and shaft are not involved."""
    from . import tub
    lo, hi = P.BAR_Z0 - P.LOCK_PIN_OUT, tub.z0() + P.TUB_FLOOR_T - PIN_TIP_GAP
    return bd.Pos(P.LOCK_PIN_R, P.WPN_AXIS_Y, lo) * _z_cyl(P.LOCK_PIN_D / 2, hi - lo)


def parts():
    return {"skid_arm": foot(), "bearing_caster": bearing(), "weapon_shaft": shaft(), "skid_dome": dome(), "lock_pin": lock_pin()}
