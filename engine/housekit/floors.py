"""Room, Opening and Floor: turn room outlines and openings into walls, floors, ceilings, trim and light."""
import numpy as np
from contextlib import contextmanager
from shapely.geometry import Polygon, box as sbox, Point
from shapely.affinity import affine_transform
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from .geom import Model, Z, polys, trimesh_flip
from . import joinery as J
@contextmanager
def moving(m, parts):
    """what is drawn inside goes into parts, to move with a glass door"""
    nf, nm = len(m.faces), len(m.meshes); yield; parts.extend(m.faces[nf:]+m.meshes[nm:])

class Room:
    def __init__(s, id, name, pts, h, floor='floor', wall='paint', ceil='ceiling', base='base', label=None, dims=None, walk=True, show=True):
        s.id, s.name, s.h, s.floor, s.ceil, s.base, s.label, s.dims, s.walk, s.show = id, name, h, floor, ceil, base, label, dims, walk, show
        s.wall = wall if callable(wall) else (lambda mid, n, w=wall: w); p = [tuple(q) for q in pts]
        if Polygon(p).exterior.is_ccw is False: p = p[::-1]
        s.pts = p; s.poly = Polygon(p)

class Opening:
    """kind: door | window | cased | niche.  axis 'x': wall runs along x, span is x, at = y of the wall's middle."""
    def __init__(s, axis, span, at, z0, z1, kind='door', tol=.2, depth=None, mat='reveal', floor=None, trim=True, **k):
        s.axis, s.span, s.at, s.z0, s.z1, s.kind, s.tol, s.depth, s.mat, s.floor, s.trim, s.k = axis, tuple(sorted(span)), at, z0, z1, kind, tol, depth, mat, floor, trim, k; s.c = []

class Floor:
    NOBASE = ()   # wall finishes that run to the floor
    sun = False                                # True: daylight and sunshine come in
    def __init__(s, outline, rooms, openings, new=None, solids=(), cut=1.9, holes=None):
        s.m = Model(cut); s.outline = outline; s.rooms = rooms; s.op = openings; s.new = new; s.holes = holes; s.obst = []; s.lights = []; s.portals = []; s.low = []; s.outside = []; s.doors = {}
        s.solids = list(solids)
        s.exterior_walk = []  # Open decks join the walk mask without adding walls or a ceiling.
        if holes is not None: s.obst.extend(polys(holes))
        s.build()
    def build(s):
        m, cut = s.m, s.m.cut; full = unary_union([r.poly for r in s.rooms]); out = Polygon(orient(Polygon(s.outline)).exterior.coords)
        W = out.difference(full); edges = []
        for r in s.rooms:
            p = r.pts; n = len(p)
            for i in range(n):
                a, b = np.array(p[i]), np.array(p[(i+1) % n]); L = np.linalg.norm(b-a)
                if L > 1e-3: edges.append(dict(room=r, o=b, u=(a-b)/L, L=L, h=r.h, holes=[], gaps=[], cas=[]))
        c = list(out.exterior.coords)
        H = max(r.h for r in s.rooms)
        for a, b in zip(c[:-1], c[1:]):
            a, b = np.array(a), np.array(b); L = np.linalg.norm(b-a); edges.append(dict(room=None, o=a, u=(b-a)/L, L=L, h=H+.12, holes=[], gaps=[], cas=[]))
        for o in s.op:
            k = 0 if o.axis == 'x' else 1; hit = []
            for e in edges:
                if abs(e['u'][1-k]) > .01: continue
                cc = e['o'][1-k]; t = sorted(((o.span[0]-e['o'][k])*e['u'][k], (o.span[1]-e['o'][k])*e['u'][k])); ov = min(t[1], e['L'])-max(t[0], 0)
                if abs(cc-o.at) < o.tol and ov > .5*(o.span[1]-o.span[0]): hit.append((e, max(t[0], 0), min(t[1], e['L']), cc))
            if not hit: raise ValueError(f'opening {o.axis}{o.span} at {o.at} touches no wall')
            if o.depth: hit = [min(hit, key=lambda q: abs(q[3]-o.at))]
            if 'room' in o.k: hit = [q for q in hit if q[0]['room'] and q[0]['room'].id == o.k['room']]
            if not hit or (not o.depth and o.kind != 'void' and len(hit) != 2):
                raise ValueError(f'Expected two wall faces for {o.axis} {o.span} at {o.at}')
            for e, t0, t1, cc in hit:
                e['holes'].append(affine_transform(o.k['shape'], [e['u'][k], 0, 0, 1, -e['o'][k]*e['u'][k], 0]) if 'shape' in o.k else sbox(t0, o.z0, t1, o.z1)); o.c.append(cc)      # shape: polygon in (span, z)
                if o.z0 < .05: e['gaps'].append((t0, t1))
                if o.trim and o.kind in ('door', 'cased', 'window') and e['room']: e['cas'].append((t0, t1, o))
            if o.kind == 'void':            # bare gap where a stair passes through; k['well'] = its plan, open at the cut
                o.lo, o.hi = min(o.c), max(o.c); W = W.difference(o.k.get('well', Polygon())); continue
            lo, hi = min(o.c), max(o.c); a, b = o.span
            if o.depth:
                e = hit[0][0]; n = np.array([e['u'][1], -e['u'][0]])[1-k]; lo, hi = sorted((o.c[0], o.c[0]-n*o.depth)); back = lo if n > 0 else hi
                UU = np.array([*e['u'], 0]); oo = [0, 0, o.z0]; oo[k] = a if e['u'][k] > 0 else b; oo[1-k] = back
                m.quad(oo, UU, Z, b-a, o.z1-o.z0, o.mat, split=True)
            elif hi-lo < .02: lo, hi = o.at-.1, o.at+.1
            o.lo, o.hi = lo, hi
            ext = [q[3] for q in hit if q[0]['room'] is None]; o.ext = bool(ext)
            if ext and not o.depth: y1 = ext[0]; y_ = lo if abs(y1-hi) < .01 else hi; y_ += (y1-y_)*.46 if o.kind == 'window' else np.sign(y1-y_)*.03; q0, q1 = sorted((y_, y1)); s.outside.append(sbox(a, q0, b, q1) if k == 0 else sbox(q0, a, q1, b))
            pt = lambda q, w, z: (q, w, z) if k == 0 else (w, q, z)
            along, across = np.eye(3)[k], np.eye(3)[1-k]; sg = 1 if k == 0 else -1  # along x across = sg*Z
            d = hi-lo; h = o.z1-o.z0
            m.quad(pt(a, lo, o.z0) if sg > 0 else pt(a, hi, o.z0), across*sg, Z, d, h, o.mat, split=True)
            m.quad(pt(b, hi, o.z0) if sg > 0 else pt(b, lo, o.z0), -across*sg, Z, d, h, o.mat, split=True)
            m.quad(pt(a, hi, o.z1) if sg > 0 else pt(a, lo, o.z1), along, -across*sg, b-a, d, o.mat, 'top' if o.z1 > cut else 'base')
            if o.z0 > .01: m.quad(pt(a, lo, o.z0) if sg > 0 else pt(a, hi, o.z0), along, across*sg, b-a, d, o.mat)
            elif o.depth: m.quad(pt(a, lo, .002) if sg > 0 else pt(a, hi, .002), along, across*sg, b-a, d, o.mat)
            else: m.face(sbox(*((a, lo, b, hi) if k == 0 else (lo, a, hi, b))), (0, 0, 0), (1, 0, 0), (0, 1, 0), o.floor or 'floor', worlduv=True)
            if o.z0 < cut < o.z1: W = W.difference(sbox(*((a, lo-.004, b, hi+.004) if k == 0 else (lo-.004, a, hi+.004, b))))
            if o.kind == 'window':
                inner = [q for q in hit if q[0]['room']]; y_in = inner[0][3]; outward = 1 if (hi if abs(y_in-lo) < .01 else lo) > y_in else -1; depth = d
                rot, org = (0, (a, y_in)) if (k == 0 and outward > 0) else (180, (b, y_in)) if k == 0 else (90, (y_in, a)) if outward < 0 else (-90, (y_in, b))
                with m.at(*org, 0, rot) as q: J.window(q, b-a, o.z0, o.z1, depth, **{'mull': 1, 'bars': 0, **{k_: v_ for k_, v_ in o.k.items() if k_ in ('mull', 'bars', 'style', 'lites', 'shade', 'frosted')}})
                g = y_in+outward*depth*.45; s.portals.append(dict(k=k, a=a+.05, b=b-.05, c=g, z0=o.z0+.05, z1=o.z1-.05, n=-outward, sky=o.k.get('sky', 1)))
        # wall faces, skirting, casings
        for e in edges:
            r, u, L, h = e['room'], e['u'], e['L'], e['h']; f = sbox(0, 0, L, h)
            for q in e['holes']: f = f.difference(q)
            o3, U = np.array([*e['o'], 0]), np.array([*u, 0]); n = np.array([u[1], -u[0]]); mid = e['o']+u*L/2
            if r is None: m.face(f, o3, U, Z, 'ext', split=True, flat=1.0); continue
            mat = r.wall(mid, n); m.face(f, o3, U, Z, mat, split=True)
            rot = np.degrees(np.arctan2(u[1], u[0])); iv = [(0, L)]
            for t0, t1 in e['gaps']:
                w = .065; iv = [x for a, b in iv for x in ((a, min(b, t0-w)), (max(a, t1+w), b)) if x[1]-x[0] > .01]
            with m.at(*e['o'], 0, rot):
                if r.base and mat not in s.NOBASE:
                    for a, b in iv: J.skirting(m, a, b, r.base)
                for t0, t1, op in e['cas']: J.casing(m, t0, t1, op.z0, op.z1, op.kind, cut, h, op.k)
        for r in s.rooms:
            fl = r.poly.difference(s.holes) if s.holes is not None else r.poly
            m.face(fl, (0, 0, 0), (1, 0, 0), (0, 1, 0), r.floor, worlduv=True) if isinstance(r.floor, str) else [m.face(fl.intersection(g), (0, 0, 0), (1, 0, 0), (0, 1, 0), q, worlduv=True) for q, g in r.floor]
            cl = r.poly
            if r.ceil and not isinstance(r.ceil, str): cl = cl.difference(r.ceil[1]);
            m.face(trimesh_flip(cl) if cl.geom_type == 'Polygon' else unary_union([trimesh_flip(p) for p in polys(cl)]), (0, 0, r.h), (1, 0, 0), (0, -1, 0), (r.ceil if isinstance(r.ceil, str) else r.ceil[0] if r.ceil else 'ceiling'), 'top')
        W = W.buffer(0)
        for g, mt in ([(W.intersection(s.new), 'capnew'), (W.difference(s.new), 'cap')] if s.new is not None else [(W, 'cap')]):
            m.face(g.buffer(-.0005).buffer(.0005, join_style=2), (0, 0, cut), (1, 0, 0), (0, 1, 0), mt, 'cap', flat=1.0)
        s.W = W; pl = out.buffer(0); lid = pl.difference(unary_union([r.ceil[1] for r in s.rooms if r.ceil and not isinstance(r.ceil, str)]+[o.k['shaft'] for o in s.op if 'shaft' in o.k]))      # stairs stay open to their own shaft
        m.face(lid, (0, 0, H+.12), (1, 0, 0), (0, 1, 0), 'ext', 'roof', flat=1)
        c = list(orient(pl).exterior.coords)
        for a, b in zip(c[:-1], c[1:]): L = np.hypot(b[0]-a[0], b[1]-a[1]); m.quad((*a, -.16), ((b[0]-a[0])/L, (b[1]-a[1])/L, 0), Z, L, .16, 'plinth', flat=1)
    # -- helpers
    def soffit(s, x0, y0, x1, y1, z, h, name=None):
        s.m.box(x0, y0, z, x1, y1, h, 'ceiling', 'top', skip='t'); s.low.append(dict(r=[x0, y0, x1, y1], z=z))
    def put(s, fn, x, y, rot, *a, z=0, foot=None, **k):
        with s.m.at(x, y, z, rot): fn(s.m, *a, **k)
        if foot: s.block(x, y, rot, *foot)
    def block(s, x, y, rot, x0, y0, x1, y1):
        a = np.radians(rot); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); s.obst.append(Polygon(np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])@R.T+[x, y]))
    def light(s, x, y, z, I=1., kind='can'):
        s.m.cyl((x, y, z-.01), .085, .009, 'glow', layer='top'); s.lights.append((x, y, z-(.012 if kind == 'can' else .11), I, 1.6 if kind == 'can' else .3, .05 if kind == 'can' else .12))
    def leaf(s, o, hinge, swing, ang, style='plain', w=None, h=None, knob=None):
        """hinge 'lo'|'hi' end of span; swing +1/-1 across axis; ang degrees open.  Each leaf that can move is also noted in s.doors."""
        k = 0 if o.axis == 'x' else 1; W = w or (o.span[1]-o.span[0]); face = o.hi if swing > 0 else o.lo; hp = o.span[0] if hinge == 'lo' else o.span[1]
        off = face-swing*.02; x, y = (hp, off) if k == 0 else (off, hp); d = 1 if hinge == 'lo' else -1
        base = (0 if d > 0 else 180) if k == 0 else (90 if d > 0 else -90); sign = (1 if k == 0 else -1)*d*swing; turn = sign*ang
        nf, nm = len(s.m.faces), len(s.m.meshes)
        with s.m.at(x, y, 0, base+turn): J.door(s.m, W, (h or o.z1)-.004, style, knob=knob) if isinstance(style, str) else style(s.m, W, (h or o.z1)-.004)
        if isinstance(style, str) and style.endswith('fixed'): return None      # a fixed pane beside a door does not move
        key = f"{o.axis}{round(hp*100)}_{round(o.at*100)}"
        s.door_part(key, nf, nm, o, kind='swing', pivot=[x, y], baked=base+turn, closed=base, sign=sign, drawn=ang if ang > 20 else 0, w=W, h=(h or o.z1)-.004, pair=None, slide=None)
        return key
    def door_part(s, key, nf, nm, o, **d):
        """the geometry drawn since (nf, nm) moves as one door"""
        assert key not in s.doors, key
        for a in s.m.faces[nf:]+s.m.meshes[nm:]: a['door'] = key
        if d['kind'] == 'swing': trim_to_leaf(s.m.faces[nf:], d)
        o.door = True
        # shut: drawn closed and between two indoor spaces, so what is behind it should not be left black by the light bake
        s.doors[key] = dict(d, ext=o.ext, shut=d['kind'] == 'slide' or not d['drawn'], lo=o.lo, hi=o.hi, span=o.span, axis=o.axis)
    def pair(s, o, swing, ang, style='plain', **k):
        w = (o.span[1]-o.span[0])/2; a, b = s.leaf(o, 'lo', swing, ang, style, w, **k), s.leaf(o, 'hi', swing, ang, style, w, **k)
        s.doors[a]['pair'], s.doors[b]['pair'] = b, a
    def glass_door(s, key, parts, pivot, closed, sign, w, h, z0, most=90):
        """A frameless glass door, drawn shut with no wall opening of its own: pivot is the hinge axis, closed the
        bearing of the leaf, sign the way it swings, z0 its bottom edge, most the angle the glass hinges stop at."""
        assert parts and key not in s.doors, key
        for a in parts: a['door'] = key
        (px, py), t = pivot, np.radians(closed); ends = sorted(((px, px+w*np.cos(t)), (py, py+w*np.sin(t))), key=np.ptp)
        axis = 'x' if np.ptp((px, px+w*np.cos(t))) > w/2 else 'y'; span, across = (ends[1], ends[0])
        s.doors[key] = dict(kind='swing', pivot=list(pivot), baked=closed, closed=closed, sign=sign, drawn=0, w=w, h=h, pair=None, slide=None,
                            ext=False, shut=True, lo=min(across)-.01, hi=max(across)+.01, span=tuple(sorted(span)), axis=axis, z0=z0, most=most)
    def walk(s):
        """Where people can stand with every door out of the way; the page adds each door as it stands (s.doors)."""
        g = [r.poly for r in s.rooms if r.walk] + s.exterior_walk
        for o in s.op:
            if o.z0 < .05 and not o.depth and o.z1 > 1.6 and (not o.k.get('shut') or getattr(o, 'door', False)): a, b = o.span; g.append(sbox(a, o.lo-.02, b, o.hi+.02) if o.axis == 'x' else sbox(o.lo-.02, a, o.hi+.02, b))
        f = unary_union(g).buffer(.005).difference(unary_union(s.obst) if s.obst else Polygon()).buffer(-.17).simplify(.01); f = [p for p in polys(f) if p.area > .15]
        return [[np.round(np.array(r.coords)[:-1], 3).tolist() for r in [p.exterior, *p.interiors]] for p in f]

def trim_to_leaf(faces, d):
    """A pane drawn past its own leaf is hidden in the wall while the door is shut; trim it so it doesn't swing out with the door."""
    t = np.radians(d['baked']); along = np.array([np.cos(t), np.sin(t), 0]); P0 = np.array([*d['pivot'], 0])
    for a in faces:
        x = (a['pos']-P0)@along; z = a['pos'][:, 2]
        if x.min() > -.05 and x.max() < d['w']+.05 and z.max() < d['h']+.05: continue
        p = a['pos']+(np.clip(x, .004, d['w']-.004)-x)[:, None]*along; p[:, 2] = np.minimum(p[:, 2], d['h']-.004)
        v2 = np.c_[(p-a['o'])@a['u'], (p-a['o'])@a['v']]; a['uv'] = a['uv']+(v2-a['v2']); a['pos'], a['v2'] = p, v2; a['poly'] = Polygon(v2).convex_hull

MOST = 175            # no hinged leaf turns further than this: it is flat against its own wall by then
GAP = .01             # left between the leaf (or its knob) and whatever stops it
CELL = .02

def surface(a, rng):
    """points over one face or mesh, about 1.7 cm apart"""
    p = np.asarray(a['pos'], float); t = p[np.asarray(a['f'])]
    area = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2; n = np.minimum((area/.0003).astype(int)+1, 4000)
    r = rng.random((n.sum(), 2)); flip = r.sum(1) > 1; r[flip] = 1-r[flip]; t = np.repeat(t, n, 0)
    return np.concatenate([p, t[:, 0]+(t[:, 1]-t[:, 0])*r[:, :1]+(t[:, 2]-t[:, 0])*r[:, 1:]])

def leaf_frame(pts, pivot, bearing):
    """plan points as (along the leaf, across it, height) with the leaf at this bearing"""
    t = np.radians(bearing); c, s_ = np.cos(t), np.sin(t); q = pts[:, :2]-pivot
    return q@[c, s_], q@[-s_, c], pts[:, 2]

class Leaf:
    """One swing door's own shape, taken from what was drawn: how far it stands out on each side, knob and all."""
    def __init__(s, d, pts):
        s.d, s.pts, s.pivot, s.w = d, pts, np.array(d['pivot'], float), d['w']
        u, v, z = leaf_frame(pts, s.pivot, d['baked']); s.local = np.c_[u, v, z]
        s.z0, s.z1 = max(d.get('z0', 0)+.008, .035), d.get('z0', 0)+d['h']
        nu, nz = int(s.w/CELL)+2, int(s.z1/CELL)+2; lo, hi = np.full((nu, nz), 9.), np.full((nu, nz), -9.)
        k = (u >= 0) & (u < s.w+CELL) & (z >= 0) & (z < s.z1); i = ((u[k]/CELL).astype(int), (z[k]/CELL).astype(int))
        np.minimum.at(lo, i, v[k]); np.maximum.at(hi, i, v[k])
        for axis in (0, 1):          # spread by one cell, so nothing slips between samples
            lo = np.minimum(lo, np.minimum(np.roll(lo, 1, axis), np.roll(lo, -1, axis))); hi = np.maximum(hi, np.maximum(np.roll(hi, 1, axis), np.roll(hi, -1, axis)))
        s.lo, s.hi = lo-GAP, hi+GAP
    def near(s, pts):
        """the points the leaf could ever reach"""
        z = pts[:, 2]; r = np.hypot(*(pts[:, :2]-s.pivot).T)
        return pts[(z > s.z0) & (z < s.z1) & (r > .09) & (r < s.w+.12)]
    def hits(s, pts, deg):
        """which of pts (already s.near) are inside the leaf when it has turned deg from shut"""
        u, v, z = leaf_frame(pts, s.pivot, s.d['closed']+s.d['sign']*deg)
        k = np.flatnonzero((u > .09) & (u < s.w-.012) & (np.abs(v) < .2)); out = np.zeros(len(pts), bool)     # the last centimetre is the latch jamb and its casing
        i, j = (u[k]/CELL).astype(int), (z[k]/CELL).astype(int); out[k] = (v[k] > s.lo[i, j]) & (v[k] < s.hi[i, j])
        return out
    def pose(s, deg):
        """its own points, turned deg from shut"""
        t = np.radians(s.d['closed']+s.d['sign']*deg); c, s_ = np.cos(t), np.sin(t); u, v, z = s.local.T
        return np.c_[s.pivot[0]+u*c-v*s_, s.pivot[1]+u*s_+v*c, z]

def door_fit(leaf, others):
    """How far a leaf can turn from shut before it meets a wall, a casing, a fitting or a piece of furniture (whole degrees)."""
    P = leaf.near(others); most = int(leaf.d.get('most', MOST))
    frame = leaf.hits(P, 0) | leaf.hits(P, 2) | leaf.hits(P, 4)                # the jambs and stops it closes against
    P = P[~frame]
    for deg in range(5, most+1):
        if leaf.hits(P, deg).sum() > 8: return deg-1
    return most

def door_angles(F, opts=None):
    """{id: degrees} each swing door turns when opened; opts: the furniture choices standing (None: everything drawn).
    A door drawn open never opens less than it was drawn.  0: something stands against it, it stays shut."""
    rng = np.random.default_rng(0); doors = getattr(F, 'doors', {}); fixed, own = [], {k: [] for k in doors}
    for a in F.m.faces+F.m.meshes:
        k = a.get('door')
        if k in own: own[k].append(surface(a, rng))
        elif opts is None or a.get('opt') is None or a['opt'] in opts: fixed.append(surface(a, rng))
    own = {k: np.concatenate(v) for k, v in own.items()}; fixed = np.concatenate(fixed) if fixed else np.zeros((0, 3))
    leaves = {k: Leaf(d, own[k]) for k, d in doors.items() if d['kind'] == 'swing'}; out = {}
    for k, a in leaves.items():
        rest = [fixed]
        for j, pts in own.items():
            if j == k or j in doors[k].get('behind', ()): continue
            rest.append(pts)                                    # as drawn
            if j in leaves and doors[j]['drawn']: rest.append(leaves[j].pose(0))       # and shut
        out[k] = door_fit(a, np.concatenate(rest))
    drawn = {k: doors[k]['drawn'] for k in leaves}
    def settle():                                               # each leaf of a pair stops where it stops
        for k in leaves: out[k] = max(out[k], drawn[k]) if drawn[k] else (out[k] if out[k] >= 15 else 0)
    settle()
    for _ in range(MOST):                                       # two open leaves must not stand in each other
        clash = set()
        for k, a in leaves.items():
            for j, b in leaves.items():
                if j <= k or np.hypot(*(a.pivot-b.pivot)) > a.w+b.w+.2: continue
                if a.hits(a.near(b.pose(out[j])), out[k]).sum() > 8 or b.hits(b.near(a.pose(out[k])), out[j]).sum() > 8:
                    can = [i for i in (k, j) if out[i] > drawn[i]]
                    if can: clash.add(max(can, key=lambda i: out[i]))
        if not clash: break
        for i in clash: out[i] -= 1
        settle()
    return out

def door_meta(F):
    """s.doors as the page reads it: {id: {kind, pivot, z0, baked, closed, open, pair, slide, foot, w, h, hole}}, degrees and plan metres."""
    out = {}; doors = getattr(F, 'doors', {})
    swing = door_angles(F)                           # with every furniture choice drawn (the bake), the tightest of them
    for k, d in doors.items():
        r = lambda v: [round(float(q), 4) for q in v]
        e = dict(kind=d['kind'], pivot=r(d['pivot']), z0=0, pair=d['pair'], w=round(float(d['w']), 4), h=round(float(d['h']), 3))
        if d['kind'] == 'swing':
            ang = swing[k]
            closed = float(d['closed']); openat = closed+d['sign']*float(ang)
            t = np.radians(np.linspace(closed, openat, int(ang/10)+2)); px, py = d['pivot']
            e.update(baked=round(float(d['baked']), 3), closed=round(closed, 3), open=round(openat, 3), slide=None, foot=[r((px, py))]+[r((px+d['w']*np.cos(a), py+d['w']*np.sin(a))) for a in t])
        else:
            (x0, y0), (dx, dy) = d['pivot'], d['slide']; x1 = x0+d['w']; a, b = min(x0, x0+dx), max(x1, x1+dx)
            e.update(baked=0, closed=0, open=0, slide=r(d['slide']), foot=[r((a, y0-.02)), r((b, y0-.02)), r((b, y0+.02)), r((a, y0+.02))])
        if d.get('behind'): e['behind'] = list(d['behind'])
        if d['ext']:       # the outside shell's own copy of this door is cleared away when it opens
            a, b = d['span']; e['hole'] = r((a, d['lo']-.3, b, d['hi']+.3) if d['axis'] == 'x' else (d['lo']-.3, a, d['hi']+.3, b))
        out[k] = e
    return out
