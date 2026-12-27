"""Everyday objects. Local +Y faces the room. Dimensions in metres."""
from math import cos, sin, pi
import numpy as np
from shapely.geometry import Polygon

from . import catalog_furniture as c, catalog_bath as bath
from .geom import top


def _oval(x,y,z,a,b,n=16):
    return [(x+a*cos(t),y+b*sin(t),z) for t in np.arange(n)*(2*pi/n)]


def vase(m,h=.62,pottery="oat",leaf="olive"):
    """Shouldered vase and a spray of elliptical leaves."""
    m.lathe([(a*h,b*h) for a,b in [(0,0),(.09,0),(.117,.048),(.128,.19),
             (.119,.244),(.058,.313),(.056,.36),(.046,.36),(.044,.22),(0,.21)]],
            (0,0,0),pottery,seg=24)
    for i in range(5):
        with m.at(0,0,0,137.5*i):
            length=h*(.43+.045*(i*3%5))
            span=h*(.09+.057*i)
            def stem(t):
                return (.014*h+span*t**1.6,0,.36*h+length*t)
            m.tube([(.012*h,0,.21*h)]+[stem(t) for t in np.linspace(0,1,9)],
                   .004*h,"smoked",6)
            for j in range(7):
                t=.25+j*.12
                x,_,z=stem(t)
                with m.at(x,0,z,(-1)**j*(72-5*j)):
                    rings=[]
                    for u in (0,.28,.6,.91,1):
                        a=h*(.001+.033*sin(pi*u))
                        rings.append([(h*.114*u,b,z0+h*(.11*u-.047*u*u))
                                      for b,z0 in [(0,-.002),(a,.32*a),(0,.002),(-a,.32*a)]])
                    m.loft(rings,leaf if (i+j)%3 else "pine",crease=68)


def candle(m,wax="canvas",pot="celadon"):
    m.lathe([(0,0),(.042,0),(.049,.009),(.049,.103),(.044,.103),
             (.044,.085),(0,.085)],(0,0,0),pot,seg=20)
    m.cyl((0,0,.085),.043,.003,wax,seg=20)
    m.cyl((0,0,.088),.002,.013,"shadow",seg=6)


def tumbler(m,metal="alloy"):
    m.lathe([(0,0),(.032,0),(.039,.104),(.036,.104),(.029,.009),(0,.009)],
            (0,0,0),"glass",seg=18,layer="glass")
    for z,r in [(0,.032),(.102,.039)]:
        m.lathe([(r-.003,0),(r,0),(r,.002),(r-.003,.002),(r-.003,0)],
                (0,0,z),metal,seg=18)


def bottle(m,h=.26,body="pine",metal="gilt",pump=False):
    m.lathe([(a*h,b*h) for a,b in [(0,0),(.126,0),(.14,.025),(.14,.63),
             (.128,.696),(.059,.765),(.05,.87),(0,.87)]],(0,0,0),body,seg=16)
    m.cyl((0,0,.87*h),.061*h,.13*h,metal,seg=12,bev=.002)
    if pump:
        m.tube([(0,0,h),(.047,0,h),(.053,0,h-.009)],.005,metal,8)


def bar_cart(m,w=.69,wood="smoked",metal="gilt"):
    a=w/2-.033
    for x in (-a,a):
        for y in (.035,.345):
            m.cyl((x-.012,y,.039),.039,.024,"graphite","x",16)
            m.cyl((x-.014,y,.039),.021,.028,metal,"x",12)
            m.cyl((x,y,.069),.01,.778,metal,seg=10)
        m.cyl((x,.035,.843),.012,.31,metal,"y",10)
    for z in (.158,.716):
        with m.at(0,0,z-.028):
            c.slab(m,w,.38,.028,wood)
        for y in (.035,.345):
            m.cyl((-a,y,z+.064),.006,2*a,metal,"x",8)
    for i,mat in enumerate(("pine","smoked","celadon")):
        with m.at(-a+.092+.109*i,.17,.158):
            bottle(m,.295-.035*i,mat,metal)
    for x in (.039,.16):
        for y in (.127,.243):
            with m.at(x,y,.716):
                tumbler(m,metal)
    with m.at(-.158,.176,.716):
        bottle(m,.328,"smoked",metal)


def arm_throw(m,d=.47,cloth="canvas",stripe="indigo",drop=.415):
    """Drape over an 18 cm arm. Anchor at outer arris, hanging toward +X."""
    rings=[]
    for u in np.linspace(0,1,31):
        wave=.011*sin(23*u)+.005*cos(49*u)
        end=-drop+.038*u+.021*sin(8*u)
        path=[(-.214,-.133),(-.207,-.043),(-.192,-.008),(-.175,.004),
              (-.121,.006),(-.046,.006),(-.014,.003),(.003,-.009),
              (.011,-.035),(.021+wave*.3,-.11),(.025+wave,end*.7),
              (.037+wave,end)]
        p=np.array(path)
        dz,dx=np.gradient(p,axis=0).T
        normal=np.c_[-dx,dz]/np.hypot(dx,dz)[:,None]
        ring=np.vstack((p,p[::-1]+normal[::-1]*(.018+wave*.47)))
        rings.append([(x,u*d+.015*sin(6*z+u*4),z) for x,z in ring])
    # Follow each longitudinal fold through both thicknesses and bind the ends.
    for i,(p,q) in enumerate(zip(rings,rings[1:])):
        m.loft([q,p],stripe if i in (2,4,25,27) else cloth,cap0=False,cap1=False,crease=73)
    for ring,reverse in [(rings[0],False),(rings[-1],True)]:
        n=len(ring)
        faces=[f for j in range(n//2-1) for f in [(j,j+1,n-j-1),(j+1,n-j-2,n-j-1)]]
        m.mesh(ring,[f[::-1] for f in faces] if reverse else faces,cloth)
    for ring in rings[::2]:
        x,y,z=ring[11]
        m.tube([(x,y,z),(x+.006,y,z-.032)],.004,cloth,5)


def folded(m,w=.385,d=.266,cloth="indigo",sweater=False):
    for i in range(2):
        with m.at(0,-d/2,.038*i,i*2):
            c.slab(m,w,d,.038,cloth,.025,.012)
    if sweater:
        for s in (-1,1):
            with m.at(s*w*.26,-d*.48,.076,s*12):
                c.slab(m,.105,d*.91,.037,cloth,.023,.012)
        m.lathe([(.048,0),(.068,0),(.062,.014),(.05,.014),(.048,0)],
                (0,-d*.29,.076),cloth,seg=20)


def basket(m,h=.444,reed="ashwood",cloth="canvas",laundry=False):
    """Oval hamper with wrapped cane rim, hand loops and rolled or folded linens."""
    m.loft([_oval(0,0,z,.26*r,.189*r,24) for r,z in
            [(.81,0),(1,h),(.94,h),(.93,h-.075)]],reed)
    for i in range(12):
        t=i/11
        r=.81+.19*t
        m.tube(_oval(0,0,t*(h-.016)+.008,.26*r,.189*r,24)+[(.26*r,0,t*(h-.016)+.008)],
               .007,reed if i%4 else "smoked",6)
    for s in (-1,1):
        m.tube([(s*.25,.07*cos(t),h+.067*sin(t)) for t in np.linspace(0,pi,10)],
               .011,"smoked",7)
    if laundry:
        for i,mat in enumerate((cloth,"canvas","celadon")):
            with m.at(0,0,h-.075+.076*i,3-i*4):
                folded(m,.324,.222,mat)
    else:
        for i,mat in enumerate((cloth,"canvas","cinnamon")):
            x=.134*(i-1)
            m.cyl((x,0,h-.075),.065,.204-.043*i,mat,seg=16,bev=.014)
            m.cyl((x,0,h+.129-.043*i),.029,.004,"smoked",seg=16)


def garment(m,length=.879,cloth="indigo",belt=False):
    """Hanging coat or belted robe. Origin on wall at hook height."""
    bath.hook(m)
    m.tube([(-.034,.082,-.071),(0,.047,.01),(.034,.082,-.071)],.007,cloth,7)
    rings=[]
    for t,w in [(1,.149),(.91,.141),(.53,.118),(.35,.107),(.18,.128),(.11,.125),(.05,.042)]:
        rings.append([(x,y+.008*sin(61*x+t),z+.012*t*sin(25*x+t))
                      for x,y,z in _oval(0,.083,-length*t,w,.057,28)])
    m.loft(rings,cloth,crease=74)
    for s in (-1,1):
        m.loft([_oval(s*x,y,-t*length,w,.036) for t,x,y,w in
                [(.718,.114,.161,.033),(.67,.119,.16,.041),(.412,.147,.122,.038),
                 (.202,.139,.095,.041),(.123,.101,.093,.029)]],cloth)
        m.tube([(s*.027,.088,-.05),(s*.064,.142,-.126),(s*.011,.15,-.271)],
               .012,cloth,8)
    if belt:
        m.loft([_oval(0,.084,-t*length,.125,.076) for t in (.466,.423)],cloth)
        for s in (-1,1):
            m.tube([(0,.16,-length*.44),(.038*s,.178,-length*(.66+s*.042))],.014,cloth)
    else:
        for t in (.37,.5,.63,.76):
            m.cyl((0,.135,-length*t),.009,.015,"gilt","y",8)


def tote(m,cloth="canvas",strap="smoked"):
    bath.hook(m)
    m.loft([_oval(0,.092,z,a,b,20) for z,a,b in
            [(-.577,.119,.067),(-.553,.149,.077),(-.252,.141,.053),
             (-.252,.13,.044),(-.295,.127,.039)]],cloth)
    for y in (.047,.14):
        m.tube([(-.078,y,-.316),(-.077,y,-.24),(-.014,.045,.005),
                (.014,.045,.005),(.077,y,-.24),(.078,y,-.316)],.009,strap,8)


def boot_tray(m,w=.73):
    c.slab(m,w,.316,.015,"graphite")
    for x in (-w/2,w/2-.012):
        m.box(x,0,.015,x+.012,.316,.035,"graphite")
    for y in (0,.304):
        m.box(.012-w/2,y,.015,w/2-.012,y+.012,.035,"graphite")
    for i,mat in enumerate(("indigo","indigo","cinnamon","cinnamon")):
        with m.at((i-1.5)*.155,.154,.015,(6,-3,-9,1)[i]):
            m.loft([_oval(0,0,z,.056,.13) for z in (0,.022)],"canvas")
            m.loft([_oval(0,y,z,a,b) for y,z,a,b in
                    [(0,.022,.055,.129),(.002,.054,.054,.119),(.039,.082,.046,.085),
                     (.063,.107+.015*(i//2),.044,.059)]],mat)
            m.loft([_oval(0,.066,z,.032,.046) for z in (.106+.015*(i//2),.109+.015*(i//2))],"shadow")
            for j in range(3):
                m.cyl((-.031,-.062+.026*j,.074+.008*j),.003,.062,"canvas","x",6)


def umbrella_stand(m,metal="gilt"):
    m.lathe([(0,0),(.096,0),(.106,.017),(.106,.488),(.094,.488),(.093,.406),(0,.406)],
            (0,0,0),metal,seg=18)
    for s,mat in ((-1,"indigo"),(1,"cinnamon")):
        z=.812+s*.044
        x=s*.045
        m.lathe([(.02,0),(.043,.274),(.025,.322),(0,.327)],(x,0,.406),mat,seg=12)
        m.tube([(x,0,.731)]+[(x,.044-.044*cos(t),z+.044*sin(t))
                             for t in np.linspace(0,pi,10)]+[(x,.088,z-.053)],.01,"smoked",8)


def landing_shelf(m,w=.68,wood="smoked"):
    c.slab(m,w,.229,.036,wood)
    for i in range(4):
        with m.at(-.11,.121,.036+i*.006,i*4-5):
            m.box(-.111,-.056,0,.111,.056,.006,"oat" if i%2 else "base")
    with m.at(.121,.118,.036):
        c.bowl(m,.098,"celadon",False)
        m.lathe([(.019,0),(.022,0),(.022,.004),(.019,.004),(.019,0)],
                (0,0,.006),"gilt",seg=16)
        for a in (15,76):
            with m.at(0,0,.01,a):
                m.box(.014,-.009,0,.046,.009,.005,"alloy")


def toothbrushes(m,cup="oat"):
    m.lathe([(0,0),(.033,0),(.041,.112),(.036,.112),(.029,.009),(0,.009)],
            (0,0,0),cup,seg=18)
    for s,mat in ((-1,"celadon"),(1,"indigo")):
        m.tube([(.012*s,0,.01),(.026*s,0,.132),(.034*s,0,.173),
                (.034*s,0,.21+.012*s)],.006,mat,7)
        m.box(.034*s-.006,.005,.18+.012*s,.034*s+.006,.015,.208+.012*s,"china")


def pen_cup(m,body="smoked"):
    m.cyl((0,0,0),.04,.094,body,seg=16,bev=.004)
    for i,mat in enumerate(("gilt","graphite","cinnamon","ochre","indigo")):
        with m.at(0,0,0,i*72):
            m.tube([(.022,0,.094),(.041,0,.169+.011*(i%3))],.005,mat,6)


def pinboard(m,w=.89,h=.58,wood="smoked"):
    c.slab(m,w,.028,h,wood)
    m.box(.026-w/2,.028,.026,w/2-.026,.036,h-.026,"ashwood")
    for i in range(6):
        x=(i%3-1)*w*.275
        z=h*(.26+.412*(i//3))+.022*cos(3*i)
        m.box(x-.084,.036,z-.064,x+.084,.04,z+.064,("canvas","oat","celadon")[i%3])
        m.cyl((x,.04,z+.054),.008,.009,"cinnamon","y",9)


def detergent(m,body="celadon"):
    m.loft([_oval(0,0,z,a,b) for z,a,b in
            [(0,.082,.058),(.024,.092,.069),(.189,.091,.064),(.241,.067,.047),(.267,.036,.032)]],body)
    m.cyl((0,0,.267),.036,.04,"indigo",seg=16,bev=.003)
    m.tube([(.047,0,.23),(.11,0,.235),(.136,0,.197),(.136,0,.101),(.074,0,.078)],.014,body,8)
    m.loft([[(.092*cos(a),.068*sin(a),z) for a in np.linspace(.89,2.25,9)] +
            [(.089*cos(a),.064*sin(a),z) for a in np.linspace(2.25,.89,9)]
            for z in (.066,.166)],"oat")


def airer(m,w=.964,metal="alloy"):
    """Wall-hung telescoping drying rail."""
    for x in (-w/2,w/2):
        m.box(x-.024,0,-.083,x+.024,.024,.034,metal)
        m.tube([(x,.024,-.069),(x,.178,0),(x,.018,0)],.011,metal,8)
    for y in (.055,.111,.176):
        m.cyl((-w/2,y,0),.009,w,metal,"x",10)
    for s,mat in ((-1,"indigo"),(1,"canvas")):
        with m.at(s*w*.241,.176):
            bath.towel(m,w*.382,.473+.084*s,.009,mat)


def speaker(m,w=.18,wood="smoked"):
    c.slab(m,w,.193,1.62*w,wood)
    for z,r in ((w*.55,w*.39),(w*1.212,w*.17)):
        m.cyl((0,.193,z),r,.009,"graphite","y",20)
        m.cyl((0,.202,z),r*.825,.006,"shadow","y",20)
        m.cyl((0,.208,z),r*.363,.01,"metal","y",16,bev=.004)


def reading_light(m,h=1.55,metal="gilt",shade="indigo"):
    m.cyl((0,0,0),.143,.032,"marble",seg=24,bev=.006)
    m.tube([(0,0,.032),(0,0,h-.075),(0,.014,h-.019),(0,.08,h),
            (0,.306,h),(0,.334,h-.022),(0,.334,h-.066)],.012,metal,10)
    m.lathe([(.134,0),(.14,.003),(.092,.122),(.054,.152),(.021,.155),(0,.155)],
            (0,.334,h-.211),shade,seg=24)
    m.cyl((0,.334,h-.212),.134,.007,"glow",seg=20)


def cutting_board(m,w=.436,wood="ashwood"):
    c.slab(m,w,.262,.028,wood,.036)
    with m.at(-.003,.112,.028,17):
        m.prism(Polygon([(-.18,.023),(.046,.023),(.046,-.026),(-.101,-.022),
                         (-.14,-.013)]),0,.004,"alloy")
        m.box(.046,-.014,0,.166,.016,.018,"graphite")
        for x in (.072,.132):
            m.cyl((x,0,.018),.003,.002,"inox",seg=8)


def dish_rack(m,count=4,metal="alloy"):
    """Stoneware plates standing in a slotted timber base."""
    w=.047*count+.034
    c.slab(m,w,.237,.016,"smoked")
    for i in range(count+1):
        x=.047*(i-count/2)
        m.tube([(x,.022,.016),(x,.022,.107),(x,.215,.107),(x,.215,.016)],.005,metal,7)
        if i<count:
            m.lathe([(0,0),(.047,0),(.103,.018),(.103,.023),(.05,.006),(0,.006)],
                    (x+.011,.118,.119),"china" if i%2 else "celadon","x",24)


def citrus(m,r=.171,pot="oat",fruit="ochre"):
    m.lathe([(0,0),(.092,0),(r,.052),(r-.006,.056),(r-.036,.015),
             (.109,.012),(0,.012)],(0,0,0),pot,seg=28)
    for i in range(7):
        angle=i*pi/3
        x,y=(.077*cos(angle),.077*sin(angle)) if i<6 else (0,0)
        m.lathe([(.034*cos(t),.044*sin(t)) for t in np.linspace(-pi/2,pi/2,10)],
                (x,y,.056),fruit,seg=12)


def runner(m,length=1.13,w=.212,cloth="indigo"):
    c.slab(m,w,length,.006,cloth,.009,.001)
    for s in (-1,1):
        x=s*w*.391
        m.box(x-.004,0,.006,x+.004,length,.008,"canvas")


def mailbox(m,body="indigo",metal="gilt"):
    c.slab(m,.347,.14,.295,body)
    with m.at(0,.003,.295):
        c.slab(m,.361,.151,.028,metal)
    m.box(-.124,.14,.196,.124,.145,.236,"shadow")
    m.box(-.138,.145,.231,.138,.167,.25,metal)
    m.cyl((0,.14,.109),.014,.009,metal,"y",12)


def lights(m,w=3.3,drop=.203,count=9):
    """Suspended festoon with end fittings at z=0."""
    def pt(t):
        return (w*t,0,-4*drop*t*(1-t))
    with top(m):
        m.tube([pt(t) for t in np.linspace(0,1,2*count+1)],.006,"shadow",6)
        for i in range(count):
            x,y,z=pt((i+.5)/count)
            m.cyl((x,y,z-.053),.019,.056,"graphite",seg=10)
            m.lathe([(0,0),(.027,.009),(.04,.033),(.037,.055),(.016,.079),(0,.079)],
                    (x,y,z-.132),"glow",seg=12)


def hose(m,pipe="pine",metal="gilt"):
    m.cyl((0,0,0),.112,.177,"graphite","y",20)
    for y in (.024,.174):
        m.cyl((0,y,0),.211,.013,"graphite","y",24)
    for i in range(7):
        m.lathe([(.129,0),(.192,0),(.194,.009),(.19,.018),(.129,.018),(.129,0)],
                (0,.04+i*.019,0),pipe,"y",28)
    m.cyl((0,.187,0),.062,.024,metal,"y",16)
    m.tube([(.181,.14,0),(.208,.14,-.18),(.208,.14,-.398),
            (.173,.14,-.468),(.101,.14,-.48),(.055,.14,-.422),(.055,.14,-.339)],.013,pipe)
    m.cyl((.055,.14,-.342),.018,.071,metal,seg=10)


def bicycle(m,paint="cinnamon",tyre="graphite"):
    """Diamond frame city bicycle in a low wheel stand, front wheel at +X."""
    for x in (-.536,.536):
        for r,b,mat in [(.316,.024,tyre),(.286,.012,"alloy")]:
            m.lathe([(r+b*cos(a),b*sin(a)) for a in np.linspace(0,2*pi,9)],
                    (x,0,.34),mat,"y",40)
        m.cyl((x,-.065,.34),.033,.13,"graphite","y",14)
        for i in range(18):
            a=i*pi/9
            m.tube([(x,.031*(-1)**i,.34),(x+.285*cos(a),0,.34+.285*sin(a))],.002,"inox",5)
    crank=(-.108,0,.307)
    seat=(-.235,0,.784)
    head=(.361,0,.791)
    m.tube([seat,crank,head,seat],.022,paint,10)
    for s in (-1,1):
        m.tube([crank,(-.536,s*.055,.34),seat],.012,paint,8)
        m.tube([head,(.415,s*.048,.61),(.536,s*.055,.34)],.016,paint,8)
        m.tube([(-.108,s*.054,.307),(-.108+s*.117,s*.064,.307+.101*s),
                (-.108+s*.117,s*.142,.307+.101*s)],.013,"graphite",8)
    m.cyl((-.108,.032,.307),.093,.018,"graphite","y",22)
    m.tube([(-.536,.043,.375),(-.108,.043,.399),(-.019,.043,.313),
            (-.108,.043,.215),(-.536,.043,.305),(-.558,.043,.34),(-.536,.043,.375)],.006,"metal",6)
    m.tube([seat,(-.271,0,.922)],.019,"inox")
    m.loft([_oval(-.261,0,z,a,b) for z,a,b in [(.91,.072,.04),(.931,.139,.069),(.958,.115,.063)]],"smoked")
    m.tube([head,(.323,0,.933),(.389,0,.993)],.02,"inox")
    m.tube([(.313,-.264,1.019),(.388,-.142,.993),(.388,.142,.993),(.313,.264,1.019)],.015,"inox")
    for s in (-1,1):
        m.tube([(.316,s*.264,1.019),(.376,s*.166,.998)],.022,"smoked")
        m.tube([(-.704,s*.04,.014),(-.79,s*.039,.231),(-.826,s*.039,.014)],.01,"graphite")
    m.box(-.85,-.104,0,-.68,.104,.019,"graphite")


def salt_cellar(m,pot="smoked"):
    m.lathe([(0,0),(.045,0),(.053,.016),(.052,.071),(.045,.071),(.044,.062),(0,.062)],
            (0,0,0),pot,seg=16)
    m.cyl((0,0,.062),.044,.003,"china",seg=16)
    m.tube([(-.01,0,.066),(.071,.012,.104)],.005,"ashwood",6)


def herb_box(m,w=.68,wood="smoked"):
    """Window box with three clumps of culinary herbs."""
    for i in range(4):
        with m.at(0,0,i*.059):
            c.slab(m,w,.211,.059,wood)
    m.box(.013-w/2,.014,.236,w/2-.013,.197,.239,"shadow")
    for i in range(3):
        for j in range(7):
            with m.at((i-1)*w*.309,.103,.239,j*137+i*41):
                h=.211+.054*cos(i*7+j)
                a=.037+j*.014
                m.tube([(0,0,0),(a,0,h)],.003,"pine",5)
                for t in (.43,.69,.97):
                    for s in (-1,1):
                        with m.at(a*t,0,h*t,s*74):
                            m.loft([[(x,0,z-.002),(x,b,z+.005),(x,0,z+.002),(x,-b,z+.005)]
                                    for x,b,z in [(0,.001,0),(.047,.023,.037),(.086,.001,.044)]],
                                   "pine" if (i+j)%3==0 else "olive",crease=75)


def bath_shelf(m,w=.433,stone="marble",metal="gilt"):
    c.slab(m,w,.124,.026,stone)
    for x,h,mat in ((-.113,.226,"pine"),(-.022,.177,"celadon"),(.088,.196,"oat")):
        with m.at(x,.064,.026):
            bottle(m,h,mat,metal)
