"""Modular casework, worktops and kitchen equipment."""
from math import pi, cos, sin
import numpy as np
from shapely.geometry import Polygon
from .geom import rrect
from . import catalog_furniture as c
from .catalog_bath import towel


def _box(m, x0, y0, z0, x1, y1, z1, mat, r=.006, b=.002, n=3):
    """box with rounded upright corners and eased top and bottom arrises"""
    R = lambda i, z: rrect(x0+i, y0+i, x1-i, y1-i, max(r-i, .0008), z, n)
    m.loft([R(b, z0), R(0, z0+b), R(0, z1-b), R(b, z1)], mat, crease=40)


def _rod(m, pts, r, mat, seg=8):
    m.tube(pts, r, mat, seg)


def _disc(m, x, y, z, r, t, mat, seg=16, bev=.0015):
    """short cylinder standing out toward +y"""
    m.cyl((x, y, z), r, t, mat, 'y', seg, bev=bev)


def espresso(m, color="celadon", grip="smoked"):
    BLUE, WOOD = color, grip
    BLK, CHR, STL = "graphite", "alloy", "inox"
    FACE, SCREEN, DIAL = "china", "screen", "shadow"
    # four black conical feet
    for x in (-.135, .135):
        for y, x in ((.092, x*.84), (.445, x)):
            m.lathe([(0, 0), (.016, 0), (.017, .004), (.011, .022), (0, .022)], (x, y, 0), BLK, seg=14)
    # black plinth under the rear body
    _box(m, -.128, .062, .022, .128, .329, .086, BLK, .01, .003)
    # drip tray: blue box, chrome rim, slotted stainless grate over a dark well
    _box(m, -.171, .332, .018, .171, .475, .064, BLUE, .008, .002)
    for x0, y0, x1, y1 in ((-.171, .464, .171, .475), (-.171, .332, .171, .339), (-.171, .3395, -.162, .4635), (.162, .3395, .171, .4635)):
        _box(m, x0, y0, .0642, x1, y1, .074, CHR, .002, .001, 1)
    m.box(-.1618, .3393, .0642, .1618, .4637, .0652, BLK, skip='d')
    for i in range(21):                                  # bars running front to back
        x = -.1605+i*.016
        m.box(x, .340, .068, x+.0042, .463, .0725, STL, skip='d')
    for y in (.3405, .400, .4575): m.box(-.1615, y, .0682, .1615, y+.005, .0727, STL, skip='d')
    for x in (-.083, .083):                              # the square openings
        for y in (.363, .416):
            m.box(x-.016, y, .0692, x+.016, y+.027, .0733, STL, skip='d')
            m.box(x-.012, y+.004, .0733, x+.012, y+.023, .0744, BLK, skip='d')
    # rear body: a wedge that widens and leans back as it rises
    R = lambda hw, y0, z: rrect(-hw, y0, hw, .33, .007, z, 3)
    m.loft([R(.129, .068, .086), R(.131, .062, .092), R(.150, .020, .218), R(.166, .003, .346), R(.164, .005, .35)], BLUE, crease=40)
    # front panel under the control box, carrying the gauges
    F = lambda hw, z: rrect(-hw, .329, hw, .372, .006, z, 3)
    m.loft([F(.130, .088), F(.132, .092), F(.148, .222), F(.147, .2285)], BLUE, crease=40)
    # side plates, standing above the cup deck as its side walls
    for s in (-1, 1):
        S = lambda y0, y1, z: rrect(min(s*.1665, s*.180), y0, max(s*.1665, s*.180), y1, .0025, z, 2)
        m.loft([S(.022, .334, .226), S(.018, .336, .232), S(.001, .336, .374), S(.002, .334, .378)], BLUE, crease=40)
        _rod(m, [(s*.160, .02, .366), (s*.160, .30, .366)], .0035, CHR, 8)
        for y in (.03, .29): _rod(m, [(s*.160, y, .366), (s*.168, y, .366)], .003, CHR, 6)
        for z in (.244, .356): _disc(m, s*.1735, .3355, z, .0042, .0022, CHR, 10, .0008)
        for y, z in ((.04, .345), (.30, .345), (.30, .25)):          # and on the outer faces
            m.cyl((s*.1797 if s > 0 else -.1819, y, z), .0042, .0022, CHR, 'x', 10, bev=.0008)
    # cup deck: stainless with two banks of slots, low blue lip at the back
    m.box(-.1662, .012, .350, .1662, .30, .355, STL, skip='d')
    for x in (-.072, .072):
        for i in range(17):
            y = .05+i*.0135
            m.box(x-.036, y, .355, x+.036, y+.0042, .3565, BLK, skip='d')
    _box(m, -.165, .004, .3505, .165, .0115, .362, BLUE, .002, .001, 1)
    # control box carried forward over the group
    _box(m, -.161, .3005, .228, .161, .452, .355, BLUE, .006, .002)
    for x in (-.149, .149):
        for z in (.24, .343): _disc(m, x, .4518, z, .0038, .002, CHR, 10, .0008)
    # little display
    _box(m, -.019, .4515, .318, .019, .4545, .343, SCREEN, .0015, .0006, 1)
    # paddle: walnut bar with a groove, dark end pieces, and its raised head toward the viewer's right
    _box(m, -.088, .452, .266, .092, .478, .306, WOOD, .012, .005)
    m.box(-.022, .4778, .2835, .074, .4785, .2885, BLK, skip='f')
    for x0, x1 in ((-.103, -.0882), (.0922, .104)): _box(m, x0, .452, .276, x1, .470, .297, BLK, .004, .0015, 2)
    _box(m, -.074, .4522, .262, -.030, .502, .314, WOOD, .008, .0035)
    _box(m, -.0745, .5022, .266, -.0295, .508, .311, CHR, .004, .0015, 2)
    _box(m, -.0752, .470, .3142, -.0288, .5075, .318, CHR, .0016, .001, 1)
    # viewer's left knob: walnut collar, stainless cap with a slot
    x, z = .127, .284
    _disc(m, x, .452, z, .029, .011, WOOD, 24, .002)
    _disc(m, x, .463, z, .0245, .026, CHR, 24, .003)
    _disc(m, x, .489, z, .018, .0012, DIAL, 24, 0)
    m.box(x-.017, .4902, z-.0022, x+.017, .491, z+.0022, STL, skip='f')
    # viewer's right knob: stainless rim round a black face with four marks
    x = -.127
    _disc(m, x, .452, z, .0255, .008, WOOD, 24, .0015)
    _disc(m, x, .460, z, .028, .026, CHR, 24, .003)
    _disc(m, x, .486, z, .023, .004, BLK, 24, .0012)
    _disc(m, x, .490, z, .007, .002, CHR, 14, .0006)
    for dx, dz in ((0, .0155), (0, -.0155), (.0155, 0), (-.0155, 0)):
        m.box(x+dx-.0028, .4898, z+dz-.0018, x+dx+.0028, .4908, z+dz+.0018, FACE, skip='f')
    # two pressure gauges on the lower front
    for x in (-.112, .112):
        m.lathe([(0, 0), (.0235, 0), (.0235, .012), (.0215, .015), (.019, .013), (.019, .01)], (x, .3718, .178), CHR, 'y', 24)
        _disc(m, x, .3818, .178, .019, .0006, FACE, 24, 0)
        for a in np.radians(np.arange(-40, 221, 32.5)):
            c, s = np.cos(a), np.sin(a)
            _rod(m, [(x+.0135*c, .3827, .178+.0135*s), (x+.017*c, .3827, .178+.017*s)], .0006, BLK, 4)
        _rod(m, [(x, .3832, .178), (x+.008, .3832, .190)], .0009, BLK, 5)
        _disc(m, x, .3824, .178, .0025, .0016, BLK, 10, 0)
        _disc(m, x*1.04, .3715, .118, .004, .0025, CHR, 10, .0008)
    # group head
    g = (0, .385, 0)
    m.lathe([(0, .193), (.034, .193), (.037, .197), (.037, .206), (.046, .209), (.047, .222), (.044, .2285), (0, .2285)], g, CHR, seg=28)
    _rod(m, [(0, .369, .218), (0, .378, .218)], .022, CHR, 12)
    # portafilter: basket, two spouts, ferrule and the turned walnut handle
    m.lathe([(0, .166), (.022, .168), (.031, .177), (.0335, .193), (0, .193)], g, CHR, seg=24)
    for x in (-.011, .011): _rod(m, [(x, .385, .17), (x*1.5, .388, .155), (x*1.5, .39, .147)], .005, CHR, 8)
    m.lathe([(0, 0), (.0105, 0), (.0115, .02), (.0145, .024), (.0145, .032), (0, .032)], (0, .415, .181), CHR, 'y', 18)
    m.lathe([(0, .032), (.0125, .032), (.0135, .048), (.0175, .078), (.0192, .1), (.0175, .11), (.011, .115), (0, .116)], (0, .415, .181), WOOD, 'y', 20)
    # hot water spout on the viewer's left
    m.cyl((.108, .412, .205), .0085, .0235, CHR, seg=14, bev=.0015)
    m.cyl((.108, .412, .196), .0062, .0092, STL, seg=12)
    # steam wand on the viewer's right
    m.cyl((-.105, .40, .214), .012, .0142, CHR, seg=16, bev=.003)
    _rod(m, [(-.105, .40, .218), (-.107, .408, .208), (-.118, .421, .201), (-.138, .437, .197), (-.152, .448, .190), (-.160, .456, .176),
             (-.167, .466, .140), (-.172, .474, .096)], .0058, CHR, 10)
    _rod(m, [(-.1717, .4735, .100), (-.1727, .4752, .086), (-.1735, .4764, .076)], .0085, BLK, 12)


def shaker(m,w,h,mat="oat",rail=.06,style="shaker"):
    """Recessed field, stepped inner bead and a bevel on the outer edge."""
    a = w/2
    if style == "slab":
        m.box(-a,0,0,a,.022,h,mat,skip="f")
        return
    r = min(rail,h*.23,w*.23)
    m.box(-a,0,0,a,.01,h,mat,skip="b")
    profiles = [(0,.009),(.002,.022),(r-.006,.022),(r-.003,.019),
                (r,.019),(r+.005,.011)]
    rings = []
    for i,y in profiles:
        rings.append([(-a+i,y,i),(-a+i,y,h-i),(a-i,y,h-i),(a-i,y,i)])
    m.loft(rings,mat,cap0=False,cap1=False,crease=32)
    q = r+.005
    m.quad((a-q,.011,q),(-1,0,0),(0,0,1),w-2*q,h-2*q,mat)


def cabinet(m,w=.6,d=.6,h=.877,mat="oat",metal="gilt",style="shaker",
            drawers=0,doors=2,upper=False,crown=False,basin=False):
    a = w/2
    z0 = .004 if upper else .1
    if not upper:
        m.box(.026-a,.01,.001,a-.026,d-.083,z0,"shadow",skip="dt")
    m.box(-a,.001,z0,a,d-.024,h,mat,skip="ft" if basin else "f")
    n = drawers or doors
    for i in range(n):
        x = 0 if drawers else (i+.5)*w/n-a
        z = z0+.004 + (i*(h-z0)/n if drawers else 0)
        height = (h-z0)/(n if drawers else 1)-.008
        width = w/(1 if drawers else n)-.006
        with m.at(x,d-.023,z):
            shaker(m,width,height,mat,style=style)
        if drawers:
            c.pull(m,x,d,z+height*.55,min(.23,width*.42),metal)
        elif height<.36:
            c.pull(m,x,d,z+.06,.125,metal)
        else:
            handle = z+(.151 if upper else min(.96,height-.148))
            c.pull(m,x+(-1 if i%2 else 1)*(width/2-.045),d,handle,
                   .26 if height>1.3 else .146,metal,True)
    if crown:
        with m.at(0,d-.038,h+.066):
            c.crown(m,w,.0,mat)


def counter(m,w,d=.65,h=.036,mat="marble",cutout=None):
    """Eased stone with lined openings given by a polygon or multipolygon."""
    a = w/2
    rings = [rrect(i-a,i,a-i,d-i,.009-i,z,4)
             for i,z in ((.003,0),(0,.003),(0,h-.004),(.001,h-.001),(.004,h))]
    m.loft(rings,mat,cap0=False,cap1=False)
    if cutout is not None:
        # Close the stone reveal all the way down to the undermount flange.
        from shapely.geometry.polygon import orient
        for opening in getattr(cutout,"geoms",[cutout]):
            lip = np.asarray(orient(opening,sign=-1).exterior.coords)[:-1]
            m.loft([np.c_[lip,np.full(len(lip),z)] for z in (0,h)],mat,cap0=False,cap1=False)
    for ring,z,sign in [(rings[0],0,-1),(rings[-1],h,1)]:
        p = Polygon(ring[:,:2])
        if cutout is not None:
            p = p.difference(cutout)
        if sign<0:
            from .geom import trimesh_flip
            p = trimesh_flip(p)
        m.face(p,(0,0,z),(1,0,0),(0,sign,0),mat)


def sink(m,w=.61,d=.413,depth=.218,mat="china",grate=True):
    """Bowl opening at local z=0. Returns a matching polygon for counter."""
    r = min(.049,d*.13)
    rings = [rrect(i-w/2,i,w/2-i,d-i,max(.015,r-i*.5),z,6)
             for i,z in ((0,0),(.004,-.005),(.009,.04-depth),(.013,.021-depth),
                         (.021,.009-depth),(.036,.002-depth),(.052,-depth))]
    m.loft(rings,mat,cap0=False,crease=67)
    m.cyl((0,d*.4,-depth+.001),.037,.005,"inox")
    m.cyl((0,d*.4,-depth+.006),.024,.002,"graphite")
    if grate:
        for x in np.linspace(.064-w/2,w/2-.064,12):
            m.cyl((x,.046,.023-depth),.0025,d-.092,"inox","y",6)
        for y in (.054,d-.054):
            m.cyl((.057-w/2,y,.02-depth),.003,w-.114,"inox","x",6)
    return Polygon(rings[0][:,:2])


def faucet(m,metal="gilt",h=.39,reach=.206):
    m.lathe([(0,0),(.032,0),(.032,.009),(.022,.014),(.019,.105),
             (.014,.123)],(0,0,0),metal,seg=18)
    neck = [(0,0,.102)]+[(0,reach/2*(1-cos(a)),h-reach/2*(1-sin(a)))
                          for a in np.linspace(0,pi,17)]
    m.tube(neck,.012,metal)
    z = h-reach/2-.062
    m.cyl((0,reach,z),.018,.065,metal,bev=.004)
    m.cyl((0,reach,z-.003),.014,.004,"shadow")
    m.cyl((0,0,.071),.016,.042,metal,"x")
    m.tube([(.037,0,.072),(.055,.006,.104),(.061,.017,.169)],.006,metal,8)


def fridge(m,w=.86,d=.736,h=1.86,mat="inox"):
    a = w/2
    m.box(.023-a,.025,0,a-.023,d-.09,.089,"graphite")
    m.box(-a,.013,.066,a,d-.063,h-.013,"graphite")
    split = .335*h
    for x0,x1,z0,z1 in ((-a,a,.069,split-.006),(-a,-.005,split+.006,h),(.005,a,split+.006,h)):
        _box(m,x0,d-.064,z0,x1,d,z1,mat,.016,.005)
    for x in (-.043,.043):
        c.pull(m,x,d,h*.655,h*.465,"alloy",True,.014)
    c.pull(m,0,d,split-.057,w-.136,"alloy",False,.014)
    for i in range(3):
        m.box(.084-a,d-.016,.015+i*.014,a-.084,d-.009,.023+i*.014,"inox")


def _controls(m,w,d,z,knobs):
    for x in np.linspace(-w*.395,w*.395,knobs):
        if abs(x)<.08:
            continue
        m.cyl((x,d,z),.034,.01,"graphite","y",16)
        m.cyl((x,d+.01,z),.028,.033,"alloy","y",20,bev=.004)
        m.box(x-.002,d+.043,z+.006,x+.002,d+.045,z+.024,"shadow")
    m.box(-.073,d,z-.026,.073,d+.004,z+.026,"screen")
    for i in (-1,0,1):
        m.box(i*.022-.006,d+.004,z-.007,i*.022+.006,d+.006,z+.006,"glow")


def dishwasher(m,w=.596,d=.611,h=.876,mat="inox"):
    a = w/2
    m.box(-a,.015,.003,a,d-.056,h,"graphite")
    for lo,hi in ((.101,h-.09),(h-.073,h-.003)):
        _box(m,-a,d-.058,lo,a,d,hi,mat)
    _controls(m,w,d,h-.039,0)
    c.pull(m,0,d,h-.126,w*.82,"alloy",r=.01)


def wall_oven(m,w=.73,d=.624,h=.68,mat="inox",knobs=3):
    a = w/2
    m.box(-a,0,0,a,d-.033,h,"graphite")
    _box(m,-a,d-.034,.01,a,d,h-.126,mat)
    _box(m,-a,d-.034,h-.116,a,d,h,mat)
    _box(m,.043-a,d,.055,a-.043,d+.006,h-.215,"screen",.002,.001)
    _box(m,.08-a,d+.006,.096,a-.08,d+.011,h-.253,"smoke",.002,.001)
    for i in range(3):
        m.box(.088-a,d+.011,.122+i*.065,a-.088,d+.013,.125+i*.065,"graphite")
    c.pull(m,0,d,h-.169,w*.87,"alloy",r=.013)
    _controls(m,w,d,h-.06,knobs)


def microwave(m,w=.57,d=.415,h=.342,mat="inox"):
    a = w/2
    m.box(-a,0,0,a,d,h,mat)
    m.box(.016-a,d,.017,a-.112,d+.01,h-.017,"screen")
    m.box(.056-a,d+.01,.059,a-.166,d+.012,h-.058,"smoke")
    c.pull(m,a-.136,d+.01,h/2,h*.7,"alloy",True)
    m.box(a-.104,d,.015,a-.012,d+.008,h-.017,"graphite")
    for i in range(4):
        for j in range(3):
            m.cyl((a-.086+.026*j,d+.008,.062+i*.038),.007,.003,"inox","y",8)


def cooktop(m,w=.75,d=.602):
    with m.at(0,.005):
        c.slab(m,w-.012,d-.015,.017,"screen")
    for x in (-w*.226,w*.226):
        for y in (.265*d,.729*d):
            r = .089 if (x<0)==(y<.4) else .113
            m.cyl((x,y,.017),r,.003,"alloy",seg=30)
            m.cyl((x,y,.02),r-.004,.004,"graphite",seg=30)
            m.cyl((x,y,.024),r*.62,.019,"shadow")
            m.cyl((x,y,.043),r*.54,.006,"inox")
            for a in (0,45,90,135):
                with m.at(x,y,.033,a):
                    for sign in (-1,1):
                        u,v = sorted((sign*.042,sign*.139))
                        m.box(u,-.005,0,v,.005,.024,"graphite")


def range_oven(m,w=.756,d=.662,h=.913,mat="inox",linen="canvas"):
    a = w/2
    m.box(-a,.02,.002,a,d-.04,.213,"graphite")
    _box(m,-a,d-.042,.08,a,d,.202,mat)
    with m.at(0,0,.212):
        wall_oven(m,w,d,h-.229,mat,5)
    with m.at(0,0,h-.017):
        cooktop(m,w,d)
    with m.at(.145,d+.052,h-.186):
        towel(m,.208,.326,.013,linen)


def hood(m,w=.81,d=.522,h=.83,mat="inox"):
    a = w/2
    with m.at(0,.002):
        c.slab(m,w,d,.074,mat,.007)
    m.loft([rrect(-a+i,.006,a-i,v,.014,z,4) for i,v,z in
            ((.017,d-.019,.074),(.035,d-.031,.113),(.27*w,.265,.314),(.27*w,.265,h))],
           mat,crease=32)
    m.box(.105-a,.043,-.003,a-.105,d-.12,0,"graphite")
    for i in range(13):
        y = .063+i*(d-.212)/13
        m.box(.119-a,y,-.006,a-.119,y+.009,-.003,"inox")
    for x in (-a+.062,a-.062):
        m.cyl((x,d-.071,-.006),.028,.007,"glow")


def kettle(m,color="celadon"):
    m.lathe([(0,0),(.092,0),(.096,.017),(.097,.062),(.078,.185),
             (.064,.2),(0,.201)],(0,.111,0),color)
    m.cyl((0,.111,.201),.066,.011,"alloy",bev=.004)
    m.cyl((0,.111,.212),.021,.012,"graphite")
    m.tube([(.069,.11,.055),(.139,.11,.072),(.15,.11,.154),(.063,.11,.184)],.012,"graphite")
    m.tube([(-.064,.11,.09),(-.103,.11,.103),(-.148,.11,.191)],.021,"alloy")


def toaster(m,color="oat"):
    c.slab(m,.273,.181,.168,color,.036,.016)
    for y in (.048,.117):
        m.box(-.109,y,.168,.109,y+.022,.17,"shadow")
    m.cyl((.082,.18,.052),.02,.014,"inox","y")
    c.pull(m,-.021,.18,.046,.088,"inox")



def kitchen(m,w=4.48,base="celadon",upper="oat",trim="gilt",splash="pooltile",
            style="shaker",stone="marble",accent="cinnamon",appliance="inox"):
    """Single-wall run, 4.32 m minimum. Fridge, prep, wash, prep and cooking."""
    if w < 4.32:
        raise ValueError("Kitchen needs 4.32 m of clear wall")
    start = -w/2
    edge = start+.9
    center = edge+1.62
    stove = w/2-.823
    with m.at(start+.438,0):
        fridge(m,mat=appliance)
    with m.at(start+.44,0,1.898):
        cabinet(m,.878,.62,.532,upper,trim,style,upper=True,crown=True)
    m.box(edge-.022,.004,0,edge,.697,2.433,upper)
    for x0,x1,count in ((edge,edge+.603,3),(edge+1.211,edge+2.029,0),
                        (edge+2.029,stove-.385,3),(stove+.385,w/2,3)):
        with m.at((x0+x1)/2,0):
            cabinet(m,x1-x0-.003,.614,.877,base,trim,style,drawers=count,basin=not count)
    with m.at(edge+.907,0):
        dishwasher(m,mat=appliance)
    with m.at(stove,0):
        range_oven(m,mat=appliance,linen=accent)
    with m.at(center,.164,.913):
        cut = sink(m)
    from shapely.affinity import translate
    for left,right in ((edge,stove-.383),(stove+.383,w/2)):
        x = (left+right)/2
        with m.at(x,0,.877):
            counter(m,right-left,mat=stone,cutout=translate(cut,center-x,.164) if left==edge else None)
    with m.at(center,.091,.913):
        faucet(m,trim)
    m.box(edge,.003,.913,w/2,.022,1.528,splash,skip="f")
    m.box(stove-.419,.003,1.528,stove+.419,.022,2.43,splash,skip="f")
    for x0,x1,n in ((edge,stove-.422,3),(stove+.422,w/2,1)):
        dx = (x1-x0)/n
        for j in range(n):
            with m.at(x0+(j+.5)*dx,.022,1.525):
                cabinet(m,dx-.002,.342,.905,upper,trim,style,doors=2 if n>1 else 1,
                        upper=True,crown=True)
        m.box(x0,.294,1.518,x1,.318,1.525,"glow")
    with m.at(stove,.022,1.634):
        hood(m,.83,h=.858,mat=appliance)
    with m.at(edge+.288,.05,.913):
        espresso(m,accent)
    with m.at(w/2-.211,.191,.913,7):
        kettle(m,upper)
    with m.at(edge+.548,.45,.913,-25):
        cup(m)
    with m.at(center-.413,.148,.913):
        m.cyl((0,0,0),.036,.114,"pine",bev=.012)
        m.cyl((0,0,.114),.014,.032,trim)
        m.tube([(0,0,.146),(.034,0,.146),(.038,0,.137)],.005,trim)
    with m.at(center+.62,.043,.913):
        preparation(m)
    with m.at(center+.52,.412,.913):
        c.plant(m,.354,"oat")
    for x in (edge+.771,center+.49):
        m.box(x-.062,.022,1.073,x+.062,.031,1.16,"base")
        for dx in (-.03,.03):
            m.cyl((x+dx,.031,1.116),.021,.004,"oat","y",12)
            for sign in (-1,1):
                u = x+dx+sign*.007
                m.box(u-.002,.035,1.11,u+.002,.037,1.123,"shadow")


def island(m,w=1.51,d=.86,mat="pine",trim="gilt",stone="marble",style="shaker"):
    depth = min(.61,d-.05)
    for side in (-1,1):
        with m.at(side*(w-.094)*.25,d-depth-.025):
            cabinet(m,(w-.097)*.5,depth,.877,mat,trim,style,drawers=3 if side>0 else 0)
        x = side*(w/2-.033)
        m.box(x-.013,.024,.001,x+.013,d-.022,.877,mat)
    m.box(.042-w/2,d-depth-.047,.016,w/2-.042,d-depth-.025,.877,mat)
    for x in np.linspace(.072-w/2,w/2-.072,int(w/.044)):
        m.box(x-.014,d-depth-.064,.026,x+.014,d-depth-.047,.87,mat,skip="b")
    with m.at(0,0,.877):
        counter(m,w,d,.046,stone)
    with m.at(.172*w,d*.58,.923):
        c.bowl(m,.159,"smoked")



def cup(m,mat="china",radius=.041):
    r = radius
    m.lathe([(0,0),(.69*r,0),(.9*r,.011),(r,.081),(.91*r,.081),(.84*r,.068),
             (.7*r,.017),(0,.017)],(0,0,0),mat,seg=20)
    m.tube([(r*.885+.027*sin(t),0,.046+.023*cos(t))
            for t in np.linspace(0,pi,12)],.005,mat,8)
    m.cyl((0,0,.064),r*.837,.004,"smoked")


def preparation(m,wood="smoked"):
    """Boards, a crock, two spoons and a slotted spatula."""
    for x,y,w,h in ((-.075,0,.21,.331),(.024,.027,.161,.244)):
        _box(m,x-w/2,y,0,x+w/2,y+.022,h,wood)
        m.cyl((x,y+.011,h),.021,.093,wood,seg=14)
        m.cyl((x,y+.012,h+.062),.007,.022,"shadow","y",10)
    m.cyl((.104,.133,0),.059,.149,"oat",bev=.004)
    m.cyl((.104,.133,.149),.052,.001,"shadow",seg=14)
    for i in (-1,0,1):
        x,y = .104+.044*i,.128+.017*i*i
        m.tube([(.104,.133,.042),(x,y,.243+i*.024)],.006,wood,7)
        m.cyl((x,y,.231+i*.024),.021,.047,wood,seg=12,bev=.01)


def _oven_front(m, w, d, lo, hi, steel, trim):
    a = w/2
    _box(m,-a,d-.048,lo,a,d,hi,steel)
    _box(m,.042-a,d,lo+.049,a-.042,d+.006,hi-.115,"screen")
    _box(m,.073-a,d+.006,lo+.08,a-.073,d+.009,hi-.146,"smoke")
    for i in range(3):
        z = lo+.109+i*(hi-lo-.3)/2
        m.box(.083-a,d+.009,z,a-.083,d+.011,z+.005,"graphite")
    c.pull(m,0,d,hi-.053,w-.075,trim,r=.016)
    for x in (-a+.055,a-.055):
        m.cyl((x-.007,d+.064,hi-.053),.018,.014,steel,"x",14)


def pro_range(m,w=1.2192,d=.711,steel="inox",trim="alloy"):
    """Six sealed burners, side griddle, two ovens. Cooking surface at .934."""
    a = w/2
    m.box(.037-a,.032,0,a-.037,d-.081,.13,"shadow")
    m.box(-a,.026,.097,a,d-.046,.902,"graphite")
    _box(m,-a,.027,.89,a,.091,1.115,steel)
    _box(m,-a,.024,1.103,a,.109,1.123,trim)
    for x in np.linspace(.055-a,a-.055,35):
        m.box(x-.009,.091,1.054,x+.009,.094,1.084,"graphite")
    _box(m,-a,d-.055,.091,a,d,.183,steel)
    for i in range(4):
        z = .107+i*.016
        m.box(.047-a,d,z,a-.047,d+.002,z+.006,"shadow")
    for x,fraction in ((-.195*w,.61),(.305*w,.39)):
        with m.at(x):
            _oven_front(m,w*fraction-.009,d,.189,.741,steel,trim)
    _box(m,-a,d-.074,.749,a,d+.004,.898,steel)
    for j,x in enumerate(np.linspace(.082-a,a-.082,9)):
        z = .818
        _disc(m,x,d+.003,z,.048,.011,"graphite")
        _disc(m,x,d+.014,z,.04,.012,trim,24)
        _disc(m,x,d+.026,z,.035,.032,steel,24,.005)
        _box(m,x-.01,d+.056,z-.026,x+.01,d+.069,z+.03,trim,.004)
        m.box(x-.003,d+.069,z+.013,x+.003,d+.071,z+.027,"shadow")
        _disc(m,x,d+.004,.877,.004,.003,"cinnamon" if j<7 else "glow",8,0)
    # One heavy perimeter casting for each pair of burners.
    pitch = (w-.04)/4
    for i in range(3):
        cx = .02-a+pitch*(i+.5)
        with m.at(cx,0,.902):
            for x in (-pitch/2+.008,pitch/2-.008):
                m.box(x-.007,.099,.001,x+.007,d-.055,.032,"shadow")
            for y in (.109,(d+.045)/2,d-.065):
                m.box(.015-pitch/2,y-.008,.001,pitch/2-.015,y+.008,.032,"shadow")
            for j in range(2):
                y = .109+(j+.5)*(d-.174)/2
                r = .048 if i==1 or j else .057
                m.cyl((0,y,0),r+.019,.005,steel,seg=20)
                m.cyl((0,y,.005),r,.014,trim,seg=20)
                m.cyl((0,y,.019),r+.004,.006,"shadow",seg=20,bev=.002)
                for angle in range(0,360,45):
                    with m.at(0,y,0,angle):
                        length = (pitch/2-.012 if angle%180==0 else (d-.174)/4-.006)
                        m.box(.039,-.007,.018,length*(1.414 if angle%90 else 1),.007,.032,"shadow")
    x = a-.02-pitch
    _box(m,x,.1,.902,a-.02,d-.055,.922,"inox")
    for u in (x,a-.031):
        m.box(u,.101,.92,u+.011,d-.057,.947,steel)
    m.box(x+.022,d-.098,.922,a-.042,d-.073,.924,"graphite")


def pot_filler(m,reach=.49,metal="gilt"):
    """Twin swivel arms folded across a wall flange at the supply height."""
    _disc(m,0,0,0,.046,.026,metal)
    _disc(m,0,.025,0,.019,.064,metal)
    for x,y,z in [(0,.084,0),(-reach*.52,.126,.06),(-reach*.085,.219,.12)]:
        m.cyl((x,y,z-.033),.021,.11,metal,seg=14,bev=.003)
        if z!=.06:
            m.cyl((x,y,z+.077),.011,.019,metal,seg=10)
            m.cyl((x-.071,y,z+.095),.007,.088,metal,"x",10)
    m.tube([(0,.084,.026),(-reach*.52,.126,.026)],.013,metal)
    m.tube([(-reach*.52,.126,.115),(-reach*.085,.219,.115)],.013,metal)
    m.cyl((-reach*.085,.219,.001),.014,.089,metal,bev=.002)


def plaster_hood(m,w=1.36,d=.64,h=.94,plaster="paint",metal="gilt"):
    """Flared plaster canopy. Anchor at the underside, behind the baffle."""
    from .geom import top
    a = w/2
    _box(m,-a,0,0,a,d,.134,plaster,.024)
    _box(m,-a-.006,-.002,.033,a+.006,d+.006,.092,metal,.021)
    for x in np.linspace(.056-a,a-.056,8):
        _disc(m,x,d+.005,.061,.006,.004,metal,10)
    m.box(.062-a,.058,-.006,a-.062,d-.054,0,"graphite")
    for x in np.linspace(.166-a,a-.166,26):
        m.box(x-.008,.086,-.012,x+.008,d-.117,-.006,"inox")
    for x in (.099-a,a-.099):
        m.cyl((x,d-.101,-.01),.029,.005,"glow",seg=16)
    with top(m):
        m.loft([rrect(-a+i,0,a-i,d-i*1.32,.024,.133+(h-.133)*z,5)
                for i,z in [(0,0),(.012,.09),(.068,.24),(.147,.41),
                            (.196,.57),(.215,.75),(.215,1)]],plaster)


def panel_cold(m,w=.61,d=.665,h=2.55,wood="oat",metal="gilt",side=1):
    """Integrated refrigerator or freezer. Pair opposite pull sides."""
    a = w/2
    m.box(.016-a,.016,0,a-.016,d-.07,.11,"shadow")
    m.box(-a,0,.1,a,d-.023,h,wood)
    for z,height in ((.104,1.944),(2.054,h-2.058)):
        with m.at(0,d-.022,z):
            shaker(m,w-.006,height,wood,.071)
    c.pull(m,side*(a-.041),d,1.134,1.12,metal,True,.014)
    c.pull(m,side*(a-.041),d,2.185,.144,metal,True)
    for i in range(4):
        m.box(.044-a,d-.07,.02+.017*i,a-.044,d-.066,.027+.017*i,"graphite")


def glazed_cooler(m,w=.48,d=.634,h=2.55,wood="oat",metal="gilt",rows=10):
    """Glass-front wine storage with timber racks. Short units fit below a counter."""
    a = w/2
    end = min(2.048,h-.006)
    m.box(-a,.01,.09,a,d-.406,end,"shadow")
    m.box(.018-a,.015,0,a-.018,d-.048,.104,"graphite")
    for i in range(4):
        m.box(.034-a,d-.048,.017+i*.018,a-.034,d-.043,.024+i*.018,"inox")
    for s in (-1,1):
        x = s*(a-.026)
        m.box(x-.024,d-.407,.1,x+.024,d,end,"graphite")
    for z in (.102,end-.069):
        m.box(.05-a,d-.406,z,a-.05,d,z+.067,"graphite")
    for i,z in enumerate(np.linspace(.201,end-.231,rows)):
        m.box(.051-a,d-.395,z,a-.051,d-.052,z+.019,"ashwood")
        for j,x in enumerate(np.linspace(.102-a,a-.102,max(2,int((w-.12)/.087)))):
            m.lathe([(0,0),(.037,0),(.038,.182),(.036,.202),(.017,.235),
                     (.014,.291),(0,.291)],(x,d-.366,z+.057),"pine" if (i+j)%3 else "smoke","y",10)
            m.cyl((x,d-.109,z+.057),.015,.038,"cinnamon" if j%2 else metal,"y",10)
    m.box(.049-a,d-.018,.168,a-.049,d-.01,end-.068,"glass","glass",split=False)
    c.pull(m,.027-a,d,(.11+end)/2,(end-.11)*.68,metal,True,.011)
    if h>2.2:
        with m.at(0,0,2.05):
            cabinet(m,w,d,h-2.05,wood,metal,doors=1,upper=True)


def steam_tower(m,w=.69,d=.665,h=2.55,wood="oat",metal="gilt"):
    """Tall housing with a compact steam oven and warming drawer."""
    cabinet(m,w,d,.811,wood,metal,drawers=2)
    a = w/2
    m.box(-a,.002,.811,a,d-.025,1.523,wood)
    _box(m,.012-a,d-.029,.817,a-.012,d,.988,"graphite")
    c.pull(m,0,d,.94,w*.67,metal,r=.01)
    _oven_front(m,w-.024,d,.996,1.399,"graphite",metal)
    _box(m,.012-a,d-.033,1.407,a-.012,d,1.518,"screen")
    _controls(m,w,d,1.46,3)
    with m.at(0,0,1.52):
        cabinet(m,w,d,h-1.52,wood,metal,upper=True)


def panel_dishwasher(m,w=.6,d=.634,h=.867,wood="pine",metal="gilt"):
    m.box(.018-w/2,.009,.001,w/2-.018,d-.074,.11,"shadow")
    m.box(-w/2,.008,.1,w/2,d-.023,h,"graphite")
    with m.at(0,d-.022,.104):
        shaker(m,w-.006,h-.11,wood,.067)
    c.pull(m,0,d,h-.042,w*.71,metal,r=.011)


def workstation(m,w=1.08,d=.678,z=.867,t=.054,stone="marble",metal="gilt",prep=False):
    """Counter and undermount bowl over an open base. z is the underside."""
    from shapely.affinity import translate
    bw,bd = w-.145,d-.226
    with m.at(0,.155,z):
        hole = sink(m,bw,bd,.193 if prep else .236,"inox")
        for y in (.012,bd-.012):
            m.box(.038-bw/2,y-.009,-.028,bw/2-.038,y+.009,-.017,"inox")
        if not prep:
            with m.at(-bw*.29,.005,-.017):
                c.slab(m,bw*.29,bd-.01,.026,"smoked")
            for x in np.linspace(.23*bw,.41*bw,8):
                m.cyl((x,.006,-.011),.005,bd-.012,"alloy","y",8)
    with m.at(0,0,z):
        counter(m,w,d,t,stone,translate(hole,0,.155))
    with m.at(0,.082,z+t):
        faucet(m,metal,.338 if prep else .504,.194 if prep else .281)
        if not prep:
            m.cyl((0,.281,.262),.022,.063,metal,seg=16,bev=.004)
            m.cyl((0,.281,.259),.018,.005,"shadow")
            m.cyl((0,0,.113),.026,.177,metal,seg=16)
            m.cyl((0,0,.274),.009,.279,metal,"y",10)
            for i in range(9):
                m.cyl((0,0,.298+.006*i),.016,.003,"graphite",seg=10)


def waterfall_island(m,w=2.57,d=1.04,stone="marble",wood="pine",metal="gilt",seats=4,
                     prep=True,stagger=0,fruit=True):
    """Prep station, fluted knee space and stools. Allow .19 + stagger behind the back edge."""
    from shapely.affinity import translate
    t,z = .074,.856
    bay = (w-2*t)/3
    for i in (-1,0,1):
        with m.at(i*bay,d-.658):
            cabinet(m,bay-.006,.628,z,wood,metal,drawers=3 if i!=-1 else 0,basin=prep and i==-1)
    for s in (-1,1):
        x = s*(w-t)/2
        _box(m,x-t/2,.002,0,x+t/2,d-.002,z,stone)
    for x in np.arange(t+.016-w/2,w/2-t,.034):
        m.box(x-.011,d-.689,.015,x+.011,d-.655,z,wood)
    opening = None
    if prep:
        with m.at(-bay,d-.495,z):
            opening = translate(sink(m,.421,.387,.18,"inox"),-bay,d-.495)
        with m.at(-bay,d-.578,z+t):
            faucet(m,metal,.341,.205)
    with m.at(0,0,z):
        counter(m,w,d,t,stone,opening)
    if fruit:
        with m.at(.229*w,.51*d,z+t):
            c.bowl(m,.165,"smoked")
    for i in range(seats):
        offset = stagger*((i*7+1)%5)/4
        with m.at((i-(seats-1)/2)*(w-2*t)/seats,-.19-offset,0,(-1)**i*offset*44):
            c.stool(m,"smoked","canvas")


def task_strip(F,x,y,rot,w,z=1.51,power=.26):
    """Recessed linear diffuser. Anchor on the underside at the lens centre."""
    m = F.m
    with m.at(x,y,z,rot):
        m.box(-w/2,-.016,-.013,w/2,.016,0,"inox")
        m.box(.012-w/2,-.013,-.016,w/2-.012,.013,-.013,"glow")
        n = max(1,round(w/.54))
        for i in range(n):
            pos = m.xf@[((i+.5)/n-.5)*w,0,-.041,1]
            F.lights.append((*pos[:3],power/n,1.45,.089))


def induction(m,w=.766,d=.502):
    """Low glass deck with four double-lined zones and touch indicators."""
    c.slab(m,w,d,.01,"graphite",.012)
    with m.at(0,.002,.01):
        c.slab(m,w-.004,d-.004,.004,"screen",.011,.001)
    for s in (-1,1):
        for t in (-1,1):
            r=.094+.013*s*t
            for a in (r,r-.009):
                m.lathe([(a-.002,0),(a,0),(a,.0015),(a-.002,.0015),(a-.002,0)],
                        (s*w*.267,d*(.47+t*.216),.014),"metal",seg=32)
    for i in range(8):
        m.cyl(((i-3.5)*.019,d-.032,.014),.004,.002,"oat",seg=8)


def backsplash(m,w,h,stone="marble",depth=.032):
    m.box(-w/2,0,0,w/2,depth,h,stone)
