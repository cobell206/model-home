"""Alternative lounge arrangements with a common rug and table."""
from housekit import catalog_furniture as c


def sofa(m):
    c.sofa(m,2.16,.9,.877,cushions=2,fabric="marine")
    for x,a,fabric in ((-.68,-16,"cream"),(.654,11,"cinnamon"),(.39,-14,"cream")):
        with m.at(x,.48,.492,a):
            c.pillow(m,.377 if x!=.39 else .296,fabric)


def chair(m):
    c.armchair(m,.927,.845,.889,"cinnamon","cream")


def table(m):
    c.coffee_table(m,.754,1.053,"walnut","marble")
    with m.at(.056,-.139,.4,9):
        c.books(m,3,False)
    with m.at(-.08,.225,.4):
        c.bowl(m,.116,"peacock",False)


ITEMS = {"sofa": ("sofa", {}), "chair": ("chair", {}),
         "rug": ("rug", {"w":2.816,"d":2.429,"field":"cream","border":"marine"}),
         "table": ("table", {})}
rug = c.rug
FOOT = {"sofa":(-1.08,0,1.08,.9), "chair":(-.464,0,.464,.845), "table":(-.377,-.526,.377,.526)}
