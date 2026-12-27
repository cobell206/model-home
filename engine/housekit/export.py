import numpy as np

def geometry_rows(lm, VX, E, POS, W, H, enc, mt):
    """Batch by layer, texture, choice and door, so each row can be hidden or moved as a unit."""
    import base64
    groups = {}
    def variants(a):        # a face whose finish can be chosen goes out once per choice, on the same light
        if not a.get('swap'): yield a.get('opt'), a['mat']; return
        group, under = a['swap']
        pre = a.get('opt')   # also inside a geometry choice: shown when both picks match ('g1:c1&g2:c2')
        for choice, mat in under.items(): yield (f'{pre}&' if pre else '') + f'{group}:{choice}', mat
    def add(opt, door, layer, mat, p, n, uv, t2, f, vl):
        tx, tint, gl, me = mt.M[mat]; key = ('glass' if mat == 'glass' else layer, tx, opt, door); g = groups.setdefault(key, dict(p=[], n=[], uv=[], t=[], c=[], l=[], f=[], k=0)); k = len(p); per = mt.PERIOD.get(tx, (1, 1))
        g['p'].append(np.round(p/POS).astype('<i2')); g['n'].append(np.round(n*32767).astype('<i2')); q = uv/np.array(per); q = q-np.floor(q.min(0)); g['uv'].append(q.astype('<f4')); g['t'].append(np.round(np.clip(t2, 0, 1)*65535).astype('<u2'))
        g['c'].append(np.broadcast_to(np.r_[mt.hexrgb(tint), gl*127+(128 if me else 0)].astype(np.uint8), (k, 4))); g['l'].append(vl.astype(np.uint8)); g['f'].append((f+g['k']).astype('<u4')); g['k'] += k
    for a in lm:
        for opt, mat in variants(a): add(opt, a.get('door'), a['layer'], mat, a['pos'], a['nv'] if a.get('drape') else np.broadcast_to(a['n'], a['pos'].shape), a['uv'], (a['tx']+.5)/[W, H], a['f'], np.zeros((len(a['pos']), 4)))
    for a in VX:
        k = len(a['p']); e = np.full((k, 3), a['flat'] or 1.) if 'r' not in a else E[a['r'][0]:a['r'][0]+a['r'][1]];
        for opt, mat in variants(a): add(opt, a.get('door'), a['layer'], mat, a['p'], a['n'], a['uv'], np.zeros((k, 2)), a['f'], np.c_[enc(e), np.full(k, 255)])
    b64 = lambda a: base64.b64encode(np.concatenate(a).tobytes()).decode(); recs = []
    for (layer, tx, opt, door), g in groups.items():
        recs.append(dict(layer=layer, tex=tx, n=g['k'], p=b64(g['p']), nr=b64(g['n']), uv=b64(g['uv']), t=b64(g['t']), c=b64(g['c']), l=b64(g['l']), f=b64(g['f'])))
        if opt: recs[-1]['opt'] = opt
        if door: recs[-1]['door'] = door
    return recs
