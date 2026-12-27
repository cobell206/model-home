"""A bedroom suite, a small study and a landing above the straight flight."""
from contextlib import nullcontext
from math import hypot
from shapely.geometry import box, Polygon
from housekit import Floor, Room, Opening, finish
from housekit import catalog_bath as b, catalog_furniture as c, catalog_kitchen as k


def build(state):
    h = 2.62
    rooms = [
        Room("landing","Landing",[(.2,.2),(2.58,.2),(2.58,6.2),(.2,6.2)],h,
             floor="oak", label=(1.83,2.6)),
        Room("bed","Bedroom",[(2.72,.2),(9.4,.2),(9.4,3.35),(2.72,3.35)],h,
             floor="oak", label=(5.51,1.75)),
        Room("bath","Bath",[(4.62,3.49),(9.4,3.49),(9.4,6.2),(4.62,6.2)],h,
             floor="slate", label=(6.56,4.49)),
        Room("study","Study",[(2.72,3.49),(4.48,3.49),(4.48,6.2),(2.72,6.2)],h,
             floor="oak", label=(3.6,4.65))]
    bed = Opening("y",(.88,1.82),2.65,0,2.14)
    study = Opening("y",(3.76,4.67),2.65,0,2.14)
    bath = Opening("x",(4.93,5.87),3.42,0,2.14)
    F = Floor([(0,0),(9.6,0),(9.6,6.4),(0,6.4)], rooms,
              [bed,study,bath,Opening("x",(3.68,6.92),.1,.64,2.32,"window",mull=2),
               Opening("x",(3.04,4.16),6.3,1.12,2.34,"window"),
               Opening("x",(5.02,5.66),6.3,1.2,2.32,"window",mull=0),
               Opening("x",(.45,1.74),6.3,.8,2.25,"window")],
              holes=box(.2,1.25,1.2,4.65))
    F.leaf(bed,"lo",1,65,style=c.door)
    F.leaf(study,"lo",1,0,style=c.door)
    F.leaf(bath,"lo",1,0,style=c.door)
    m = F.m
    # See the last treads through the opening without loading another storey.
    for step in range(3,16):
        y, z = .65+.25*step, .18*(step-15)
        m.box(.21,y,z-.18,1.18,y+.25,z,"oak",skip="bd")
    for i in range(14):
        m.cyl((1.24,1.26+i*.25,0),.014,.93,"ink",seg=10)
    m.box(1.2,1.23,.93,1.28,4.57,.99,"oak")
    m.box(.21,1.2,0,1.25,1.25,.99,"paint")
    F.block(0,0,0,.2,1.2,1.28,4.65)

    bedroom(F)
    bathroom(F,state)
    office(F)
    utility(F)
    for x,y in [(1.75,2.8),(1.23,5.34),(4.42,1.6),(7.42,1.6),(5.9,4.8),(8,5.15),(3.6,4.95)]:
        F.light(x,y,h,1.055)
    F.eye = [4.12,1.84,90]
    roof(m,h+.12)
    return F


def bedroom(F):
    F.put(c.bed,9.382,1.773,90,1.748,2.182,"smoked","linen","rust","ink",
          foot=(-.934,0,.934,2.2))
    F.put(c.rug,7.546,.481,0,2.787,2.557,"wool","ink")
    for y in (.55,2.982):
        F.put(c.nightstand,9.362,y,90,.518,"smoked",foot=(-.26,0,.26,.426))
        F.put(c.lamp,9.116,y,0,.501,"ink","wool",z=.54)
        F.lights.append((9.116,y,.929,.158,.4,.084))
    for y in (.827,2.713):
        F.m.box(9.319,y,.122,9.399,y+.027,2.533,"ashwood")
    F.put(c.art,9.393,1.773,90,1.432,.79,"rust","pine",z=1.415)
    F.put(c.curtains,5.296,.203,0,3.252,2.466,cloth="wool")
    F.put(c.dresser,3.893,3.337,180,1.677,.472,.815,foot=(-.84,0,.84,.474))
    F.put(b.mirror,3.897,3.342,180,1.075,.857,z=1.023)
    F.put(c.books,3.612,3.108,11,3,False,z=.815)
    F.put(c.plant,4.431,3.106,0,.514,"ink",z=.815)
    F.put(c.plant,3.984,.571,0,1.249,foot=(-.201,-.201,.201,.201))
    F.put(c.crown,6.06,3.35,180,6.68,2.62)
    F.put(c.crown,6.06,.2,0,6.68,2.62)
    for x,phase in ((6.437,4.7),(7.269,7.5)):
        F.put(c.art,x,3.344,180,.703,.982,"linen","indigo",phase=phase,z=.998)
    F.put(c.crown,9.4,1.775,90,3.15,2.62)


def soaking_tub(m,w=1.69,d=.79):
    """Continuous oval shell, deck-mounted waste and floor-standing filler."""
    import numpy as np
    theta = np.linspace(0,2*np.pi,65)[:-1]
    rings = [np.column_stack((w/2*a*np.cos(theta),d/2*b*np.sin(theta),np.full(64,z)))
             for a,b,z in [(.71,.67,0),(.74,.72,.024),(.93,.927,.371),(.998,1,.57),
                           (1,1,.598),(.989,.981,.612),(.955,.914,.613),
                           (.946,.895,.595),(.875,.829,.357),(.68,.658,.148),
                           (.57,.578,.111),(.483,.501,.102)]]
    m.loft(rings,"china",crease=68)
    m.cyl((0,0,.102),.039,.007,"brass",bev=.002)
    m.cyl((0,d/2+.087,0),.083,.019,"brass",bev=.005)
    m.cyl((0,d/2+.087,.019),.025,.819,"brass")
    m.tube([(0,d/2+.087,.815),(0,d/2+.087,.846),(0,d/2+.054,.865),
            (0,d/2-.154,.865),(0,d/2-.184,.848),(0,d/2-.184,.817)],.017,"brass")
    m.cyl((-.066,d/2+.087,.741),.033,.132,"brass","x",16)
    for x in (-.059,.059):
        m.cyl((x,d/2+.087,.749),.008,.121,"brass",seg=10)
    with m.at(-.357,0,.615,6):
        c.slab(m,.236,d+.019,.022,"smoked")
    for y,h in ((.108,.114),(.201,.073)):
        m.cyl((-.397,y,.637),.037,h,"oat",bev=.003)


def wet_room(F,tile):
    m = F.m
    # Open at the front of the left screen. The floor continues into the shower.
    m.box(7.945,3.49,0,9.398,3.519,2.61,tile)
    m.box(9.373,3.519,0,9.399,5.035,2.61,tile)
    # A deep lined pocket within the furred supply wall.
    for x0,z0,x1,z1 in [(7.945,.001,9.373,1.086),(7.945,1.452,9.373,2.61),
                        (7.945,1.086,8.153,1.452),(8.868,1.086,9.373,1.452)]:
        m.box(x0,3.521,z0,x1,3.65,z1,tile)
    m.box(8.151,3.518,1.084,8.871,3.667,1.111,"stone")
    for x,h,mat in [(8.278,.166,"pine"),(8.381,.222,"china"),(8.475,.185,"smoked")]:
        m.cyl((x,3.596,1.111),.036,h,mat,bev=.009)
        m.cyl((x,3.596,1.111+h),.017,.027,"brass")
    F.put(b.shower_valve,9.373,4.137,90,"brass",2.266,.496)
    m.box(8.784,4.604,.015,9.37,5.012,.406,tile)
    m.box(8.756,4.572,.406,9.371,5.015,.464,"stone")
    m.box(8.151,3.728,.001,9.197,3.791,.005,"graphite")
    for i in range(24):
        x = 8.162+i*.043
        m.box(x,3.732,.005,x+.032,3.786,.007,"inox")
    m.box(7.958,3.65,.006,7.97,4.316,2.184,"glass","glass",split=False)
    m.box(7.958,5.02,.006,9.372,5.032,2.184,"glass","glass",split=False)
    for z in (.005,2.177):
        m.box(7.953,3.65,z,7.975,4.316,z+.014,"brass")
        m.box(7.953,5.015,z,9.374,5.037,z+.014,"brass")
    for x,y in [(7.964,4.308),(7.964,5.026)]:
        m.cyl((x,y,.006),.012,2.181,"brass",seg=10)
    for bounds in [(7.94,3.49,7.983,4.316),(7.944,5.012,9.384,5.041),
                   (8.747,4.57,9.4,5.02),(7.94,3.49,9.4,3.667)]:
        F.block(0,0,0,*bounds)


def bathroom(F,state):
    m = F.m
    tile = "blue" if state=="remodel" else "slate"
    with finish(m,"splash") if state=="remodel" else nullcontext():
        wet_room(F,tile)
        m.box(5.674,6.17,.813,7.574,6.198,2.484,tile)
    for x in (6.16,7.09):
        F.put(b.vanity,x,6.169,180,.928,.566,"smoked","brass","stone",foot=(-.464,0,.464,.566))
        F.put(b.mirror,x,6.17,180,.684,1.09,z=1.048)
    for x in (5.708,6.625,7.542):
        c.sconce(F,x,6.17,180,1.428,"brass",.242)
    F.put(c.blind,5.341,6.196,180,.758,.337,z=2.39)
    F.put(b.toilet,5.219,6.17,180,foot=(-.21,0,.21,.735))
    F.put(soaking_tub,8.477,5.619,0,foot=(-.847,-.398,.847,.493))
    F.put(c.rug,6.618,4.871,0,1.432,.587,"wool","linen")
    # Heated brass ladder with an exposed valve and folded bath sheet.
    for x in (6.329,7.052):
        m.cyl((x,3.584,.246),.021,1.57,"brass",seg=14,bev=.004)
        for z in (.364,1.7):
            m.cyl((x,3.49,z),.016,.096,"brass","y",12)
            m.cyl((x,3.49,z),.038,.014,"brass","y",14)
    m.cyl((7.052,3.584,.173),.029,.094,"brass",seg=14,bev=.004)
    for i in range(16):
        m.cyl((6.329,3.584,.311+i*.095),.012,.723,"brass","x",10)
    F.put(b.towel,6.653,3.584,0,.501,.632,.012,"canvas",z=1.451)
    F.block(0,0,0,6.294,3.49,7.093,3.654)


def office(F):
    F.put(c.desk,3.603,6.194,180,1.531,.63,.771,foot=(-.77,0,.77,.63))
    F.put(c.chair,3.559,5.094,0,fabric="rust",foot=(-.24,0,.24,.513))
    F.put(c.lamp,4.163,5.963,0,.376,"brass",z=.771)
    F.put(c.plant,3.044,5.954,0,.412,z=.771)
    for j in range(3):
        with F.m.at(4.473,4.618,1.064+j*.404,90):
            c.slab(F.m,1.469,.246,.037,"ashwood")
            with F.m.at(-.622,.042,.037):
                c.books(F.m,10+j*3)
            with F.m.at(.312,.123,.037,4):
                if j==1:
                    c.books(F.m,4,False)
                else:
                    c.plant(F.m,.318)
    F.put(c.blind,3.6,6.194,180,1.235,.303,z=2.413)
    F.put(c.art,3.603,3.496,0,.892,.774,"ochre","ink",z=1.064)


def utility(F):
    # Stacked loads in an open, trimmed cabinet beside the landing window.
    for i,key in enumerate(("wash","dry")):
        b.laundry(F,key,2.57,5.671,90,z=i*.87,dryer=bool(i))
    with F.m.at(2.576,5.671,0,90):
        for x in (-.378,.354):
            F.m.box(x,.003,0,x+.024,.751,2.412,"ashwood")
        with F.m.at(0,0,1.772):
            k.cabinet(F.m,.707,.698,.641,"sage",upper=True,crown=True)
    F.put(c.art,2.57,2.803,90,.817,1.052,"celadon","pine",z=1.086)
    F.put(c.rug,1.934,1.997,0,.948,2.289,"wool","rust")


def roof(m,eave):
    # Two planes with an overhang, gable ends and raised seams.
    run, rise = 3.42, 1.32
    length = hypot(run,rise)
    for x,y,sign,light in [(-.22,-.22,1,1.35),(9.82,6.62,-1,.72)]:
        across = (sign,0,0)
        slope = (0,sign*run/length,rise/length)
        z = eave-.22*rise/run
        m.quad((x,y,z),across,slope,10.04,length,"roofing","cover",flat=light)
        for i in range(20):
            m.quad((x+sign*(.1+.5*i),y,z+.012),across,slope,.028,length,
                   "metal","cover",flat=.64)
        m.quad((x,y,z-.1),across,(0,0,1),10.04,.1,"ink","cover",flat=1)
    for y in (-.284,6.675):
        m.box(-.27,y-.052,eave-.186,9.871,y+.052,eave-.085,"ink","cover",split=False)
    for x in (.288,9.283):
        m.cyl((x,-.061,-.083),.039,eave-.098,"ink",seg=12,layer="cover")
        m.tube([(x,-.061,eave-.2),(x,-.061,eave-.271),(x,-.28,eave-.181)],
               .039,"ink",10,layer="cover")
    end = Polygon([(0,0),(6.4,0),(3.2,3.2*rise/run)])
    for x,y,sign in [(0,6.4,-1),(9.6,0,1)]:
        m.face(end,(x,y,eave),(0,sign,0),(0,0,1),"cedar","cover",flat=1)
