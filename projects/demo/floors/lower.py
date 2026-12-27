"""Living room and kitchen. The proposal moves a wall and widens the passage."""
from housekit import Floor, Room, Opening
from shapely.geometry import box

H = 2.68


def build(state):
    proposed = state == "remodel"
    wall = 4.30 if proposed else 3.85
    rooms = [
        Room("living", "Living", [(.2,.2),(wall,.2),(wall,5.6),(.2,5.6)], H,
             floor="birch", ceil=("ceiling", box(.20,1.25,1.2,4.65)), label=(2.35,2.7)),
        Room("kitchen", "Kitchen", [(wall+.14,.2),(7.4,.2),(7.4,5.6),(wall+.14,5.6)], H,
             floor="birch", label=(5.92,3.68)),
    ]
    passage = Opening("y", (1.15,3.55) if proposed else (1.32,2.32), wall+.07, 0, 2.18,
                      kind="cased" if proposed else "door", floor="birch")
    entry = Opening("x", (1.52,2.52), .1, 0, 2.18)
    F = Floor([(0,0),(7.6,0),(7.6,5.8),(0,5.8)], rooms, [
        passage, entry, Opening("x",(4.9,6.95),.1,.8,2.3,"window"),
        Opening("y",(1.42,3.67),7.5,.94,2.3,"window"),
        Opening("x",(1.4,3.45),5.7,1.05,2.36,"window")])
    F.leaf(entry, "lo", 1, 0)
    if not proposed:
        F.leaf(passage, "lo", 1, 0)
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
    F.block(0,0,0,1.61,4.65,3.56,5.52)
    m.cyl((2.56,3.6,.015),.22,.32,"ink")
    m.cyl((2.56,3.6,.335),.46,.045,"birch")
    F.block(0,0,0,2.10,3.14,3.02,4.06)

    m.box(4.58,5,0,7.35,5.59,.86,"ink")
    for i in range(5):
        x = 4.59 + .55*i
        m.box(x,4.977,.085,x+.54,5,.85,"sage" if proposed else "birch")
        m.box(x+.18,4.95,.74,x+.36,4.977,.76,"brass")
        m.box(x,5.23,1.48,x+.54,5.58,2.32,"sage")
    m.box(4.56,4.94,.86,7.37,5.6,.915,"stone")
    m.box(4.6,5.57,.915,7.32,5.59,1.48,"slate")
    m.box(6.26,5,.916,7.05,5.46,.94,"ink")
    for x in (6.45,6.86):
        for y in (5.12,5.34):
            m.cyl((x,y,.94),.09,.003,"metal")
    m.box(4.98,5.014,.916,5.72,5.43,.922,"metal")
    m.tube([(5.35,5.5,.92),(5.35,5.5,1.24),(5.35,5.29,1.24),(5.35,5.29,1.15)],.016,"brass")
    F.block(0,0,0,4.56,4.94,7.37,5.6)
    for x in (2.5,5.9):
        for y in (1.55,4.12):
            F.light(x,y,H,1.24)
    F.eye = [2.76,1.02,0]
    return F
