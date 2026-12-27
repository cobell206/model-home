"""A one-bedroom flat with a balcony facing a fictional skyline."""
from shapely.geometry import box
from housekit import Floor, Room, Opening

from housekit import catalog_furniture as c, catalog_bath as bath, catalog_kitchen as k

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
    F.leaf(front,"hi",1,0,style=c.door)
    F.leaf(bath,"lo",-1,0,style=c.door)
    F.leaf(bed,"hi",1,0,style=c.door)
    F.leaf(deck,"lo",1,0,style=glazed)
    balcony(F)
    kitchen(F)
    bedroom(F)
    bathroom(F)
    for x,y in [(3.17,1.65),(1.36,1.38),(1.9,4.38),(5.32,1.46),
                (7.33,1.42),(5.26,4.23),(7.52,4.68)]:
        F.light(x,y,H,1.3)
    F.eye = [4.37,1.43,14]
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
    F.put(c.table,6.68,7.31,0,.646,h=.693,wood="walnut",finish="marble",foot=(-.32,-.32,.32,.32))
    for x,rot in ((5.84,-90),(7.55,90)):
        F.put(c.chair,x,7.3,rot,wood="walnut",fabric="marine",foot=(-.24,0,.24,.52))
    for y,h in [(6.89,.76),(7.51,1.29)]:
        F.put(c.plant,8.21,y,0,h,"walnut",foot=(-.22,-.22,.22,.22))
    F.put(c.plant,6.68,7.31,0,.26,z=.693)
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



def kitchen(F):
    F.put(k.kitchen,6.22,.205,0,4.49,"peacock","ashwood","bronze","pool",
          "slab","marble","celadon",foot=(-2.245,0,2.245,.781))
    F.put(k.island,7.48,2.824,180,1.854,.888,"walnut","bronze",style="slab",
          foot=(-.93,0,.93,.888))
    for x in (7.06,7.87):
        F.put(c.stool,x,3.123,180,"walnut","cream",foot=(-.22,0,.22,.43))
        c.pendant(F,x,2.347,H,1.937,.168,"bronze")
    for x in (5.35,6.42,7.69):
        F.lights.append((x,.512,1.492,.175,1.45,.089))
    c.dining(F,5.404,2.557,.5,"walnut","marine",45)
    F.put(c.media,3.958,4.766,-90,1.937,"walnut",False,foot=(-.97,0,.97,.39))
    F.put(c.art,3.95,4.77,-90,1.42,.999,"peacock","walnut",phase=5.6,z=.79)
    F.put(c.books,4.16,4.312,-84,3,False,z=.49)
    F.put(c.art,8.494,4.728,90,1.67,1.09,"cinnamon","peacock",z=1.12)
    F.put(c.blind,8.49,1.94,90,1.861,.361,"cream",z=2.474)
    F.put(c.curtains,6.87,6.34,180,2.641)
    F.put(c.plant,5.685,5.938,0,1.297,"marble",foot=(-.213,-.213,.213,.213))
    F.put(c.rug,3.179,.28,0,1.036,1.123,"cream","walnut")
    for y in (1.76,1.95,2.14):
        F.put(bath.hook,2.563,y,-90,z=1.598)


def bedroom(F):
    F.put(k.cabinet,1.335,2.694,0,2.137,.511,2.455,"ashwood","bronze","slab",
          doors=4,foot=(-1.07,0,1.07,.54))
    F.put(c.rug,1.44,3.589,0,2.67,2.314,"cream","walnut")
    F.put(c.bed,.219,4.726,-90,1.623,2.137,"walnut","cream","cinnamon","marine",
          foot=(-.87,0,.87,2.17))
    for y in (3.56,5.887):
        F.put(c.nightstand,.22,y,-90,.475,"walnut",foot=(-.24,0,.24,.424))
        F.put(c.lamp,.431,y,0,.429,"bronze",z=.54)
        F.lights.append((.46,y,.822,.135,.32,.12))
    for y,accent in ((4.41,"ochre"),(5.035,"celadon")):
        F.put(c.art,.204,y,-90,.552,.771,accent,"peacock",phase=3 if y>5 else 0,z=1.349)
    F.put(c.curtains,2.035,6.346,180,2.56)
    F.put(c.crown,2.,2.69,0,3.6,H)
    F.put(c.crown,.2,4.52,-90,3.66,H)
    F.put(c.crown,3.8,4.52,90,3.66,H)
    F.put(c.crown,2.,6.35,180,3.6,H)
    F.put(c.plant,3.337,5.912,0,1.341,"walnut",foot=(-.22,-.22,.22,.22))


def bathroom(F):
    bath.shower(F,"shower",.203,1.967,-90,1.15,.954,"pool","bronze")
    F.put(bath.toilet,.218,.741,-90,foot=(-.21,0,.21,.715))
    F.put(bath.vanity,1.808,2.527,180,1.091,.51,"walnut","bronze",style="slab",
          foot=(-.55,0,.55,.508))
    F.m.box(1.164,2.529,.88,2.419,2.549,2.416,"pool")
    F.put(bath.mirror,1.808,2.529,180,.773,1.023,"bronze",z=1.025)
    for x in (1.305,2.303):
        c.sconce(F,x,2.527,180,1.407,"bronze",.274)
    F.put(bath.towel_bar,1.337,.201,0,.516,.427,"cream",z=1.27)
    F.put(c.art,.204,.787,-90,.548,.664,"celadon","pine",z=1.207)
