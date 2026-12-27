"""Sanitary fittings and utility appliances."""
from math import sin, cos, pi
import numpy as np
from shapely.geometry import Polygon
from .geom import Z, rrect, dshape, top
from . import catalog_furniture as c


def _rounded_front(m, bounds, y0, y1, radius, mat, bevel=.003, opening=None):
    """Enamel pressing with a small rolled edge around its front face."""
    x0, z0, x1, z1 = bounds
    rings = []
    for y, inset in ((y0, bevel), (y0+bevel, 0), (y1-bevel, 0), (y1, bevel)):
        outline = rrect(x0+inset, z0+inset, x1-inset, z1-inset,
                        radius-inset*.65, 0, n=5)[::-1]
        outline[:, [1, 2]] = outline[:, [2, 1]]
        outline[:, 1] = y
        rings.append(outline)
    m.loft(rings, mat, crease=44, cap0=False, cap1=False)
    m.face(Polygon(rings[0][:, (0, 2)]), (0, y0, 0), (1, 0, 0), Z, mat)
    front = rings[-1][:, (0, 2)]*[-1, 1]
    m.face(Polygon(front, holes=opening), (0, y1, 0), (-1, 0, 0), Z, mat)


def _control_panel(m, z0, w, d, h, dryer, series):
    compact = series == 'compact'
    older = series == 'older'
    bottom, top = z0+h*(.866 if compact else .869), z0+h-.019
    center = (bottom+top)/2
    span = w*(.466 if compact else .451)
    panel_depth = d+.006
    _rounded_front(m, (-span, bottom, span, top), d-.004, panel_depth, .011,
                   'china' if older else 'graphite')
    # The drawer seam and finger recess are separate from the controls.
    drawer_left, drawer_right = w*.217, span-.009
    if not dryer or compact:
        _rounded_front(m, (drawer_left, bottom+.009, drawer_right, top-.007),
                       panel_depth-.003, panel_depth+.002, .005,
                       'china' if older else 'screen', bevel=.001)
        m.box(drawer_left+.010, panel_depth+.002, center-.005, drawer_right-.009,
              panel_depth+.004, center+.002, 'shadow', skip='f')
    kx = w*.060 if compact else .014
    r = .023 if compact else .027
    m.lathe([(0, 0), (r+.004, 0), (r+.004, .002), (r, .004), (r-.002, .011),
             (r-.005, .014), (0, .014)], (kx, panel_depth, center),
            'inox' if older else 'alloy', 'y', 40)
    m.cyl((kx, panel_depth+.013, center), r-.005, .003,
          'graphite', 'y', 32, bev=.001)
    for angle in np.linspace(.55, 5.7, 11):
        x, z = kx+(r+.010)*np.cos(angle), center+(r+.010)*np.sin(angle)
        m.box(x-.0015, panel_depth+.001, z-.0015, x+.0015,
              panel_depth+.002, z+.0015, 'alloy', skip='f')
    display_left, display_right = -span+.012, -w*.115
    _rounded_front(m, (display_left, center-.020, display_right, center+.025),
                   panel_depth-.002, panel_depth+.002, .005, 'screen', bevel=.001)
    for x in np.linspace(display_left+.015, display_right-.014, 4 if dryer else 5):
        m.box(x-.005, panel_depth+.0025, center-.010, x+.005,
              panel_depth+.0035, center-.007, 'alloy', skip='f')
    for x in np.linspace(display_left+.017, display_left+.061, 3):
        for side in (-1, 1):
            m.box(x-.003, panel_depth+.0025, center+.011+side*.005, x+.003,
                  panel_depth+.0035, center+.012+side*.005, 'alloy', skip='f')
    m.cyl((display_right-.011, panel_depth+.0015, center+.009), .005, .002,
          'graphite', 'y', 12)


def _machine(m, z0, w, d, h, dryer, body, series, doors=None):
    """doors: a list to collect the door (rim, glazing, grip) that swings open, with its hinge in plan."""
    compact = series == 'compact'
    older = series == 'older'
    panel_y = d-(.025 if compact else .040)
    base, top = z0+.010, z0+h-.005
    r = w*(.414 if compact else .423 if not older else .395)
    center_z = z0+h*(.487 if compact else .521 if not older else .495)
    hole = [(.75*r*cos(a), center_z+.75*r*sin(a)) for a in np.arange(64)*pi/32]
    _rounded_front(m, (-w/2, base, w/2, top), .003, panel_y, .018, body, .009, [hole])
    m.box(-w/2+.035, .044, z0, w/2-.035, panel_y-.025, base+.001,
          'shadow', skip='t')
    if not (compact or older):
        # The recessed field below the controls follows the capsule form in the elevation.
        _rounded_front(m, (-w*.449, z0+h*.135, w*.449, z0+h*.881),
                       panel_y-.007, panel_y+.006, .112, body, .004, [hole])

    c = (0, panel_y, center_z)
    # Lip, compressed rubber bellows and recessed stainless drum.
    m.lathe([(r-.003, -.001), (r+.001, .002), (r+.001, .010), (r-.001, .014),
             (r-.007, .015),(.76*r,.01),(.71*r,.012),(.675*r,0),(.69*r,-.018),
             (.67*r,-.032),(.7*r,-.047),(.74*r,-.06)], c, 'shadow', 'y', 64)
    depth = d*.54
    m.lathe([(.737*r,-.055),(.805*r,-.081),(.85*r,-.117),(.85*r,-depth+.022),
             (.75*r,-depth),(.37*r,-depth),(.32*r,-depth+.024),(0,-depth+.024)],
            c, "inox", "y", 48)
    for i in range(3):
        a = i*pi*2/3
        x, z = .829*r*cos(a), center_z+.829*r*sin(a)
        m.cyl((x,panel_y-depth+.038,z),.022,depth-.171,"alloy","y",10,bev=.006)
    rim = 'inox' if older else 'graphite'
    nf, nm = len(m.faces), len(m.meshes)
    m.lathe([(r-.002, .011), (r-.002, .020), (r-.008, .030),
             (r-.017, .035), (r-.028, .036), (r-.040, .032),
             (r-.049, .024), (r-.049,.016), (r-.042,.013), (r-.012,.012),
             (r-.002,.011)], c, rim, 'y', 64, crease=46)
    # Smoked, slightly domed glazing, with a darker shoulder against the molded rim.
    glass_depth = .029 if older else .037
    m.lathe([(0,.016), (r*.55,.015), (r*.68,.012), (r-.048,.016),
             (r-.048, .023), (r-.055, glass_depth-.004), (r*.70, glass_depth+.004),
             (r*.43, glass_depth+.008), (r*.19, glass_depth+.010), (0, glass_depth+.0105)],
            c, 'smoke', 'y', 72, crease=52)
    # A low arc on the latch side catches light like the inset handgrip.
    # Compact machines have right-hand grips.
    turn = np.pi if (dryer or compact) else 0
    angle = np.linspace(-.33, .34, 11)+turn
    grip = r-.025
    m.tube([(grip*np.cos(a), panel_y+.034+.007*np.cos(a-turn),
             center_z+grip*np.sin(a)) for a in angle], .0045, rim, 8)
    if doors is not None:
        # Hinged on the side away from the grip; it swings out toward the room.
        side = 1 if turn else -1
        T = m.xf; hinge = T@[side*(r+.004), panel_y+.022, center_z, 1]; along = T[:2, :2]@[-side, 0]
        doors.append(dict(parts=m.faces[nf:]+m.meshes[nm:], pivot=[float(hinge[0]), float(hinge[1])],
                          closed=float(np.degrees(np.arctan2(along[1], along[0]))), sign=-side,
                          w=2*r+.008, h=2*r+.008, z0=float(hinge[2])-r-.004))
    _control_panel(m, z0, w, panel_y+.003, h, dryer, series)
    if compact:
        x, z = -w*.335, z0+.103
        m.cyl((x, panel_y-.001, z), .055, .004, 'shadow', 'y', 40, bev=.001)
        m.cyl((x, panel_y+.002, z), .052, .006, body, 'y', 44, bev=.002)
        m.box(x-.007, panel_y+.006, z+.038, x+.007, panel_y+.009, z+.041,
              'graphite', skip='f')
        if dryer:
            for xx in (-.019, -.0095, 0, .0095, .019):
                m.box(x+xx-.002, panel_y+.007, z-.015, x+xx+.002, panel_y+.009,
                      z+.015, 'shadow', skip='f')


def toilet(m, mat="china"):
    R = []
    for z in (0, .012, .10, .20, .28, .34, .378, .39):
        t = np.clip(z/.36, 0, 1)**1.3; g = 1 if z not in (0, .39) else .985; R.append(dshape((.118+.068*t)*g, (.215+.04*t)*g, .455, .115+.03*t, .03, .30, z))
    m.loft(R, mat)
    lid = lambda s, z: dshape(.19*s, .258*s, .462, .168*s, .205, .36, z); m.loft([lid(.985, .394), lid(1, .398), lid(1, .410), lid(.985, .413), lid(.985, .416), lid(1, .419), lid(1, .432), lid(.97, .440)], mat)
    b = lambda e, r, z: rrect(-.2-e, .012-e, .2+e, .195+e, r, z)
    m.loft([b(-.012, .03, .372), b(0, .035, .385), b(0, .035, .757)], mat, cap1=False); m.loft([b(.004, .035, .757), b(.008, .035, .761), b(.008, .035, .782), b(0, .032, .792)], mat)
    m.cyl((0, .1, .792), .022, .005, "alloy")


def towel(m, width=.38, drop=.54, radius=.012, mat="canvas"):
    """Sweep a padded U across the rail. Each end has a narrow woven band."""
    rings = []
    for u in np.linspace(-1, 1, 17):
        edge = abs(u)**12
        x = u*width/2
        wave = np.sin(7*u+.7) + .45*np.cos(13*u-.3)
        thickness = (.024 if mat == "canvas" else .019)*(1-.24*edge)
        inner = radius+.00016
        outer = []
        inside = []
        for side in (1, -1):
            length = drop*(1+.035*side+.012*u+.009*wave)
            # A little extra cloth in the folds towards the hem.
            for t in np.linspace(0, 1, 9):
                ripple = np.sin(9*u+side*.6+t*.9)
                gap = t*(.009+.005*ripple+.003*wave)
                depth = thickness*(1+.11*t*wave)
                z = -t*(length-.057)
                y = side*(inner+gap)
                inside.append((y, z))
                outer.append((y+side*depth, z))
            for h, scale in [(.051, 1), (.047, .82), (.024, .82), (.020, 1), (.009, 1)]:
                inside.append((y, h-length))
                outer.append((y+side*depth*scale, h-length))
            if side == 1:
                inside.reverse()
                outer.reverse()
                for angle in np.linspace(0, np.pi, 13)[1:-1]:
                    direction = np.array([np.cos(angle), np.sin(angle)])
                    inside.append(inner*direction)
                    outer.append((inner+thickness)*direction)
        # Turn the hems under and close the two ends of the cross section.
        def hem(i):
            a, b = np.array(outer[i]), np.array(inside[i])
            mid = (a+b)/2
            return [mid+(a-mid)*np.cos(t)-[0, .009*np.sin(t)]
                    for t in np.linspace(0, np.pi, 5)[1:-1]]

        section = np.array(outer+hem(-1)+inside[::-1]+hem(0)[::-1])
        sway = .004*np.sin(4*section[:, 1]+8*section[:, 0]+u)
        rings.append(np.c_[x+sway, section])

    # Match the inner and outer contours at the selvedges. A fan across
    # the concave U would close the space occupied by the rail.
    n = len(rings[0])
    faces = []
    for offset in range(0, n*(len(rings)-1), n):
        for j in range(n):
            a, b = offset+j, offset+(j+1)%n
            faces.extend([(a,b,b+n), (a,b+n,a+n)])
    for offset in (0, n*(len(rings)-1)):
        for j in range(n//2-4):
            a, b = offset+j, offset+j+1
            c, d = offset+n-4-j, offset+n-5-j
            faces.extend([(a,b,d), (a,d,c)])
            if j == 0:
                faces.extend([(a,c,c+1), (a,c+1,c+2), (a,c+2,c+3)])
            elif j == n//2-5:
                faces.extend([(b,b+1,b+2), (b,b+2,b+3), (b,b+3,d)])
    faces = np.asarray(faces)
    faces[-2*(n-2):-(n-2)] = faces[-2*(n-2):-(n-2), ::-1]
    m.mesh(np.vstack(rings), faces, mat, crease=65)


def laundry(F,key,x,y,rot,z=0,w=.64,d=.686,h=.87,dryer=False,body="china"):
    """Register the round door as an independent moving leaf."""
    doors = []
    with F.m.at(x,y,z,rot):
        _machine(F.m,0,w,d,h,dryer,body,"compact",doors)
    F.glass_door(key,**doors[0],most=112)
    if z<.5:
        F.block(x,y,rot,-w/2,0,w/2,d)


def hook(m,metal="gilt"):
    m.cyl((0,0,0),.024,.008,metal,"y",16)
    m.tube([(0,.008,0),(0,.055,0),(0,.064,.026)],.008,metal,10)


def towel_bar(m,w=.62,drop=.56,linen="canvas",metal="gilt"):
    for x in (-w/2,w/2):
        m.cyl((x,0,0),.028,.012,metal,"y",16)
        m.cyl((x,.012,0),.012,.063,metal,"y",12)
    m.cyl((-w/2-.012,.075,0),.012,w+.024,metal,"x",12)
    with m.at(0,.075):
        towel(m,w*.71,drop,.012,linen)


def mirror(m,w=.78,h=.852,frame="gilt"):
    a = w/2
    m.box(-a,.001,0,a,.027,h,frame)
    m.quad((a-.017,.029,.017),(-1,0,0),(0,0,1),w-.034,h-.034,"mirror")


def vanity(m,w=1.1,d=.533,wood="smoked",metal="gilt",stone="marble",style="shaker"):
    from .catalog_kitchen import cabinet, sink, counter, faucet
    from shapely.affinity import translate
    with m.at(0,0,.159):
        cabinet(m,w-.036,d-.03,.681,wood,metal,style,upper=True,basin=True)
    with m.at(0,.131,.881):
        hole = sink(m,min(.564,w-.168),d-.185,.143,grate=False)
    with m.at(0,0,.84):
        counter(m,w,d,.041,stone,translate(hole,0,.131))
    with m.at(0,.071,.881):
        faucet(m,metal,.251,.151)
    if w>.87:
        x = w/2-.099
        m.cyl((x,.148,.881),.043,.126,"oat",bev=.014)
        m.cyl((x,.148,1.007),.017,.035,metal)
        m.tube([(x,.148,1.037),(x-.044,.156,1.037)],.005,metal)
        with m.at(-x,.161,.881):
            c.plant(m,.288,"china")


def shower_valve(m,metal="alloy",h=2.11,reach=.323):
    m.cyl((0,0,1.075),.083,.014,metal,"y",32,bev=.005)
    m.cyl((0,.013,1.075),.036,.057,metal,"y",22,bev=.004)
    m.tube([(0,.062,1.075),(.009,.071,.966)],.011,metal)
    with top(m):
        m.cyl((0,0,h),.036,.012,metal,"y",16)
        m.tube([(0,0,h),(0,reach-.033,h),(0,reach,h-.018),(0,reach,h-.064)],.012,metal)
        m.cyl((0,reach,h-.083),.128,.025,metal,bev=.004)
        m.cyl((0,reach,h-.089),.117,.006,"graphite")
        for i in range(16):
            a = i*pi/8
            m.cyl((.094*cos(a),reach+.094*sin(a),h-.092),.004,.004,metal,seg=6)


def _glass(m,w,h,metal):
    m.box(0,-.005,0,w,.005,h,"glass","glass",split=False)
    for x in (0,w-.009):
        m.box(x,-.007,0,x+.009,.007,h,metal)
    for z in (0,h-.012):
        m.box(0,-.008,z,w,.008,z+.012,metal)


def shower(F,key,x,y,rot,w=1.08,d=.95,tile="pooltile",metal="gilt",flush=False):
    """Corner enclosure. Tiled back and left (-X) return. Hinge at right."""
    m = F.m
    a = w/2
    with m.at(x,y,0,rot):
        rise = 0 if flush else .058
        if rise:
            m.box(-a,0,0,a,d,rise,"marble")
        m.box(-a,.001,rise,a,.024,2.418,tile)
        m.box(-a,.024,rise,.022-a,d,2.418,tile)
        m.box(.026-a,.025,rise,a-.025,d-.029,rise+.003,tile)
        m.box(-.183,.187,rise+.003,.183,.231,rise+.006,"inox")
        with m.at(0,.024):
            shower_valve(m,metal)
        with m.at(a-.009,.024,rise+.001,90):
            _glass(m,d-.047,2.026,metal)
        with m.at(.021-a,d-.01,rise+.001):
            _glass(m,w-.691,2.026,metal)
        with m.at(a-.019,d-.01,rise+.006,180):
            nf,nm = len(m.faces),len(m.meshes)
            _glass(m,.641,2.021,metal)
            for z in (.272,1.725):
                m.box(-.011,-.013,z,.059,.013,z+.082,metal)
            for side in (0,180):
                with m.at(.569,0,1.003,side):
                    c.pull(m,0,.005,0,.292,metal,True,.01)
            parts = m.faces[nf:]+m.meshes[nm:]
            pivot = m.xf[:2,3].tolist()
            F.glass_door(key,parts,pivot,rot+180,1,.641,2.021,rise+.006)
    F.block(x,y,rot,-a,0,a,d)


def tub(m,w=1.78,d=.84,h=.532,tile="pooltile",metal="gilt"):
    """Apron tub with a tiled return, rain head and fixed bath screen."""
    from .catalog_kitchen import sink,counter
    from shapely.affinity import translate
    a = w/2
    m.box(-a,.001,0,a,.021,2.407,tile)
    m.box(-a,.021,0,.022-a,d,2.407,tile)
    with m.at(.012,.104,h):
        hole = sink(m,w-.212,d-.19,h-.115,"china",False)
    with m.at(.012,.023,h-.057):
        counter(m,w-.029,d-.023,.057,"china",translate(hole,0,.081))
    m.box(.026-a,d-.054,.027,a-.007,d-.011,h-.057,"china")
    m.box(a-.056,.023,.027,a-.007,d-.054,h-.057,"china")
    m.box(.03-a,.023,0,a-.039,d-.063,.051,"graphite")
    with m.at(.023-a,d*.5,0,-90):
        shower_valve(m,metal,2.19)
        m.cyl((0,0,.694),.033,.024,metal,"y")
        m.tube([(0,.02,.694),(0,.161,.694),(0,.163,.652)],.019,metal)
    with m.at(.026-a,d-.034,h):
        _glass(m,w*.521,1.575,metal)
        c.pull(m,.32,.005,.67,.44,metal)
        with m.at(.32,.034,.67):
            towel(m,.27,.374,.008,"canvas")
    with m.at(a-.121,.151,h):
        m.cyl((0,0,0),.041,.15,"pine",bev=.009)
        m.cyl((0,0,.15),.024,.034,"gilt")


def heated_rail(m,w=.52,metal="gilt",linen="canvas",bars=12):
    """Wall anchor at bottom of ladder."""
    for x in (-w/2,w/2):
        m.cyl((x,.092,0),.017,.094*bars,metal,seg=12,bev=.003)
        for z in (.084,.094*bars-.084):
            m.cyl((x,0,z),.015,.092,metal,"y",10)
            m.cyl((x,0,z),.032,.012,metal,"y",12)
    for i in range(bars):
        m.cyl((-w/2,.092,.094*(i+.5)),.011,w,metal,"x",10)
    with m.at(-.028,.092,.094*(bars-1.5)):
        towel(m,.717*w,.493,.011,linen)
