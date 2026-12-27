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
             floor="birch", label=(1.83,2.6)),
        Room("bed","Bedroom",[(2.72,.2),(8.6,.2),(8.6,3.35),(2.72,3.35)],h,
             floor="birch", label=(5.51,1.75)),
        Room("bath","Bath",[(4.62,3.49),(8.6,3.49),(8.6,6.2),(4.62,6.2)],h,
             floor="slate", label=(6.56,4.49)),
        Room("study","Study",[(2.72,3.49),(4.48,3.49),(4.48,6.2),(2.72,6.2)],h,
             floor="birch", label=(3.6,4.65))]
    bed = Opening("y",(.88,1.82),2.65,0,2.14)
    study = Opening("y",(3.76,4.67),2.65,0,2.14)
    bath = Opening("x",(4.93,5.87),3.42,0,2.14)
    F = Floor([(0,0),(8.8,0),(8.8,6.4),(0,6.4)], rooms,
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
        m.box(.21,y,z-.18,1.18,y+.25,z,"birch",skip="bd")
    for i in range(14):
        m.cyl((1.24,1.26+i*.25,0),.014,.93,"ink",seg=10)
    m.box(1.2,1.23,.93,1.28,4.57,.99,"birch")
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
    F.put(c.bed,8.582,1.773,90,1.748,2.182,"smoked","linen","rust","ink",
          foot=(-.934,0,.934,2.2))
    F.put(c.rug,6.746,.481,0,2.787,2.557,"wool","ink")
    for y in (.55,2.982):
        F.put(c.nightstand,8.562,y,90,.518,"smoked",foot=(-.26,0,.26,.426))
        F.put(c.lamp,8.316,y,0,.501,"ink","wool",z=.54)
        F.lights.append((8.316,y,.929,.158,.4,.084))
    for y in (.827,2.713):
        F.m.box(8.519,y,.122,8.599,y+.027,2.533,"ashwood")
    F.put(c.art,8.593,1.773,90,1.432,.79,"rust","pine",z=1.415)
    F.put(c.curtains,5.296,.203,0,3.252,2.466,cloth="wool")
    F.put(c.dresser,3.893,3.337,180,1.677,.472,.815,foot=(-.84,0,.84,.474))
    F.put(b.mirror,3.897,3.342,180,1.075,.857,z=1.023)
    F.put(c.books,3.612,3.108,11,3,False,z=.815)
    F.put(c.plant,4.431,3.106,0,.514,"ink",z=.815)
    F.put(c.plant,3.984,.571,0,1.249,foot=(-.201,-.201,.201,.201))
    F.put(c.crown,5.66,3.35,180,5.88,2.62)
    F.put(c.crown,5.66,.2,0,5.88,2.62)
    for x,phase in ((6.437,4.7),(7.269,7.5)):
        F.put(c.art,x,3.344,180,.703,.982,"linen","indigo",phase=phase,z=.998)
    F.put(c.crown,8.6,1.775,90,3.15,2.62)


def bathroom(F,state):
    m = F.m
    tile = "blue" if state=="remodel" else "slate"
    with finish(m,"splash") if state=="remodel" else nullcontext():
        F.put(b.tub,8.596,4.469,90,1.947,.904,.536,tile,"brass",foot=(-.974,0,.974,.904))
        m.box(5.751,6.17,.816,7.524,6.198,2.4,tile)
    F.put(b.vanity,6.641,6.17,180,1.636,.559,"ink","brass","stone",foot=(-.82,0,.82,.56))
    F.put(b.mirror,6.641,6.17,180,1.09,1.027,z=1.051)
    for x in (5.924,7.36):
        c.sconce(F,x,6.17,180,1.387,"brass",.322)
    F.put(c.blind,5.341,6.196,180,.758,.337,z=2.39)
    for x in (5.748,7.537):
        m.box(x-.009,6.168,.816,x+.009,6.198,2.414,"brass")
    m.box(5.739,6.164,2.4,7.546,6.198,2.415,"brass")
    F.put(b.toilet,5.219,6.17,180,foot=(-.21,0,.21,.735))
    F.put(b.towel_bar,4.623,5.162,-90,.631,.546,"wool",z=1.3)
    F.put(b.towel_bar,6.783,3.493,0,.721,.62,"linen",z=1.345)
    F.put(c.rug,6.618,4.935,0,1.295,.552,"wool","linen")
    F.put(c.plant,8.086,5.855,0,.956,"smoked",foot=(-.179,-.179,.179,.179))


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
    for x,y,sign,light in [(-.22,-.22,1,1.35),(9.02,6.62,-1,.72)]:
        across = (sign,0,0)
        slope = (0,sign*run/length,rise/length)
        z = eave-.22*rise/run
        m.quad((x,y,z),across,slope,9.24,length,"roofing","cover",flat=light)
        for i in range(19):
            m.quad((x+sign*(.1+.5*i),y,z+.012),across,slope,.028,length,
                   "metal","cover",flat=.64)
        m.quad((x,y,z-.1),across,(0,0,1),9.24,.1,"ink","cover",flat=1)
    for y in (-.284,6.675):
        m.box(-.27,y-.052,eave-.186,9.071,y+.052,eave-.085,"ink","cover",split=False)
    for x in (.288,8.483):
        m.cyl((x,-.061,-.083),.039,eave-.098,"ink",seg=12,layer="cover")
        m.tube([(x,-.061,eave-.2),(x,-.061,eave-.271),(x,-.28,eave-.181)],
               .039,"ink",10,layer="cover")
    end = Polygon([(0,0),(6.4,0),(3.2,3.2*rise/run)])
    for x,y,sign in [(0,6.4,-1),(8.8,0,1)]:
        m.face(end,(x,y,eave),(0,sign,0),(0,0,1),"cedar","cover",flat=1)
