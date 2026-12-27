"""Remove the entire cross wall between the kitchen and dining room."""
from shapely.geometry import box
from housekit import Floor, Room, Opening

from housekit import catalog_furniture as c, catalog_bath as bath, catalog_kitchen as k, option

H = 2.68


def build(state):
    proposed = state == "remodel"
    rooms = [
        Room("powder","Powder",[(-1.74,4.79),(.06,4.79),(.06,6.2),(-1.74,6.2)],
             2.47, floor="slate",label=(-.758,5.39)),
        Room("living", "Living", [(.2,.2),(3.85,.2),(3.85,6.2),(.2,6.2)], H,
             floor="birch", ceil=("ceiling", box(.2,1.25,1.2,4.65)), label=(2.4,2.7)),
        Room("kitchen", "Kitchen + dining" if proposed else "Kitchen",
             list(box(3.99,.2 if proposed else 2.88,8.6,6.2).exterior.coords)[:-1],
             H, floor="birch", label=(6.2,3.8)),
    ]
    entry = Opening("x", (1.52,2.52), .1, 0, 2.18)
    powder = Opening("y",(4.955,5.805),.13,0,2.124)
    openings = [
        powder,
        entry, Opening("y",(.7,2.4),3.92,0,2.34,"cased",floor="birch"),
        Opening("x",(5.55,8.05),.1,.68,2.36,"window",mull=2),
        Opening("y",(3.28,5.16),8.7,1.06,2.3,"window"),
        Opening("x",(1.4,3.45),6.3,1.05,2.36,"window")]
    if not proposed:
        rooms.append(Room("dining","Dining",[(3.99,.2),(8.6,.2),(8.6,2.74),(3.99,2.74)],
                          H, floor="birch", label=(6.45,1.5)))
        passage = Opening("x",(4.32,5.32),2.81,0,2.18,floor="birch")
        openings.append(passage)
    F = Floor([(0,0),(8.8,0),(8.8,6.4),(-1.94,6.4),(-1.94,4.59),(0,4.59)], rooms, openings)
    F.leaf(entry,"lo",1,0,style=c.door)
    F.leaf(powder,"lo",-1,0,style=c.door)
    if not proposed:
        F.leaf(passage,"lo",1,0,style=c.door)
    garden(F)
    c.dining(F,6.722,1.469,.621,"smoked","linen",45)
    m = F.m
    # Sixteen risers terminate at the upper landing.
    for i in range(16):
        y, z = .65+.25*i, .18*(i+1)
        m.box(.22,y,0,1.16,y+.25,z-.035,"paint",skip="bdt" if i<15 else "dt")
        m.box(.21,y-.015,z-.035,1.18,y+.25,z,"ashwood")
        m.cyl((.212,y-.016,z-.017),.017,.963,"ashwood","x",10,layer="top" if z>1.9 else "base")
        if i<15:
            m.cyl((1.13,y+.05,z),.017,.83,"ink",seg=10,layer="base" if z < 1.1 else "top")
    m.tube([(1.13,.70,1.01),(1.13,1.89,1.867)],.033,"ink")
    m.tube([(1.13,1.89,1.867),(1.13,4.45,3.71)],.033,"ink",layer="top")
    F.block(0,0,0,.2,.65,1.2,4.65)

    lounge(F)
    kitchen(F,proposed)
    powder_room(F)
    for x,y in ((2.48,1.523),(2.5,4.36),(4.91,4.34),(7.96,4.5)):
        F.light(x,y,H,1.145)
    c.pendant(F,6.722,1.469,H,1.829,.274)
    F.eye = [4.64,.92,25] if proposed else [3.16,1.01,-15]
    return F


def lounge(F):
    F.put(c.bench,3.181,.211,0,1.037,.361,"smoked","linen",foot=(-.52,0,.52,.36))
    for x in (2.876,3.184,3.49):
        F.put(bath.hook,x,.201,0,z=1.513)
    F.put(c.rug,2.025,.28,0,1.219,.842,"wool","rust")
    F.put(c.curtains,2.424,6.197,180,2.05,2.465,1.445,"wool")
    F.put(c.sofa,2.754,6.08,180,1.941,.894,.91,cushions=2,fabric="rust",
          foot=(-.97,0,.97,.9))
    for x,angle,mat in [(2.167,15,"wool"),(3.31,-18,"linen")]:
        F.put(c.pillow,x,5.592,180+angle,.393,mat,z=.493)
    F.put(c.rug,2.509,3.178,0,2.386,2.406,"wool","ink")
    F.put(c.coffee_table,2.357,4.442,0,.914,.524,"smoked","ashwood",
          foot=(-.457,-.262,.457,.262))
    F.put(c.books,2.202,4.447,6,2,False,z=.4)
    F.put(c.bowl,2.614,4.438,0,.122,"ink",False,z=.4)
    for x,rot in ((1.704,-13),(3.353,14)):
        F.put(c.armchair,x,2.886,rot,.732,.739,.834,"linen","wool",
              foot=(-.366,0,.366,.739))
    F.put(c.media,3.845,4.392,90,1.331,"smoked",foot=(-.67,0,.67,.386))
    F.put(c.art,3.843,3.166,90,.724,.928,"cinnamon","pine",z=1.101)
    F.put(c.side_table,1.492,5.895,0,.418,.56,foot=(-.21,-.21,.21,.21))
    F.put(c.lamp,1.492,5.895,0,.551,"ink",z=.56)
    F.lights.append((1.492,5.895,.966,.18,.33,.093))
    F.put(c.plant,.657,5.953,0,.93,"smoked",foot=(-.19,-.19,.19,.19))
    c.sconce(F,3.843,2.612,90,1.719,"brass",.195)
    F.put(c.crown,2.021,.2,0,3.65)
    F.put(c.crown,2.021,6.2,180,3.65)
    F.put(c.crown,3.85,3.2,90,6.)


def kitchen(F,proposed):
    F.put(k.kitchen,6.291,6.195,180,4.517,"ink" if proposed else "ashwood",
          "oat" if proposed else "ashwood","brass","pooltile" if proposed else "slate",
          "shaker","stone","celadon" if proposed else "cinnamon",foot=(-2.265,0,2.265,.784))
    for x in (4.872,6.103,7.254):
        F.lights.append((x,5.851,1.494,.197,1.45,.091))
    if proposed:
        with option(F,"layout","island") as active:
            if active:
                for x in (5.822,6.65):
                    c.pendant(F,x,3.845,H,1.928,.18,"brass",.556)
    else:
        F.put(k.island,7.171,2.884,0,2.178,.647,"ashwood","brass","stone",
              foot=(-1.089,0,1.089,.648))
        F.put(k.toaster,7.857,3.013,0,z=.923)
    F.put(c.blind,8.596,4.22,90,2.023,.39,"wool",z=2.377)
    F.put(c.curtains,6.8,.202,0,2.5,2.485)
    F.put(c.art,4.001,4.428,-90,.817,1.063,"celadon","pine",z=1.069)
    F.put(c.art,8.596,1.409,90,1.064,.859,"celadon","smoked",phase=4.82,z=1.019)
    F.put(c.plant,8.154,2.358,0,1.14,"oat",foot=(-.19,-.19,.19,.19))


def powder_room(F):
    F.put(c.art,-1.739,5.454,-90,.62,.775,"celadon","pine",phase=5.1,z=1.148)
    F.put(bath.toilet,-1.718,5.492,-90,foot=(-.215,0,.215,.718))
    F.put(bath.vanity,-.552,6.194,180,.819,.425,"ink",foot=(-.41,0,.41,.425))
    F.put(bath.mirror,-.552,6.19,180,.576,.833,z=1.096)
    F.put(bath.towel_bar,-1.319,6.192,180,.387,.357,"linen",z=1.306)
    c.sconce(F,-.552,6.19,180,1.974)
    F.light(-.91,5.445,2.47,.81)
    F.m.box(-2.024,4.49,2.793,.01,6.49,2.908,"roofing","cover",split=False)


def garden(F):
    m = F.m
    m.box(-2.89,-2.96,-.32,9.75,7.28,-.16,"grass",flat=.84)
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
    for x in (-2.5,9.4):
        m.box(x-.21,1,-.16,x+.21,7.04,.42,"hedge",flat=.87)
    m.box(-2.71,6.7,-.16,9.61,7.1,.43,"leaf",flat=.86)

    # Staggered foliage, a picket screen and a jointed front walk.
    for i in range(12):
        x = 3.733+i*.493
        F.put(c.plant,x,-.564,0,.564+.154*(i%3),"hedge",9,z=-.156)
    for i in range(36):
        x = -2.656+i*.342
        m.box(x,7.128,-.16,x+.315,7.169,1.197,"cedar")
    for i in range(10):
        x = -2.675+i*1.351
        m.box(x,7.04,-.16,x+.087,7.18,1.266,"smoked")
        m.box(x-.01,7.032,1.266,x+.097,7.189,1.299,"ink")
    for y in (-2.646,-2.085):
        m.box(1.17,y-.25,-.158,2.947,y+.269,-.14,"slate")
    for x in (1.,3.14):
        m.box(x-.112,-1.197,0,x+.112,-.997,.366,"stone")
        m.box(x-.122,-1.207,.366,x+.122,-.987,.417,"ink")
        m.box(x-.124,-1.207,2.281,x+.124,-.987,2.452,"base")
    c.sconce(F,2.846,-.006,180,1.478,"ink")
    for x in (.288,8.483):
        m.cyl((x,-.061,-.144),.039,2.949,"ink",seg=12)
    m.box(-.067,-.127,2.683,8.866,-.012,2.785,"ink","top")
    for x in (5.479,8.052):
        m.box(x,-.042,.61,x+.068,-.002,2.424,"base")
    for z in (.612,2.36):
        m.box(5.47,-.053,z,8.13,-.003,z+.068,"base")
