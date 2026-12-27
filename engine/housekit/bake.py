"""Lightmap layout, receiver sampling and directional filtering."""
import os
import subprocess
import time
from pathlib import Path
import numpy as np
from . import floors
from .export import geometry_rows
from .worker import tangent_axes


def oidn(img, normal, lib):
    """Filter linear light with surface normals as a guide."""
    import ctypes as C
    o = C.CDLL(str(lib))
    o.oidnNewDevice.restype = C.c_void_p; o.oidnNewFilter.restype = C.c_void_p; o.oidnNewFilter.argtypes = [C.c_void_p, C.c_char_p]
    for f in ('oidnCommitDevice', 'oidnCommitFilter', 'oidnExecuteFilter', 'oidnReleaseFilter', 'oidnReleaseDevice'): getattr(o, f).argtypes = [C.c_void_p]
    o.oidnSetSharedFilterImage.argtypes = [C.c_void_p, C.c_char_p, C.c_void_p, C.c_int]+[C.c_size_t]*5
    o.oidnGetDeviceError.argtypes = [C.c_void_p, C.POINTER(C.c_char_p)]
    dev = o.oidnNewDevice(1); o.oidnCommitDevice(dev); flt = o.oidnNewFilter(dev, b'RT')
    a = np.ascontiguousarray(img, np.float32); out = np.zeros_like(a); h, w = a.shape[:2]
    o.oidnSetFilterBool.argtypes = [C.c_void_p, C.c_char_p, C.c_bool]; o.oidnSetFilterBool(flt, b'hdr', True)
    nm = np.ascontiguousarray(normal, np.float32); flat = np.full_like(a, .7)
    for name, arr in ((b'color', a), (b'albedo', flat), (b'normal', nm), (b'output', out)): o.oidnSetSharedFilterImage(flt, name, arr.ctypes.data, 3, w, h, 0, 0, 0)
    o.oidnCommitFilter(flt); o.oidnExecuteFilter(flt); msg = C.c_char_p()
    if o.oidnGetDeviceError(dev, C.byref(msg)): raise RuntimeError(f'OIDN: {msg.value}')
    o.oidnReleaseFilter(flt); o.oidnReleaseDevice(dev); return out


def denoiser():
    # The optional rendering wheel bundles a CPU filter on some platforms.
    exe = Path(os.environ.get("BLENDER", ".venv-render/bin/python")).absolute()
    for root in exe.parent.parent.glob("lib/python*/site-packages/bpy/lib"):
        for name in ("libOpenImageDenoise.dylib", "libOpenImageDenoise.so.2"):
            if (root/name).is_file():
                return root/name
    return None


def trace(work, state, **data):
    scene, result = work/"scene.npz", work/"light.npy"
    np.savez(scene, **data)
    exe = Path(os.environ.get("BLENDER", ".venv-render/bin/python")).absolute()
    script = Path(__file__).with_name("worker.py")
    if not exe.is_file():
        raise FileNotFoundError("Set BLENDER to the render interpreter or executable")
    args = (["-I", "-B", script] if "python" in exe.name.lower() else
            ["--background", "--factory-startup", "--python-exit-code", "1", "--python", script, "--"])
    result.unlink(missing_ok=True)
    subprocess.run([exe, *args, scene, result], check=True, cwd=work)
    return np.load(result)


class BakeLayers:
    """One shared atlas, but separate ray scenes for the room and each choice.

    Receivers keep their atlas/vertex order. Each ray scene includes the room
    plus at most one choice. Map its hit ids back to the common triangle list.
    """
    def __init__(self, floor, charts, texels, vx, nR):
        self.tags = [None, *getattr(floor, 'optFoot', {})]
        self.receivers = np.zeros(nR, np.int16)
        start = 0
        for a, pixels in zip(charts, texels, strict=True):
            self.receivers[start:start+len(pixels)] = self.tags.index(a.get('opt'))
            start += len(pixels)
        for a in vx:
            if 'r' in a:
                start, count = a['r']
                self.receivers[start:start+count] = self.tags.index(a.get('opt'))
        self.blocks = []

    def occluder(self, a):
        self.blocks.append((len(a['f']), self.tags.index(a.get('opt')), a['layer'] == 'top'))

    def build(self, pv, pf):
        import open3d as o3d
        counts, owners, top = zip(*self.blocks)
        owners = np.repeat(owners, counts)
        self.top = np.repeat(top, counts)
        self.triangles, self.scenes = [], []
        for slot in range(len(self.tags)):
            ids = np.flatnonzero((owners == 0) | (owners == slot))
            scene = o3d.t.geometry.RaycastingScene(nthreads=2)
            scene.add_triangles(o3d.core.Tensor(pv), o3d.core.Tensor(pf[ids]))
            self.triangles.append(ids)
            self.scenes.append(scene)

    def batches(self, idx, chunk):
        for slot in range(len(self.tags)):
            part = idx if len(self.tags) == 1 else idx[self.receivers[idx] == slot]
            for i in range(0, len(part), chunk):
                yield slot, part[i:i+chunk]

    def cast(self, slot, rays):
        import open3d as o3d
        scene = self.scenes[slot]
        hit = scene.cast_rays(o3d.core.Tensor(rays))
        pid = hit['primitive_ids'].numpy()
        ok = pid != scene.INVALID_ID
        pid[ok] = self.triangles[slot][pid[ok]]
        return hit

    def hidden_by_top(self, P, N, idx):
        mask = np.zeros(len(P), bool)
        for slot, j in self.batches(idx, 250_000):
            pid = self.cast(slot, np.c_[P[j], N[j]])['primitive_ids'].numpy()
            ok = pid != self.scenes[slot].INVALID_ID
            mask[j[ok]] = self.top[pid[ok]]
        return idx[mask[idx]]


def closets(floor):
    """[(plan polygon, ids of the shut indoor doors that close it off)] for rooms nobody walks into."""
    from shapely.geometry import box
    shut = {k: d for k, d in getattr(floor, 'doors', {}).items() if d['shut'] and not d['ext']}; out = []
    for r in floor.rooms:
        ids = {k for k, d in shut.items() if not r.walk and r.poly.distance(box(d['span'][0], d['lo'], d['span'][1], d['hi']) if d['axis'] == 'x' else box(d['lo'], d['span'][0], d['hi'], d['span'][1])) < .08}
        if ids: out.append((r.poly, ids))
    return out


def face_out(floor, E, charts, VX, P, N):
    """A door drawn open has faces turned to a wall; shut, they are in the open.  Give a face much darker than the
    walls round the doorway their light instead."""
    leaf = np.zeros(len(E), bool)
    for a in charts: leaf[a['ix']] = bool(a.get('door'))
    for a in VX:
        if a.get('door') and 'r' in a: leaf[a['r'][0]:a['r'][0]+a['r'][1]] = True
    wall = ~leaf & (np.abs(N[:, 2]) < .3) & (P[:, 2] > 1.) & (P[:, 2] < 1.8)
    for key, d in getattr(floor, 'doors', {}).items():
        if d['shut']: continue
        parts = [a for a in charts if a.get('door') == key and a['whole'].area > .1]
        t = np.radians(d['closed']); mid = np.array(d['pivot'])+np.array([np.cos(t), np.sin(t)])*d['w']/2
        near = wall & (np.linalg.norm(P[:, :2]-mid, axis=1) < d['w']/2+.3)
        if not parts or near.sum() < 50: continue
        ref = np.percentile(E[near], 60, axis=0); top_ = ref.mean()
        for a in parts:
            if np.median(E[a['ix']].mean(1)) < .7*top_: E[a['ix']] = ref*.85
        for a in VX:
            if a.get('door') == key and 'r' in a:
                q = slice(a['r'][0], a['r'][0]+a['r'][1]); low = E[q].mean(1) < .4*top_; e = E[q]; e[low] = ref*.6


def direction_map(outdir, state, charts, W, H, TI, N, E, tilted, known):
    from PIL import Image
    from scipy.ndimage import gaussian_filter, distance_transform_edt
    # One sample per 2x2 texels. Blur radiance before division, strictly within each chart.
    idx = np.flatnonzero(((TI%2)==0) & ((TI//W%2)==0) & known[TI])
    n = N[idx]
    x, y = tangent_axes(n)
    a,b,c,d = tilted[idx].T
    slope = ((a-b)[:,None]*x + (c-d)[:,None]*y)*np.sqrt(.5)
    e = E[idx] @ np.array([.2126,.7152,.0722],np.float32)
    # For a uniform hemisphere the tilted/flat ratio is (1+cos)/2. For a
    # frontal beam it's cos. Their difference estimates the axial component.
    axial = (.853553*e-(a+b+c+d)*.25)/.146447
    raw = np.zeros((H//2,W//2,6),np.float32)
    raw[TI[idx]//W//2,TI[idx]%W//2] = np.column_stack((slope,axial,e,np.ones(len(idx))))
    atlas = np.zeros((H//2,W//2,3),np.float32)
    occ = np.zeros(atlas.shape[:2],bool)
    for ch in charts:
        u,v = ch['at']; w,h = ch['n2']
        sl = np.s_[v//2:(v+h+1)//2,u//2:(u+w+1)//2]
        f = gaussian_filter(raw[sl],(1.32,1.32,0),mode='nearest')
        valid = f[:,:,5]>.01
        if not valid.any(): continue
        if not valid.all(): f = f[tuple(distance_transform_edt(~valid,return_distances=False,return_indices=True))]
        g = f[:,:,:4]/np.maximum(f[:,:,4:5]+.014*f[:,:,5:],1.e-6)
        # The opposite tilted sample can clip at grazing angles. Keep a small
        # positive normal component then, to bound the horizon response.
        tangent = g[:,:,:3]
        mag = np.linalg.norm(tangent,axis=2,keepdims=True)
        forward = np.clip(g[:,:,3:4],.32*mag,.96)
        normal = np.array([0,0,1]) if ch.get('drape') else ch['n']
        vec = tangent + normal*forward
        atlas[sl] = vec / np.maximum(1.,np.linalg.norm(vec,axis=2,keepdims=True))
        occ[sl] = True
    # Half-resolution charts still have two texels of separation. Dilate one
    # texel for bilinear filtering and encode without chroma subsampling.
    dist, ii = distance_transform_edt(~occ,return_indices=True)
    atlas = np.where((dist<=1.5)[:,:,None],atlas[tuple(ii)],0.)
    path = outdir/f'{state}-dir.webp'
    for steps in (63,31,15):
        values = np.round(atlas*steps)*(127/steps)
        Image.fromarray(np.rint(128+values).astype('uint8')).save(path.with_suffix('.part'),format='WEBP',lossless=True,method=4)
        if path.with_suffix('.part').stat().st_size < 3_000_000: break
    path.with_suffix('.part').replace(path)
    print(f'  direction {path.stat().st_size/1e6:.3f} MB, {steps} steps per sign',flush=True)



def bake(project, F, state, outdir, work):
    mt = project.materials
    import json, open3d as o3d, shapely, trimesh
    from scipy.ndimage import gaussian_filter, distance_transform_edt
    from scipy.spatial import cKDTree
    from PIL import Image
    T0 = time.time()
    rng = np.random.default_rng(1)
    m, SUN = F.m, F.sun
    D = float(project.quality.get("density", 24))
    samples = vsamples = int(project.quality.get("samples", 32))
    if min(D, samples) <= 0: raise ValueError("Expected positive density and samples")
    solar = project.sun
    path = outdir/"daylight.webp"
    daylight = (np.exp2(np.asarray(Image.open(path),np.float32)*(8/255))-1)/16
    WARM = np.array([1, .925, .82]); SCALE = 3.0
    BOUNCE = lambda mat: (lambda a: a*.55+a.mean()*.45)(mt.albedo(mat))*1.08   # keep some colour bleed, not a brown cast
    # ---- split planar faces into lightmap charts and vertex-lit pieces
    lm, vx = [], []
    for a in m.faces:
        if a['mat'] in ('glass', 'glow') or a['flat'] is not None: vx.append(a); continue
        a['pos'] = np.asarray(a['pos'])
        whole = a['parent'][1] if a['parent'] else a['poly']; x0, y0, x1, y1 = whole.bounds; w, h = x1-x0, y1-y0
        if a['mat'] == 'mirror': vx.append(a); continue
        if min(w, h) > .11 and whole.area > .03:
            d_ = D
            a['b'] = (x0, y0, w, h); a['whole'] = whole; a['n2'] = (int(np.ceil(w*d_))+1, int(np.ceil(h*d_))+1); a['d'] = d_; lm.append(a)
        else: vx.append(a)
    W = int(project.quality.get("atlas", 1024))
    if W < 128 or W > 4096 or W % 16:
        raise ValueError("Atlas width must be a multiple of 16 from 128 to 4096")
    pad = 4
    while True:
        order = sorted(range(len(lm)), key=lambda i: -lm[i]['n2'][1]); x = y = rowh = 0; seen = {}; charts = []
        for i in order:
            k = lm[i]['parent'] and lm[i]['parent'][0]
            if k in seen: lm[i]['at'] = seen[k]; continue
            w, h = lm[i]['n2']
            if x+w+pad > W: x = 0; y += rowh+pad; rowh = 0
            lm[i]['at'] = (x, y); charts.append(lm[i])
            if k: seen[k] = (x, y)
            x += w+pad; rowh = max(rowh, h)
        H = int(np.ceil((y+rowh+pad)/16)*16)
        widest = max(a['n2'][0] for a in charts)+pad
        if H <= W and widest <= W: break
        shrink = min(np.sqrt(W/H), W/widest)*.97
        D *= shrink
        if D < 1: raise ValueError('Cannot pack charts at even 1 pixel/m')
        for a in lm:
            a['d'] *= shrink
            a['n2'] = tuple(int(np.ceil(x*a['d']))+1 for x in a['b'][2:])
    # ---- receivers
    TP, TN, TI, border = [], [], [], []
    for a in charts:
        x0, y0, w, h = a['b']; nx, ny = a['n2']; s = np.linspace(0, 1, nx)*w; t = np.linspace(0, 1, ny)*h; e = .004; S, T = np.meshgrid(np.clip(s, e, w-e)+x0, np.clip(t, e, h-e)+y0)
        ok = shapely.contains_xy(a['whole'].buffer(.6/a['d']), S, T) if a['whole'].area < w*h*.995 else np.ones_like(S, bool)
        # The extra half texel around an irregular face may see the sun through
        # a ceiling or jamb. Fill from the room side, as for inset rectangle edges.
        if a['whole'].area < w*h*.995:
            inside = shapely.contains_xy(a['whole'].buffer(-.0035), S, T)
            j, i = np.nonzero(ok & ~inside)
            border.append((a['at'][1]+j)*W+a['at'][0]+i)
        j, i = np.nonzero(ok); TP.append(a['o']+S[ok][:, None]*a['u']+T[ok][:, None]*a['v']+a['n']*.0025); TN.append(np.broadcast_to(a['n'], (len(i), 3))); TI.append((a['at'][1]+j)*W+a['at'][0]+i)
    nT = sum(map(len, TP))
    VX = []  # every vertex-lit piece: pos, normal, faces, uv, mat, layer, flat
    for a in vx:
        p, f, uv = a['pos'], a['f'], a['uv']; big = a['flat'] is None and max(np.ptp(p, 0)) > .3
        if big:
            v, f2 = trimesh.remesh.subdivide_to_size(p, f, .25, max_iter=14); v = np.asarray(v); u2 = np.c_[(v-a['o'])@a['u'], (v-a['o'])@a['v']]; uv = u2+(a['uv'][0]-a['v2'][0]); p, f = v, np.asarray(f2)
        VX.append(dict(swap=a.get('swap'), opt=a.get('opt'), door=a.get('door'), p=p, n=np.broadcast_to(a['n'], p.shape), f=f, uv=uv, mat=a['mat'], layer=a['layer'], flat=a['flat'], c=p.mean(0), par=a['parent'] and a['parent'][0], thin=np.ptp(a['v2'], 0).min() < .035))
    for a in m.meshes:
        n = np.nan_to_num(a['n']); ax = np.abs(n).argmax(1); p = a['pos']; uv = np.where((ax == 2)[:, None], p[:, :2], np.where((ax == 0)[:, None], p[:, [1, 2]], p[:, [0, 2]]))
        VX.append(dict(swap=a.get('swap'), opt=a.get('opt'), door=a.get('door'), p=p, n=n, f=a['f'], uv=uv, mat=a['mat'], layer=a['layer'], flat={'glow': 1.6, 'lamp': .8}.get(a['mat']), c=None))
    def along(a):                                            # moulding strips: read the light a few centimetres in from an end that is buried in a sill or a ceiling
        p, f = a['p'], a['f']; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); d = p[e[:, 1]]-p[e[:, 0]]; L = np.linalg.norm(d, axis=1); out = np.zeros_like(p)
        k = np.argsort(L); k = k[L[k] > .12]; out[e[k, 0]] = d[k]*np.minimum(.04/L[k], .25)[:, None]; return out
    off = 0
    for a in VX:
        if a['flat'] is None and a['mat'] not in ('glass', 'glow'):
            ext_ = np.ptp(a['p'], 0); ins = np.zeros(3) if a['c'] is None else np.clip(a['c']-a['p'], -1, 1)*np.where(ext_ > .7*ext_.max(), 1, 0); ins = np.clip(ins, -.03, .03)+(0 if a['c'] is None else np.clip(a['c']-a['p'], -.002, .002)); ins = along(a) if a['c'] is None else ins; TP.append(a['p']+a['n']*.004+ins); TN.append(a['n']); a['r'] = (nT+off, len(a['p'])); off += len(a['p'])
    P, N = np.concatenate(TP).astype(np.float32), np.concatenate(TN).astype(np.float32); nR = len(P)
    OUT = ~shapely.contains_xy(shapely.Polygon(F.outline).buffer(-.001), P[:, 0], P[:, 1])   # surfaces that see the open sky directly
    for g in F.outside: OUT |= shapely.contains_xy(g.buffer(.003), P[:, 0], P[:, 1])
    OUT = OUT.astype(np.float32)
    # ---- occluders
    layers = BakeLayers(F, charts, TI, VX, nR)
    counts = [len(q) for q in TI]
    TI = np.concatenate(TI)
    pv, pf, talb, base, leaves = [], [], [], 0, []
    for a in lm:
        x0, y0, w, h = a['b']; nx, ny = a['n2']; q = np.c_[(a['v2'][:, 0]-x0)/w*(nx-1)+a['at'][0], (a['v2'][:, 1]-y0)/h*(ny-1)+a['at'][1]]; a['tx'] = q
        if a['layer'] == 'next': continue      # hidden in the 3D view, so they must not leave their shadow behind
        k = len(a['f']); pv.append(a['pos']); pf.append(a['f']+base); base += len(a['pos'])
        layers.occluder(a); talb.append(np.broadcast_to(BOUNCE(a['mat']), (k, 3))); leaves += [a.get('door')]*k
    for a in VX:
        if a['mat'] in ('glass', 'glow') or a['layer'] in ('cap', 'roof', 'next'): continue
        k = len(a['f']); pv.append(a['p']); pf.append(a['f']+base); base += len(a['p']); layers.occluder(a); al = BOUNCE(a['mat'])*(.6 if mt.M[a['mat']][3] else 1); talb.append(np.broadcast_to(al, (k, 3))); leaves += [a.get('door')]*k
    pv, pf = np.concatenate(pv).astype(np.float32), np.concatenate(pf).astype(np.uint32); talb = np.concatenate(talb).astype(np.float32); fn = np.cross(pv[pf[:, 1]]-pv[pf[:, 0]], pv[pf[:, 2]]-pv[pf[:, 0]])
    layers.build(pv, pf)

    del TP, TN
    print(f'{state}: {len(charts)} charts, {W}x{H} at {D:.1f} px/m, {nR/1e6:.2f}M receivers, {len(pf)} tris, layout {time.time()-T0:.1f}s', flush=True)
    portals = np.array([[w[k] for k in ('k','a','b','c','z0','z1','n')] for w in F.portals], float).reshape(-1,7)

    tilted = np.zeros((nT,4),np.float32)
    sample = (TI%2==0) & (TI//W%2==0)
    E = np.empty((nR, 3), np.float32); behind = closets(F); leaves = np.array([q or '' for q in leaves])
    for slot, tag in enumerate(layers.tags):
        idx = np.flatnonzero(layers.receivers == slot)
        if not len(idx): continue
        # The inside of a closet is traced again with its shut door out of the way, so it isn't black when
        # the page opens it.  Only there: everywhere else the door stays, and its lamps don't leak out.
        parts = [(idx, layers.triangles[slot], '')]; rest = np.ones(len(idx), bool)
        for c, (poly, ids) in enumerate(behind):
            inner = rest & shapely.contains_xy(poly.buffer(.004), P[idx, 0], P[idx, 1]); rest &= ~inner
            faces = layers.triangles[slot]; faces = faces[~np.isin(leaves[faces], list(ids))]
            parts.append((idx[inner], faces, f'-c{c}'))
        parts[0] = (idx[rest], layers.triangles[slot], '')
        print('  lighting', tag or 'room', flush=True)
        for part, faces, suffix in parts:
            if not len(part): continue
            pick = np.flatnonzero(sample[part[:part.searchsorted(nT)]])
            light = trace(work, (state if not slot else f'{state}-{slot}')+suffix, pv=pv, pf=pf[faces], talb=talb[faces],
                          P=P[part], N=N[part], lights=np.array(F.lights, float).reshape(-1,6), portals=portals,
                          nT=part.searchsorted(nT), sun=bool(SUN), opened=False, warm=WARM,
                          daylight=daylight, solar=solar, pick=pick, dsamples=min(128,samples),
                          samples=samples, vsamples=vsamples)
            if light.shape != (len(part)+4*len(pick),3) or not np.isfinite(light).all() or light.max() <= 0:
                raise ValueError(f'Invalid Cycles output for {tag or state}')

            E[part] = light[:len(part)]
            tilted[part[pick]] = (light[len(part):] @ np.array([.2126,.7152,.0722],np.float32)).reshape(-1,4)
    np.maximum(E, 0, out=E)
    # An open closet is dimmer than the room in front of it.
    if behind:
        walls = np.abs(N[:, 2]) < .5; ref = np.median(E[walls].mean(1))
        for poly, _ in behind:
            inner = shapely.contains_xy(poly.buffer(.004), P[:, 0], P[:, 1]); level = np.median(E[inner & walls].mean(1)) if (inner & walls).any() else 0
            if level > .7*ref: E[inner] *= .7*ref/level
    # ---- indoors, the few surfaces that stick out past the walls also see the sky
    ray_rng = np.random.default_rng(3)
    def rays_from(idx, n_rays, chunk=50_000):
        for slot, j in layers.batches(idx, chunk):
            q = len(j); n = N[j].astype(np.float32)
            k = np.arange(n_rays); u1 = ((k+.5)/n_rays+ray_rng.random((q, 1))/n_rays) % 1; u2 = (k*.61803398875+ray_rng.random((q, 1))) % 1; r = np.sqrt(u1); ph = 2*np.pi*u2
            sg = np.where(n[:, 2] >= 0, 1., -1.); a = -1/(sg+n[:, 2]); bb = n[:, 0]*n[:, 1]*a
            t1 = np.stack([1+sg*n[:, 0]**2*a, sg*bb, -sg*n[:, 0]], -1); t2 = np.stack([bb, sg+n[:, 1]**2*a, -n[:, 1]], -1)
            d = (r*np.cos(ph))[..., None]*t1[:, None]+(r*np.sin(ph))[..., None]*t2[:, None]+np.sqrt(1-u1)[..., None]*n[:, None]
            ray = np.empty((q*n_rays, 6), np.float32); ray[:, :3] = np.repeat(P[j], n_rays, 0); ray[:, 3:] = d.reshape(-1, 3)
            yield j, ray, layers.cast(slot, ray)
    for j, ray, hit in rays_from(np.nonzero(OUT > 0)[0], 48):
        miss = hit['primitive_ids'].numpy() == o3d.t.geometry.RaycastingScene.INVALID_ID

        h,w = daylight.shape[:2]
        u = ((.5-np.arctan2(ray[:,4],ray[:,3])/(2*np.pi))*w).astype(int)%w
        v = np.minimum(h-1,(np.arccos(np.clip(ray[:,5],-1,1))*h/np.pi).astype(int))
        E[j] += (miss[:,None]*daylight[v,u]).reshape(len(j),48,3).mean(1)

    # ---- texels that lie inside a solid or flat against something: their value is not real, fill them from around
    buried = np.zeros(nT, bool)
    for j, ray, hit in rays_from(np.arange(nT), 12):
        t = hit['t_hit'].numpy(); pid = hit['primitive_ids'].numpy(); ok = pid != o3d.t.geometry.RaycastingScene.INVALID_ID; back = np.zeros(len(t), bool)
        back[ok] = np.einsum('ij,ij->i', fn[pid[ok].astype(np.int64)], ray[ok, 3:]) > 0
        covered = (t < .012).reshape(len(j), 12).mean(1) > .9; inside = (back & (t < .25)).reshape(len(j), 12).mean(1) > .55
        buried[j] = covered | (inside)
    if border:
        outside = np.zeros(W*H, bool)
        outside[np.concatenate(border)] = True
        buried |= outside[TI]
    print(f'  buried or edge texels {buried.sum()} of {nT}', flush=True)

    denoised = False
    if lib := denoiser():
        print("  HDR filter enabled")
        img = np.zeros((H*W, 3), np.float32); have = np.zeros(H*W, bool); img[TI] = E[:nT]; have[TI[~buried]] = True
        img = img.reshape(H, W, 3); have = have.reshape(H, W)
        for a in charts:
            x, y = a['at']; nx, ny = a['n2']; c = slice(y, y+ny), slice(x, x+nx); k = have[c]
            if k.all() or not k.any(): continue
            ii = distance_transform_edt(~k, return_distances=False, return_indices=True); img[c] = img[c][ii[0], ii[1]]
        occ = np.zeros(H*W, bool); occ[TI] = True; occ = occ.reshape(H, W)
        ii = distance_transform_edt(~occ, return_distances=False, return_indices=True); img = img[ii[0], ii[1]]
        nimg = np.zeros((H*W, 3), np.float32); nimg[TI] = N[:nT]; nimg = nimg.reshape(H, W, 3)[ii[0], ii[1]]
        try:
            E[:nT] = np.maximum(oidn(img, nimg, lib).reshape(-1, 3)[TI], 0)
            denoised = True
        except (OSError, AttributeError, RuntimeError) as exc:
            print("  Using chart filter only", exc)
        del img, nimg, ii, occ, have

    start = 0
    for a, n_ in zip(charts, counts): a['ix'] = np.arange(start, start+n_); start += n_

    # ---- vertex-lit pieces: average with neighbours that face the same way
    for slot in range(len(layers.tags)):
        ids = np.flatnonzero(layers.receivers[nT:] == slot)+nT
        if not len(ids): continue
        p, n, e = P[ids], N[ids], E[ids]; tree = cKDTree(p)
        for i in range(0, len(p), 200_000):
            d, j = tree.query(p[i:i+200_000], k=24, distance_upper_bound=.075, workers=2); ok = np.isfinite(d); j = np.where(ok, j, 0)
            w = ok*np.exp(-(np.where(ok, d, 0)/.037)**2)*np.clip(np.einsum('ij,ikj->ik', n[i:i+200_000], n[j]), 0, 1)**10
            w[d == 0] = np.maximum(w[d == 0], 1e-3)
            E[ids[i:i+len(d)]] = (w[..., None]*e[j]).sum(1)/np.maximum(w.sum(1), 1e-9)[:, None]
    # Wide lofts have a fan of long triangles across the cap. A single
    # noisy sample at the rim can shade a whole wedge. Smooth over a
    # wider patch on that same mesh, respecting creases and opposite sides.
    for a in VX:
        if 'r' not in a or a['c'] is not None: continue
        p, n = a['p'], a['n']
        if len(p) < 25 or np.sort(np.ptp(p, axis=0))[-2] < .30: continue
        if np.bincount(a['f'].ravel()).max() < 12: continue
        start, count = a['r']
        light = E[start:start+count]
        d, j = cKDTree(p).query(p, k=min(64, count), distance_upper_bound=.24)
        j = np.where(np.isfinite(d), j, 0)
        cosine = np.clip(np.einsum('ij,ikj->ik', n, n[j]), 0, 1)
        w = np.exp(-(d/.13)**2)*cosine**18
        light[:] = (.1*light+(w[..., None]*light[j]).sum(1))/(.1+w.sum(1)[:, None])
    print(f'  light ready {time.time()-T0:.0f}s', flush=True)

    for a in VX:
        if 'r' in a and a['c'] is not None: q = slice(a['r'][0], a['r'][0]+a['r'][1]); e = E[q]; l_ = e.mean(1); hi = np.percentile(l_, 80); e[:] = .2 if hi < .05 else e; bad = l_ < .22*hi; e[bad] = e[~bad].mean(0)*.6 if (~bad).any() else e[bad]
    # long strips have light only at their ends: an end that touches something else must not blacken the whole length
    for a in VX:
        if 'r' not in a or a['c'] is not None: continue
        f_ = a['f']; p_ = a['p']; el = np.linalg.norm(p_[f_]-p_[np.roll(f_, 1, 1)], axis=2).max(1)
        if el.max() < .15: continue
        q = np.arange(a['r'][0], a['r'][0]+a['r'][1]); v_ = np.zeros(len(p_), bool); v_[f_[el > .15].ravel()] = True; l_ = E[q].mean(1); hi = np.percentile(l_[v_], 75)
        if hi < .02: continue
        lo = np.maximum(l_, .42*hi); tone = E[q][v_].mean(0); tone = tone/max(tone.mean(), 1e-6); w_ = v_ & (l_ < .42*hi); E[q[w_]] = lo[w_][:, None]*tone
    # thin edges next to a window would sparkle: hold them near the light level around them; then join the halves of pieces cut at 1.9 m
    top_ = 1.3*np.percentile(E[:nT][layers.receivers[:nT] == 0].mean(1), 75); weld = {}
    for a in VX:
        if 'r' not in a or a['c'] is None: continue
        q = slice(a['r'][0], a['r'][0]+a['r'][1])
        if a['thin']: l_ = E[q].mean(1); E[q] *= np.minimum(1, top_/np.maximum(l_, 1e-6))[:, None]
        if a['par']:
            for i, v in enumerate(np.round(a['p'], 3)): weld.setdefault((a['par'], *v.tolist()), []).append(a['r'][0]+i)
    for ix in weld.values():
        if len(ix) > 1: E[ix] = E[ix].mean(0)
    face_out(F, E, charts, VX, P, N)
    # ---- filter inside each chart, grow edges
    hid = np.nonzero((E[:nT].max(1) < .012) & (P[:nT, 2] < 2.0))[0]                    # only where the thing in front is not drawn when the walls are cut
    hid = layers.hidden_by_top(P, N, hid)
    known = np.zeros(H*W, bool); known[TI[~buried]] = True; known[TI[hid]] = False; print(f'  uncovered texels {len(hid)}  thin cap {top_:.2f}')
    def fill(f, k):
        out, w = f*k[..., None], k.copy()
        for sg in (1.5, 4, 10, 25):
            if (w > 0).all(): break
            g = gaussian_filter(k, sg, mode='nearest'); n = np.stack([gaussian_filter(f[..., c]*k, sg, mode='nearest') for c in range(3)], -1)/np.maximum(g, 1e-6)[..., None]; m_ = (w == 0) & (g > .02); out[m_] = n[m_]; w[m_] = 1
        if not (w > 0).all() and (w > 0).any(): ii = distance_transform_edt(w == 0, return_distances=False, return_indices=True); out = out[ii[0], ii[1]]
        return out

    # An edge-aware pass within each
    # chart treats residual low-contrast noise on narrow strips and at seams.
    # Use the local variance of a prefiltered guide to preserve hard shadows.
    raw = np.zeros((H*W, 3), np.float32)
    raw[TI] = E[:nT]
    raw = raw.reshape(H, W, 3)
    kn = known.reshape(H, W)
    res = np.zeros_like(raw)
    for a in charts:
        x, y = a['at']; nx, ny = a['n2']; c = slice(y, y+ny), slice(x, x+nx)
        k = kn[c].astype(np.float32)
        if not k.any():
            res[c] = raw[c]
            continue
        def blur(s, sigma):
            g = np.maximum(gaussian_filter(k, sigma), 1e-6)
            return gaussian_filter(s*k, sigma)/g
        light = raw[c]
        f = np.stack([blur(v, .62 if denoised else 1.05) for v in light.transpose(2,0,1)], axis=-1)
        radius = max(1.2 if denoised else 2.1, .027*a['d'])
        guide = blur(f.mean(2), 1.1)
        mu = blur(guide, radius)
        variance = np.maximum(0., blur(guide**2, radius)-mu**2)
        weight = 1/(1+(variance/(.006+.08*mu)**2)**2)
        for v in f.transpose(2,0,1):
            v += weight*(blur(v, radius)-v)
        if not k.all(): f = fill(f, k)
        res[c] = f
    fl = np.concatenate([raw[a['at'][1]:a['at'][1]+a['n2'][1], a['at'][0]:a['at'][0]+a['n2'][0]].reshape(-1, 3) for a in charts if a.get('drape') or a['n'][2] > .9]).mean(1); fl = fl[fl > 0]
    print('  floor light p10/50/90/99', np.percentile(fl, [10, 50, 90, 99]).round(2)); occ = res.max(-1) > 0; ii = distance_transform_edt(~occ, return_distances=False, return_indices=True); d = distance_transform_edt(~occ); res = np.where((d <= 2)[..., None], res[ii[0], ii[1]], .4)
    enc = lambda e: np.clip(np.sqrt(np.maximum(e, 0)/SCALE)*255+.5, 0, 255).astype(np.uint8)
    outdir.mkdir(parents=True, exist_ok=True); lm8 = np.clip(np.sqrt(np.maximum(res, 0)/SCALE)*255+rng.random((H, W, 1))-.0, 0, 255).astype(np.uint8)   # grain instead of banding
    # Stage both files locally, so replacing a symlink in a comparison page
    # never changes its original target.
    direction_map(outdir,state,charts,W,H,TI,N,E,tilted,known)
    atlas = outdir/f'{state}-light.webp'
    geometry = outdir/f'{state}.json'
    Image.fromarray(lm8).save(atlas.with_suffix('.part'), format='WEBP', lossless=True, quality=60, method=4)
    # ---- export, one group per layer + texture
    far = max(float(np.abs(np.asarray(a['pos'])).max()) for a in [*m.faces, *m.meshes]); POS = max(.0005, np.ceil(far/32700*1e5)/1e5)        # metres per position step; 16 bits must reach the farthest twig
    # what a camera would do in each room: brighten its walls and ceiling to the same level and take out about half of the lamps' warm cast
    def camera(ok):
        if ok.sum() < 40: return None
        e = E[:nT][ok]; e = e[e.max(1) > .004]
        if len(e) < 40: return None
        g = np.median(e, 0); w = (g.mean()/g)**.55; w /= w@[.2126, .7152, .0722]; return round(float(np.clip(.43/np.median(e.mean(1)), .62, 2.3)), 3), w.astype(float).round(4).tolist()
    side = (layers.receivers[:nT] == 0) & (N[:nT, 2] < .5) & (P[:nT, 2] > .3); CAM = [camera(side & shapely.contains_xy(r.poly.buffer(.05), P[:nT, 0], P[:nT, 1])) for r in F.rooms]; whole = camera(side & (OUT[:nT] < .5)) or (1., [1., 1., 1.])
    for r, c in zip(F.rooms, CAM): print(f'    {r.name or r.id}: {c}')
    print('  camera', whole)
    recs = geometry_rows(lm, VX, E, POS, W, H, enc, mt)
    mirrors = [dict(o=np.round(a['o']+a['u']*a['v2'][:, 0].min()+a['v']*a['v2'][:, 1].min(), 4).tolist(), u=np.round(a['u'], 4).tolist(), v=np.round(a['v'], 4).tolist(), w=round(float(np.ptp(a['v2'][:, 0])), 4), h=round(float(np.ptp(a['v2'][:, 1])), 4)) for a in m.faces if a['mat'] == 'mirror' and np.ptp(a['v2'], 0).min() > .12 and a['poly'].area > .93*np.prod(np.ptp(a['v2'], 0))]      # flat rectangular ones; round ones keep the room's reflection
    hf = None
    cf = None
    up_ = [a for a in [*m.faces, *m.meshes] if 'ceil' in a['mat'] and np.asarray(a['n']).reshape(-1, 3)[:, 2].min() < -.3]; q_ = o3d.t.geometry.RaycastingScene(nthreads=4)
    for a in up_: q_.add_triangles(o3d.core.Tensor(np.asarray(a['pos'], np.float32)), o3d.core.Tensor(np.asarray(a['f'], np.uint32)))
    lo_, hi_ = np.array(F.outline).min(0), np.array(F.outline).max(0); nx, ny = (np.ceil((hi_-lo_)/.1)+1).astype(int); X_, Y_ = np.meshgrid(lo_[0]+.1*np.arange(nx), lo_[1]+.1*np.arange(ny)); r_ = np.zeros((X_.size, 6), np.float32); r_[:, 0] = X_.ravel()+1e-4; r_[:, 1] = Y_.ravel()+1e-4; r_[:, 2] = .4; r_[:, 5] = 1
    t_ = q_.cast_rays(o3d.core.Tensor(r_))['t_hit'].numpy(); cf = dict(x0=round(float(lo_[0]), 3), y0=round(float(lo_[1]), 3), d=.1, nx=int(nx), ny=int(ny), z=np.where(np.isfinite(t_), np.round((np.where(np.isfinite(t_), t_, 0)+.4)*100), 0).astype(int).tolist())
    meta = dict(layer='meta', scale=SCALE, q=POS, nb=16, mirrors=mirrors, hf=hf, cf=cf, outline=np.round(F.outline, 3).tolist(), rooms=[dict(name=r.name, at=r.label, dims=r.dims, h=r.h, poly=np.round(r.pts, 3).tolist()) for r in F.rooms if r.show and r.label], heights=[dict(poly=np.round(r.pts, 3).tolist(), h=r.h, **(dict(ev=c[0], wb=c[1]) if c else {})) for r, c in zip(F.rooms, CAM)], low=F.low, walk=F.walk(), eye=F.eye, ev=whole[0], wb=whole[1], frame=getattr(F, 'frame', None),
        walls=[np.round(np.array(q.coords)[:-1], 3).tolist() for p in floors.polys(F.W) for q in [p.exterior, *p.interiors]], bounds=np.round(np.r_[np.array(F.outline).min(0), np.array(F.outline).max(0)], 3).tolist())
    meta.update(directional=True, cut=m.cut)
    if getattr(F, 'options', None): meta.update(options=F.options, optFoot=F.optFoot)
    if getattr(F, 'doors', None): meta['doors'] = floors.door_meta(F)
    with open(geometry.with_suffix('.part'), 'w') as f: f.write('[\n'+',\n'.join(json.dumps(r, allow_nan=False, separators=(',', ':')) for r in [meta, *recs])+'\n]\n')
    atlas.with_suffix('.part').replace(atlas)
    geometry.with_suffix('.part').replace(geometry)
    print(f"  done {time.time()-T0:.0f}s: {(outdir/f'{state}.json').stat().st_size/1e6:.2f} MB geometry, {(outdir/f'{state}-light.webp').stat().st_size/1e6:.2f} MB light", flush=True)
