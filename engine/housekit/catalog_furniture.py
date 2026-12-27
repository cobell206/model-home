"""Furniture, decorative objects, fittings and lighting in plan metres."""
from math import cos, sin, pi
import numpy as np
import trimesh
from .geom import rrect, top, rbox
from shapely.geometry import Polygon


def _tilt(deg, pivot):
    """lean about an x-parallel axis through pivot (y, z); positive takes the top toward the back (-y)"""
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); py, pz = pivot

    def f(P):
        P = np.array(P, float); y, z = P[:, 1]-py, P[:, 2]-pz
        P[:, 1], P[:, 2] = py+c*y-s*z, pz+s*y+c*z
        return P
    return f


def _axis(lo, hi, r, step, k):
    """sample positions along one side of a rounded box: k steps over each 45 degree corner, even over the flat"""
    t = r*np.tan(np.radians(np.linspace(0, 45, k+1)))
    flat = np.linspace(lo+r, hi-r, max(int(np.ceil((hi-lo-2*r)/step)), 1)+1)
    return np.concatenate([(lo+r-t)[::-1], flat[1:-1], hi-r+t])


def _soft(m, lo, hi, r, mat, bulge=(0, 0, 0), step=.1, k=2, move=None):
    """upholstered block: rounded edges, each face crowned by bulge[axis] in the middle"""
    lo, hi = np.array(lo, float), np.array(hi, float)
    ax = [_axis(lo[i], hi[i], r, step, k) for i in range(3)]
    P, F = [], []; n = 0
    for a in range(3):
        b, c = (a+1) % 3, (a+2) % 3
        for side in (0, 1):
            B, C = np.meshgrid(ax[b], ax[c], indexing='ij'); g = np.empty(B.shape+(3,))
            g[..., a] = (lo, hi)[side][a]; g[..., b] = B; g[..., c] = C
            P.append(g.reshape(-1, 3))
            I = n+np.arange(B.size).reshape(B.shape)
            q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
            if not side: q = q[:, ::-1]
            F += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; n += B.size
    P = np.concatenate(P); F = np.concatenate(F)
    Q = np.clip(P, lo+r, hi-r); N = P-Q; N /= np.linalg.norm(N, axis=1)[:, None]
    V = Q+N*r
    t = np.clip((Q-(lo+hi)/2)/np.maximum((hi-lo)/2-r, 1e-6), -1, 1)
    for a in range(3):
        b, c = (a+1) % 3, (a+2) % 3
        V[:, a] += bulge[a]*N[:, a]*(1-t[:, b]**2)*(1-t[:, c]**2)
    if move: V = move(V)
    mesh = trimesh.Trimesh(V, F, process=True); mesh.update_faces(mesh.nondegenerate_faces())
    m.mesh(mesh.vertices, mesh.faces, mat, crease=180)


def _welt(m, pts, mat, rad=.0055, closed=True, step=.14, seg=4, move=None):
    """piping cord along a polyline"""
    pts = np.array(pts, float); Q = []
    ends = np.roll(pts, -1, 0) if closed else pts[1:]
    for a, b in zip(pts, ends):
        L = np.linalg.norm(b-a)
        if L < 1e-5: continue
        for s in np.linspace(0, 1, max(int(np.ceil(L/step)), 1), endpoint=False): Q.append(a+(b-a)*s)
    if not closed: Q.append(pts[-1])
    Q = np.array(Q)
    if move: Q = move(Q)
    n = len(Q)
    T = np.roll(Q, -1, 0)-np.roll(Q, 1, 0) if closed else np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.cross(T[0], [.31, .52, .8]); ref /= np.linalg.norm(ref)
    P = []; a = np.linspace(0, 2*np.pi, seg+1)[:-1]
    for q, t in zip(Q, T):
        x = ref-t*(ref@t); x /= np.linalg.norm(x); y = np.cross(t, x); ref = x
        P += list(q+rad*(np.outer(np.cos(a), x)+np.outer(np.sin(a), y)))
    F = []
    for i in range(n if closed else n-1):
        for j in range(seg):
            p, q = i*seg+j, i*seg+(j+1) % seg; u, v = ((i+1) % n)*seg+j, ((i+1) % n)*seg+(j+1) % seg
            F += [[p, q, v], [p, v, u]]
    if not closed:
        c = len(P); P += [Q[0], Q[-1]]; e = (n-1)*seg
        for j in range(seg): F += [[c, (j+1) % seg, j], [c+1, e+j, e+(j+1) % seg]]
    m.mesh(P, F, mat, crease=80)


def _ring(lo, hi, r, axis, side, cut=.33):
    """the seam round one face of a soft block: a rectangle with clipped corners on the rounded edge"""
    d = r*(1-np.cos(np.pi/4)); b, c = (axis+1) % 3, (axis+2) % 3
    lv = lo[axis]+d if side == 0 else hi[axis]-d
    u0, u1, v0, v1 = lo[b]+d, hi[b]-d, lo[c]+d, hi[c]-d; k = r*cut
    out = []
    for u, v in ((u0+k, v0), (u1-k, v0), (u1, v0+k), (u1, v1-k), (u1-k, v1), (u0+k, v1), (u0, v1-k), (u0, v0+k)):
        p = [0., 0., 0.]; p[axis] = lv; p[b] = u; p[c] = v; out.append(p)
    return out


def _cushion(m, lo, hi, r, mat, welt, faces, bulge, move=None, rad=.0055, **k):
    _soft(m, lo, hi, r, mat, bulge, move=move, **k)
    for axis, side in faces: _welt(m, _ring(lo, hi, r, axis, side), welt, rad, move=move)


def sofa(m, w=2.18, d=.95, h=.92, arm_w=.18, arm_h=.68, seat_h=.49, cushions=3, fabric="canvas", welt=None):
    """track-arm sofa: straight arms full depth, loose seat and back cushions, contrast welt, block feet"""
    welt = welt or fabric
    hw = w/2; inner = hw-arm_w; leg = .055; base_top = .295
    for sx in (-1, 1):                                              # short dark block feet
        for y0 in (.02, d-.11):
            x0, x1 = sorted((sx*(hw-.012), sx*(hw-.112)))
            _soft(m, (x0, y0, 0), (x1, y0+.09, leg+.004), .004, "smoked", step=.2, k=1)
    for sx in (-1, 1):                                              # arms
        x0, x1 = sorted((sx*inner, sx*hw)); lo, hi = np.array((x0, 0, leg)), np.array((x1, d, arm_h))
        r = .024
        _soft(m, lo, hi, r, fabric, (.004, 0, .004), step=.14, k=2)
        _welt(m, _ring(lo, hi, r, 1, 1), welt)
        e = r*(1-np.cos(np.pi/4))
        for x in (x0+e, x1-e): _welt(m, [(x, e, hi[2]-e), (x, d-e, hi[2]-e)], welt, closed=False)
        _welt(m, [(x0+e, e, hi[2]-e), (x1-e, e, hi[2]-e)], welt, closed=False)
    _cushion(m, (-inner-.003, .045, leg), (inner+.003, d-.012, base_top), .014, fabric, welt, [], (0, 0, 0))   # front rail
    _soft(m, (-inner-.004, .004, .27), (inner+.004, .21, h-.14), .035, fabric, step=.14)                             # back frame
    cw = 2*inner/cushions
    for i in range(cushions):
        x0 = -inner+i*cw+.002; x1 = x0+cw-.004
        _cushion(m, (x0, .2, base_top+.003), (x1, d-.002, seat_h-.018), .032, fabric, welt,
                 [(2, 0), (2, 1)], (0, .008, .022), step=.14)
        # back cushion: upright block leaning back on the frame
        z0 = seat_h-.02; mv = _tilt(10, (.27, z0))
        _cushion(m, (x0+.001, .25, z0), (x1-.001, .45, h-.012), .055, fabric, welt,
                 [(1, 1), (1, 0)], (.004, .035, .016), move=mv, step=.15, k=2, rad=.005)



def pad(m, w, d, h, fabric="canvas", radius=.035, tilt=0, puff=.012):
    """Piped cushion, leaning back by tilt degrees."""
    r = min(radius, min(w,d,h)*.43)
    _cushion(m, (-w/2,0,0), (w/2,d,h), r, fabric, fabric,
             [(1 if tilt else 2,1)], (puff*.36,puff,puff),
             move=_tilt(tilt,(d/2,0)), step=.16, k=2, rad=.003)


def pillow(m, w=.41, fabric="cinnamon", tilt=16):
    pad(m,w,.15,w*.92,fabric,.058,tilt,.055)


def armchair(m, w=.9, d=.86, h=.88, fabric="indigo", accent="canvas"):
    sofa(m,w,d,h,.135,.64,.46,1,fabric)
    with m.at(.045,.45,.465,-9):
        pillow(m,.33,accent,14)


def recliner(m, w=.92, d=.95, h=1.06, fabric="indigo"):
    sofa(m,w,d,h,.16,.65,.47,1,fabric)
    with m.at(0,d-.035,.09):
        pad(m,w-.32,.09,.2,fabric,.035,4)
    with m.at(0,.265,h-.23):
        pad(m,w-.35,.16,.19,fabric,.06,12)
    m.cyl((w/2,.6,.41),.032,.01,"alloy","x")


def slab(m,w,d,h,mat="smoked",r=.018,bevel=.003):
    """Rounded slab with a rolled edge. Origin at bottom back."""
    r = min(r,w*.47,d*.47)
    b = min(bevel,r*.75,h*.4)
    m.loft([rrect(-w/2+i,i,w/2-i,d-i,r-i,z,4)
            for i,z in ((b,0),(0,b),(0,h-b),(b,h))],mat,crease=48)


def chair(m,w=.48,d=.52,h=.84,wood="smoked",fabric="canvas",seat=.45):
    a = w/2
    for side in (-1,1):
        for y in (.065,d-.07):
            m.tube([(side*(a-.028),y+(.045 if y>.2 else -.05),0),
                    (side*(a-.066),y,seat-.035)],.021,wood,9)
        m.tube([(side*(a-.068),.072,seat-.062),
                (side*(a-.045),.035,h-.045)],.019,wood,9)
    with m.at(0,.025,seat-.088):
        slab(m,w-.026,d-.03,.035,wood,.085)
    with m.at(0,.025,seat-.053):
        _soft(m,(-a+.01,0,0),(a-.01,d-.019,.055),.023,fabric,(0,0,.009),k=1)
    # Bent plywood crest with rounded returns.
    rings = []
    for t in np.linspace(-1,1,14):
        y = .014+t*t*.07
        rings.append(rrect(y-.014,h-.167+t*t*.018,y+.014,h-t*t*.021,
                           .011,t*a,3)[:,[2,0,1]])
    m.loft(rings,wood,crease=62)
    if seat>.55:
        m.tube([(x,y,seat-.41) for x,y in
                [(-a+.046,.055),(-a+.046,d-.04),(a-.046,d-.04),
                 (a-.046,.055),(-a+.046,.055)]],.012,"gilt",8)


def stool(m,wood="smoked",fabric="canvas",seat=.65):
    chair(m,.44,.43,seat+.2,wood,fabric,seat)


def table(m,w=1.28,d=None,h=.76,wood="smoked",finish=None):
    """Turned pedestal and round top, or a rounded rectangle when d is set."""
    r = min(w,d or w)/2
    m.lathe([(0,0),(.57*r,0),(.58*r,.024),(.54*r,.04),(.29*r,h*.17),
             (.21*r,h*.32),(.2*r,h*.72),(.32*r,h-.07),(.48*r,h-.043)],
            (0,0,0),wood,seg=32)
    m.cyl((0,0,h*.22),r*.275,.014,"gilt",seg=32)
    if d is None:
        m.cyl((0,0,h-.045),r,.045,finish or wood,seg=52,bev=.009)
    else:
        with m.at(0,-d/2,h-.045):
            slab(m,w,d,.045,finish or wood,min(.16,r*.5),.007)


def coffee_table(m,w=1.04,d=.62,wood="smoked",finish="marble"):
    table(m,w,d,.4,wood,finish)


def side_table(m,w=.46,h=.52,wood="smoked"):
    table(m,w,None,h,wood)


def dining(F,x,y,r=.59,wood="smoked",fabric="canvas",angle=0,centre=True,stagger=0):
    """Set four places around a pedestal with a shallow fruit bowl."""
    m = F.m
    F.put(table,x,y,0,2*r,wood=wood,foot=(-r,-r,r,r))
    if centre:
        F.put(bowl,x,y,0,z=.76)
    for a in range(angle,360+angle,90):
        back = r+.315+stagger*sin(a*.17)
        with m.at(x,y,0,a):
            with m.at(0,back,0,180):
                chair(m,wood=wood,fabric=fabric)
            with m.at(0,r-.15,.76):
                m.lathe([(0,0),(.065,0),(.12,.014),(.118,.018),(.07,.008),(0,.008)],
                        (0,0,0),"china",seg=24)
                m.box(-.151,-.077,0,-.142,.081,.005,"alloy")
                m.box(.137,-.074,0,.182,.084,.009,fabric)
        F.block(x,y,a,-.24,back-.52,.24,back)


def desk(m,w=1.4,d=.6,h=.75,wood="smoked"):
    a = w/2
    for x in (.065-a,a-.065):
        for y in (.055,d-.055):
            m.tube([(x,y,0),(x*.96,y,h-.03)],.027,wood,9)
        m.box(x-.014,.04,.18,x+.014,d-.04,.214,wood)
    with m.at(0,0,h-.043):
        slab(m,w,d,.043,wood)
    m.box(-a+.117,.035,h-.147,a-.117,d-.024,h-.044,wood)
    pull(m,0,d-.024,h-.095)
    with m.at(0,.11,h,-6):
        slab(m,.348,.246,.015,"alloy")
        m.box(-.171,.002,.014,.171,.017,.238,"graphite")
        m.box(-.159,.017,.03,.159,.019,.225,"screen")
        for i in range(6):
            m.box(-.15,.04+.021*i,.015,.15,.058+.021*i,.017,"graphite")


def pull(m,x,y,z,length=.15,metal="gilt",vertical=False,r=.007):
    def point(t,off):
        return x+(0 if vertical else t),y+off,z+(t if vertical else 0)
    for t in (-length*.39,length*.39):
        m.cyl(point(t,0),r*1.3,4*r,metal,"y",10)
    m.cyl(point(-length/2,4*r),r,length,metal,"z" if vertical else "x",12,bev=.0015)


def dresser(m,w=1.5,d=.46,h=.82,wood="smoked",cols=2,rows=3):
    a = w/2
    for x in (-a+.06,a-.06):
        for y in (.06,d-.06):
            m.lathe([(.017,0),(.026,.027),(.029,.13)],(x,y,0),wood,seg=10)
    m.box(-a,.004,.123,a,d-.027,h-.03,wood)
    with m.at(0,0,h-.03):
        slab(m,w+.016,d+.01,.03,wood)
    for i in range(cols):
        for j in range(rows):
            x = -a+(i+.5)*w/cols
            z = .132+(j+.5)*(h-.17)/rows
            dx,dz = w/(2*cols)-.005,(h-.17)/(2*rows)-.004
            m.box(x-dx,d-.027,z-dz,x+dx,d,z+dz,wood,skip="f")
            pull(m,x,d,z,.12)


def nightstand(m,w=.49,wood="smoked"):
    dresser(m,w,.412,.54,wood,1,2)


def media(m,w=1.84,wood="smoked",tv=True):
    dresser(m,w,.37,.49,wood,3,1)
    if tv:
        a = w*.355
        m.box(-a,.026,.67,a,.071,.67+a*1.125,"graphite")
        m.box(.01-a,.071,.681,a-.01,.074,.66+a*1.125,"screen")
        with m.at(0,.125,.49):
            slab(m,w*.53,.083,.065,"graphite")
    with m.at(.39*w,.185,.49):
        plant(m,.37)


def bench(m,w=1.1,d=.39,wood="smoked",fabric="canvas"):
    for x in (-w/2+.074,w/2-.074):
        m.box(x-.021,.018,0,x+.021,d-.018,.38,wood)
    m.box(.05-w/2,.025,.117,w/2-.05,d-.02,.146,wood)
    m.box(-w/2,0,.37,w/2,d,.406,wood)
    with m.at(0,0,.406):
        pad(m,w-.02,d,.053,fabric,.02)


def rug(m,w=2,d=2.5,field="canvas",border="indigo"):
    a = w/2
    m.box(-a,0,.002,a,d,.012,field,skip="d")
    for inset,width in ((.035,.014),(.069,.008),(.093,.028)):
        for y in (inset,d-inset-width):
            m.box(inset-a,y,.012,a-inset,y+width,.014,border,skip="d")
        for x in (inset-a,a-inset-width):
            m.box(x,inset+width,.012,x+width,d-inset-width,.014,border,skip="d")
    # A row of woven diamonds on either end of the field.
    if d>1.32:
        count = max(3, round((w-.4)/.112))
        for x in np.linspace(-a+.2,a-.2,count):
            for y in (.179,d-.179):
                with m.at(x,y,.012,45):
                    m.box(-.024,-.024,0,.024,.024,.002,border,skip="d")
    for i in range(int(w/.075)):
        x = .04-a+.075*i
        for y in (-.03,d):
            m.box(x,y,.003,x+.039,y+.03,.009,field,skip="d")


def throw(m,w=1.7,d=.52,drop=.22,fabric="cinnamon"):
    """Soft folded runner with draped ends and narrow woven borders."""
    rings = []
    for t in np.linspace(-1,1,51):
        x = np.clip(t*1.22,-1,1)
        sag = max(0,abs(t)-.777)/.223
        y = .016*sin(t*7)
        z = .01*sin(t*13)-drop*sag**1.4
        ring = rrect(y,z,y+d,z+.04,.014,w*x/2+.025*t*sag,3)[:,[2,0,1]]
        ring[:,2] += .008*np.sin(ring[:,1]*34+t*8)
        rings.append(ring)
    m.loft(rings,fabric,crease=75)
    for k in (4,5,6):
        m.tube([r[k] for r in rings],.003,"canvas",6)


def coverlet(m,w=1.7,d=2.16,cloth="cinnamon",braid="canvas"):
    """Doubled blanket following the duvet crown, with longer fall to the right."""
    a=w/2+.048
    # Sweep the folded section across the bed, then turn it down both sides.
    rings=[]
    for u in np.linspace(-1,1,81):
        side=1 if u>0 else -1
        turn=min(1,max(0,(abs(u)-.72)/.13))*pi/2
        fall=max(0,(abs(u)-.85)/.15)
        x=side*((a-.078)*min(1,abs(u)/.72)+.089*sin(turn)+.018*fall)
        y=d-.688+.062*u+.017*sin(8*u)
        z=.558+.089*cos(turn)-(.218+.043*side)*fall
        z+=.021*max(0,1-(x/a)**2)
        depth=.472+.039*cos(5*u)
        ring=[]
        for v,t in [(0,.008),(.013,0),(.16,0),(.32,0),(depth-.009,0),
                    (depth,.009),(depth,.029),(depth-.012,.042),
                    (depth-.08,.042),(depth-.09,.062),(depth-.12,.067),
                    (.09,.063),(.009,.057),(0,.04)]:
            ripple=.005*sin(26*v+u*8)+(.006+.006*fall)*sin(23*u+6*v)
            height=t+ripple
            ring.append((x+side*height*sin(turn),y+v,z+height*cos(turn)))
        rings.append(ring)
    m.loft(rings,cloth,crease=68)
    for j in (6,9,10):
        m.tube([ring[j] for ring in rings],.0035,braid,6)


def duvet(m,w=1.7,d=2.16,linen="canvas"):
    """Crowned duvet with a flared, rippled hem around the rails."""
    a = w/2+.048
    def field(P):
        x,y,z = np.moveaxis(P,-1,0)
        low = np.clip((.603-z)/.25,0,1)
        crown = .022*np.clip(1-(x/a)**2,0,1)+.005*np.sin(5*x+2*y)*np.sin(5*y-2*x)
        wave = .007*low*(np.sin(19*y+2*np.sin(6*y))*(abs(x)>a-.12)
                         +np.sin(17*x+2*np.sin(5*x))*(y>d-.12))
        q = np.stack([x*a/(a+.011*low),y-.011*low,z-crown],-1)
        dist = rbox(q,(-a,.596,.18),(a,d+.046,.636),.078)
        return np.maximum(dist-wave,.284+.014*np.sin(8*y+5*x)-z)
    m.sdf(field,(-a-.06,.54,.23),(a+.06,d+.106,.724),linen,h=.027,faces=1960)


def bed(m,w=1.7,d=2.16,wood="smoked",linen="canvas",accent="cinnamon",head="indigo",braid=None):
    a = w/2
    m.box(.09-a,.1,.003,a-.09,d-.1,.215,wood)
    with m.at(0,.02,.19):
        slab(m,w+.07,d-.01,.146,wood,.047,.008)
    for i in range(7):
        with m.at((i-3)*(w+.12)/7,.004,.29):
            pad(m,(w+.12)/7-.005,.115,.89,head,.036,0,.007)
    with m.at(0,.122,.331):
        pad(m,w,d-.136,.224,"canvas",.055)
    duvet(m,w,d,linen)
    for side in (-1,1):
        with m.at(side*w*.237,.203,.56,side*3):
            pad(m,w*.447,.203,.43,"canvas",.078,14,.069)
        with m.at(side*w*.203,.393,.57,-side*6):
            pad(m,w*.384,.158,.355,linen,.067,13,.059)
    with m.at(-.032,.565,.626,5):
        pad(m,.55,.16,.237,accent,.058,11,.047)
    with m.at(0,.725,.626):
        pad(m,w+.087,.24,.066,"canvas",.032)
    if braid:
        coverlet(m,w,d,accent,braid)
    else:
        with m.at(0,d-.725,.652):
            throw(m,w+.142,.464,.237,accent)


def books(m,count=6,vertical=True):
    """Plain bound volumes. Origin at lower left."""
    t = 0
    for i in range(count):
        shade = ("indigo","oat","pine","cinnamon","ochre","celadon")[i%6]
        h,d,w = .202+.023*(i*3%5),.166+.012*(i*5%3),.026+.005*(i*2%5)
        if vertical:
            m.box(t,0,0,t+w,d,h,shade)
            for z in (.026,h-.037):
                m.box(t+.003,d,z,t+w-.003,d+.002,z+.003,"gilt")
        else:
            with m.at(0,0,t,i*4):
                m.box(-h/2,-d/2,0,h/2,d/2,w,shade)
                m.box(.006-h/2,d/2,.004,h/2-.006,d/2+.002,w-.004,"oat")
        t += w+.002 if vertical else w


def bowl(m,r=.148,mat="oat",fruit=True):
    m.lathe([(a*r,b*r) for a,b in [(0,0),(.41,0),(.71,.13),(1,.47),(.96,.49),
                                  (.67,.18),(.38,.06),(0,.06)]],(0,0,0),mat)
    if fruit:
        for i in range(5):
            a = i*2*pi/5
            x,y = r*.465*cos(a),r*.465*sin(a)
            m.lathe([(r*.245*cos(t),r*.26*sin(t)) for t in np.linspace(-pi/2,pi/2,8)],
                    (x,y,.38*r),"ochre" if i%2 else "olive",seg=12)
            m.tube([(x,y,.60*r),(x+.006,y,.69*r)],.002,"smoked",5)


def plant(m,h=.76,pot="oat",leaves=13):
    """Thrown ceramic and alternating arching, creased lanceolate leaves."""
    m.lathe([(h*a,h*b) for a,b in [(0,0),(.113,0),(.13,.018),(.158,.245),
             (.164,.255),(.163,.27),(.147,.27),(.143,.24),(0,.24)]],(0,0,0),pot,seg=18)
    m.cyl((0,0,.241*h),.141*h,.002,"shadow",seg=18)
    for i in range(leaves):
        t = i/leaves
        with m.at(0,0,.242*h,137.5*i):
            p = np.array([(.043,0,0),(.054+t*.108,0,.36-.263*t)])*h
            m.tube(p,h*.004,"pine",5)
            rings=[]
            for u in (.0,.18,.46,.71,.91,.998):
                a = .002+.074*sin(pi*u)**.8
                x = .054+t*.108+u*(.116+t*.184)
                z = .36-.263*t+(.4-.3*t)*u-.185*t*u*u+.052*sin(pi*u)
                rings.append(np.array([(x,z0,z+dz) for z0,dz in
                            ((0,-.004), (a,.28*a),(0,.004),(-a,.28*a))])*h)
            # Lower edge first, then the right edge as viewed down the stem.
            m.loft(rings,"olive" if i%3 else "pine",crease=62)


def art(m,w=1.1,h=.88,accent="cinnamon",dark="indigo",frame="smoked",phase=0):
    """Floating frame and a layered landscape of cut paper."""
    a = w/2
    m.box(-a,.001,0,a,.031,h,frame)
    m.box(.021-a,.031,.021,a-.021,.036,h-.021,"canvas")
    m.box(-.421*w,.036,.093*h,.421*w,.038,.907*h,"oat")
    m.cyl((.166*w*cos(phase),.038,.65*h),min(w,h)*.154,.003,"ochre","y",44)
    if phase>4:
        for i in range(6):
            x = w*(-.31+.125*i)
            m.box(x,.043,h*.158,x+.066*w,.048,h*(.49+.14*sin(i+phase)),
                  accent if i%2 else dark)
        return
    for i,color in enumerate((accent,dark)):
        pts = [(x*w,h*(.493-i*.18+.091*cos(x*7+phase+3*i)+.043*sin(x*12+phase)))
               for x in np.linspace(-.421,.421,45)]
        shape = Polygon(pts+[(.421*w,.093*h),(-.421*w,.093*h)])
        m.face(shape,(0,.042+i*.003,0),(-1,0,0),(0,0,1),color)


def blind(m,w,h=.334,mat="canvas"):
    """Partly raised Roman shade, top edge at the local origin."""
    m.box(-w/2,.018,-h,w/2,.048,0,mat)
    for i in range(4):
        z = -h+i*h*.193
        m.cyl((-w/2,.054,z),.024,w,mat,"x",10)
        m.box(-w/2,.055,z,w/2,.071,z+h*.178,mat)
    m.tube([(w/2-.019,.039,0),(w/2-.019,.039,-h-.29)],.003,"gilt",6)


def curtains(m,w,h=2.47,length=None,cloth="canvas"):
    """Pair of gathered full-height drapes on a rail at height h."""
    length = length or h-.039
    with top(m):
        m.cyl((-w/2-.22,.114,h),.016,w+.44,"graphite","x",12)
    for side in (-1,1):
        for i in range(9):
            x = side*(w/2-.165+i*.044)
            m.cyl((x,.114,h-.06),.019,.06,"gilt",seg=8,layer="top")
            y = .107+.023*cos(i*pi)
            for z0,z1,layer in [(h-length,1.9,"base"),(1.9,h-.035,"top")]:
                if z1<=z0:
                    continue
                rings=[]
                for z in np.linspace(z0,z1,6):
                    s = (h-z)/length
                    xc = x+side*.021*s*sin(i*.6)
                    rings.append(rrect(xc-.031,y-.036,xc+.031,y+.036,.029,z,4))
                m.loft(rings,cloth,layer,crease=73)


def lamp(m,h=.465,base="smoked",shade="canvas"):
    m.lathe([(r*h,t*h) for r,t in [(0,0),(.16,0),(.205,.048),(.22,.19),
             (.187,.328),(.082,.436),(.067,.5),(0,.5)]],(0,0,0),base,seg=24)
    m.cyl((0,0,.48*h),.026*h,.32*h,"gilt")
    m.lathe([(r*h,t*h) for r,t in [(.32,.61),(.327,.61),(.246,1),
                                    (.236,1),(.32,.61)]],(0,0,0),shade)
    m.cyl((0,0,.636*h),.31*h,.023*h,"glow")
    for z,r in ((.61,.325),(1,.243)):
        edge = [(r*h*cos(t),r*h*sin(t),z*h) for t in np.linspace(0,2*pi,37)]
        m.tube(edge,.003,"gilt",6)
    m.cyl((0,0,.989*h),.237*h,.008,"glow")


def pendant(F,x,y,ceiling=2.7,z=1.93,r=.18,metal="gilt",power=.72,opal=False):
    m = F.m
    with top(m):
        m.cyl((x,y,ceiling-.028),.06,.028,metal)
        m.cyl((x,y,z+r),.006,ceiling-z-r,"graphite",seg=8)
        m.lathe([(a*r,b*r) for a,b in [(1,0),(.985,.12),(.91,.34),(.76,.53),
                (.37,.74),(.144,.81),(.14,1.08),(0,1.08)]],(x,y,z),metal)
        if opal:
            m.lathe([(r*a,r*b) for a,b in [(0,-.65),(.28,-.602),(.51,-.422),(.64,-.23),
                     (.671,0),(.653,.085)]],(x,y,z),"glow",seg=28,crease=64)
            m.cyl((x,y,z-.007),r,.012,metal,seg=32,bev=.003)
        else:
            m.cyl((x,y,z),r*.997,.017,"glow",seg=32)
    F.lights.append((x,y,z-.021-(r*.65 if opal else 0),power,1.25,r*.6))


def sconce(F,x,y,rot,z=1.79,metal="gilt",power=.37):
    m = F.m
    with m.at(x,y,z,rot):
        m.cyl((0,0,0),.065,.022,metal,"y")
        m.tube([(0,0,0),(0,.123,0),(0,.123,.083)],.012,metal)
        m.cyl((0,.123,.06),.043,.035,metal)
        m.lathe([(.089*cos(t),.089*sin(t)) for t in np.linspace(-pi/2,pi/2,13)],
                (0,.123,.171),"glow",seg=18)
        pos = m.xf@[0,.22,.173,1]
        F.lights.append((*pos[:3],power,.35,.096))


def door(m,w,h,mat="oat",metal="gilt"):
    """Panelled leaf for Floor.leaf, with hinges and a lever on each side."""
    m.box(.005,-.014,.012,w-.005,.014,h,mat)
    for z in (.22,h/2,h-.22):
        m.cyl((.006,.017,z),.008,.089,metal,seg=10)
    for s in (-1,1):
        with m.at(w if s<0 else 0,0,0,180 if s<0 else 0):
            for x in (.005,w-.105):
                m.box(x,.014,.013,x+.1,.022,h,mat,skip="f")
            for z,dz in ((.013,.16),(.855,.112),(h-.103,.103)):
                m.box(.105,.014,z,w-.105,.022,z+dz,mat,skip="f")
            x = w-.071 if s>0 else .071
            m.cyl((x,.022,.985),.034,.01,metal,"y",bev=.002)
            m.cyl((x,.032,.985),.014,.046,metal,"y",12)
            m.tube([(x+s*.009,.074,.985),(x-s*.113,.074,.985)],.011,metal)


def crown(m,w,h=2.68,mat="base"):
    with top(m):
        for d,t in ((.021,.09),(.034,.076),(.052,.047),(.074,.026)):
            m.box(-w/2,0,h-t,w/2,d,h,mat,skip="tf")
