"""Alternative lounge arrangements with a common rug and table."""
from housekit import catalog_furniture as c, catalog_living as life


def sofa(m):
    c.sofa(m,2.16,.9,.877,cushions=2,fabric="marine")
    with m.at(1.08,.304,.68):
        life.arm_throw(m,.567,"cream","cinnamon")
    for x,a,fabric in ((-.65,-11,"cream"),(.647,9,"cinnamon"),(.229,-9,"cream")):
        with m.at(x,.562,.492,a):
            c.pillow(m,.377 if x!=.229 else .296,fabric)


def chair(m):
    c.armchair(m,.927,.845,.889,"cinnamon","cream")


def table(m):
    c.coffee_table(m,.754,1.053,"walnut","marble")
    with m.at(.052,-.149,.4,9):
        c.books(m,3,False)
    with m.at(-.08,.225,.4):
        life.vase(m,.536,"peacock")
    with m.at(-.195,-.304,.4):
        life.candle(m,pot="coral")


ITEMS = {"plant": ("plant", {"h":1.297,"pot":"marble"}),
         "sofa": ("sofa", {}), "chair": ("chair", {}),
         "rug": ("rug", {"w":3.13,"d":2.781,"field":"cream","border":"marine"}),
         "table": ("table", {})}
plant = c.plant
rug = c.rug
FOOT = {"plant":(-.213,-.213,.213,.213),
        "sofa":(-1.08,0,1.08,.9), "chair":(-.464,0,.464,.845), "table":(-.377,-.526,.377,.526)}
