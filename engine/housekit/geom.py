"""Geometry core: planar faces become lightmap charts, everything else is lit per vertex.
Frame: metres, x right / y up the architect's sheet, z up, floor = 0."""
import numpy as np, trimesh
from shapely.geometry import Polygon, box as sbox
from shapely.geometry.polygon import orient
from skimage.measure import marching_cubes
import fast_simplification

Z = np.array([0, 0, 1.])
FT = .3048

def polys(g):
    if g.is_empty: return []
    return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon' and p.area > 1e-5]

class Model:
    def __init__(s, cut=1.9):
        s.cut = cut; s.force = None; s.pid = 0; s.faces = []; s.meshes = []; s.xf = np.eye(4)
    # ---- planar face: polygon in (u,v) metres on plane O,U,V; normal = U x V
    def face(s, poly, O, U, V, mat, layer='base', uv0=(0, 0), split=False, flat=None, worlduv=False, parent=None):
        layer = s.force if s.force and layer == 'base' else layer; O, U, V = (np.asarray(a, float) for a in (O, U, V))
        for p in polys(poly):
            if split:
                c = s.cut - O[2] - s.xf[2, 3]; x0, y0, x1, y1 = p.bounds
                lo, hi = p.intersection(sbox(x0 - 1, y0 - 1, x1 + 1, c)), p.intersection(sbox(x0 - 1, c, x1 + 1, y1 + 1))
                s.pid += 1; par = (s.pid, p) if lo.area > 1e-5 and hi.area > 1e-5 else None
                s.face(lo, O, U, V, mat, layer, uv0, flat=flat, parent=par); s.face(hi, O, U, V, mat, 'top', uv0, flat=flat, parent=par); continue
            v2, f = trimesh.creation.triangulate_polygon(orient(p), engine='earcut'); v2 = np.asarray(v2)
            a, b, c = v2[f[:, 0]], v2[f[:, 1]], v2[f[:, 2]]
            cr = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0]); f = f.copy(); f[cr < 0] = f[cr < 0][:, ::-1]
            R = s.xf[:3, :3]; o = R@O + s.xf[:3, 3]; u, v = R@U, R@V; n = np.cross(u, v)
            pos = o + v2[:, :1]*u + v2[:, 1:]*v
            uv = pos[:, :2].copy() if worlduv else v2 + np.asarray(uv0)
            s.faces.append(dict(poly=p, v2=v2, f=np.asarray(f), pos=pos, n=n, o=o, u=u, v=v, mat=mat, layer=layer, uv=uv, flat=flat, parent=parent))
    def quad(s, O, U, V, w, h, mat, layer='base', **k): s.face(sbox(0, 0, w, h), O, U, V, mat, layer, **k)
    def box(s, x0, y0, z0, x1, y1, z1, mat, layer='base', skip='', split=True, **k):
        X, Y = np.array([1., 0, 0]), np.array([0, 1., 0]); w, d, h = x1-x0, y1-y0, z1-z0
        F = {'f': ((x0, y0, z0), X, Z, w, h), 'r': ((x1, y0, z0), Y, Z, d, h), 'b': ((x1, y1, z0), -X, Z, w, h), 'l': ((x0, y1, z0), -Y, Z, d, h),
             't': ((x0, y0, z1), X, Y, w, d), 'd': ((x0, y1, z0), X, -Y, w, d)}
        split = split and layer != 'top'; c = s.cut-s.xf[2, 3]
        for key, (O, U, V, a, b) in F.items():
            lay = 'top' if split and ((key == 't' and z1 > c) or (key == 'd' and z0 >= c)) else layer
            if key not in skip and a > 1e-4 and b > 1e-4: s.quad(O, U, V, a, b, mat, lay, split=split and key in 'frbl', **k)
        if split and z0 < c-.002 and z1 > c+.002 and mat != 'glass': s.quad((x0, y0, c), X, Y, w, d, mat, 'cap', flat=1.0)
    def prism(s, poly, z0, z1, mat, top=None, layer='base', split=False, bottom=True):
        """vertical extrusion of a plan polygon"""
        for p in polys(poly):
            p = orient(p)
            for ring in [p.exterior, *p.interiors]:
                c = np.array(ring.coords)
                for a, b in zip(c[:-1], c[1:]):
                    L = np.linalg.norm(b-a)
                    if L > 1e-4: s.quad((*a, z0), (*((b-a)/L), 0), Z, L, z1-z0, mat, layer, split=split)
            s.face(p, (0, 0, z1), (1, 0, 0), (0, 1, 0), top or mat, layer, worlduv=True)
            if bottom: s.face(trimesh_flip(p), (0, 0, z0), (1, 0, 0), (0, -1, 0), mat, layer)
    # ---- free-form mesh
    def mesh(s, V, F, mat, layer='base', crease=40, normals=None):
        layer = s.force if s.force and layer == 'base' else layer
        if normals is not None: p = np.asarray(V)@s.xf[:3, :3].T+s.xf[:3, 3]; s.meshes.append(dict(pos=p, n=normals@s.xf[:3, :3].T, f=np.asarray(F), mat=mat, layer=layer)); return
        m = trimesh.Trimesh(np.asarray(V, float), np.asarray(F), process=True, merge_tex=True); m.apply_transform(s.xf)
        if crease < 180: m = trimesh.graph.smooth_shade(m, angle=np.radians(crease))
        s.meshes.append(dict(pos=np.array(m.vertices), n=np.array(m.vertex_normals), f=np.array(m.faces), mat=mat, layer=layer))
    def lathe(s, prof, c, mat, axis='z', seg=32, layer='base', crease=35):
        r = np.array(prof, float); th = np.linspace(0, 2*np.pi, seg+1)[:-1]
        P = np.stack([np.outer(r[:, 0], np.cos(th)), np.outer(r[:, 0], np.sin(th)), np.repeat(r[:, 1:], seg, 1)], -1).reshape(-1, 3)
        F = []
        for i in range(len(r)-1):
            for j in range(seg):
                a, b = i*seg+j, i*seg+(j+1) % seg; F += [[a, b, b+seg], [a, b+seg, a+seg]]
        P = P@AX[axis].T + np.asarray(c); m = trimesh.Trimesh(P, F, process=True); m.update_faces(m.nondegenerate_faces());
        s.mesh(m.vertices, m.faces, mat, layer, crease)
    def cyl(s, c, r, h, mat, axis='z', seg=24, layer='base', bev=.0):
        b = min(bev, r*.5, h*.4); s.lathe([(0, 0), (r-b, 0), (r, b), (r, h-b), (r-b, h), (0, h)] if b else [(0, 0), (r, 0), (r, h), (0, h)], c, mat, axis, seg, layer)
    def tube(s, pts, r, mat, seg=12, layer='base'):
        pts = np.array(pts, float); P = []; F = []; t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        ref = np.array([0, 0, 1.]) if abs(t[0][2]) < .9 else np.array([1., 0, 0]); a = np.linspace(0, 2*np.pi, seg+1)[:-1]
        for i, p in enumerate(pts):
            x = np.cross(ref, t[i]); x /= np.linalg.norm(x); y = np.cross(t[i], x); ref = y; P += list(p + r*(np.outer(np.cos(a), x)+np.outer(np.sin(a), y)))
        for i in range(len(pts)-1):
            for j in range(seg):
                a0, b0 = i*seg+j, i*seg+(j+1) % seg; F += [[a0, b0, b0+seg], [a0, b0+seg, a0+seg]]
        n = len(P); e = (len(pts)-1)*seg; P += [pts[0], pts[-1]]
        for j in range(seg): F += [[n, (j+1) % seg, j], [n+1, e+j, e+(j+1) % seg]]
        s.mesh(P, F, mat, layer, 50)
    def sdf(s, fn, lo, hi, mat, h=.01, faces=4000, layer='base', crease=60):
        V, F = polygonize(fn, lo, hi, h*.75, int(faces*1.7)); e = .0025; I = np.eye(3)*e   # normals and final position come from the field itself
        for _ in range(3):
            N = np.stack([fn(V+I[i])-fn(V-I[i]) for i in range(3)], -1)/(2*e); L = np.maximum(np.linalg.norm(N, axis=1), .3)[:, None]; d = np.clip(fn(V)[:, None], -h, h); V = V-N/L**2*d*.9
        s.mesh(V, F, mat, layer, normals=N/np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None])
    def loft(s, rings, mat, layer='base', crease=50, cap0=True, cap1=True):
        """stack of closed contours with equal point counts, outward faces for counter-clockwise rings going up"""
        n = len(rings[0]); P = [p for r in rings for p in np.asarray(r, float)]; F = []
        for i in range(len(rings)-1):
            for j in range(n): a, b = i*n+j, i*n+(j+1) % n; F += [[a, b, b+n], [a, b+n, a+n]]
        for on, r, o, flip in ((cap0, rings[0], 0, 1), (cap1, rings[-1], (len(rings)-1)*n, 0)):
            if on: c = len(P); P.append(np.asarray(r, float).mean(0)); F += [[c, o+(j+1) % n, o+j] if flip else [c, o+j, o+(j+1) % n] for j in range(n)]
        s.mesh(P, F, mat, layer, crease)
    def at(s, x=0, y=0, z=0, rot=0):
        a = np.radians(rot); T = np.eye(4); T[:2, :2] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]; T[:3, 3] = x, y, z
        return _XF(s, T)

class _XF:
    def __init__(s, m, T): s.m, s.T = m, T
    def __enter__(s): s.old = s.m.xf; s.m.xf = s.old@s.T; return s.m
    def __exit__(s, *a): s.m.xf = s.old

AX = {'z': np.eye(3), 'x': np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]), 'y': np.array([[0, 1., 0], [0, 0, 1], [1, 0, 0]]),
      '-x': np.array([[0, 0, -1.], [0, 1, 0], [1, 0, 0]]), '-y': np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]), '-z': np.array([[1., 0, 0], [0, -1, 0], [0, 0, -1]])}
def trimesh_flip(p): return Polygon([(x, -y) for x, y in p.exterior.coords], [[(x, -y) for x, y in r.coords] for r in p.interiors])

# ---- signed distance helpers (P: ...x3)
def polygonize(fn, lo, hi, h, faces=None):
    lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi-lo)/h).astype(int)+1
    g = np.stack(np.meshgrid(*[lo[i]+h*np.arange(n[i]) for i in range(3)], indexing='ij'), -1)
    V, F, _, _ = marching_cubes(fn(g), 0, spacing=(h,)*3); V = V+lo; F = F[:, ::-1]
    m = trimesh.Trimesh(V, F, process=True)
    if m.volume < 0: F = F[:, ::-1]
    if faces and len(F) > faces: V, F = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int32), target_count=faces)
    return V, F
def sm(a, b, k): h = np.clip(.5+.5*(b-a)/k, 0, 1); return b+(a-b)*h-k*h*(1-h)
def rbox(P, lo, hi, r): lo, hi = np.array(lo), np.array(hi); q = np.abs(P-(lo+hi)/2)-(hi-lo)/2+r; return np.linalg.norm(np.maximum(q, 0), axis=-1)+np.minimum(q.max(-1), 0)-r
def ell(P, c, r): r = np.array(r); q = (P-np.array(c)); a = np.linalg.norm(q/r, axis=-1); b = np.linalg.norm(q/r**2, axis=-1); return a*(a-1)/np.maximum(b, 1e-6)
def cone(P, a, b, ra, rb, sq=(1, 1, 1)):
    q = np.array(sq); P = P*q; a, b = np.array(a)*q, np.array(b)*q; ab = b-a; t = np.clip(((P-a)@ab)/(ab@ab), 0, 1); return np.linalg.norm(P-a-t[..., None]*ab, axis=-1)-(ra+(rb-ra)*t)

class top:
    """everything drawn inside goes with the ceiling layer"""
    def __init__(s, m): s.m = m
    def __enter__(s): s.m.force = 'top'
    def __exit__(s, *a): s.m.force = None

def rrect(x0, y0, x1, y1, r, z, n=12):
    """rounded rectangle contour, counter-clockwise"""
    P = []
    for cx, cy, a0 in ((x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180), (x1-r, y0+r, 270)):
        for a in np.radians(np.linspace(a0, a0+90, n)): P.append((cx+r*np.cos(a), cy+r*np.sin(a), z))
    return np.array(P)
def dshape(a, b, cy, hw, y0, y1, z, n=64):
    """ellipse blended into a straight back (toilet outline), sampled by angle"""
    from shapely.ops import unary_union
    t = np.linspace(0, 2*np.pi, 121)[:-1]; H = unary_union([Polygon(np.c_[a*np.cos(t), cy+b*np.sin(t)]), sbox(-hw, y0, hw, y1).buffer(-.02).buffer(.02)]).convex_hull; c = np.array([0, (y0+cy+b)/2]); P = []
    from shapely.geometry import LineString
    for q in np.linspace(0, 2*np.pi, n+1)[:-1]: g = H.exterior.intersection(LineString([c, c+3*np.array([np.cos(q), np.sin(q)])])); g = np.array(getattr(g, 'geoms', [g])[0].coords)[0]; P.append((*g, z))
    return np.array(P)
