"""Estimate moving shadow direction and softness on a floor grid."""
import json, base64
import numpy as np
import open3d as o3d, shapely
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt
STEP, Z = .15, .35

def floor_light(data, state, x0, y0, nx, ny):
    """baked irradiance of the floor under each grid cell (nan where there is none)"""
    meta, *rows = json.loads((data/f'{state}.json').read_text()); q = meta['q']
    tex = np.asarray(Image.open(data/f'{state}-light.webp').convert('RGB'), float)/255; H, W = tex.shape[:2]
    E = np.full((ny, nx), np.nan); un = lambda s, t: np.frombuffer(base64.b64decode(s), t)
    for r in rows:
        if r['layer'] != 'base' or r.get('opt') or r.get('door'): continue
        p = un(r['p'], np.int16).reshape(-1, 3)*q; f = un(r['f'], np.uint32).reshape(-1, 3); uv = un(r['t'], np.uint16).reshape(-1, 2)/65535; vl = un(r['l'], np.uint8).reshape(-1, 4)
        for tri in f:
            a, b, c = p[tri]
            if abs(a[2]) > .04 or abs(b[2]) > .04 or abs(c[2]) > .04 or vl[tri[0], 3] > 127: continue
            u, v = b[:2]-a[:2], c[:2]-a[:2]; det = u[0]*v[1]-u[1]*v[0]
            if det < 1e-6: continue                                   # upward faces only
            lo = np.minimum(np.minimum(a, b), c); hi = np.maximum(np.maximum(a, b), c)
            i0, i1 = max(int(np.ceil((lo[0]-x0)/STEP)), 0), min(int((hi[0]-x0)/STEP), nx-1); j0, j1 = max(int(np.ceil((lo[1]-y0)/STEP)), 0), min(int((hi[1]-y0)/STEP), ny-1)
            if i1 < i0 or j1 < j0: continue
            X, Y = np.meshgrid(np.arange(i0, i1+1), np.arange(j0, j1+1)); dx, dy = x0+X*STEP-a[0], y0+Y*STEP-a[1]
            s = (dx*v[1]-dy*v[0])/det; t = (u[0]*dy-u[1]*dx)/det; ok = (s >= -.002) & (t >= -.002) & (s+t <= 1.002)
            st = uv[tri[0]]+s[ok][:, None]*(uv[tri[1]]-uv[tri[0]])+t[ok][:, None]*(uv[tri[2]]-uv[tri[0]])
            e = tex[np.clip((st[:, 1]*H).astype(int), 0, H-1), np.clip((st[:, 0]*W).astype(int), 0, W-1)]**2*meta['scale']
            E[Y[ok], X[ok]] = e@[.2126, .7152, .0722]
    return E, meta

def shade(data, state, F):
    m = F.m
    V, I, n = [], [], 0
    for a in m.faces+m.meshes:
        if a['mat'] in ('glass', 'glow') or a['layer'] in ('cap', 'roof', 'next') or a.get('opt'): continue
        p = np.asarray(a['pos'], np.float32); V.append(p); I.append(np.asarray(a['f'], np.uint32)+n); n += len(p)
    scene = o3d.t.geometry.RaycastingScene(); scene.add_triangles(o3d.core.Tensor(np.concatenate(V)), o3d.core.Tensor(np.concatenate(I)))
    # ---- sources: position, strength, cos power, facing (windows), size
    S = []
    for x, y, z, I_, p, r in np.array(F.lights, float): S.append((x, y, z, I_*.93, p, 0, 0, 0, max(r, .03), max(r, .06)+.02))
    for w in F.portals:
        k, a, b, c, z0, z1, nn = (w[q] for q in ('k', 'a', 'b', 'c', 'z0', 'z1', 'n')); nu, nv = 4, 3; dA = (b-a)*(z1-z0)/nu/nv
        for u in (np.arange(nu)+.5)/nu:
            for v in (np.arange(nv)+.5)/nv:
                s = a+u*(b-a); z = z0+v*(z1-z0); nrm = [0, 0, 0]; nrm[1-int(k)] = nn
                pos = (s, c, z) if k == 0 else (c, s, z)
                S.append((*pos, 2.2*dA, -1, *nrm, np.sqrt(dA/np.pi), .12))
    if not S: raise ValueError("A floor needs a light or a window")
    S = np.array(S, float)
    x0, y0, x1, y1 = json.loads((data/f'{state}.json').read_text())[0]['bounds']; nx, ny = int(np.ceil((x1-x0)/STEP))+1, int(np.ceil((y1-y0)/STEP))+1
    X, Y = np.meshgrid(x0+np.arange(nx)*STEP, y0+np.arange(ny)*STEP); P = np.stack([X.ravel(), Y.ravel(), np.full(X.size, Z)], 1); nP, nS = len(P), len(S)
    D = S[None, :, :3]-P[:, None]; d = np.linalg.norm(D, axis=2); D /= d[..., None]; up = np.maximum(D[..., 2], 0)
    win = S[:, 4] < 0
    cs = np.where(win, np.maximum(-(D*S[None, :, 5:8]).sum(2), 0), 1.)
    lobe = np.where(win, 1., np.maximum(D[..., 2], 0)**np.maximum(S[:, 4], 0))
    E = S[:, 3]*up*cs*lobe/np.maximum(d*d, .12)
    rays = np.empty((nP, nS, 6), np.float32); rays[..., :3] = P[:, None]; rays[..., 3:] = D
    t = scene.cast_rays(o3d.core.Tensor(rays.reshape(-1, 6)))['t_hit'].numpy().reshape(nP, nS)
    E *= t > d-S[None, :, 9]
    floorE, meta = floor_light(data, state, x0, y0, nx, ny)
    ang = np.arctan(S[:, 8]/np.maximum(d, .1))
    Vv, tan = np.zeros((nP, 3)), np.full(nP, .35)
    for c in range(nP):
        k = E[c] > 1e-4
        if not k.any(): continue
        e, q = E[c, k], D[c, k]; dots = np.clip(q@q.T, 0, 1); best = np.argmax((dots**6)@e); w = e*dots[best]**4
        L = w@q; L /= np.linalg.norm(L); th = np.arccos(np.clip(q@L, -1, 1))
        tan[c] = np.tan(min(np.sqrt((w*(th**2+ang[c, k]**2)).sum()/w.sum()), 1.))*.8
        Vv[c] = L*w.sum()
    fl = floorE.ravel()
    direct = E.sum(1); known = np.isfinite(fl)
    print(state, f'{nS} sources, floor cells {known.sum()}; median baked/direct', round(float(np.median(fl[known]/np.maximum(direct[known], .05))), 2))
    # the share of the floor's light in that bundle
    ref = np.where(known, fl, np.nan)
    ij = distance_transform_edt(~np.isfinite(ref.reshape(ny, nx)), return_distances=False, return_indices=True); ref = ref.reshape(ny, nx)[ij[0], ij[1]].ravel()
    mag = np.linalg.norm(Vv, axis=1); f = np.clip(mag/np.maximum(np.maximum(ref, direct*1.15), .05), 0, .75)
    Vv *= (f/np.maximum(mag, 1e-9))[:, None]
    # smooth within each room, so a shadow turns gently as something moves and nothing bleeds through walls
    Vg, tg, rg = Vv.reshape(ny, nx, 3), tan.reshape(ny, nx), ref.reshape(ny, nx)
    outV, outT, outR = Vg.copy(), tg.copy(), rg.copy()
    for room in F.rooms:
        mask = shapely.contains_xy(room.poly.buffer(.04), X, Y)
        if not mask.any(): continue
        wsum = gaussian_filter(mask.astype(float), 2.)
        blur = lambda a: (gaussian_filter(np.where(mask, a, 0.), 2.)/np.maximum(wsum, 1e-9))[mask]
        for k in range(3): outV[..., k][mask] = blur(Vg[..., k])
        outT[mask] = blur(tg); outR[mask] = blur(rg)
    b64 = lambda a: base64.b64encode(a.tobytes()).decode()
    out = dict(x0=round(x0, 3), y0=round(y0, 3), d=STEP, nx=nx, ny=ny, v=b64(np.round(outV*127).astype(np.int8)), s=b64(np.clip(np.round(outT*255), 0, 255).astype(np.uint8)), e=b64(np.clip(np.round(outR*40), 0, 255).astype(np.uint8)))
    (data/f'{state}-shade.json').write_text(json.dumps(out, separators=(',', ':')))
    mg = np.linalg.norm(outV, axis=2); print('  share median %.2f p90 %.2f; softness median %.2f; %d kB' % (np.median(mg), np.percentile(mg, 90), np.median(outT), (data/f'{state}-shade.json').stat().st_size//1024))
