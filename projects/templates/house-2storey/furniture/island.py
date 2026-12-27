"""An island and a window-height appliance counter."""
from housekit import catalog_kitchen as k, catalog_furniture as c, catalog_living as life


def island(m):
    k.waterfall_island(m,stone="stone",wood="ink",metal="brass",stagger=.136)
    with m.at(.029,.432,.93,-12):
        life.cutting_board(m)


def run(m):
    for side in (-1,1):
        with m.at(.521*side,0):
            k.cabinet(m,1.037,.608,.877,"ink","brass",drawers=3 if side<0 else 0)
    with m.at(0,.001,.877):
        k.counter(m,2.105,.648,.036,"stone")
    with m.at(-.702,.104,.913):
        k.toaster(m)
    with m.at(.029,.038,.913):
        k.microwave(m)
    with m.at(.689,.27,.913):
        c.plant(m,.472)


ITEMS = {"island": ("island", {}), "run": ("run", {})}
FOOT = {"island": (-1.285,-.36,1.285,1.04), "run": (-1.052,0,1.052,.648)}
