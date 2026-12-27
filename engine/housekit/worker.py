"""Private array exchange with the renderer."""
import sys
import time
import numpy as np

def render(src, dst):
    import bpy
    z = np.load(src); T0 = time.time()
    pv, pf, talb, P, N, lights, portals = (z[k] for k in ('pv', 'pf', 'talb', 'P', 'N', 'lights', 'portals')); nT, sun, opened = int(z['nT']), bool(z['sun']), bool(z['opened'])
    WARM = z['warm'];
    S_T, S_V = int(z['samples']), int(z['vsamples'])
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    device = 'CPU'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    c = sc.cycles; c.device = device; c.use_adaptive_sampling = False; c.max_bounces = 5; c.diffuse_bounces = 3; c.transparent_max_bounces = 16
    c.sample_clamp_direct = 0; c.sample_clamp_indirect = 8; c.use_light_tree = True; c.filter_width = 1.; c.seed = 1
    sc.render.use_persistent_data = True
    print('  Cycles', bpy.app.version_string, device, flush=True)

    def material(name):
        m = bpy.data.materials.new(name); nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new('ShaderNodeOutputMaterial')
    def math(nt, op, a, b=None, clamp=False):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    pixels = z['daylight']
    image = bpy.data.images.new('daylight', pixels.shape[1], pixels.shape[0], float_buffer=True)
    rgba = np.ones((*pixels.shape[:2],4), np.float32); rgba[:,:,:3] = pixels[::-1]
    image.pixels.foreach_set(rgba.ravel()); image.update()
    def daylight(nt, dest, incoming=None):
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = image
        if incoming is not None:
            rev = nt.nodes.new('ShaderNodeVectorMath'); rev.operation = 'SCALE'
            rev.inputs['Scale'].default_value = -1; nt.links.new(incoming, rev.inputs[0])
            nt.links.new(rev.outputs[0], env.inputs[0])
        nt.links.new(env.outputs[0], dest)
    def sep_z(nt, out):
        n = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(out, n.inputs[0]); return n.outputs[2]
    def obj(name, verts, faces_n, mat):
        me = bpy.data.meshes.new(name); nv, nf = len(verts), faces_n.shape[0]
        me.vertices.add(nv); me.vertices.foreach_set('co', np.ascontiguousarray(verts, np.float32).ravel())
        me.loops.add(nf*3); me.loops.foreach_set('vertex_index', np.ascontiguousarray(faces_n, np.int32).ravel())
        me.polygons.add(nf); me.polygons.foreach_set('loop_start', np.arange(0, nf*3, 3, dtype=np.int32))
        me.update(calc_edges=True); me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o

    # occluders: the diffuse bounce colour of each face; the back of a face gives no light
    m, nt, out = material('solid'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'alb'; d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(at.outputs['Color'], d.inputs['Color'])
    k = nt.nodes.new('ShaderNodeBsdfDiffuse'); k.inputs['Color'].default_value = (0, 0, 0, 1); g = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(d.outputs[0], mx.inputs[1]); nt.links.new(k.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    solid = obj('solid', pv, pf, m); ca = solid.data.attributes.new('alb', 'FLOAT_COLOR', 'FACE'); ca.data.foreach_set('color', np.c_[talb, np.ones(len(talb))].astype(np.float32).ravel())

    def point(name, kind, energy, color, loc=(0, 0, 0)):
        l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = tuple(color); o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o); return l, o
    for i, (x, y, zz, I, p, r) in enumerate(lights):     # E = I cos / d2 (times cos^p below the fitting), E = irradiance / pi
        l, o = point(f'lamp{i}', 'POINT', 4*np.pi**2*I, WARM, (x, y, zz)); l.shadow_soft_size = max(r, .02)
        if hasattr(l, 'use_soft_falloff'): l.use_soft_falloff = False
        if p:
            l.use_nodes = True; nt = l.node_tree; em = nt.nodes['Emission']; gg = nt.nodes.new('ShaderNodeNewGeometry')
            down = math(nt, 'MAXIMUM', math(nt, 'MULTIPLY', sep_z(nt, gg.outputs['Incoming']), -1.), 0.); nt.links.new(math(nt, 'POWER', down, float(p)), em.inputs['Strength'])
    if sun:
        S = z['solar']
        from mathutils import Vector
        l, o = point('sun', 'SUN', 2.15*np.pi, (1., .92, .78)); l.angle = .022; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(S).to_track_quat('Z', 'Y')

    # windows: a one-sided glowing pane, sky seen looking up through it and ground looking down; invisible from outside and to the sun
    if len(portals):
        gain = 1.15 if sun else 2.2
        m, nt, out = material('window'); gg = nt.nodes.new('ShaderNodeNewGeometry')

        em = nt.nodes.new('ShaderNodeEmission'); daylight(nt, em.inputs['Color'], gg.outputs['Incoming'])
        em.inputs['Strength'].default_value = gain*np.pi
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(gg.outputs['Backfacing'], mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
        V, F = [], []
        for k_, a, b, cc, z0, z1, n in portals:
            k_ = int(k_); q = [(s_, cc, zz) if k_ == 0 else (cc, s_, zz) for s_, zz in ((a, z0), (b, z0), (b, z1), (a, z1))]
            nrm = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
            if nrm[1-k_]*n < 0: q = q[::-1]
            j = len(V); V += q; F += [(j, j+1, j+2), (j, j+2, j+3)]
        w = obj('windows', np.array(V), np.array(F), m); w.visible_shadow = False

    wd = bpy.data.worlds.new('w'); sc.world = wd; nt = wd.node_tree; bg = nt.nodes['Background']
    if opened:
        daylight(nt, bg.inputs['Color'])
    else: bg.inputs['Color'].default_value = (0, 0, 0, 1)

    # receivers: one tiny triangle per light sample point, one bake-image pixel each, unseen by all rays
    m, nt, out = material('recv'); d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(d.outputs[0], out.inputs[0]); tex = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = tex
    b = sc.render.bake; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = False; b.margin = 0; b.use_clear = True; b.target = 'IMAGE_TEXTURES'
    E = np.zeros((len(P), 3), np.float32); IW = 2048
    def bake(idx, samples, label):
        t = time.time(); n = len(idx); IH = max(1, -(-n//IW)); p = P[idx].astype(np.float64); nn = N[idx].astype(np.float64); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
        sg = np.where(nn[:, 2] >= 0, 1., -1.); a = -1/(sg+nn[:, 2]); bb = nn[:, 0]*nn[:, 1]*a
        t1 = np.stack([1+sg*nn[:, 0]**2*a, sg*bb, -sg*nn[:, 0]], -1); t2 = np.stack([bb, sg+nn[:, 1]**2*a, -nn[:, 1]], -1); h = .0006
        V = np.stack([p-h*t1-h*.577*t2, p+h*t1-h*.577*t2, p+h*1.155*t2], 1).reshape(-1, 3)
        i = np.arange(n); x, y = i % IW, i//IW; uv = np.stack([np.c_[x+.02, y+.02], np.c_[x+.98, y+.02], np.c_[x+.5, y+.98]], 1)/[IW, IH]
        o = obj('recv', V, np.arange(3*n).reshape(-1, 3), m); o.data.uv_layers.new(name='uv').data.foreach_set('uv', uv.astype(np.float32).ravel())
        for a_ in ('diffuse', 'glossy', 'transmission', 'shadow', 'volume_scatter'): setattr(o, 'visible_'+a_, False)
        img = bpy.data.images.new('light', IW, IH, float_buffer=True, alpha=True); tex.image = img
        for q in sc.collection.objects: q.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o; c.samples = samples
        bpy.ops.object.bake(type='DIFFUSE')
        px = np.empty(IW*IH*4, np.float32); img.pixels.foreach_get(px); E[idx] = px.reshape(-1, 4)[:n, :3]
        bpy.data.meshes.remove(o.data); bpy.data.images.remove(img)
        print(f'  {label}: {n/1e6:.2f}M points x {samples} in {time.time()-t:.0f}s', flush=True)
    CH = 1_500_000
    for i in range(0, nT, CH): bake(np.arange(i, min(i+CH, nT)), S_T, 'texels')
    for i in range(nT, len(P), CH): bake(np.arange(i, min(i+CH, len(P))), S_V, 'vertices')

    # Keep original receivers and vertex samples in their original order.
    pick = z['pick']
    if len(pick):
        base = E
        P = np.repeat(P[pick], 4, axis=0)
        n = N[pick]
        x, y = tangent_axes(n)
        N = (n[:,None]+np.stack((x,-x,y,-y),1)).reshape(-1,3)
        E = np.empty_like(N)
        for i in range(0, len(P), CH): bake(np.arange(i,min(i+CH,len(P))), int(z['dsamples']), 'slopes')
        E = np.concatenate((base,E))
    np.save(dst, E); print(f'  traced in {time.time()-T0:.0f}s', flush=True)

def tangent_axes(n):
    ref = np.zeros_like(n)
    ref[:,2] = np.abs(n[:,2]) < .85
    ref[:,1] = 1-ref[:,2]
    x = np.cross(ref,n); x /= np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-6)
    return x, np.cross(n,x)



if __name__ == '__main__':
    render(*sys.argv[-2:])
