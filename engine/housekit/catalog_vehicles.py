"""Vehicles for the catalogue.  Everything is procedural and generic.

offroader(m, colour="slate"): a boxy four-door off-roader, about 4.8 x 1.95 x 1.85 m on a
2.95 m wheelbase: long flat hood level with the belt line, tall greenhouse, short overhangs.  Local frame: origin on the ground midway between the axles, nose toward +Y,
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

COLOURS = {"slate": "#66808f", "sage": "#6f7d6a", "blue": "#2c4a6b", "sand": "#b4a282",
           "graphite": "#5a5f63", "rust": "#94492f"}

# [texture, tint, gloss, metal].  High gloss on a dielectric stands in for clearcoat.
MATERIALS = {
    **{f"veh_paint_{k}": ["", v, .86, 0] for k, v in COLOURS.items()},
    "veh_hardtop": ["", "#191b1d", .38, 0],
    "veh_hardtop_white": ["", "#d8d8d3", .42, 0],
    "veh_plastic": ["", "#202224", .24, 0],
    "veh_trim": ["", "#0e0f11", .55, 0],
    "veh_gap": ["", "#07080a", .08, 0],
    "veh_rubber": ["", "#1d1d1e", .12, 0],
    "veh_tread": ["", "#272728", .08, 0],
    "veh_rim": ["", "#45484e", .6, 1],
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
FOOT = {"offroader": (-1.0, -2.51, 1.0, 2.36)}
ITEMS = {"offroader": ("offroader", {})}


def write_materials(project_root):
    path = Path(project_root)/"mats"/"vehicles.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(MATERIALS, indent=2)+"\n")
    return path


# Shared dimensions, metres.
AXLE = 1.475           # axles at y = +-AXLE
TYRE = .432            # tyre radius
HALF = .910            # body half-width, without flares
BELT = 1.200           # one straight belt line from headlamps to tail lamps
SCREEN = .715          # foot of the windscreen
FACE = 2.300           # front face of the bumper
ROOF_HALF, ROOF_FRONT, ROOF_BACK = .842, .475, -2.165
ARCH = [(-.530, .56), (-.505, .86), (-.400, .975), (.400, .975), (.505, .86), (.530, .56)]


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


def _solid(m, shape, place, w0, w1, mat, bevel=.008, layer="base", step=.34):
    """Extrude a 2D polygon (holes allowed) from w0 to w1 with chamfered edges.

    ``place(u, v, w)`` maps arrays of local coordinates to model coordinates, so a
    part can be drawn in its most natural plane and then leaned or tapered."""
    p = orient(shape)
    # Arcs that meet end to end leave repeated points, which have no mitre.
    rings = [np.array(r.coords)[:-1] for r in (p.exterior, *p.interiors)]
    rings = [r[np.linalg.norm(r-np.roll(r, 1, 0), axis=1) > 1e-6] for r in rings]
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
    """Tumblehome: the greenhouse leans inward about 5 cm between belt and roof."""
    return x-np.sign(x)*.1*np.maximum(z-BELT, 0)


def _block(m, x0, y0, z0, x1, y1, z1, mat, bevel=.008, **kw):
    bevel = min(bevel, (x1-x0)*.3, (y1-y0)*.3, (z1-z0)*.3)
    _solid(m, box(x0, y0, x1, y1), _plan, z0, z1, mat, bevel, **kw)


def _disc(cx, cz, r, n=28):
    a = np.linspace(0, 2*np.pi, n, endpoint=False)
    return Polygon(np.c_[cx+r*np.cos(a), cz+r*np.sin(a)])


def _rounded(x0, z0, x1, z1, r):
    return box(x0+r, z0+r, x1-r, z1-r).buffer(r, quad_segs=4)


def _line(m, pts, r, mat, step=.28, seg=6):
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
    """One wheel about the local origin, axle along X, outer face toward +X.  Radius TYRE."""
    def turn(profile, mat, seg=32):
        m.lathe(profile, (0, 0, 0), mat, "x", seg)

    k = TYRE/.42
    turn([(r*k, h) for r, h in ((.250, -.105), (.305, -.140), (.368, -.142), (.395, -.125), (.402, -.095),
                                (.402, .095), (.395, .125), (.368, .142), (.305, .140), (.266, .122),
                                (.250, .105))], "veh_rubber")
    turn([(.330, .1415), (.326, .147), (.320, .147), (.315, .1415)], "veh_tread")

    verts, faces = [], []

    def lug(angle, span, x0, x1, skew, r1):
        base = len(verts)
        for r, shrink in ((.398*k, 1.), (r1, .82)):
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                a = angle+t*span*shrink/2+s*skew/2
                z = r*np.sin(a)
                verts.append(((x0+x1)/2+s*(x1-x0)/2*shrink, r*np.cos(a),
                              max(z, -TYRE+.002) if ground else z))
        for i in range(4):
            j = (i+1) % 4
            faces.extend(((base+i, base+4+i, base+4+j), (base+i, base+4+j, base+j)))
        faces.extend(((base+4, base+6, base+5), (base+4, base+7, base+6)))

    pitch = 2*np.pi/26
    for j in range(26):
        for s in (-1, 1):
            # Shoulder blocks alternate in reach; the two centre rows are chevrons.
            edge = .139 if j % 2 else .146
            lug(j*pitch, .70*pitch, *sorted((s*.078, s*edge)), 0, TYRE)
            lug((j+.5)*pitch+(s > 0)*.18*pitch, .62*pitch, *sorted((s*.008, s*.064)), s*.05, TYRE-.001)
    m.mesh(verts, faces, "veh_tread", crease=25)

    # Barrel, back plate, bolted outer ring, six broad spokes, hub and nuts.
    turn([(.252, -.105), (.228, -.10), (.222, .085), (.240, .120), (.252, .106)], "veh_rim")
    turn([(0, -.02), (.224, -.02), (.224, -.012), (0, -.012)], "veh_gap", 32)
    turn([(0, .0), (.15, .0), (.15, .022), (0, .022)], "veh_trim", 32)
    turn([(.268, .105), (.262, .134), (.250, .141), (.228, .141), (.222, .128), (.228, .112)], "veh_rim")
    for i in range(16):
        a = i*np.pi/8
        m.cyl((.139, .245*np.cos(a), .245*np.sin(a)), .0075, .009, "veh_steel", "x", 6)
    for i in range(6):
        a = i*np.pi/3+np.pi/2
        c, s = np.cos(a), np.sin(a)
        spoke = Polygon([(.055, -.040), (.228, -.052), (.228, .052), (.055, .040)])
        _solid(m, spoke, lambda u, v, w: (w, u*c-v*s, u*s+v*c), .066, .112, "veh_rim", .009, step=0)
    turn([(0, .03), (.092, .03), (.092, .114), (.076, .124), (0, .124)], "veh_rim", 30)
    turn([(0, .124), (.040, .124), (.034, .142), (0, .142)], "veh_trim", 20)
    for i in range(6):
        a = i*np.pi/3+np.pi/6
        m.cyl((.120, .066*np.cos(a), .066*np.sin(a)), .010, .016, "veh_steel", "x", 8)


def _flare(m, cy, s):
    """Squared arch flare with rounded corners, standing 7 cm off the body side."""
    outer = Polygon([(cy-.650, .40), (cy-.545, 1.075), (cy+.545, 1.075), (cy+.630, .40)])
    outer = outer.buffer(-.07, quad_segs=4).buffer(.07, quad_segs=4)
    shape = outer.difference(Polygon([(cy+u, v) for u, v in [(ARCH[0][0], .30), *ARCH, (ARCH[-1][0], .30)]]))
    shape = shape.intersection(box(cy-.8, .545, cy+.8, 1.2))
    _solid(m, shape, _side_of(s), .875, .980, "veh_plastic", .022)
    # Wheel-well liner behind the opening.
    liner = [(cy+u, v) for u, v in ARCH]
    for (y0, z0), (y1, z1) in zip(liner[:-1], liner[1:]):
        band = Polygon([(y0, z0), (y1, z1), (y1, z1+.02), (y0, z0+.02)])
        _solid(m, band, _side_of(s), .52, .89, "veh_gap", 0, step=0)


def _side_of(s):
    return lambda u, v, w: (s*w, u, v)


# ---------------------------------------------------------------- body
def _end_shell(m, y_end, y_from, z0, z1, mat, bevel=.014, half=None, r=.075, thick=.06, warp=False):
    """Nose or tail wall with rounded vertical corners, returning along the sides to y_from."""
    half = HALF if half is None else half
    d = np.sign(y_end-y_from)
    a = np.linspace(0, np.pi/2, 6)

    def path(inset):
        rr = max(r-inset, .008)
        cx, cy = half-inset-rr, y_end-d*(inset+rr)
        right = [(half-inset, y_from)]+[(cx+rr*np.cos(t), cy+d*rr*np.sin(t)) for t in a]
        return right+[(-x, y) for x, y in right[::-1]]

    place = (lambda u, v, w: (_cab_x(u, w), v, w)) if warp else _plan
    _solid(m, Polygon(path(0)+path(thick)[::-1]), place, z0, z1, mat, bevel)


def _sides(m, paint):
    for s in (-1, 1):
        place = _side_of(s)
        # Doors and rear quarter, with the rear arch cut out.
        quarter = [(-2.05, .66), (-AXLE+ARCH[0][0], .56)] + [(-AXLE+u, v) for u, v in ARCH[1:]] + \
                  [(-.90, .53), (.90, .53), (.90, BELT), (-2.105, BELT), (-2.105, .66)]
        _solid(m, Polygon(quarter), place, .850, HALF, paint, .014)
        # Front fender: its top carries the belt line forward to the headlamps.
        fender = [(.904, .53)] + [(AXLE+u, v) for u, v in ARCH] + \
                 [(2.085, .66), (2.085, 1.188), (.904, BELT)]
        _solid(m, Polygon(fender), place, .70, HALF, paint, .022)
        # Shoulder that closes the corner between fender and door beside the cowl.
        _block(m, min(s*.70, s*.852), .70, .93, max(s*.70, s*.852), .906, BELT-.002, paint, .006)
        _flare(m, AXLE, s)
        _flare(m, -AXLE, s)
        # Rocker.
        _block(m, min(s*.70, s*.90), -.94, .47, max(s*.70, s*.90), .94, .545, "veh_plastic", .015)

        # Door shut lines, proud of the skin by a couple of millimetres.
        x = s*(HALF+.001)
        for pts in ([(.70, BELT-.012), (.72, .90), (.76, .575)], [(-.22, BELT-.012), (-.22, .575)],
                    [(-1.13, BELT-.012), (-1.13, 1.09), (-.96, .94), (-.85, .72), (-.84, .575)],
                    [(.76, .575), (-.84, .575)]):
            _line(m, [(x, y, z) for y, z in pts], .0045, "veh_gap")
        # Flush rectangular handles.
        for y in (-.085, -.995):
            _solid(m, _rounded(y-.092, 1.045, y+.092, 1.11, .012), place, HALF-.002, HALF+.004, "veh_gap", 0)
            _solid(m, _rounded(y-.082, 1.054, y+.082, 1.101, .007), place, HALF+.003, HALF+.010, "veh_trim", .002)
        # Belt weatherstrip under the glass, and the matching crease along the fender.
        _line(m, [(s*.895, -2.10, BELT+.004), (s*.895, .69, BELT+.004)], .011, "veh_trim")
        _line(m, [(s*(HALF-.004), .72, BELT-.035), (s*(HALF-.004), 2.06, BELT-.047)], .006, "veh_gap")
        # Fuel door on the left rear quarter.
        if s < 0:
            m.lathe([(0, 0), (.052, 0), (.055, .008), (0, .008)], (-HALF-.007, -1.93, 1.135), "veh_plastic", "x", 24)
        # Marker lamp in the front flare.
        _block(m, min(s*.975, s*.988), 1.96, .925, max(s*.975, s*.988), 2.04, .985, "veh_amber", .004, step=0)
        # Trail sight: a small fin on the front corner of the fender.
        sight = Polygon([(1.93, 1.17), (2.075, 1.17), (2.065, 1.262), (2.025, 1.266)])
        _solid(m, sight, place, .835, .880, "veh_trim", .007, step=0)


def _hood(m, paint):
    hood = [(SCREEN, .93), (2.085, .93), (2.125, 1.10), (2.115, 1.170), (2.06, 1.197), (SCREEN, BELT+.022)]
    _solid(m, Polygon(hood), _side(0), -.697, .697, paint, .022)
    # Low centre panel, flat, tapering toward the nose.
    def bulge(u, v, w):
        k = 1-.14*np.clip((u-SCREEN)/1.3, 0, 1)
        return w*k, u, v
    crown = [(.78, 1.200), (1.98, 1.186), (1.90, 1.219), (.78, 1.235)]
    _solid(m, Polygon(crown), bulge, -.46, .46, paint, .012)
    for s in (-1, 1):
        _line(m, [(s*.705, .74, 1.214), (s*.705, 2.06, 1.190)], .005, "veh_gap")
        _block(m, s*.40-.02, .86, 1.232, s*.40+.02, .90, 1.246, "veh_trim", .004, step=0)
    # Cowl panel under the windscreen.
    _block(m, -.86, .665, 1.19, .86, .775, 1.228, "veh_plastic", .012)


def _nose(m, paint):
    # Painted face with rounded corners, then a wide flat grille carrying the round lamps.
    _end_shell(m, 2.150, 2.075, .70, 1.188, paint, .016)
    _solid(m, _rounded(-.775, .815, .775, 1.160, .07), _front, 2.140, 2.168, "veh_plastic", .010)
    _solid(m, _rounded(-.755, .835, .755, 1.140, .055), _front, 2.165, 2.171, "veh_gap", 0)
    for z in (.853, .888, .923, 1.040, 1.075, 1.110):          # fine horizontal slots
        _block(m, -.47, 2.170, z, .47, 2.181, z+.012, "veh_trim", .003)
    for x in (-.25, .25):
        _block(m, x-.008, 2.170, .845, x+.008, 2.179, 1.130, "veh_trim", .002, step=0)
    # The plain bar across the middle, running into both lamp surrounds.
    _solid(m, _rounded(-.53, .952, .53, 1.028, .016), _front, 2.170, 2.194, "veh_steel", .007)
    for s in (-1, 1):
        cx, cz = s*.615, .988
        ring = Polygon(_disc(cx, cz, .132).exterior.coords, [_disc(cx, cz, .108).exterior.coords])
        _solid(m, ring, _front, 2.168, 2.200, "veh_trim", .006, step=0)
        m.lathe([(0, 0), (.110, 0), (.096, .014), (.054, .025), (0, .028)], (cx, 2.170, cz), "veh_lens", "y", 32)
        # Light ring shaped like a C, open toward the outside of the car.
        a = np.linspace(np.radians(48), np.radians(312), 30)+(0 if s > 0 else np.pi)
        arc = np.r_[np.c_[cx+.099*np.cos(a), cz+.099*np.sin(a)], np.c_[cx+.078*np.cos(a), cz+.078*np.sin(a)][::-1]]
        _solid(m, Polygon(arc), _front, 2.180, 2.204, "veh_led", .002, step=0)
        m.lathe([(0, 0), (.038, 0), (.030, .012), (0, .015)], (cx, 2.194, cz), "veh_steel", "y", 20)
    # Valance under the face.
    _block(m, -.64, 2.03, .56, .64, 2.14, .71, "veh_plastic", .02)


def _bumpers(m):
    front = Polygon([(-.94, 2.17), (-.90, 2.11), (.90, 2.11), (.94, 2.17), (.68, FACE), (-.68, FACE)])
    _solid(m, front, _plan, .575, .775, "veh_plastic", .032)
    plate = Polygon([(2.06, .42), (2.19, .42), (2.285, .575), (2.06, .575)])
    _solid(m, plate, _side(0), -.46, .46, "veh_steel", .016)
    for x in (-.24, 0, .24):
        _line(m, [(x, 2.214, .449), (x, 2.272, .544)], .009, "veh_gap")
    _block(m, -.175, FACE-.002, .625, .175, FACE+.004, .735, "veh_gap", 0)      # blank plate recess
    for s in (-1, 1):
        # Fog lamps and tow hooks.
        m.lathe([(0, 0), (.052, 0), (.052, .010), (.040, .016), (0, .018)], (s*.55, FACE-.006, .68), "veh_lens", "y", 20)
        x = s*.32
        m.tube([(x, 2.28, .70), (x, 2.315, .702), (x, 2.338, .685), (x, 2.336, .650),
                (x, 2.315, .635), (x, 2.28, .645)], .018, "veh_hook", 8)

    rear = Polygon([(-.95, -2.11), (.95, -2.11), (.95, -2.19), (.84, -2.28), (-.84, -2.28), (-.95, -2.19)])
    _solid(m, rear, _plan, .525, .690, "veh_plastic", .030)
    _block(m, -.72, -2.288, .690, .72, -2.20, .706, "veh_trim", .006)     # step pad
    _block(m, .30, -2.287, .555, .64, -2.279, .66, "veh_gap", 0)          # blank plate recess
    _block(m, -.06, -2.32, .52, .06, -2.25, .58, "veh_trim", .012)        # hitch receiver
    for s in (-1, 1):
        x = s*.47
        m.tube([(x, -2.26, .555), (x, -2.31, .555), (x, -2.33, .52), (x, -2.30, .49), (x, -2.265, .50)],
               .017, "veh_hook", 8)


# Side window openings in (y, z): front door, rear door, rear quarter.
WINDOWS = ([(-.17, 1.235), (.575, 1.235), (.375, 1.680), (-.17, 1.680)],
           [(-1.08, 1.235), (-.275, 1.235), (-.275, 1.680), (-1.08, 1.680)],
           [(-1.98, 1.250), (-1.22, 1.250), (-1.22, 1.680), (-1.91, 1.680)])


def _greenhouse_sides(m, top):
    for s in (-1, 1):
        place = lambda u, v, w, s=s: (s*_cab_x(w, v), u, v)
        outline = [(-2.10, BELT), (.70, BELT), (.440, 1.735), (-2.10, 1.735)]
        shell = Polygon(outline, list(WINDOWS))
        _solid(m, shell, place, .828, .878, top, .008)
        for win in WINDOWS:
            _pane(m, [(s*_cab_x(.854, z), y, z) for y, z in win][::s])
            seal = [(s*_cab_x(.879, z), y, z) for y, z in win]
            _line(m, seal+[seal[0]], .008, "veh_trim")
        # Black B pillar, door frames and the split before the rear section.
        _solid(m, box(-.278, 1.235, -.167, 1.680), place, .874, .884, "veh_trim", .003)
        for pts in ([(.70, BELT), (.445, 1.712), (-.22, 1.712), (-.22, BELT)],
                    [(-.22, 1.712), (-1.13, 1.712), (-1.13, BELT)]):
            _line(m, [(s*_cab_x(.880, z), y, z) for y, z in pts], .0045, "veh_gap")


def _roof_ring(inset, z):
    """Roof outline shrunk by inset, with rounded plan corners, as points at height z."""
    out = []
    for cx, cy, r, a0 in ((1, 1, .14, 0), (-1, 1, .14, 90), (-1, -1, .11, 180), (1, -1, .11, 270)):
        rr = max(r-inset, .02)
        x = cx*(ROOF_HALF-inset-rr)
        y = (ROOF_FRONT-inset-rr) if cy > 0 else (ROOF_BACK+inset+rr)
        for t in np.radians(a0+np.linspace(0, 90, 7)):
            out.append((x+rr*np.cos(t), y+rr*np.sin(t), z))
    # Break up the long edges so they take light.
    pts = []
    for i, p in enumerate(out):
        q = np.array(out[(i+1) % len(out)])
        p = np.array(p)
        n = 8 if (i % 7 == 6 and i % 14 == 13) else (4 if i % 7 == 6 else 1)
        pts += [p+(q-p)*k/n for k in range(n)]
    return np.array(pts)


# Roof section as (inset, height): a rolled edge, then a slight crown.
ROOF = [(.012, 1.712), (0, 1.725), (0, 1.765), (.006, 1.790), (.022, 1.812), (.045, 1.826),
        (.075, 1.833), (.22, 1.841), (.50, 1.845)]


def _roof_z(x, y):
    d = min(ROOF_HALF-abs(x), ROOF_FRONT-y, y-ROOF_BACK)
    return float(np.interp(d, [r[0] for r in ROOF[2:]], [r[1] for r in ROOF[2:]]))


def _roof(m, top, rails):
    rings = [_roof_ring(*r) for r in ROOF]
    n = len(rings[0])
    verts = np.vstack(rings+[[(0, (ROOF_FRONT+ROOF_BACK)/2, ROOF[-1][1]+.001)],
                             [(0, (ROOF_FRONT+ROOF_BACK)/2, ROOF[0][1])]])
    faces = []
    for k in range(len(rings)-1):
        for i in range(n):
            j = (i+1) % n
            a, b = k*n, (k+1)*n
            faces += [(a+i, a+j, b+j), (a+i, b+j, b+i)]
    last = (len(rings)-1)*n
    for i in range(n):
        j = (i+1) % n
        faces += [(last+i, last+j, len(verts)-2), (j, i, len(verts)-1)]
    m.mesh(verts, faces, top, "base", 40)
    # Joints: two panels over the front seats, one behind them, then the fixed rear.
    seam = "veh_gap" if top == "veh_hardtop" else "veh_plastic"
    xs = np.linspace(-ROOF_HALF+.004, ROOF_HALF-.004, 61)
    for y in (-.22, -1.13):
        _line(m, [(x, y, _roof_z(x, y)) for x in xs], .0055, seam)
    _line(m, [(0, y, _roof_z(0, y)+.001) for y in np.linspace(-.22, ROOF_FRONT-.03, 6)], .0055, seam)
    if rails:
        for s in (-1, 1):
            _line(m, [(s*.64, .24, 1.842), (s*.64, .16, 1.874), (s*.64, -1.90, 1.874), (s*.64, -1.98, 1.842)],
                  .017, "veh_trim", seg=8)
            for y in (.05, -.93, -1.80):
                _block(m, s*.64-.022, y-.05, 1.830, s*.64+.022, y+.05, 1.868, "veh_plastic", .008, step=0)


def _screen(m):
    base, tip = np.array([0, SCREEN, 1.215]), np.array([0, .440, 1.725])
    length = np.linalg.norm(tip-base)
    up = (tip-base)/length
    normal = np.array([0, up[2], -up[1]])

    def place(u, v, w):
        t = v/length
        x = u*(1-.056*t)
        return x, base[1]+up[1]*v+normal[1]*w, base[2]+up[2]*v+normal[2]*w

    def point(u, v, w):
        return tuple(float(a[0]) for a in place(np.array([u]), np.array([v]), np.array([w])))

    opening = [(-.815, .055), (.815, .055), (.815, length-.055), (-.815, length-.055)]
    frame = Polygon(box(-.874, 0, .874, length).exterior.coords, [opening])
    _solid(m, frame, place, -.045, .012, "veh_trim", .01)
    _pane(m, [point(u, v, -.012) for u, v in opening])
    # Parked wipers and their arms.
    for x0, x1, pivot in ((-.66, -.04, -.50), (.06, .66, .22)):
        _line(m, [point(x0, .085, .026), point(x1, .100, .026)], .009, "veh_gap")
        _line(m, [point(pivot, .01, .018), point((x0+x1)/2, .092, .036)], .008, "veh_gap")


def _tail(m, paint, top, spare):
    # Side-hinged swing gate in a wall with rounded corners.
    _end_shell(m, -2.180, -2.105, .66, BELT, paint, .016)
    _line(m, [(-.74, -2.182, BELT-.008), (-.74, -2.182, .72), (.74, -2.182, .72), (.74, -2.182, BELT-.008)],
          .0045, "veh_gap")
    for z in (.82, 1.11):
        _block(m, .70, -2.205, z-.033, .79, -2.178, z+.033, "veh_trim", .008, step=0)
    _block(m, -.70, -2.203, 1.05, -.56, -2.178, 1.10, "veh_trim", .01, step=0)
    # Tall thin lamps wrapped round the corners.
    for s in (-1, 1):
        def corner(r0, r1, z0, z1, a0, a1, mat, bevel, s=s):
            a = np.radians(np.linspace(a0, a1, 7))
            cx, cy = HALF-.075, -2.180+.075
            ring = np.r_[np.c_[cx+r0*np.cos(a), cy-r0*np.sin(a)], np.c_[cx+r1*np.cos(a), cy-r1*np.sin(a)][::-1]]
            _solid(m, Polygon(ring), lambda u, v, w: (s*u, v, w), z0, z1, mat, bevel)
        corner(.082, .060, .815, 1.180, 0, 92, "veh_trim", .005)
        corner(.088, .078, .840, 1.155, 4, 86, "veh_red", .003)
        corner(.092, .085, .940, 1.000, 14, 76, "veh_led", .002)
    # Flip-up window: rounded hardtop corners, framed glass and its wiper.
    frame = Polygon([(-.80, BELT), (.80, BELT), (.755, 1.735), (-.755, 1.735)],
                    [[(-.70, 1.265), (-.665, 1.665), (.665, 1.665), (.70, 1.265)]])
    _solid(m, frame, _front, -2.180, -2.130, top, .008)
    _end_shell(m, -2.180, -2.095, BELT, 1.730, top, .008, half=.878, r=.09, thick=.085, warp=True)
    pane = [(-.70, 1.265), (.70, 1.265), (.665, 1.665), (-.665, 1.665)]
    _pane(m, [(x, -2.155, z) for x, z in pane])
    seal = [(x, -2.182, z) for x, z in pane]
    _line(m, seal+[seal[0]], .010, "veh_trim")
    _line(m, [(-.60, -2.19, 1.27), (-.53, -2.196, 1.445)], .011, "veh_gap")
    _line(m, [(-.66, -2.196, 1.34), (-.40, -2.196, 1.55)], .009, "veh_trim")
    _block(m, -.17, -2.205, 1.685, .17, -2.175, 1.715, "veh_red", .008, step=0)    # high brake lamp
    if spare:
        _block(m, -.17, -2.245, .90, .17, -2.18, 1.20, "veh_trim", .02)
        with m.at(0, -2.355, 1.070, -90):
            _wheel(m, False)


def _under(m):
    """Chassis, axles and the closing panels seen through the arches."""
    for s in (-1, 1):
        _block(m, s*.43-.05, -2.12, .43, s*.43+.05, 2.02, .55, "veh_gap", 0, step=0)
    for y in (-AXLE, AXLE):
        m.cyl((-.70, y, TYRE), .048, 1.40, "veh_trim", "x", 14)
        m.lathe([(0, -.12), (.09, -.09), (.125, 0), (.09, .09), (0, .12)], (.05, y, TYRE), "veh_trim", "x", 18)
        for s in (-1, 1):
            m.tube([(s*.54, y-.06, .46), (s*.52, y-.02, .90)], .028, "veh_trim", 8)
    _block(m, -.52, .80, .53, .52, 2.02, .93, "veh_gap", 0, step=0)     # engine bay mass
    _block(m, -.50, -2.10, .55, .50, -1.0, .66, "veh_gap", 0, step=0)
    m.tube([(.30, -1.0, .45), (.33, -1.9, .50), (.62, -2.17, .48), (.66, -2.24, .48)], .035, "veh_steel", 10)


def _cabin(m):
    """Just enough inside to read through the glass."""
    trim, seat = "veh_interior", "veh_seat"
    _block(m, -.84, -.95, .57, .84, .72, .62, trim, step=.5)             # floor
    _block(m, -.85, .70, .60, .85, .75, 1.17, trim, step=.5)             # firewall
    _block(m, -.84, -2.11, .965, .84, -.95, 1.0, trim)                  # load floor
    _block(m, -.60, -.99, .62, .60, -.95, .99, trim, step=.5)
    for s in (-1, 1):
        _block(m, s*.838-.012, -2.10, .60, s*.838+.012, .70, 1.188, trim, .004, step=.5)
    _block(m, -.83, .46, 1.01, .83, .68, 1.19, trim, .04, step=.5)      # dashboard
    _block(m, -.16, .435, .93, .16, .48, 1.15, "veh_trim", .015)        # screen
    _block(m, -.14, -.25, .62, .14, .48, .86, trim, .03)                # console
    # Steering wheel, left-hand drive.
    a = np.linspace(0, 2*np.pi, 29)
    lean = np.radians(20)
    m.tube([(-.39+.18*np.cos(t), .33-.18*np.sin(t)*np.sin(lean), 1.13+.18*np.sin(t)*np.cos(lean)) for t in a],
           .017, "veh_trim", 8)
    m.tube([(-.56, .33, 1.13), (-.22, .33, 1.13)], .016, "veh_trim", 6)
    m.tube([(-.39, .33, 1.13), (-.39, .50, 1.07)], .03, "veh_trim", 8)
    for x, y, w in ((-.40, -.24, .50), (.40, -.24, .50), (0, -1.02, 1.38)):
        _block(m, x-w/2, y-.02, .80, x+w/2, y+.45, .93, seat, .045, step=0)
        back = Polygon([(y+.02, .88), (y+.12, .90), (y-.02, 1.45), (y-.13, 1.43)])
        _solid(m, back, _side(0), x-w/2, x+w/2, seat, .035, step=0)
        for hx in ((x,) if w < 1 else (-.42, .42)):
            _block(m, hx-.12, y-.14, 1.47, hx+.12, y-.05, 1.62, seat, .035, step=0)
    # Roll bar behind the rear seat, and the headliner.
    m.tube([(-.78, -1.17, .98), (-.76, -1.17, 1.60), (-.68, -1.17, 1.68), (.68, -1.17, 1.68),
            (.76, -1.17, 1.60), (.78, -1.17, .98)], .032, "veh_trim", 8)
    _block(m, -.79, -2.09, 1.695, .79, .41, 1.710, trim, 0, step=.5)
    m.tube([(0, .42, 1.67), (0, .41, 1.64)], .012, "veh_trim", 6)
    _block(m, -.10, .385, 1.60, .10, .42, 1.65, "veh_trim", .01, step=0)


def _mirrors(m, paint):
    """Squared housings on stalks from the front doors' top corners."""
    for s in (-1, 1):
        _solid(m, _rounded(.50, 1.10, .66, 1.19, .02), _side_of(s), HALF-.002, HALF+.018, "veh_trim", .006, step=0)
        _line(m, [(s*.92, .58, 1.155), (s*.99, .57, 1.20), (s*1.03, .56, 1.25)], .024, "veh_trim", seg=8)
        x0, x1 = sorted((s*.975, s*1.155))
        _solid(m, _rounded(x0, 1.225, x1, 1.425, .035), _front, .505, .615, "veh_plastic", .022)
        _solid(m, _rounded(x0+.018, 1.243, x1-.018, 1.407, .025), _front, .498, .506, "veh_lens", .002)
        _solid(m, _rounded(x0+.012, 1.335, x1-.012, 1.412, .02), _front, .614, .626, paint, .005, step=0)


def _steps(m):
    """Tube rock rails with a tread plate, hung under the doors."""
    for s in (-1, 1):
        x = s*.965
        m.tube([(s*.84, .86, .50), (x, .80, .43), (x, .55, .42), (x, 0, .42), (x, -.55, .42),
                (x, -.80, .43), (s*.84, -.86, .50)], .033, "veh_trim", 10)
        x0, x1 = sorted((s*.875, s*.955))
        _block(m, x0, -.76, .425, x1, .76, .450, "veh_plastic", .008)
        for k in range(10):
            _block(m, x0+.012, -.72+k*.15, .449, x1-.012, -.64+k*.15, .457, "veh_tread", .002, step=0)
        for y in (-.62, 0, .62):
            m.tube([(s*.93, y, .42), (s*.82, y, .45), (s*.76, y, .52)], .022, "veh_trim", 8)


def offroader(m, colour="slate", *, hardtop="black", spare=True, steps=True, rails=False, interior=True):
    """Draw a boxy four-door off-roader into model ``m``.

    colour: a key of COLOURS.  hardtop: "black" or "white".  spare, steps, rails: the
    tailgate wheel, rock rails and roof rails.  interior: seats and dash seen through
    the windows."""
    if colour not in COLOURS:
        raise ValueError(f"Unknown colour {colour}; choose from {', '.join(COLOURS)}")
    if hardtop not in ("black", "white"):
        raise ValueError(f"Unknown hardtop {hardtop}; choose black or white")
    paint = f"veh_paint_{colour}"
    top = "veh_hardtop" if hardtop == "black" else "veh_hardtop_white"
    _under(m)
    _sides(m, paint)
    _hood(m, paint)
    _nose(m, paint)
    _bumpers(m)
    _screen(m)
    _greenhouse_sides(m, top)
    _roof(m, top, rails)
    _tail(m, paint, top, spare)
    _mirrors(m, paint)
    if interior:
        _cabin(m)
    if steps:
        _steps(m)
    for s in (-1, 1):
        for y in (-AXLE, AXLE):
            with m.at(s*.820, y, TYRE-.002, 0 if s > 0 else 180):
                _wheel(m, True)
