"""Remove the entire cross wall between the kitchen and dining room."""
from shapely.geometry import box
from housekit import Floor, Room, Opening

H = 2.68


def build(state):
    proposed = state == "remodel"
    rooms = [
        Room("living", "Living", [(.2,.2),(3.85,.2),(3.85,6.2),(.2,6.2)], H,
             floor="birch", ceil=("ceiling", box(.2,1.25,1.2,4.65)), label=(2.4,2.7)),
        Room("kitchen", "Kitchen + dining" if proposed else "Kitchen",
             list(box(3.99,.2 if proposed else 2.88,8.6,6.2).exterior.coords)[:-1],
             H, floor="birch", label=(6.2,3.8)),
    ]
    entry = Opening("x", (1.52,2.52), .1, 0, 2.18)
    openings = [
        entry, Opening("y",(.7,2.4),3.92,0,2.34,"cased",floor="birch"),
        Opening("x",(5.55,8.05),.1,.68,2.36,"window",mull=2),
        Opening("y",(3.28,5.16),8.7,1.06,2.3,"window"),
        Opening("x",(1.4,3.45),6.3,1.05,2.36,"window")]
    if not proposed:
        rooms.append(Room("dining","Dining",[(3.99,.2),(8.6,.2),(8.6,2.74),(3.99,2.74)],
                          H, floor="birch", label=(6.45,1.5)))
        passage = Opening("x",(4.32,5.32),2.81,0,2.18,floor="birch")
        openings.append(passage)
    F = Floor([(0,0),(8.8,0),(8.8,6.4),(0,6.4)], rooms, openings)
    F.leaf(entry, "lo", 1, 0)
    if not proposed:
        F.leaf(passage, "lo", 1, 0)
    garden(F)
    dining(F)
    m = F.m
    # Sixteen risers terminate at the upper landing.
    for i in range(16):
        y, z = .65+.25*i, .18*(i+1)
        m.box(.22,y,0,1.16,y+.25,z-.035,"paint",skip="bdt")
        m.box(.21,y-.015,z-.035,1.18,y+.25,z,"birch")
        if i%2 == 0:
            m.cyl((1.13,y+.05,z),.017,.83,"ink",seg=10,layer="base" if z < 1.1 else "top")
    m.tube([(1.13,.70,1.01),(1.13,1.89,1.867)],.033,"ink")
    m.tube([(1.13,1.89,1.867),(1.13,4.45,3.71)],.033,"ink",layer="top")
    F.block(0,0,0,.2,.65,1.2,4.65)

    # Two-seat sofa with separate cushions, a rug and a low table.
    with m.at(0,.6):
        m.box(1.55,2.75,.004,3.68,4.81,.015,"wool")
        m.box(1.61,4.65,.08,3.56,5.52,.33,"ink")
        for x in (1.61,3.38):
            m.box(x,4.65,.33,x+.18,5.5,.65,"rust")
        for x in (1.8,2.59):
            m.box(x,4.65,.33,x+.78,5.32,.46,"rust")
            m.box(x,5.29,.47,x+.78,5.51,.89,"rust")
        for x in (1.69,3.47):
            for y in (4.75,5.4):
                m.cyl((x,y,.016 if y < 4.8 else 0), .038,.08,"metal")
        F.block(0,.6,0,1.61,4.65,3.56,5.52)
        m.cyl((2.56,3.6,.015),.22,.32,"ink")
        m.cyl((2.56,3.6,.335),.46,.045,"birch")
        F.block(0,.6,0,2.10,3.14,3.02,4.06)

    # Tall pantry, refrigerator, sink, drawers and hob.
    m.box(4.02,5.56,0,5.36,6.18,2.35,"ink")
    for i in range(2):
        x = 4.03+i*.67
        m.box(x,5.53,.08,x+.65,5.56,2.34,"metal" if i else "birch")
        m.box(x+.53,5.49,.76,x+.56,5.53,1.41,"brass")
    m.box(5.37,5.61,0,8.55,6.18,.86,"ink")
    for i in range(5):
        x = 5.38 + .635*i
        m.box(x,5.58,.085,x+.625,5.61,.85,"sage" if proposed else "birch")
        m.box(x+.2,5.55,.74,x+.42,5.58,.76,"brass")
        m.box(x,5.83,1.48,x+.625,6.19,2.35,"sage" if proposed else "birch")
        m.box(x+.22,5.81,1.53,x+.4,5.83,1.55,"brass")
    m.box(5.37,5.54,.86,8.57,6.19,.915,"stone")
    m.box(5.37,6.17,.915,8.56,6.19,1.48,"slate")
    m.box(7.48,5.6,.916,8.27,6.06,.94,"ink")
    for x in (7.67,8.08):
        for y in (5.72,5.94):
            m.cyl((x,y,.94),.09,.003,"metal")
    m.box(5.88,5.614,.916,6.62,6.03,.922,"metal")
    m.tube([(6.25,6.1,.92),(6.25,6.1,1.24),(6.25,5.89,1.24),(6.25,5.89,1.15)],.016,"brass")
    F.block(0,0,0,4.02,5.49,8.57,6.19)
    for x,y in [(2.5,1.7),(2.5,4.5),(4.9,3.9),(7.48,4.6),(6.72,1.5)]:
        F.light(x,y,H,1.34)
    F.eye = [4.64,.92,25] if proposed else [3.16,1.01,-15]
    return F


def dining(F):
    m = F.m
    x,y = 6.72,1.5
    m.lathe([(.34,0),(.36,.04),(.12,.12),(.09,.64),(.27,.72)],(x,y,0),"ink")
    m.cyl((x,y,.72),.61,.055,"birch",bev=.012)
    m.lathe([(.07,0),(.18,.07),(.17,.075),(.06,.015),(0,.015)],(x,y,.775),"clay")
    for angle in (0,90,180,270):
        with m.at(x,y,0,angle):
            for a in (-.17,.17):
                for b in (.54,.86):
                    m.cyl((a,b,0),.022,.42,"cedar",seg=8)
            m.box(-.22,.49,.42,.22,.92,.48,"linen")
            m.box(-.22,.89,.48,.22,.93,.88,"cedar")
        F.block(x,y,angle,-.22,.49,.22,.93)
    F.block(x,y,0,-.61,-.61,.61,.61)
    m.cyl((x,y,1.96),.012,H-1.96,"ink",layer="top")
    m.lathe([(.28,0),(.26,.065),(.11,.18),(.035,.21)],(x,y,1.79),"honey",layer="top")


def garden(F):
    m = F.m
    m.box(-.95,-1.85,-.32,9.75,7.28,-.16,"grass",flat=.84)
    m.box(.85,-1.23,-.159,3.29,0,0,"cedar")
    F.exterior_walk.append(box(.85,-1.23,3.29,0))
    m.box(.68,-1.4,2.44,3.46,0,2.57,"ink","top")
    for x in (1,3.14):
        m.box(x-.065,-1.15,0,x+.065,-1.02,2.44,"stone")
    for x0,x1 in [(-.72,.64),(3.51,9.5)]:
        m.box(x0,-1.04,-.16,x1,-.62,.23,"hedge",flat=.8)
        for i in range(round((x1-x0)/.48)):
            x = x0+.24+i*.48
            m.lathe([(.18,0),(.24,.14),(.22,.31),(.1,.41),(0,.43)],
                    (x,-.83,.05),"leaf" if i%3 else "hedge",seg=9)
    for x in (1.42,2.05,2.68):
        m.box(x-.29,-1.8,-.16,x+.29,-1.26,-.09,"stone",flat=.93)
    for x in (-.6,9.4):
        m.box(x-.21,1,-.16,x+.21,7.04,.42,"hedge",flat=.87)
    m.box(-.81,6.7,-.16,9.61,7.1,.43,"leaf",flat=.86)
