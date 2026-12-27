"""A bedroom suite, a small study and a landing above the straight flight."""
from contextlib import nullcontext
from math import hypot
from shapely.geometry import box, Polygon
from housekit import Floor, Room, Opening, finish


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
    F.leaf(bed,"lo",1,65)
    F.leaf(study,"lo",1,0)
    F.leaf(bath,"lo",1,0)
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

    with m.at(1.2,0):
        m.box(5.16,.9,0,7.32,2.67,.33,"birch")
        m.box(5.18,.92,.33,7.28,2.65,.55,"stone")
        m.box(5.155,.904,.55,6.64,2.668,.65,"linen")
        m.box(7.30,.86,.33,7.38,2.71,1.11,"sage")
        for y in (1.02,1.87):
            m.box(6.78,y,.55,7.21,y+.67,.71,"wool")
        F.block(1.2,0,0,5.15,.86,7.38,2.71)

    with m.at(1.2,0.6):
        tile = "blue" if state == "remodel" else "slate"
        with finish(m,"splash") if state == "remodel" else nullcontext():
            m.box(4.3,5.565,.9,5.95,5.595,1.86,tile)
            m.box(6.4,3.52,.01,7.39,5.58,.08,tile)
            m.box(7.37,3.51,.08,7.39,5.57,2.31,tile)
        m.tube([(7.35,4.69,.98),(7.35,4.69,2.1),(7.08,4.69,2.1)],.016,"brass",layer="top")
        m.cyl((7.08,4.69,2.06),.124,.04,"brass",layer="top")
        m.cyl((7.32,4.69,.99),.065,.05,"brass",axis="x")
        m.box(6.38,4.25,.08,6.394,5.56,2.16,"glass","glass")
        m.box(4.4,5.04,.17,5.85,5.56,.86,"ink")
        m.box(4.36,5,.86,5.9,5.56,.91,"stone")
        m.lathe([(.12,0),(.21,.12),(.20,.12),(.10,.015),(0,.015)],(5.14,5.25,.91),"stone")
        m.tube([(5.14,5.5,.91),(5.14,5.5,1.18),(5.14,5.35,1.18)],.017,"brass")
        m.quad((4.75,5.55,1.21),(1,0,0),(0,0,1),.78,.62,"mirror")
        m.box(3.91,5.37,0,4.30,5.55,.78,"stone")
        m.lathe([(.115,0),(.125,.17),(.2,.34),(.2,.405),(0,.405)],(4.11,5.15,0),"stone")
        F.block(1.2,0.6,0,3.9,4.95,4.32,5.55)
        F.block(1.2,0.6,0,4.36,5,5.9,5.56)
        F.block(1.2,0.6,0,6.38,3.51,7.4,5.59)
    for y in (.57,3.0):
        m.cyl((8.16,y,0),.27,.5,"ink")
        m.cyl((8.16,y,.5),.29,.03,"birch")
        m.cyl((8.16,y,.53),.025,.26,"brass")
        m.cyl((8.16,y,.79),.145,.16,"wool")
        F.block(8.16,y,0,-.29,-.29,.29,.29)
    m.box(3.08,2.8,0,4.56,3.33,2.28,"birch")
    for x in (3.1,3.83):
        m.box(x,2.77,.08,x+.71,2.8,2.26,"sage")
    for x in (3.73,3.91):
        m.box(x,2.73,.87,x+.025,2.77,1.21,"brass")
    F.block(0,0,0,3.08,2.73,4.56,3.33)
    m.box(4.6,.6,.002,6.66,2.95,.012,"wool")
    # Desk against the window, stool and wall shelves.
    m.box(2.79,5.56,.71,4.39,6.17,.76,"birch")
    for x in (2.84,4.29):
        m.box(x,5.6,0,x+.056,6.12,.71,"ink")
    m.cyl((3.56,5.24,0),.1,.42,"ink")
    m.cyl((3.56,5.24,.42),.23,.06,"rust")
    for z in (1.18,1.58):
        m.box(4.24,4.1,z,4.47,5.48,z+.04,"birch")
        for i,mat in enumerate(("ink","honey","rust","sage")):
            y = 4.8+.066*i
            m.box(4.28,y,z+.04,4.46,y+.06,z+.25+.025*i,mat)
    F.block(0,0,0,2.79,5.56,4.39,6.17)
    F.block(0,0,0,3.33,5.01,3.79,5.47)
    for x,y in [(1.75,2.8),(4.42,1.6),(7.42,1.6),(5.9,4.8),(8,5.15),(3.6,4.95)]:
        F.light(x,y,h,1.12)
    F.eye = [4.12,1.84,90]
    roof(m,h+.12)
    return F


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
    end = Polygon([(0,0),(6.4,0),(3.2,3.2*rise/run)])
    for x,y,sign in [(0,6.4,-1),(8.8,0,1)]:
        m.face(end,(x,y,eave),(0,sign,0),(0,0,1),"cedar","cover",flat=1)
