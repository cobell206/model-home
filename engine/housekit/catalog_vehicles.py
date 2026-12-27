"""Vehicles for the catalogue.  Everything is procedural and generic.

offroader(m, colour="sage"): a boxy four-door off-roader, about 4.8 x 1.95 x 1.85 m on a
2.95 m wheelbase.  Local frame: origin on the ground midway between the axles, nose toward +Y,
Z up.  Place it with ``with m.at(x, y, z, yaw): offroader(m)``.

Materials: a project needs the rows in MATERIALS in one of its mats/*.json files;
``write_materials(project_root)`` writes mats/vehicles.json.  Windows use the built-in
"glass" material on the "glass" layer.
"""
import json
from pathlib import Path

import numpy as np
from mapbox_earcut import triangulate_float64
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient

COLOURS = {"sage": "#6f7d6a", "blue": "#2c4a6b", "sand": "#b4a282",
           "graphite": "#5a5f63", "rust": "#94492f"}

# [texture, tint, gloss, metal].  High gloss on a dielectric stands in for clearcoat.
MATERIALS = {
    **{f"veh_paint_{k}": ["", v, .86, 0] for k, v in COLOURS.items()},
    "veh_hardtop": ["", "#191b1d", .38, 0],
    "veh_plastic": ["", "#202224", .24, 0],
    "veh_trim": ["", "#0e0f11", .55, 0],
    "veh_gap": ["", "#07080a", .08, 0],
    "veh_rubber": ["", "#1d1d1e", .12, 0],
    "veh_tread": ["", "#272728", .08, 0],
    "veh_rim": ["", "#5d6167", .62, 1],
    "veh_steel": ["", "#8d9297", .65, 1],
    "veh_lens": ["", "#8c9daa", .95, 0],
    "veh_led": ["", "#f1f6fb", .9, 0],
    "veh_red": ["", "#b8141d", .78, 0],
    "veh_amber": ["", "#e58a1f", .7, 0],
    "veh_hook": ["", "#b3301f", .45, 0],
    "veh_interior": ["", "#2b2c2e", .15, 0],
    "veh_seat": ["", "#3d3a36", .1, 0],
}

# Blocked floor area (mirrors excluded), for Floor footprints.
FOOT = {"offroader": (-1.0, -2.53, 1.0, 2.28)}
ITEMS = {"offroader": ("offroader", {})}


def write_materials(project_root):
    path = Path(project_root)/"mats"/"vehicles.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(MATERIALS, indent=2)+"\n")
    return path


# ---------------------------------------------------------------- solids
def _offset(ring, d):
    """Mitred offset of a ring toward its left, which is the material side."""
    a = ring-np.roll(ring, 1, 0)
    b = np.roll(ring, -1, 0)-ring
    a /= np.linalg.norm(a, axis=1)[:, None]
    b /= np.linalg.norm(b, axis=1)[:, None]
    na, nb = (np.c_[-e[:, 1], e[:, 0]] for e in (a, b))
    return ring+d*(na+nb)/np.maximum(1+(na*nb).sum(1), .35)[:, None]


def _split(verts, faces, step):
    """Halve only the edges longer than step, so slivers gain length-wise points
    without quartering their short sides.  Neighbours stay joined."""
    for _ in range(8):
        edges = np.sort(faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
        unique, which = np.unique(edges, axis=0, return_inverse=True)
        long = np.linalg.norm(verts[unique[:, 0]]-verts[unique[:, 1]], axis=1) > step
        if not long.any():
            break
        mid = np.where(long, len(verts)+np.cumsum(long)-1, -1)
        verts = np.vstack((verts, verts[unique[long]].mean(1)))
        out = []
        for tri, ms in zip(faces, mid[which.reshape(-1, 3)]):
            k = int((ms >= 0).sum())
            if not k:
                out.append(tri)
                continue
            # Rotate so that edge 0 is split and, with two splits, edge 1 is the other.
            r = next(i for i in range(3) if ms[i] >= 0 and (k != 2 or ms[(i+1) % 3] >= 0))
            (a, b, c), (ab, bc, ca) = np.roll(tri, -r), np.roll(ms, -r)
            if k == 1:
                out += [(a, ab, c), (ab, b, c)]
            elif k == 2:
                out += [(ab, b, bc), (a, ab, bc), (a, bc, c)]
            else:
                out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        faces = np.array(out)
    return verts, faces


def _solid(m, shape, place, w0, w1, mat, bevel=.008, layer="base", step=.3):
    """Extrude a 2D polygon (holes allowed) from w0 to w1 with chamfered edges.

    ``place(u, v, w)`` maps arrays of local coordinates to model coordinates, so a
    part can be drawn in its most natural plane and then leaned or tapered."""
    p = orient(shape)
    rings = [np.array(r.coords)[:-1] for r in (p.exterior, *p.interiors)]
    inner = [_offset(r, bevel) for r in rings] if bevel else rings
    flat = np.vstack(inner)
    ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    tri = triangulate_float64(flat, ends).reshape(-1, 3).astype(int)
    a, b, c = (flat[tri[:, i]] for i in range(3))
    cw = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0]) < 0
    tri[cw] = tri[cw][:, ::-1]
    levels = [(inner, w0), (rings, w0+bevel), (rings, w1-bevel), (inner, w1)] if bevel else [(rings, w0), (rings, w1)]
    n = len(flat)
    verts = np.vstack([np.c_[np.vstack(r), np.full(n, w)] for r, w in levels])
    faces = [tri[:, ::-1], tri+n*(len(levels)-1)]
    start = 0
    for ring in rings:
        k = len(ring)
        i = start+np.arange(k)
        j = start+(np.arange(k)+1) % k
        for level in range(len(levels)-1):
            lo, hi = level*n, (level+1)*n
            faces += [np.c_[i+lo, j+lo, j+hi], np.c_[i+lo, j+hi, i+hi]]
        start += k
    faces = np.vstack(faces)
    if step:
        verts, faces = _split(verts, faces, step)
    out = np.stack(place(verts[:, 0], verts[:, 1], verts[:, 2]), 1)
    t = out[faces]-out.mean(0)
    if np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() < 0:
        faces = faces[:, ::-1]
    m.mesh(out, faces, mat, layer, 28)


def _side(x):          # polygon in (y, z), extruded across x
    return lambda u, v, w: (w, u, v)


def _front(u, v, w):   # polygon in (x, z), extruded along y
    return u, w, v


def _plan(u, v, w):    # polygon in (x, y), extruded up
    return u, v, w


def _cab_x(x, z):
    """Tumblehome: the greenhouse leans inward above the belt."""
    return x-np.sign(x)*.085*np.maximum(z-1.22, 0)


def _greenhouse(u, v, w):
    return _cab_x(w, v), u, v


def _block(m, x0, y0, z0, x1, y1, z1, mat, bevel=.008, **kw):
    bevel = min(bevel, (x1-x0)*.3, (y1-y0)*.3, (z1-z0)*.3)
    _solid(m, box(x0, y0, x1, y1), _plan, z0, z1, mat, bevel, **kw)


def _disc(cx, cz, r, n=28):
    a = np.linspace(0, 2*np.pi, n, endpoint=False)
    return Polygon(np.c_[cx+r*np.cos(a), cz+r*np.sin(a)])


def _rounded(x0, z0, x1, z1, r):
    return box(x0+r, z0+r, x1-r, z1-r).buffer(r, quad_segs=4)


def _line(m, pts, r, mat, step=.22, seg=6):
    """Tube resampled so that long runs have enough vertices to take light."""
    out = [np.array(pts[0], float)]
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = max(1, int(np.ceil(np.linalg.norm(b-a)/step)))
        out += [a+(b-a)*i/n for i in range(1, n+1)]
    m.tube(out, r, mat, seg)


def _pane(m, pts):
    """A single flat or gently twisted pane, 6 mm thick, on the glass layer."""
    p = np.array(pts, float)
    n = np.cross(p[1]-p[0], p[-1]-p[0])
    n *= .003/np.linalg.norm(n)
    k = len(p)
    v = np.vstack((p+n, p-n))
    f = [[0, i, i+1] for i in range(1, k-1)] + [[k, k+i+1, k+i] for i in range(1, k-1)]
    for i in range(k):
        j = (i+1) % k
        f += [[i, i+k, j+k], [i, j+k, j]]
    m.mesh(v, f, "glass", "glass", 25)


# ---------------------------------------------------------------- running gear
def _wheel(m, ground):
    """One wheel about the local origin, axle along X, outer face toward +X.  Radius .42."""
    def turn(profile, mat, seg=40):
        m.lathe(profile, (0, 0, 0), mat, "x", seg)

    turn([(.245, -.105), (.305, -.140), (.368, -.142), (.395, -.125), (.402, -.095),
          (.402, .095), (.395, .125), (.368, .142), (.305, .140), (.262, .122), (.245, .105)], "veh_rubber")
    turn([(.318, .1405), (.314, .146), (.308, .146), (.303, .1405)], "veh_tread")

    verts, faces = [], []

    def lug(angle, span, x0, x1, skew, r1):
        base = len(verts)
        for r, shrink in ((.398, 1.), (r1, .82)):
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                a = angle+t*span*shrink/2+s*skew/2
                z = r*np.sin(a)
                verts.append(((x0+x1)/2+s*(x1-x0)/2*shrink, r*np.cos(a), max(z, -.418) if ground else z))
        for i in range(4):
            j = (i+1) % 4
            faces.extend(((base+i, base+4+i, base+4+j), (base+i, base+4+j, base+j)))
        faces.extend(((base+4, base+6, base+5), (base+4, base+7, base+6)))

    pitch = 2*np.pi/28
    for j in range(28):
        for s in (-1, 1):
            # Shoulder blocks alternate in reach; the two centre rows are chevrons.
            edge = .139 if j % 2 else .146
            lug(j*pitch, .70*pitch, *sorted((s*.078, s*edge)), 0, .420)
            lug((j+.5)*pitch+(s > 0)*.18*pitch, .62*pitch, *sorted((s*.008, s*.064)), s*.05, .419)
    m.mesh(verts, faces, "veh_tread", crease=25)

    # Barrel, back plate, lip, six flat spokes, hub and nuts.
    turn([(.245, -.105), (.228, -.10), (.222, .085), (.235, .118), (.247, .124),
          (.258, .116), (.245, .105)], "veh_rim")
    turn([(0, -.02), (.224, -.02), (.224, -.012), (0, -.012)], "veh_gap", 32)
    turn([(0, .0), (.15, .0), (.15, .022), (0, .022)], "veh_steel", 32)
    for k in range(6):
        a = k*np.pi/3+np.pi/2
        c, s = np.cos(a), np.sin(a)
        spoke = Polygon([(.055, -.035), (.228, -.047), (.228, .047), (.055, .035)])
        _solid(m, spoke, lambda u, v, w: (w, u*c-v*s, u*s+v*c), .066, .108, "veh_rim", .009, step=0)
    turn([(0, .03), (.088, .03), (.088, .112), (.072, .122), (0, .122)], "veh_rim", 30)
    turn([(0, .122), (.038, .122), (.032, .14), (0, .14)], "veh_trim", 20)
    for k in range(6):
        a = k*np.pi/3+np.pi/6
        m.cyl((.118, .062*np.cos(a), .062*np.sin(a)), .010, .016, "veh_steel", "x", 8)


ARCH = [(-.535, .56), (-.40, .945), (.40, .945), (.535, .56)]
AXLE = 1.475


def _flare(m, cy, s):
    outer = [(-.635, .555), (-.465, 1.045), (.465, 1.045), (.635, .555)]
    shape = Polygon([(cy+u, v) for u, v in outer+ARCH[::-1]])
    _solid(m, shape, lambda u, v, w: (s*(w-.02*np.maximum(v-.95, 0)/.1*(w > .9)), u, v), .855, .985,
           "veh_plastic", .022)
    # Wheel-well liner behind the opening.
    liner = [(cy+u, v) for u, v in ARCH]
    for (y0, z0), (y1, z1) in zip(liner[:-1], liner[1:]):
        band = Polygon([(y0, z0), (y1, z1), (y1, z1+.02), (y0, z0+.02)])
        _solid(m, band, lambda u, v, w: (s*w, u, v), .52, .87, "veh_gap", 0, step=0)


# ---------------------------------------------------------------- body
def _sides(m, paint):
    for s in (-1, 1):
        place = lambda u, v, w, s=s: (s*w, u, v)
        # Doors and rear quarter, with the rear arch cut out.
        quarter = [(-2.17, .66), (-2.06, .56)] + [(-AXLE+u, v) for u, v in ARCH] + \
                  [(-.90, .53), (.945, .53), (.945, 1.225), (-2.17, 1.225)]
        _solid(m, Polygon(quarter), place, .835, .895, paint, .014)
        # Front fender with its flat top.
        fender = [(.950, .56)] + [(AXLE+u, v) for u, v in ARCH[1:3]] + \
                 [(2.0, .66), (2.075, .70), (2.075, 1.045), (2.02, 1.085), (.950, 1.125)]
        _solid(m, Polygon(fender), place, .70, .895, paint, .02)
        _flare(m, AXLE, s)
        _flare(m, -AXLE, s)
        # Rocker.
        _block(m, min(s*.70, s*.88), -.94, .47, max(s*.70, s*.88), .94, .535, "veh_plastic", .015)

        # Door shut lines, proud of the skin by a couple of millimetres.
        x = s*.896
        for pts in ([(.90, 1.215), (.90, .575)], [(-.035, 1.215), (-.035, .575)],
                    [(-.98, 1.215), (-.98, 1.085), (-.88, .93), (-.83, .72), (-.83, .575)],
                    [(.90, .575), (-.83, .575)]):
            _line(m, [(x, y, z) for y, z in pts], .0045, "veh_gap")
        # Handles in shallow cups.
        for y in (.10, -.82):
            _solid(m, _rounded(y-.085, 1.065, y+.085, 1.135, .025), place, .893, .899, "veh_gap", 0)
            _solid(m, _rounded(y-.072, 1.09, y+.072, 1.12, .012), place, .899, .922, "veh_trim", .005)
        # Exposed hinges on the leading edge of each door.
        for y in (.905, -.03):
            for z in (.70, 1.08):
                _block(m, min(s*.892, s*.915), y-.012, z-.034, max(s*.892, s*.915), y+.075, z+.034,
                       "veh_trim", .007, step=0)
                m.cyl((s*.916, y, z-.045), .013, .09, "veh_trim", "z", 10)
        # Belt weatherstrip.
        _line(m, [(s*.882, -2.165, 1.232), (s*.882, .93, 1.232)], .011, "veh_trim")
        # Fuel door on the left rear quarter.
        if s < 0:
            m.lathe([(0, 0), (.07, 0), (.066, .012), (0, .012)], (-.905, -2.03, 1.09), "veh_plastic", "x", 24)
        # Side marker on the fender.
        _block(m, min(s*.893, s*.903), 1.99, .99, max(s*.893, s*.903), 2.05, 1.035, "veh_amber", .004, step=0)


def _hood(m, paint):
    hood = [(.955, .93), (2.06, .93), (2.085, 1.10), (2.05, 1.158), (1.90, 1.178), (.955, 1.245)]
    _solid(m, Polygon(hood), _side(0), -.697, .697, paint, .022)
    # Power bulge: tapers in plan and dies into the nose.
    def bulge(u, v, w):
        k = 1-.18*np.clip((u-1.0)/.9, 0, 1)
        return w*k, u, v
    crown = [(.99, 1.225), (1.93, 1.16), (1.93, 1.172), (1.78, 1.212), (.99, 1.276)]
    _solid(m, Polygon(crown), bulge, -.36, .36, paint, .012)
    for s in (-1, 1):
        _line(m, [(s*.705, .96, 1.20), (s*.705, 2.0, 1.125)], .005, "veh_gap")
        # Hood catches and washer jets.
        _block(m, min(s*.693, s*.73), 1.80, 1.085, max(s*.693, s*.73), 1.89, 1.125, "veh_trim", .008, step=0)
        _block(m, s*.40-.02, 1.08, 1.232, s*.40+.02, 1.12, 1.249, "veh_trim", .005, step=0)
    # Cowl panel under the windscreen.
    _block(m, -.86, .88, 1.19, .86, .985, 1.248, "veh_plastic", .012)


def _nose(m, paint):
    # Full-width face panel, then a recessed black bar carrying round lamps and slats.
    _solid(m, box(-.70, .70, .70, 1.135), _front, 2.0, 2.09, paint, .02)
    _solid(m, _rounded(-.675, .835, .675, 1.085, .045), _front, 2.085, 2.108, "veh_trim", .006)
    for z in (.875, .925, .975, 1.025):
        _block(m, -.345, 2.106, z, .345, 2.122, z+.018, "veh_plastic", .004)
    for s in (-1, 1):
        cx, cz = s*.505, .96
        for r0, r1, depth, mat in ((.122, .102, .030, "veh_plastic"), (.102, .088, .022, "veh_steel")):
            ring = Polygon(_disc(cx, cz, r0).exterior.coords, [_disc(cx, cz, r1).exterior.coords])
            _solid(m, ring, _front, 2.10, 2.108+depth, mat, .005, step=0)
        m.lathe([(0, 0), (.089, 0), (.075, .014), (.042, .024), (0, .027)], (cx, 2.108, cz), "veh_lens", "y", 28)
        ring = Polygon(_disc(cx, cz, .064).exterior.coords, [_disc(cx, cz, .052).exterior.coords])
        _solid(m, ring, _front, 2.12, 2.136, "veh_led", .002, step=0)
        # Indicators on the fender faces.
        _solid(m, _rounded(s*.80-.06, .94, s*.80+.06, 1.015, .022), _front, 2.072, 2.092, "veh_amber", .006, step=0)
    # Valance under the face.
    _block(m, -.60, 1.95, .56, .60, 2.06, .71, "veh_plastic", .02)


def _bumpers(m):
    front = Polygon([(-.93, 2.07), (-.93, 2.0), (.93, 2.0), (.93, 2.07), (.68, 2.245), (-.68, 2.245)])
    _solid(m, front, _plan, .545, .725, "veh_plastic", .028)
    _block(m, -.45, 2.02, .45, .45, 2.19, .55, "veh_trim", .03)
    _block(m, -.175, 2.243, .58, .175, 2.249, .69, "veh_gap", 0)         # blank plate recess
    for x0, x1 in ((-.195, -.175), (.175, .195)):
        _block(m, x0, 2.238, .575, x1, 2.258, .695, "veh_trim", .005, step=0)
    for s in (-1, 1):
        # Fog lamps and tow hooks.
        m.lathe([(0, 0), (.055, 0), (.055, .012), (.042, .02), (0, .022)], (s*.56, 2.238, .635), "veh_lens", "y", 20)
        x = s*.34
        m.tube([(x, 2.235, .665), (x, 2.29, .667), (x, 2.325, .645), (x, 2.322, .608),
                (x, 2.29, .592), (x, 2.262, .605)], .019, "veh_hook", 8)

    rear = Polygon([(-.94, -2.10), (.94, -2.10), (.94, -2.17), (.80, -2.28), (-.80, -2.28), (-.94, -2.17)])
    _solid(m, rear, _plan, .515, .675, "veh_plastic", .028)
    _block(m, -.72, -2.288, .675, .72, -2.19, .692, "veh_trim", .006)     # step pad
    _block(m, .30, -2.287, .545, .64, -2.279, .65, "veh_gap", 0)          # blank plate recess
    _block(m, -.06, -2.33, .515, .06, -2.25, .575, "veh_trim", .012)      # hitch receiver
    for s in (-1, 1):
        x = s*.47
        m.tube([(x, -2.26, .545), (x, -2.32, .545), (x, -2.34, .51), (x, -2.31, .48), (x, -2.27, .49)],
               .017, "veh_hook", 8)


def _greenhouse_sides(m):
    for s in (-1, 1):
        place = lambda u, v, w, s=s: (s*_cab_x(w, v), u, v)
        # Window openings: front door, rear door, quarter.
        front = [(.035, 1.285), (.835, 1.285), (.755, 1.695), (.035, 1.695)]
        rear = [(-.90, 1.285), (-.105, 1.285), (-.105, 1.695), (-.90, 1.695)]
        quarter = [(-2.02, 1.305), (-1.10, 1.305), (-1.10, 1.695), (-1.96, 1.695)]
        outline = [(-2.17, 1.232), (.945, 1.232), (.845, 1.755), (-2.14, 1.755)]
        shell = Polygon(outline, [front, rear, quarter])
        _solid(m, shell, place, .825, .878, "veh_hardtop", .008)
        for win in (front, rear, quarter):
            _pane(m, [(s*_cab_x(.852, z), y, z) for y, z in win][::s])
            seal = [(s*_cab_x(.880, z), y, z) for y, z in win]
            _line(m, seal+[seal[0]], .009, "veh_trim")
        # Door frames split from the hardtop, and the top's rear section.
        for pts in ([(.90, 1.24), (.815, 1.728), (-.03, 1.728), (-.035, 1.24)],
                    [(-.035, 1.728), (-.975, 1.728), (-.98, 1.24)]):
            _line(m, [(s*_cab_x(.879, z), y, z) for y, z in pts], .0045, "veh_gap")


def _roof(m, rails):
    top = Polygon([(-2.155, 1.735), (.855, 1.735), (.825, 1.792), (.73, 1.808), (-2.09, 1.808), (-2.155, 1.77)])
    _solid(m, top, _side(0), -.832, .832, "veh_hardtop", .024)
    # Removable panel joints.
    for y in (-.02, -1.02):
        _line(m, [(-.81, y, 1.8085), (.81, y, 1.8085)], .0055, "veh_gap")
    _line(m, [(0, 0, 1.8085), (0, .73, 1.8085)], .0055, "veh_gap")
    for s in (-1, 1):
        _line(m, [(s*.80, -2.08, 1.810), (s*.80, .72, 1.810)], .009, "veh_trim")    # gutter
        if rails:
            _line(m, [(s*.66, .50, 1.815), (s*.66, .42, 1.838), (s*.66, -1.90, 1.838), (s*.66, -1.98, 1.815)],
                  .017, "veh_trim", seg=8)
            for y in (.30, -.75, -1.78):
                _block(m, s*.66-.022, y-.05, 1.802, s*.66+.022, y+.05, 1.832, "veh_plastic", .008, step=0)


def _screen(m, paint):
    base, tip = np.array([0, .955, 1.238]), np.array([0, .832, 1.762])
    length = np.linalg.norm(tip-base)
    up = (tip-base)/length
    normal = np.array([0, up[2], -up[1]])

    def place(u, v, w):
        t = v/length
        x = u*(1-.045*t)
        return x, base[1]+up[1]*v+normal[1]*w, base[2]+up[2]*v+normal[2]*w

    def point(u, v, w):
        return tuple(float(a[0]) for a in place(np.array([u]), np.array([v]), np.array([w])))

    opening = [(-.785, .065), (.785, .065), (.785, length-.07), (-.785, length-.07)]
    frame = Polygon(box(-.872, 0, .872, length).exterior.coords, [opening])
    _solid(m, frame, place, -.045, .012, paint, .01)
    _pane(m, [point(u, v, -.012) for u, v in opening])
    seal = [point(u, v, .014) for u, v in opening]
    _line(m, seal+[seal[0]], .012, "veh_trim")
    # Parked wipers and their arms.
    for x0, x1, pivot in ((-.66, -.04, -.50), (.06, .66, .22)):
        _line(m, [point(x0, .105, .034), point(x1, .125, .034)], .010, "veh_trim")
        _line(m, [point(pivot, .01, .025), point((x0+x1)/2, .115, .045)], .009, "veh_gap")
    # Hinges at the foot of the frame.
    for s in (-1, 1):
        _block(m, s*.74-.035, .955, 1.215, s*.74+.035, .995, 1.285, "veh_trim", .01, step=0)


def _tail(m, paint, spare):
    _solid(m, box(-.835, .66, .835, 1.225), _front, -2.175, -2.115, paint, .014)
    # Gate shut lines and hinges.
    _line(m, [(-.69, -2.177, 1.22), (-.69, -2.177, .70), (.69, -2.177, .70), (.69, -2.177, 1.22)],
          .0045, "veh_gap")
    for z in (.81, 1.11):
        _block(m, .66, -2.200, z-.033, .775, -2.172, z+.033, "veh_trim", .008, step=0)
    _block(m, -.64, -2.20, 1.05, -.48, -2.173, 1.10, "veh_trim", .01, step=0)
    # Upright tail lamps at the corners.
    for s in (-1, 1):
        x0, x1 = sorted((s*.745, s*.892))
        _block(m, x0, -2.205, .84, x1, -2.14, 1.21, "veh_trim", .014)
        _block(m, x0+.02, -2.216, .865, x1-.02, -2.20, 1.185, "veh_red", .007)
        _block(m, x0+.038, -2.222, .935, x1-.038, -2.214, 1.005, "veh_led", .003, step=0)
    # Upper gate: framed glass with its wiper.
    frame = Polygon([(-.86, 1.232), (.86, 1.232), (.822, 1.755), (-.822, 1.755)],
                    [[(-.73, 1.31), (-.70, 1.68), (.70, 1.68), (.73, 1.31)]])
    _solid(m, frame, _front, -2.165, -2.11, "veh_hardtop", .008)
    pane = [(-.73, 1.31), (.73, 1.31), (.70, 1.68), (-.70, 1.68)]
    _pane(m, [(x, -2.14, z) for x, z in pane])
    seal = [(x, -2.168, z) for x, z in pane]
    _line(m, seal+[seal[0]], .010, "veh_trim")
    _line(m, [(-.18, -2.17, 1.30), (-.34, -2.182, 1.50)], .010, "veh_gap")
    _line(m, [(-.56, -2.182, 1.50), (-.12, -2.182, 1.50)], .009, "veh_trim")
    _block(m, -.20, -2.20, 1.715, .20, -2.16, 1.745, "veh_red", .008, step=0)    # high brake lamp
    if spare:
        _block(m, -.17, -2.245, .83, .17, -2.17, 1.17, "veh_trim", .03)
        with m.at(0, -2.385, 1.035, -90):
            _wheel(m, False)


def _under(m):
    """Chassis, axles and the closing panels seen through the arches."""
    for s in (-1, 1):
        _block(m, s*.43-.05, -2.12, .43, s*.43+.05, 2.02, .55, "veh_gap", 0, step=0)
    for y in (-AXLE, AXLE):
        m.cyl((-.70, y, .42), .048, 1.40, "veh_trim", "x", 14)
        m.lathe([(0, -.12), (.09, -.09), (.125, 0), (.09, .09), (0, .12)], (.05, y, .42), "veh_trim", "x", 18)
        for s in (-1, 1):
            m.tube([(s*.54, y-.06, .46), (s*.52, y-.02, .90)], .028, "veh_trim", 8)
    _block(m, -.52, 1.0, .53, .52, 1.95, .93, "veh_gap", 0, step=0)     # engine bay mass
    _block(m, -.50, -2.10, .55, .50, -1.0, .66, "veh_gap", 0, step=0)
    m.tube([(.30, -1.0, .45), (.33, -1.9, .50), (.62, -2.17, .48), (.66, -2.24, .48)], .035, "veh_steel", 10)


def _cabin(m):
    """Just enough inside to read through the glass."""
    trim, seat = "veh_interior", "veh_seat"
    _block(m, -.83, -.95, .57, .83, .93, .62, trim, step=.5)             # floor
    _block(m, -.84, .90, .60, .84, .95, 1.19, trim, step=.5)             # firewall
    _block(m, -.83, -2.11, .965, .83, -.95, 1.0, trim)                  # load floor
    _block(m, -.60, -.99, .62, .60, -.95, .99, trim, step=.5)
    for s in (-1, 1):
        _block(m, s*.822-.012, -2.11, .60, s*.822+.012, .90, 1.215, trim, .004, step=.5)
    _block(m, -.82, .68, 1.02, .82, .905, 1.20, trim, .04, step=.5)     # dashboard
    _block(m, -.16, .655, .92, .16, .70, 1.14, "veh_trim", .015)        # screen
    _block(m, -.14, -.05, .62, .14, .70, .86, trim, .03)                # console
    # Steering wheel, left-hand drive.
    a = np.linspace(0, 2*np.pi, 29)
    lean = np.radians(20)
    m.tube([(-.39+.18*np.cos(t), .56-.18*np.sin(t)*np.sin(lean), 1.14+.18*np.sin(t)*np.cos(lean)) for t in a],
           .017, "veh_trim", 8)
    m.tube([(-.56, .56, 1.14), (-.22, .56, 1.14)], .016, "veh_trim", 6)
    m.tube([(-.39, .56, 1.14), (-.39, .72, 1.08)], .03, "veh_trim", 8)
    for x, y, w in ((-.40, .02, .50), (.40, .02, .50), (0, -.78, 1.38)):
        _block(m, x-w/2, y-.02, .80, x+w/2, y+.45, .93, seat, .045, step=0)
        back = Polygon([(y+.02, .88), (y+.12, .90), (y-.02, 1.45), (y-.13, 1.43)])
        _solid(m, back, _side(0), x-w/2, x+w/2, seat, .035, step=0)
        for hx in ((x,) if w < 1 else (-.42, .42)):
            _block(m, hx-.12, y-.14, 1.47, hx+.12, y-.05, 1.63, seat, .035, step=0)
    # Roll bar behind the rear seat, and the headliner.
    m.tube([(-.76, -1.02, .98), (-.74, -1.02, 1.62), (-.66, -1.02, 1.70), (.66, -1.02, 1.70),
            (.74, -1.02, 1.62), (.76, -1.02, .98)], .032, "veh_trim", 8)
    _block(m, -.80, -2.10, 1.718, .80, .80, 1.732, trim, 0, step=.5)
    m.tube([(0, .80, 1.69), (0, .79, 1.66)], .012, "veh_trim", 6)
    _block(m, -.10, .765, 1.62, .10, .80, 1.67, "veh_trim", .01, step=0)


def _mirrors(m, paint):
    for s in (-1, 1):
        _line(m, [(s*.88, .87, 1.20), (s*.95, .85, 1.25), (s*1.0, .83, 1.29)], .022, "veh_trim", seg=8)
        x0, x1 = sorted((s*.965, s*1.125))
        _solid(m, _rounded(x0, 1.265, x1, 1.47, .045), _front, .775, .88, "veh_plastic", .022)
        _solid(m, _rounded(x0+.018, 1.285, x1-.018, 1.45, .032), _front, .768, .776, "veh_lens", .002)
        _block(m, x0+.02, .877, 1.415, x1-.02, .884, 1.438, "veh_amber", .002, step=0)


def _steps(m):
    for s in (-1, 1):
        x0, x1 = sorted((s*.875, s*1.0))
        _solid(m, _rounded(x0, -.90, x1, .90, .05), _plan, .39, .445, "veh_plastic", .014)
        for k in range(10):
            _block(m, x0+.02, -.80+k*.17, .444, x1-.02, -.73+k*.17, .452, "veh_tread", .002, step=0)
        for y in (-.68, 0, .68):
            m.tube([(s*.91, y, .41), (s*.80, y, .43), (s*.76, y, .50)], .022, "veh_trim", 8)


def offroader(m, colour="sage", *, spare=True, steps=True, rails=True, interior=True):
    """Draw a boxy four-door off-roader into model ``m``.

    colour: a key of COLOURS.  spare, steps, rails: the tailgate wheel, side steps and
    roof rails.  interior: seats and dash seen through the windows."""
    if colour not in COLOURS:
        raise ValueError(f"Unknown colour {colour}; choose from {', '.join(COLOURS)}")
    paint = f"veh_paint_{colour}"
    _under(m)
    _sides(m, paint)
    _hood(m, paint)
    _nose(m, paint)
    _bumpers(m)
    _screen(m, paint)
    _greenhouse_sides(m)
    _roof(m, rails)
    _tail(m, paint, spare)
    _mirrors(m, paint)
    if interior:
        _cabin(m)
    if steps:
        _steps(m)
    for s in (-1, 1):
        for y in (-AXLE, AXLE):
            with m.at(s*.815, y, .418, 0 if s > 0 else 180):
                _wheel(m, True)
