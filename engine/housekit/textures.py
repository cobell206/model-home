"""Seeded periodic albedo and heights. All lengths in metres."""
import numpy as np
from scipy.ndimage import map_coordinates

PERIOD = {
    "boards": (2.8, 1.44), "veneer": (1.2, 1.2), "tile": (1.2, 1.2),
    "brickwork": (.96, .6), "cloth": (.32, .32), "silk": (.48, .48),
    "mineral": (1.6, 1.6), "lime": (1., 1.), "brush": (.54, .54),
    "lap": (2.4, 1.2), "garden": (1., 1.)
}


def surface(name):
    rng = np.random.default_rng(101 + list(PERIOD).index(name))
    size = 512 if name in ("veneer", "boards", "mineral", "brickwork") else 256
    y, x = (np.indices((size, size))+.5)/size
    tau = 2*np.pi

    def field(nx, ny=None):
        ny = ny or nx
        return map_coordinates(rng.standard_normal((ny, nx)), [ny*y, nx*x],
                               order=1, mode="grid-wrap")

    grit = rng.standard_normal(x.shape)
    cloud = field(5)+.5*field(14)+.22*field(35)+.1*field(70)
    if name in ("boards", "veneer"):
        u, v = (x, y) if name == "boards" else (y, x)
        row = (8*v).astype(int)
        plank = name == "boards"
        phase = v*63 + .66*np.sin(tau*u+row*plank) + .43*cloud + .35*field(4, 38)
        grain = np.cos(tau*phase) + .36*np.cos(2*tau*phase)
        seams = ((8*v % 1 < .018) | ((u+row*.37) % 1 < .003)) & plank
        h = .16*grain-1.6*seams
        a = 235 + rng.uniform(-9,10,8)[row]*plank + 6*grain + 5*cloud - seams*65 + 3*grit
    elif name in ("brickwork", "tile"):
        brick = name == "brickwork"
        ny = 8 if brick else 4
        row = (ny*y).astype(int)
        u, v = 4*x+.5*(row % 2)*brick, ny*y
        edge = np.minimum(np.minimum(u % 1, 1-u % 1)*(.24 if brick else .3),
                          np.minimum(v % 1, 1-v % 1)*(.075 if brick else .3))
        seam = edge < .00155
        h = -1.9*np.exp(-edge/.0027)+.09*cloud
        a = 239 + rng.uniform(-13,12,(ny,4))[row,u.astype(int)%4] + cloud*4 + 1.8*grit
        a = np.where(seam, 167 if brick else 181, a)
    elif name in ("cloth", "silk"):
        thread = np.sin(tau*96*x)*np.cos(tau*96*y)
        h = .75*thread+.22*grit
        a = 235 + 12*thread + 7*grit + (4*cloud if name=="cloth" else 7*field(8,128))
    elif name == "mineral":
        veins = np.exp(-abs(np.sin(tau*(x+2*y)+.92*cloud))/.09)
        a = 245 + 3.4*cloud - 26*veins + 3*grit
        h = .034*grit
    elif name == "lap":
        course = 8*y % 1
        a = 237 - 68*np.exp(-course*15) + 2*grit
        h = course*1.8
    elif name == "brush":
        a = 231 + 8*field(3,215) + 4*grit + 8*np.sin(tau*x)
        h = .09*grit
    else:
        rough = name == "garden"
        a = 239 + (12 if rough else 2.7)*cloud + (12 if rough else 3)*grit
        h = (.49 if rough else .1)*grit
    slopes = [np.rint(5*(np.roll(h,1,i)-np.roll(h,-1,i)))*4 + 128 for i in (1,0)]
    return np.repeat(np.round(a[...,None]/2)*2, 3, axis=2), np.stack([*slopes, np.full_like(h,174)], -1)
