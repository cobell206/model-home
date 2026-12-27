"""Remove the entire cross wall between the kitchen and dining room."""
from math import sin, cos, pi
from shapely.geometry import box
from housekit import Floor, Room, Opening, finish

from housekit import catalog_living as life, catalog_garden as plants
from housekit import catalog_furniture as c, catalog_bath as bath, catalog_kitchen as k, option

H = 2.68


def build(state):
    proposed = state == "remodel"
    rooms = [
        Room("powder","Powder",[(-1.74,4.79),(.06,4.79),(.06,6.2),(-1.74,6.2)],
             2.47, floor="slate",label=(-.758,5.39)),
        Room("living", "Living", [(.2,.2),(3.85,.2),(3.85,6.2),(.2,6.2)], H,
             floor="oak", ceil=("ceiling", box(.2,1.25,1.2,4.65)), label=(2.4,2.7)),
        Room("kitchen", "Kitchen + dining" if proposed else "Kitchen",
             list(box(3.99,.2 if proposed else 2.88,9.4,6.2).exterior.coords)[:-1],
             H, floor="oak", label=(6.2,3.8)),
    ]
    entry = Opening("x", (1.52,2.52), .1, 0, 2.18)
    powder = Opening("y",(4.955,5.805),.13,0,2.124)
    openings = [
        powder,
        entry, Opening("y",(.7,2.4),3.92,0,2.34,"cased",floor="oak"),
        Opening("x",(5.55,8.05),.1,.68,2.36,"window",mull=2),
        Opening("x",(6.913,8.548),6.3,1.068,2.34,"window"),
        Opening("x",(1.4,3.45),6.3,1.05,2.36,"window")]
    if not proposed:
        rooms.append(Room("dining","Dining",[(3.99,.2),(9.4,.2),(9.4,2.74),(3.99,2.74)],
                          H, floor="oak", label=(6.45,1.5)))
        passage = Opening("x",(4.32,5.32),2.81,0,2.18,floor="oak")
        openings.append(passage)
    F = Floor([(0,0),(9.6,0),(9.6,6.4),(-1.94,6.4),(-1.94,4.59),(0,4.59)], rooms, openings)
    F.leaf(entry,"lo",1,0,style=c.door)
    F.leaf(powder,"lo",-1,0,style=c.door)
    if not proposed:
        F.leaf(passage,"lo",1,0,style=c.door)
    garden(F)
    c.dining(F,6.722,1.333,.565,"smoked","linen",45,centre=False,stagger=.073)
    F.put(life.runner,6.722,.788,0,1.09,.209,"linen",z=.76)
    F.put(life.vase,6.722,1.333,0,.664,"ink",z=.766)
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
    c.pendant(F,6.722,1.333,H,1.829,.274)
    # A 1.44 m board repeat has eight rows. Bring each oak plank to 24 cm.
    for face in m.faces:
        if face["mat"]=="oak":
            face["uv"] *= .75
    F.eye = [4.53,2.36,36] if proposed else [3.16,1.01,-15]
    return F


def lounge(F):
    F.put(c.bench,3.181,.211,0,1.037,.361,"smoked","linen",foot=(-.52,0,.52,.36))
    F.put(life.boot_tray,3.181,.238,0,z=.146)
    F.put(life.garment,2.851,.201,0,.805,"indigo",z=1.69)
    F.put(life.garment,3.222,.201,0,.684,"rust",z=1.624)
    F.put(life.tote,3.563,.201,0,"linen",z=1.69)
    F.put(life.umbrella_stand,3.477,.741,0,foot=(-.107,-.107,.107,.107))
    F.put(life.landing_shelf,3.429,.202,0,.53,z=.791)
    F.put(c.rug,2.025,.28,0,1.219,.842,"wool","rust")
    F.put(c.curtains,2.424,6.197,180,2.05,2.465,1.445,"wool")
    with finish(F.m,"upholstery"):
        F.put(c.sofa,2.754,6.08,180,1.941,.894,.91,cushions=2,fabric="rust",
              foot=(-.97,0,.97,.9))
    for x,angle,mat in [(2.259,10,"wool"),(3.28,-10,"linen")]:
        F.put(c.pillow,x,5.517,180+angle,.393,mat,z=.493)
    F.put(c.pillow,2.666,5.472,172,.272,"ink",z=.493)
    F.put(c.blind,2.424,6.199,180,1.686,.284,"wool",z=2.372)
    F.put(c.rug,2.319,2.72,0,2.036,2.419,"wool","ink")
    F.put(c.coffee_table,2.357,4.442,0,.914,.524,"smoked","ashwood",
          z=.012,foot=(-.457,-.262,.457,.262))
    F.put(c.books,2.202,4.447,6,2,False,z=.412)
    F.put(c.bowl,2.657,4.486,0,.122,"ink",False,z=.412)
    F.put(c.armchair,1.83,2.886,-17,.732,.739,.834,"linen","wool",
          z=.012,foot=(-.366,0,.366,.739))
    F.put(life.arm_throw,1.7835,5.747,180,.545,"wool","ink",z=.68)
    F.put(life.candle,2.458,4.371,0,z=.412)
    F.put(life.basket,3.085,3.155,0,.391,"ashwood","linen",z=.012,foot=(-.26,-.19,.26,.19))
    F.put(life.reading_light,1.452,3.901,-178,metal="brass",z=.012,foot=(-.144,-.144,.144,.144))
    F.lights.append((1.464,3.567,1.324,.238,1.23,.103))
    hearth(F)
    F.put(c.side_table,1.492,5.831,0,.418,.56,foot=(-.21,-.21,.21,.21))
    F.put(c.lamp,1.492,5.831,0,.551,"ink",z=.56)
    F.lights.append((1.492,5.831,.966,.18,.33,.093))
    F.put(c.plant,.657,5.953,0,.93,"smoked",foot=(-.19,-.19,.19,.19))
    F.put(c.crown,2.021,.2,0,3.65)
    F.put(c.crown,2.021,6.2,180,3.65)
    F.put(c.crown,3.85,3.2,90,6.)


def hearth(F):
    """Veined stone chimney breast, recessed firebox and adjacent bookcase."""
    m = F.m
    F.block(0,0,0,3.373,3.692,3.85,5.151)
    with m.at(3.844,4.423,0,90):
        m.box(-.709,0,0,.709,.193,H-.073,"stone")
        m.box(-.69,.193,.186,.69,.345,.923,"shadow")
        for x in (-.628,.628):
            m.box(x-.081,.19,.165,x+.081,.383,1.017,"stone")
        m.box(-.709,.193,.916,.709,.383,1.017,"stone")
        c.slab(m,1.454,.468,.166,"stone")
        with m.at(0,.167,1.017):
            c.slab(m,1.476,.251,.061,"smoked")
        for z in (.169,.898):
            m.box(-.545,.341,z,.545,.366,z+.017,"brass")
        for x in (-.528,.528):
            m.box(x-.009,.341,.185,x+.009,.366,.9,"brass")
        for i in range(17):
            # Lean each flame independently, with a pale luminous centre.
            x = (i-8)*.056
            h = .104+.113*(.5+.5*sin(3.7*i))+.092*(1-abs(i-8)/8)
            for r,y,scale,mat in [(.042,.354,1,"honey"),(.022,.376,.6,"glow")]:
                rings = []
                for a,t in ((.72,0),(1,.19),(.54,.52),(.12,.92),(.04,1)):
                    xc = x+.027*t*sin(i*4+t*6)
                    rings.append([(xc+r*a*cos(j*pi/4),y+r*.34*a*sin(j*pi/4),
                                   .319+h*scale*t) for j in range(8)])
                m.loft(rings,mat)
        for i in range(3):
            with m.at(-.408,.36,.236+i*.052,(-1)**i*2):
                m.cyl((0,0,0),.036,.819,"smoked" if i==1 else "graphite","x",10)
        m.box(-.517,.41,.192,.517,.415,.895,"glass","glass",split=False)
        with m.at(0,.194,1.264):
            c.art(m,1.031,.968,"cinnamon","pine",phase=4.9)
    F.block(0,0,0,3.5,2.58,3.85,3.681)
    with m.at(3.844,3.132,0,90):
        k.cabinet(m,1.081,.329,.647,"smoked","brass")
        m.box(-.54,.001,.647,.54,.026,2.577,"ink")
        for x in (-.529,.529):
            m.box(x-.012,.026,.647,x+.012,.3,2.577,"smoked")
        for z in (.647,1.122,1.579,2.041,2.54):
            m.box(-.517,.026,z,.517,.308,z+.036,"smoked")
        for i,z in enumerate((.683,1.158,1.615,2.077)):
            with m.at(-.489 if i%2 else -.074,.067,z):
                c.books(m,13 if i%2 else 14)
            if i in (0,1):
                with m.at(.099 if i else -.426,.074,z):
                    life.speaker(m,.142)
            else:
                with m.at(.037 if i%2 else -.493,.074,z):
                    c.books(m,4)
            with m.at(.339 if i%2 else -.214,.164,z):
                if i==0:
                    c.plant(m,.286,"oat")
                elif i==1:
                    c.bowl(m,.134,"ashwood",False)
                else:
                    m.lathe([(.086,0),(.102,.104),(.053,.182),(.049,.239),
                             (.056,.253),(.042,.253),(.034,.206)],(0,0,0),"oat")
    k.task_strip(F,3.615,3.132,90,.942,2.54,.126)
    F.lights.append((3.382,4.426,.473,.085,.38,.19))


def kitchen(F,proposed):
    m = F.m
    wood = "ink" if proposed else "smoked"
    upper = "oat" if proposed else "ashwood"
    # Cooking wall, with a continuous slab up to the plaster canopy.
    F.block(0,0,0,4.01,5.5,9.39,6.2)
    F.put(k.pro_range,5.29,6.194,180,trim="brass")
    F.put(k.plaster_hood,5.29,6.165,180,h=.954,metal="brass",z=1.724)
    F.put(k.pot_filler,5.16,6.165,180,metal="brass",z=1.282)
    m.box(4.015,6.165,.92,6.826,6.199,2.67,"stone")
    m.box(6.826,6.165,.92,8.688,6.199,.996,"stone")
    with finish(F.m,"bases"):
        for a,b in [(4.017,4.676),(5.904,6.567)]:
            F.put(k.cabinet,(a+b)/2,6.195,180,b-a,.634,.867,wood,"brass",drawers=3)
    for a,b in [(4.012,4.677),(5.903,7.172),(8.255,9.382)]:
        F.put(k.counter,(a+b)/2,6.195,180,b-a,.678,.054,"stone",z=.867)
    for a,b in [(4.018,4.602),(5.979,6.821)]:
        F.put(k.cabinet,(a+b)/2,6.164,180,b-a,.365,1.05,upper,"brass",
              upper=True,crown=True,z=1.51)
        k.task_strip(F,(a+b)/2,5.88,180,b-a-.032,z=1.514)
    F.lights.append((5.29,5.691,1.68,.428,1.44,.143))
    for x in (4.566,6.675):
        m.box(x-.044,6.153,1.106,x+.044,6.166,1.194,"oat")
        for dx in (-.018,.018):
            m.cyl((x+dx,6.15,1.15),.014,.004,"metal","y",12)
    F.put(k.preparation,6.292,6.101,180,z=.921)
    F.put(k.espresso,4.333,6.092,180,"celadon",z=.921)
    F.put(k.cup,4.592,5.779,160,z=.921)
    F.put(k.cup,4.588,5.948,180,"oat",z=.921)
    F.put(life.bottle,6.016,6.04,0,.29,z=.921)
    F.put(life.salt_cellar,6.026,5.869,0,z=.921)
    F.put(c.books,6.74,6.126,180,5,z=.921)
    F.put(bath.towel,5.528,5.419,180,.356,.421,.016,"linen",z=.688)
    F.put(life.dish_rack,6.956,6.043,180,z=.921)
    with finish(F.m,"bases"):
        F.put(k.panel_dishwasher,6.87,6.195,180,wood=wood,metal="brass")
        F.put(k.cabinet,7.714,6.195,180,1.078,.634,.867,wood,"brass",basin=True)
    F.put(k.workstation,7.714,6.195,180,stone="stone",metal="brass")
    F.put(k.glazed_cooler,8.488,6.195,180,.462,h=.867,rows=4,metal="brass")
    m.cyl((7.296,6.098,.921),.037,.126,"pine",bev=.014)
    m.cyl((7.296,6.098,1.047),.013,.041,"brass")
    m.cyl((7.292,6.098,1.088),.006,.062,"brass","x",10)
    F.put(c.plant,8.244,6.189,0,.287,"china",z=1.068)
    F.put(c.blind,7.73,6.173,180,1.747,.328,"wool",z=2.434)
    # Flush right-hand bank, deep enough for the two independent columns.
    F.block(0,0,0,8.67,2.981,9.4,5.5)
    F.put(k.glazed_cooler,9.394,3.257,90,.49,.665,wood=upper,metal="brass")
    for y,side in [(3.812,1),(4.426,-1)]:
        F.put(k.panel_cold,9.394,y,90,wood=upper,metal="brass",side=side)
    F.put(k.steam_tower,9.394,5.113,90,.75,wood=upper,metal="brass")
    for y in (2.988,5.488):
        m.box(8.711,y,0,9.394,y+.022,2.56,upper)
    m.box(8.698,2.98,2.55,9.396,5.515,2.645,upper)
    if proposed:
        with option(F,"layout","island") as active:
            if active:
                for x in (5.42,6.34,7.26):
                    c.pendant(F,x,3.854,H,2.056,.183,"brass",.417)
                    m.lathe([(.0,0),(.059,.009),(.103,.046),(.12,.107),(.118,.132)],
                            (x,3.854,1.927),"glow",seg=28,layer="top")
                    m.lathe([(.171,0),(.186,0),(.186,.016),(.171,.016),(.171,0)],
                            (x,3.854,2.048),"brass",layer="top")
                    m.cyl((x,3.854,2.244),.018,.156,"brass",layer="top",bev=.003)
                F.put(c.art,4.001,4.192,-90,1.114,.892,"cinnamon","pine",z=1.031)
        with option(F,"layout","galley") as active:
            if active:
                F.put(life.cutting_board,6.389,5.587,6,z=.921)
                F.put(c.art,4.001,4.192,-90,1.19,.871,"celadon","pine",z=1.492)
    else:
        F.put(life.cutting_board,6.389,5.587,6,z=.921)
        F.put(k.island,7.171,2.884,0,2.178,.647,"smoked","brass","stone",
              foot=(-1.089,0,1.089,.648))
        F.put(k.toaster,7.857,3.013,0,z=.923)
    F.put(c.curtains,6.8,.202,0,2.5,2.485)
    F.put(c.art,9.396,1.409,90,1.262,.919,"celadon","smoked",phase=4.82,z=1.019)
    F.put(c.plant,8.998,2.358,0,1.37,"oat",foot=(-.19,-.19,.19,.19))


def powder_room(F):
    F.put(c.art,-1.739,5.454,-90,.62,.775,"celadon","pine",phase=5.1,z=1.148)
    F.put(bath.toilet,-1.718,5.492,-90,foot=(-.215,0,.215,.718))
    F.put(bath.vanity,-.552,6.194,180,.819,.425,"ink",foot=(-.41,0,.41,.425))
    F.put(life.bottle,-.89,6.053,0,.176,"pine","brass",True,z=.881)
    F.put(c.rug,-.544,5.283,0,.832,.374,"wool","linen")
    F.put(bath.mirror,-.552,6.19,180,.576,.833,z=1.096)
    F.put(bath.towel_bar,-1.319,6.192,180,.387,.357,"linen",z=1.306)
    c.sconce(F,-.552,6.19,180,1.974)
    F.light(-.91,5.445,2.47,.81)
    F.m.box(-2.024,4.49,2.793,.01,6.49,2.908,"roofing","cover",split=False)


def garden(F):
    m = F.m
    # Keep the lawn mesh out from under paving, including its grass blades.
    for a,b,u,v in [(-5.35,-4.6,-4.27,7.28),(-4.27,4.396,-1.94,7.28),
                    (-1.94,4.396,0,4.59),
                    (-.296,-4.6,1.17,-3.141),(-.296,-1.838,1.17,-1.23),
                    (-.296,-1.23,.85,0),(-.296,0,0,4.396),(2.947,-4.6,10.55,-1.23),
                    (3.29,-1.23,10.55,0),(9.6,0,10.55,7.28),(-1.94,6.4,9.6,7.28)]:
        m.box(a,b,-.32,u,v,-.16,"grass",flat=.84)
    driveway(F)
    patio(F)
    F.put(c.rug,2.038,-.766,0,1.053,.694,"smoked","wool")
    F.put(life.mailbox,1.251,-.002,180,"ink","brass",z=1.159)
    m.box(.85,-1.23,-.159,3.29,0,0,"cedar")
    F.exterior_walk.append(box(.85,-1.23,3.29,0))
    m.box(.68,-1.4,2.44,3.46,0,2.57,"ink","top")
    for x in (1,3.14):
        m.box(x-.065,-1.15,0,x+.065,-1.02,2.44,"stone")
    planting(F)
    # Picket screen.
    for i in range(45):
        x = -4.97+i*.342
        m.box(x,7.128,-.16,x+.315,7.169,1.197,"cedar")
    for i in range(12):
        x = -4.998+i*1.389
        m.box(x,7.04,-.16,x+.087,7.18,1.266,"smoked")
        m.box(x-.01,7.032,1.266,x+.097,7.189,1.299,"ink")
    # Cedar soffit.
    for j in range(21):
        x = .709+j*.131
        m.box(x,-1.371,2.418,x+.124,-.013,2.441,"cedar","top")
    for x in (1.,3.14):
        m.box(x-.112,-1.197,0,x+.112,-.997,.366,"stone")
        m.box(x-.122,-1.207,.366,x+.122,-.987,.417,"ink")
        m.box(x-.124,-1.207,2.281,x+.124,-.987,2.452,"base")
    c.sconce(F,2.846,-.006,180,1.478,"ink")
    for x in (.288,9.283):
        m.cyl((x,-.061,-.144),.039,2.949,"ink",seg=12)
    m.box(-.067,-.127,2.683,9.666,-.012,2.785,"ink","top")
    for x in (5.479,8.052):
        m.box(x,-.042,.61,x+.068,-.002,2.424,"base")
    for z in (.612,2.36):
        m.box(5.47,-.053,z,8.13,-.003,z+.068,"base")


def planting(F):
    """Step down from shrub borders to perennials along the walk."""
    m = F.m
    with m.at(z=-.16):
        for bounds in [(-5.32,-4.56,-4.316,4.4),(-.25,-4.56,1.15,-3.194),
                       (-.25,-1.785,.83,-.02),(9.81,.15,10.53,6.55),
                       (-5.32,6.55,10.53,7.04)]:
            plants.mulch_bed(m,list(box(*bounds).exterior.coords))
        plants.mulch_bed(m,[(3.32,-.03),(9.78,-.03),(9.78,-2.78),(9.6,-3.19),
                            (9.25,-3.47),(8.81,-3.57),(8.32,-3.5),(7.97,-3.26),
                            (7.65,-2.82),(7.38,-2.28),(6.99,-1.94),(6.43,-1.8),
                            (5.72,-1.82),(4.69,-2.06),(4.11,-2.11),(3.62,-1.98),
                            (3.32,-1.68)])
    # Keep each seed tied to a planting position so edits elsewhere leave it intact.
    def grow(fn,x,y,size,**kw):
        seed = round(100*x)*10000+round(100*y)+6000000
        F.put(fn,x,y,seed%360,size,seed=seed,z=-.125,**kw)
    F.put(plants.hedge,-5.23,6.8,0,15.68,.69,.37,seed=14,z=-.125)
    F.put(plants.hedge,10.17,.24,90,6.21,.74,.49,seed=48,z=-.125)
    grow(plants.serviceberry,8.76,-2.51,3.48)
    for x,y,h in [(3.98,-.74,1.07),(5.95,-.68,.94),(7.81,-.68,1.06),
                  (-4.86,-2.77,.88),(-4.85,1.74,.92)]:
        grow(plants.hydrangea,x,y,h,bloom="blush" if x==5.95 or y>0 else "porcelain")
    for x,y,r in [(4.86,-.72,.36),(6.96,-.67,.37),(8.88,-.71,.41),(.28,-.73,.38),
                  (.16,-3.76,.35),(-4.81,-4.02,.37),(-4.83,-1.32,.39),
                  (-4.79,.23,.33),(-4.86,3.32,.38)]:
        grow(plants.boxwood,x,y,r)
    for x,y,h in [(3.81,-1.53,.73),(5.38,-.78,.54),(7.43,-1.61,.71),
                  (9.31,-1.36,.84),(.62,-3.94,.59),(-4.86,-3.45,.63),
                  (-4.85,-1.98,.83),(-4.91,-.58,.78),(-4.81,1.02,.71),
                  (-4.85,2.62,.91),(-4.83,4.02,.68)]:
        grow(plants.fountain_grass,x,y,h)
    for x,y,r in [(.29,-1.36,.29),(.59,-.27,.19),(.73,-3.49,.26),
                  (4.39,-1.64,.31),(5.38,-1.44,.28),(6.48,-1.33,.3),
                  (7.99,-1.91,.32),(8.3,-2.58,.33),(8.86,-2.99,.28),
                  (9.26,-2.54,.32),(-4.61,-2.19,.21),(-4.68,.66,.23)]:
        grow(plants.hosta,x,y,r)
    for x,y,h in [(.61,-1.37,.47),(.26,-4.23,.43),(4.8,-1.51,.56),
                  (5.89,-1.47,.48),(6.86,-1.43,.53),(7.91,-2.54,.59),
                  (8.42,-3.07,.45),(-4.65,-1.76,.43),(-4.63,2.18,.49)]:
        grow(plants.salvia,x,y,h)


def driveway(F):
    from housekit import catalog_vehicles as vehicles

    m = F.m
    # Recessed joint bed below the broomed panels, walk and public sidewalk.
    def paving(x0,y0,x1,y1,nx,ny):
        m.box(x0,y0,-.18,x1,y1,-.014,"shadow",skip="d")
        w,d = (x1-x0)/nx,(y1-y0)/ny
        for i in range(nx):
            for j in range(ny):
                x,y = x0+i*w,y0+j*d
                m.box(x+.006,y+.006,-.015,x+w-.006,y+d-.006,0,"concrete",skip="d")
        F.exterior_walk.append(box(x0,y0,x1,y1))
    paving(-4.27,-4.6,-.296,4.396,2,5)
    paving(-5.35,-5.97,10.55,-4.6,11,1)
    paving(1.17,-4.6,2.947,-1.23,1,5)
    paving(-.296,-3.141,1.17,-1.838,2,1)
    # A flat timber-lined carport tucked under the eave beside the stair.
    m.box(-4.317,-.94,2.46,-.085,4.449,2.625,"roofing","top")
    m.box(-4.29,-.916,2.432,-.11,4.437,2.46,"ashwood","top")
    for i in range(17):
        x = -4.243+i*.251
        m.box(x,-.916,2.624,x+.021,4.426,2.649,"roofing","top")
    for x in (-4.121,-.432):
        for y in (-.711,4.208):
            m.box(x-.071,y-.071,0,x+.071,y+.071,2.439,"smoked")
            m.box(x-.097,y-.097,0,x+.097,y+.097,.289,"ink")
            F.block(x,y,0,-.099,-.099,.099,.099)
        m.box(x-.085,-.92,2.274,x+.085,4.431,2.432,"smoked","top")
    for x in (-3.65,-.914):
        for y in (.01,3.526):
            m.cyl((x,y,2.419),.066,.013,"glow",layer="top")
    for j in range(18):
        x = -4.113+j*.214
        m.box(x,4.303,0,x+.143,4.356,2.427,"cedar")
    # Nose faces the sidewalk. Use the same transform for the obstacle and body.
    F.put(vehicles.offroader,-2.182,-.906,174,colour="slate",rails=True,
          foot=vehicles.FOOT["offroader"])
    # A low retaining edge around the recessed beds.
    for x,y0,y1 in [(-4.316,-4.592,4.397),(-.296,-4.592,-3.194),(-.296,-1.785,-.006)]:
        m.box(x,y0,-.16,x+.046,y1,.018,"concrete")
    m.box(-.286,-3.194,-.16,1.16,-3.143,.018,"concrete")
    m.box(-.286,-1.836,-.16,1.16,-1.785,.018,"concrete")
    for x in (.971,3.137):
        for y in (-4.22,-1.634):
            m.cyl((x,y,-.16),.044,.539,"ink",seg=12)
            m.cyl((x,y,.379),.052,.078,"glow",seg=12)
            m.cyl((x,y,.457),.061,.019,"ink",seg=12)
    for x in (1,3.14):
        F.block(x,-1.097,0,-.123,-.111,.123,.111)


def patio(F):
    """A covered sitting area behind the parking bay."""
    F.put(c.table,-2.715,3.352,0,.665,h=.638,wood="cedar",finish="stone",
          foot=(-.334,-.334,.334,.334))
    F.put(life.vase,-2.715,3.352,0,.407,"rust",z=.638)
    for x,rot in ((-3.789,-111),(-1.638,111)):
        F.put(c.chair,x,3.553,rot,.626,.614,.903,"cedar","linen",
              foot=(-.315,0,.315,.614))
        with F.m.at(x,3.553,0,rot):
            with F.m.at(0,.143,.471):
                c.pillow(F.m,.389,"rust",13)
    F.put(k.cup,-2.519,3.25,-26,"oat",z=.638)
    F.put(k.cup,-2.924,3.304,171,"ink",z=.638)
    F.put(life.bicycle,-.655,2.964,90,"rust",foot=(-.89,-.273,.89,.273))
    F.put(life.hose,-1.103,4.303,180,z=1.318)
    for x in (-3.128,-2.301):
        F.put(life.herb_box,x,4.218,180,.784,"smoked",foot=(-.392,0,.392,.211))
    for y in (2.557,3.861):
        F.put(life.lights,-4.04,y,0,3.528,z=2.307)
        for x in (-3.29,-1.82):
            F.lights.append((x,y,1.932,.392,.82,.115))
