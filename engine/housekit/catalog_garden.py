"""Garden planting. Place at soil level and supply the garden palette from the house template."""
from math import cos, sin, tau

import numpy as np
import trimesh
from shapely.geometry import Polygon

_UP = np.array([0., 0., 1.])
_SPHERE = trimesh.creation.icosphere(subdivisions=1)
_GREENS = ("hedge", "myrtle", "leaf", "shoot")
_GOLDEN = 2.399963


def _unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def _radial(angle):
    return np.array([cos(angle), sin(angle), 0.])


def _sprays(m, rng, roots, axes, size, colors, tips=4):
    """Folded leaves sharing the base of each shoot."""
    count = len(roots)
    n = 3*tips
    axis = _unit(axes)
    u = _unit(np.cross(axis, rng.normal(size=axis.shape)))
    v = np.cross(axis,u)
    a = (np.arange(tips)+rng.uniform(-.26,.26,(count,tips))) * (tau/tips)
    ray = np.cos(a)[:,:,None]*u[:,None] + np.sin(a)[:,:,None]*v[:,None]
    across = np.cross(axis[:,None],ray)
    length = size*rng.uniform(.7,1.28,(count,tips,1))
    lift = rng.uniform(-.25,1.05,(count,tips,1))
    tip = length*(ray + lift*axis[:,None])
    middle = .49*tip + .12*length*axis[:,None]
    width = length*rng.uniform(.24,.44,(count,tips,1))*across
    edges = np.stack((middle-width,tip,middle+width),axis=2).reshape(count,n,3)
    pos = np.concatenate((roots[:,None],roots[:,None]+edges),axis=1)
    normal = axis[:,None]-lift*ray
    bent = np.stack((normal-.39*across,normal+.45*ray,normal+.39*across),axis=2)
    normals = _unit(np.concatenate((axis[:,None],bent.reshape(count,n,3)),axis=1))
    petals = [(0,j,j+1) for j in range(1,n+1,3)] + [(0,j+1,j+2) for j in range(1,n+1,3)]
    petals = np.array(petals)
    shades = rng.integers(len(colors),size=count)
    for i,color in enumerate(colors):
        mask = shades==i
        if mask.any():
            faces = petals + (n+1)*np.arange(mask.sum())[:,None,None]
            m.mesh(pos[mask].reshape(-1,3),faces.reshape(-1,3),color,
                   normals=normals[mask].reshape(-1,3))


def _crown(m, rng, centre, radii, count, size, colors=_GREENS, square=False, tips=3):
    """A shadowed inner crown and shoots distributed over its flanks and top."""
    def shape(v):
        # Project radially to a rounded box without crowding the corners.
        return v/np.linalg.norm(v,ord=6,axis=1,keepdims=True) if square else v
    core = shape(_SPHERE.vertices)*radii*rng.uniform(.81,.99,(len(_SPHERE.vertices),1))
    m.mesh(centre+core,_SPHERE.faces,colors[0],normals=_unit(_SPHERE.vertices/radii))
    z = np.linspace(-.58 if square else -.84,1,count)
    a = np.arange(count)*_GOLDEN + rng.uniform(-.2,.2,count) + rng.uniform(0,tau)
    r = np.sqrt(1-z*z)
    dirs = np.column_stack((r*np.cos(a),r*np.sin(a),z))
    roots = centre + shape(dirs)*radii*rng.uniform(.83,1.035,(count,1))
    axes = _unit(dirs/radii) + rng.normal(0,.32,dirs.shape) + .32*_UP
    _sprays(m,rng,roots,axes,size,colors,tips)


def boxwood(m, r=.32, seed=0):
    """Clipped evergreen ball of nominal radius r with a short woody stem."""
    rng = np.random.default_rng(seed)
    h = r*rng.uniform(.91,1.07)
    m.cyl((0,0,0),.12*r,h,"bark",seg=7)
    _crown(m,rng,[0,0,h+.07], [r,r*rng.uniform(.92,1.04),h], 101,.255*r,tips=4)


def hedge(m, length, h=.65, d=.46, seed=0):
    """Low clipped hedge along +X, starting at the centre of its first end."""
    rng = np.random.default_rng(seed)
    n = max(1,round(length/.57))
    step = length/n
    for i in range(n):
        height = h*rng.uniform(.91,1.06)
        _crown(m,rng,[(i+.5)*step,0,height*.48],
               [.63*step,.47*d,height*.5],28,.27*d,square=True)


def hydrangea(m, h=.98, seed=0, bloom="porcelain"):
    """Loose broadleaf shrub, about as wide as tall, with domes of tiny florets."""
    rng = np.random.default_rng(seed)
    green = ("hedge","myrtle","leaf","myrtle")
    _crown(m,rng,[0,0,.42*h],np.array([.38,.35,.32])*h,89,.12*h,green)
    for i in range(rng.integers(6,10)):
        side = _radial(i*_GOLDEN)*np.sqrt(i/9)*rng.uniform(.33,.44)
        head = h*(side + _UP*(rng.uniform(.83,.95)-.26*np.linalg.norm(side)))
        _limb(m,[h*.3*side,head*.64,head],[h*.009,h*.008,h*.006],4,"myrtle")
        _crown(m,rng,head-.164*h*_UP,np.array([.13,.13,.113])*h,10,.103*h,green)
        radius = h*rng.uniform(.086,.126)
        _crown(m,rng,head,np.array([1,1,.88])*radius,12,.49*radius,
               (bloom,"blush",bloom,"bud"))


def fountain_grass(m, h=.71, seed=0):
    """Spray of arching strappy blades and taller golden seed heads."""
    rng = np.random.default_rng(seed)
    for color in ("reed","shoot","straw"):
        p, f = [], []
        for _ in range(26 if color!="straw" else 9):
            a = rng.uniform(0,tau)
            out = _radial(a)
            across = _radial(a+tau/4+rng.uniform(-.65,.65))
            lean = rng.uniform(.1,.69)
            rise = rng.uniform(.77,1.08)-.77*lean
            w = rng.uniform(.009,.022)*h*across
            start = .171*h*lean*out
            mid = start+h*(lean*.29*out + rise*.8*_UP)
            tip = start+h*(lean*out+(rise-.34*lean)*_UP)
            j = len(p)
            p.extend([start-w,start+w,mid-w*.67,mid+w*.67,tip])
            f.extend([(j,j+1,j+2),(j+2,j+1,j+3),(j+2,j+3,j+4)])
        # Both sides of a curled ribbon are visible through the gaps.
        faces = np.asarray(f)
        normals = _unit(np.array(p)+.11*h*_UP)
        m.mesh(p,np.vstack((faces,faces[:,::-1])),color,normals=normals)
    for i in range(6):
        tip = h*(_radial(i*_GOLDEN)*rng.uniform(.1,.41)+_UP*rng.uniform(.75,1.13))
        _limb(m,[np.zeros(3),tip],[.006*h,.004*h],3,"reed")
        _limb(m,[tip,tip*1.09,tip*1.16],[.009*h,.021*h,.003*h],4,"straw")


def hosta(m, r=.27, seed=0):
    """Low mound of folded, pointed leaves, anchored at the root crown."""
    rng = np.random.default_rng(seed)
    for i in range(17):
        a = i*_GOLDEN
        t = i/17
        direction = _radial(a)
        w = r*rng.uniform(.14,.22)*_radial(a+tau/4)
        tip = r*((.32+t*.72)*direction+(1.18-t)*_UP)*rng.uniform(.87,1.08)
        centre = .6*tip+r*(.26+.06*t)*_UP
        ridge = centre+.061*r*_UP
        m.mesh([np.zeros(3),centre-w,tip,centre+w,ridge],
               [[0,1,4],[1,2,4],[2,3,4],[3,0,4]],rng.choice(["myrtle","leaf","shoot"]),
               crease=70)


def salvia(m, h=.48, seed=0):
    """Groundcover rosette with a loose group of purple flower spikes."""
    rng = np.random.default_rng(seed)
    _crown(m,rng,[0,0,.23*h],np.array([.32,.3,.25])*h,22,.16*h)
    for i in range(7):
        tip = h*(_UP*rng.uniform(.69,1.08)+_radial(i*_GOLDEN)*rng.uniform(.07,.37))
        _limb(m,[np.zeros(3),tip*.86],[.007*h,.005*h],3,"reed")
        _limb(m,[tip*.68,tip*.82,tip],h*np.array([.034,.046,.005]),5,"violet")


def _limb(m, points, radii, sides=6, color="bark"):
    """Continuous taper through each crotch, with rings normal to the branch."""
    axis = _unit(np.gradient(points,axis=0))
    u = _unit(np.cross(axis,np.array([1.,0.,0.])))
    v = np.cross(axis,u)
    a = np.arange(sides)*tau/sides
    normal = u[:,None]*np.cos(a)[:,None]+v[:,None]*np.sin(a)[:,None]
    pos = np.asarray(points)[:,None]+normal*np.asarray(radii)[:,None,None]
    faces = []
    for i in range(len(points)-1):
        for j in range(sides):
            left,right = i*sides+j,i*sides+(j+1)%sides
            faces.extend([(left,right,right+sides),(left,right+sides,left+sides)])
    m.mesh(pos.reshape(-1,3),faces,color,normals=normal.reshape(-1,3))


def serviceberry(m, h=3.45, seed=0):
    """Small ornamental tree with a flared trunk and spreading, forked branches."""
    rng = np.random.default_rng(seed)
    lean = _radial(rng.uniform(0,tau))
    trunk = [np.zeros(3),.067*_UP, .246*_UP+.021*lean, .43*_UP-.01*lean,
             .6*_UP+.038*lean, .85*_UP+.018*lean]
    _limb(m,h*np.array(trunk),h*np.array([.043,.024,.019,.014,.01,.004]),9)
    for i in range(10):
        side = _radial(_GOLDEN*i)
        reach = rng.uniform(.235,.31)*(1-.55*(i/10)**2)
        base = trunk[min(4,2+i//3)]
        elbow = base + side*reach*.43 + _UP*rng.uniform(.077,.143)
        fork = elbow + side*reach*.37 + _UP*rng.uniform(.063,.108)
        _limb(m,h*np.array([base,elbow,fork]),h*np.array([.014,.009,.006]))
        for j in (-1,0,1):
            start = elbow if j<0 else fork
            delta = _radial(_GOLDEN*i+j*1.18)*rng.uniform(.078,.146)
            end = start+delta+_UP*rng.uniform(.046,.166)
            _limb(m,h*np.array([start,end]),h*np.array([.006,.0019]),4)
            scale = h*rng.uniform(.074,.117)
            _crown(m,rng,h*end,scale*np.array([1.08,1,.75]),40,.46*scale,
                   ("myrtle","leaf","shoot","reed"))


def mulch_bed(m, outline, edge=.042, rim="bark"):
    """Edged bed in plan coordinates. Soil sits 35 mm above the lawn anchor."""
    bed = Polygon(outline)
    inner = bed.buffer(-edge,join_style=2)
    if inner.is_empty or inner.geom_type!="Polygon":
        raise ValueError("Bed too narrow for edging")
    outer = np.array(bed.exterior.coords)
    inset = np.array(inner.exterior.coords)
    if bed.exterior.is_ccw:
        outer = outer[::-1]
    if inner.exterior.is_ccw:
        inset = inset[::-1]
    if len(outer)!=len(inset):
        raise ValueError("Bed too narrow for edging")
    first = np.linalg.norm(inset[:-1]-outer[0],axis=1).argmin()
    inset = np.concatenate((inset[first:-1],inset[:first+1]))
    m.face(inner,(0,0,.035),(1,0,0),(0,1,0),"mulch",worlduv=True)
    # Short sections give the thin edging enough vertices to catch dappled light.
    pos,faces = [],[]
    for a,b,c,d in zip(outer,outer[1:],inset,inset[1:]):
        steps = int(np.ceil(np.linalg.norm(b-a)/.18))
        for i,t in enumerate(np.linspace(0,1,steps+1)):
            x,y = a+t*(b-a)
            u,v = c+t*(d-c)
            j = len(pos)
            pos.extend([(x,y,0),(x,y,.06),(u,v,.06),(u,v,.035)])
            if i:
                for k in range(j,j+3):
                    faces.extend([(k-4,k-3,k),(k,k-3,k+1)])
    m.mesh(pos,faces,rim)
