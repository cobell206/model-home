"""A landing, a bedroom and a bath."""
from shapely.geometry import box
from housekit import Floor, Room, Opening, finish


def build(state):
    h = 2.62
    rooms = [
        Room("landing","Landing",[(.2,.2),(2.58,.2),(2.58,5.6),(.2,5.6)],h,
             floor="birch", label=(1.83,2.6)),
        Room("bed","Bedroom",[(2.72,.2),(7.4,.2),(7.4,3.35),(2.72,3.35)],h,
             floor="birch", label=(4.51,1.75)),
        Room("bath","Bath",[(2.72,3.49),(7.4,3.49),(7.4,5.6),(2.72,5.6)],h,
             floor="slate", label=(4.76,4.21))]
    bed = Opening("y",(.88,1.82),2.65,0,2.14)
    bath = Opening("y",(3.9,4.84),2.65,0,2.14)
    F = Floor([(0,0),(7.6,0),(7.6,5.8),(0,5.8)], rooms,
              [bed,bath,Opening("x",(3.68,5.92),.1,.64,2.32,"window"),
               Opening("x",(3.18,4.09),5.7,1.12,2.34,"window"),
               Opening("x",(.45,1.74),5.7,.8,2.25,"window")],
              holes=box(.2,1.25,1.2,4.65))
    F.leaf(bed,"lo",1,65)
    F.leaf(bath,"hi",1,0)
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

    m.box(5.16,.9,0,7.32,2.67,.33,"birch")
    m.box(5.18,.92,.33,7.28,2.65,.55,"stone")
    m.box(5.155,.904,.55,6.64,2.668,.65,"linen")
    m.box(7.30,.86,.33,7.38,2.71,1.11,"sage")
    for y in (1.02,1.87):
        m.box(6.78,y,.55,7.21,y+.67,.71,"wool")
    F.block(0,0,0,5.15,.86,7.38,2.71)

    with finish(m,"splash"):
        m.box(4.3,5.565,.9,5.95,5.595,1.86,"blue")
        m.box(6.4,3.52,.01,7.39,5.58,.08,"blue")
        m.box(7.37,3.51,.08,7.39,5.57,2.31,"blue")
    m.box(6.38,4.25,.08,6.394,5.56,2.16,"glass","glass")
    m.box(4.4,5.04,.17,5.85,5.56,.86,"ink")
    m.box(4.36,5,.86,5.9,5.56,.91,"stone")
    m.lathe([(.12,0),(.21,.12),(.20,.12),(.10,.015),(0,.015)],(5.14,5.25,.91),"stone")
    m.tube([(5.14,5.5,.91),(5.14,5.5,1.18),(5.14,5.35,1.18)],.017,"brass")
    m.quad((4.75,5.55,1.21),(1,0,0),(0,0,1),.78,.62,"mirror")
    m.box(3.91,5.37,0,4.30,5.55,.78,"stone")
    m.lathe([(.115,0),(.125,.17),(.2,.34),(.2,.405),(0,.405)],(4.11,5.15,0),"stone")
    F.block(0,0,0,3.9,4.95,4.32,5.55)
    F.block(0,0,0,4.36,5,5.9,5.56)
    F.block(0,0,0,6.38,3.51,7.4,5.59)
    for x,y in [(1.75,2.8),(4.42,1.6),(6.42,1.6),(4.7,4.4),(6.8,4.55)]:
        F.light(x,y,h,1.12)
    F.eye = [3.48,1.84,90]
    return F
