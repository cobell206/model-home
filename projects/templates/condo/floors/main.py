"""A one-bedroom flat with a balcony facing a fictional skyline."""
from shapely.geometry import box
from housekit import Floor, Room, Opening

H = 2.72


def build(state):
    rooms = [
        Room("entry","Entry",[(2.56,.2),(3.8,.2),(3.8,2.55),(2.56,2.55)],H,
             floor="oak",label=(3.16,1.45)),
        Room("bath","Bath",[(.2,.2),(2.42,.2),(2.42,2.55),(.2,2.55)],H,
             floor="pebble",label=(1.35,1.24)),
        Room("bed","Bedroom",[(.2,2.69),(3.8,2.69),(3.8,6.35),(.2,6.35)],H,
             floor="oak",label=(2.37,4.55)),
        Room("living","Living + kitchen",[(3.94,.2),(8.5,.2),(8.5,6.35),(3.94,6.35)],H,
             floor="oak",label=(6.26,3.28))]
    front = Opening("x",(2.71,3.66),.1,0,2.2)
    bath = Opening("y",(.6,1.54),2.49,0,2.16)
    bed = Opening("x",(2.7,3.64),2.62,0,2.16,floor="oak")
    deck = Opening("x",(4.26,5.28),6.45,0,2.4,floor="oak")
    F = Floor([(0,0),(8.7,0),(8.7,6.55),(0,6.55)], rooms, [
        front, bath, bed, deck,
        Opening("y",(.62,2.31),3.87,0,2.41,"cased",floor="oak"),
        Opening("x",(.76,3.32),6.45,.51,2.4,"window",mull=2),
        Opening("x",(5.52,8.23),6.45,.28,2.4,"window",mull=2),
        Opening("y",(1.06,2.82),8.6,1.08,2.4,"window")])
    F.leaf(front,"hi",1,0)
    F.leaf(bath,"lo",-1,0)
    F.leaf(bed,"hi",1,0)
    F.leaf(deck,"lo",1,0,style=glazed)
    balcony(F)
    kitchen(F)
    bedroom(F)
    bathroom(F)
    for x,y in [(3.17,1.65),(1.36,1.38),(1.9,4.38),(5.32,1.46),
                (7.33,1.42),(5.26,4.23),(7.52,4.68)]:
        F.light(x,y,H,1.3)
    F.eye = [4.66,1.56,23]
    return F


def glazed(m,w,h):
    for x in (.005,w-.07):
        m.box(x,-.025,.008,x+.065,.025,h,"night")
    for z in (.008,h-.072):
        m.box(.07,-.025,z,w-.07,.025,z+.072,"night")
    m.box(.07,-.004,.08,w-.07,.004,h-.072,"glass","glass")
    for y in (-.058,.058):
        m.box(w-.135,y-.012,.965,w-.024,y+.012,.99,"bronze")
        m.box(w-.05,min(0,y),.966,w-.026,max(0,y),.988,"bronze")


def balcony(F):
    m = F.m
    F.exterior_walk.append(box(4.03,6.55,8.55,7.91))
    m.box(3.95,6.55,-.16,8.63,7.99,0,"pebble")
    for x in (4,5.14,6.28,7.42,8.58):
        m.box(x-.022,7.92,0,x+.022,7.96,1.06,"night")
    m.box(4,7.934,.07,8.58,7.946,1.055,"glass","glass")
    m.box(3.97,7.91,1.06,8.61,7.97,1.11,"night")
    for x in (4,8.58):
        m.box(x-.026,6.55,0,x+.026,7.92,1.06,"opal")
        m.box(x-.03,6.55,1.06,x+.03,7.91,1.11,"night")
    for x,h in [(7.47,.49),(8.04,.75)]:
        plant(m,x,7.42,h)
    F.block(0,0,0,7.24,7.18,8.29,7.68)
    # Distant silhouettes appear in Walk only. Each row faces the apartment.
    for row,y in enumerate((14.8,11.9)):
        for i in range(18):
            x = -12+i*1.92+row*.8
            height = (i*7+row*3)%11*.34 + (1 if not row else -.72)
            tint = "mist" if not row else ("haze" if i%2 else "dusk")
            m.quad((x,y,-5),(1,0,0),(0,0,1),1.89,height+5,tint,"top",flat=1)
            m.quad((x+.24,y-.01,height),(1,0,0),(0,0,1),.84,.25,tint,"top",flat=1)
            if row:
                for j in range(5):
                    m.quad((x+.15,y-.02,height-.42-j*.54),(1,0,0),(0,0,1),
                           1.49,.17,"mist","top",flat=.92)


def plant(m,x,y,h):
    m.lathe([(.14,0),(.21,.32),(.19,.32),(.18,.28),(0,.28)],(x,y,0),"opal",seg=16)
    for i in range(8):
        with m.at(x,y,.27,i*137):
            z = h*(1-i*.06)
            m.loft([[(0,t-.04,v),(.08,t,v),(0,t+.04,v),(-.08,t,v)]
                    for t,v in [(0,0),(.17,z*.65),(.23,z)]],"fern",crease=65)


def kitchen(F):
    m = F.m
    m.box(4.01,.22,0,4.81,.88,2.38,"night")
    for z,h in [(.07,.72),(.8,1.56)]:
        m.box(4.03,.88,z,4.79,.915,z+h,"metal")
        m.box(4.68,.915,z+.1,4.71,.95,z+h-.09,"night")
    m.box(4.82,.22,0,8.47,.8,.86,"night")
    for i in range(6):
        x = 4.84+.603*i
        m.box(x,.8,.09,x+.59,.83,.85,"peacock")
        m.box(x+.21,.83,.77,x+.38,.856,.787,"bronze")
        m.box(x,.21,1.5,x+.59,.58,2.38,"oak")
    m.box(4.82,.21,.86,8.48,.87,.91,"opal")
    m.box(4.82,.204,.91,8.47,.223,1.5,"pool")
    m.box(5.32,.35,.91,5.97,.77,.92,"metal")
    m.tube([(5.66,.29,.91),(5.66,.29,1.24),(5.66,.52,1.24),(5.66,.52,1.14)],.016,"bronze")
    m.box(7.08,.34,.91,7.93,.8,.93,"night")
    for x in (7.29,7.72):
        for y in (.46,.68):
            m.cyl((x,y,.93),.084,.006,"metal")
    F.block(0,0,0,4.01,.2,8.48,.93)
    m.box(6.8,1.99,0,8.48,2.45,.9,"peacock")
    m.box(6.69,1.95,.9,8.49,2.72,.95,"opal")
    for x in (7.19,7.97):
        m.lathe([(.2,0),(.22,.025),(.032,.06),(.032,.63)],(x,2.77,0),"night")
        m.cyl((x,2.77,.63),.195,.061,"walnut",bev=.018)
        m.cyl((x,2.32,2.08),.009,H-2.08,"night",layer="top")
        m.lathe([(.148,0),(.147,.08),(.086,.16),(.015,.18)],(x,2.32,1.96),"bronze",layer="top")
    F.block(0,0,0,6.69,1.95,8.49,2.97)
    # Low sideboard and a geometric wall hanging.
    m.box(3.96,3.46,.12,4.35,5.68,.59,"walnut")
    for y in (3.51,4.22,4.93):
        m.box(4.35,y,.14,4.37,y+.69,.56,"oak")
    for y in (3.57,5.54):
        m.box(3.99,y,0,4.32,y+.055,.12,"night")
    m.box(3.945,3.84,.91,3.99,5.29,1.88,"cream")
    m.cyl((3.99,4.32,1.54),.237,.012,"sunny",axis="x")
    m.box(3.99,4.07,1.02,4.01,5.18,1.22,"peacock")
    F.block(0,0,0,3.96,3.46,4.37,5.68)


def bedroom(F):
    m = F.m
    m.box(.23,2.71,0,2.35,3.24,2.45,"walnut")
    for i in range(4):
        x = .24+i*.526
        m.box(x,3.24,.08,x+.516,3.275,2.43,"oak")
        m.box(x+(.44 if i%2==0 else .05),3.275,.81,x+(.46 if i%2==0 else .07),3.31,1.24,"night")
    F.block(0,0,0,.23,2.71,2.35,3.31)
    m.box(.22,3.8,0,.32,5.62,1.07,"peacock")
    m.box(.32,3.85,0,2.45,5.57,.32,"walnut")
    m.box(.34,3.87,.32,2.43,5.55,.55,"opal")
    m.box(.95,3.84,.55,2.44,5.58,.65,"cream")
    m.box(1.88,3.827,.65,2.25,5.59,.69,"coral")
    for y in (3.98,4.8):
        m.box(.38,y,.55,.87,y+.65,.72,"cream")
    F.block(0,0,0,.22,3.8,2.45,5.62)
    for y in (3.55,5.89):
        m.cyl((.55,y,0),.21,.48,"walnut")
        m.cyl((.55,y,.48),.23,.035,"opal")
        m.cyl((.55,y,.515),.025,.23,"bronze")
        m.cyl((.55,y,.745),.139,.165,"cream")
        F.block(.55,y,0,-.23,-.23,.23,.23)


def bathroom(F):
    m = F.m
    m.box(.23,1.38,0,1.16,2.53,.065,"pool")
    m.box(.205,1.38,.065,.23,2.53,2.39,"pool")
    m.box(1.14,1.97,.065,1.155,2.52,2.11,"glass","glass")
    m.box(.24,1.38,.065,1.14,1.395,2.11,"glass","glass")
    m.tube([(.235,2.15,1.02),(.235,2.15,2.1),(.54,2.15,2.1)],.016,"bronze",layer="top")
    m.cyl((.54,2.15,2.05),.14,.05,"bronze",layer="top")
    m.box(1.29,2,.08,2.37,2.52,.83,"oak")
    m.box(1.27,1.96,.83,2.38,2.53,.88,"opal")
    m.lathe([(.12,0),(.2,.123),(.19,.123),(.1,.019),(0,.019)],(1.8,2.2,.88),"opal")
    m.tube([(1.8,2.46,.88),(1.8,2.46,1.14),(1.8,2.26,1.14)],.016,"bronze")
    m.quad((1.42,2.535,1.2),(1,0,0),(0,0,1),.82,.82,"mirror",split=True)
    m.box(.23,.47,0,.44,.9,.8,"opal")
    m.lathe([(.12,0),(.135,.19),(.213,.34),(.213,.42),(0,.42)],(.66,.69,0),"opal")
    F.block(0,0,0,.21,1.38,1.16,2.55)
    F.block(0,0,0,1.27,1.96,2.38,2.54)
    F.block(0,0,0,.23,.47,.88,.91)
