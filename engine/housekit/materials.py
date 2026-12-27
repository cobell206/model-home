"""Private palettes and original, periodic procedural maps."""
import json
import numpy as np
from PIL import Image

PERIOD = {"boards": (2.4, 1.2), "tile": (1.2, 1.2), "cloth": (.32, .32)}
BASE = {
    "paint": "#f5f0e7", "ceiling": "#fffdf8", "base": "#fffaf2",
    "floor": "#d2ac83", "reveal": "#ece6df", "frame": "#434740",
    "door": "#c99568", "cap": "#504b44", "capnew": "#836248",
    "plinth": "#716c60", "ext": "#dad2c5", "glass": "#c8e6ea",
    "glow": "#fff4e2", "metal": "#8c8374", "mirror": "#e5e7e4",
}


def unique(pairs):
    result = {}
    for key, val in pairs:
        if key in result:
            raise ValueError(f"Duplicate key {key}")
        result[key] = val
    return result


class Materials:
    PERIOD = PERIOD

    def __init__(self, root):
        self.M = {k: ["", tint, .23, int(k == "metal")] for k, tint in BASE.items()}
        for file in sorted((root/"mats").glob("*.json")):
            for k, row in json.loads(file.read_text(), object_pairs_hook=unique).items():
                tex, tint, gloss, metal = row
                if k in self.M or (tex and tex not in PERIOD) or not 0 <= gloss <= 1 or metal not in (0,1):
                    raise ValueError(f"Invalid or duplicate material {k}")
                self.hexrgb(tint)
                self.M[k] = row

    @staticmethod
    def hexrgb(tint):
        if len(tint) != 7 or tint[0] != "#":
            raise ValueError(tint)
        return np.array(list(bytes.fromhex(tint[1:])))

    def albedo(self, name):
        return (self.hexrgb(self.M[name][1])/255)**2.2

    def generate(self, data, sun):
        def save(name, pixels):
            arr = np.clip(np.rint(pixels), 0, 255).astype("uint8")
            Image.fromarray(arr).save(data/(name+".webp"), lossless=True)
        v, u = (np.indices((128,256))+.5)/128
        z = np.cos(np.pi*v)
        a = (1-u)*np.pi
        x, y = np.sin(np.pi*v)*np.cos(a), np.sin(np.pi*v)*np.sin(a)
        align = np.clip(x*sun[0]+y*sun[1]+z*sun[2], 0, 1)
        sky = np.array([.54,.67,.86]) + (1-z[...,None])**2*.42 + align[...,None]**18*[1.3,1.1,.86]
        sky = np.where(z[...,None] < 0, np.array([.30,.32,.26]), sky)
        save("daylight", np.log2(1+16*sky)*255/8)
        registry = {}
        y, x = (np.indices((512,512))+.5)/512
        rng = np.random.default_rng(19)
        for name in sorted({row[0] for row in self.M.values()}-{""}):
            if name == "boards":
                row = (8*y).astype(int)
                seam = (8*y%1 < .013) | ((x+row*.37)%1 < .002)
                grain = np.sin(2*np.pi*(y*94+.55*np.sin(2*np.pi*x+row)+.5*np.sin(y*12*np.pi)))
                h = .2*grain-2*seam
                value = 234 + rng.uniform(-10,11,8)[row] + 5*grain - seam*51
            elif name == "tile":
                seam = (4*x%1 < .015) | (4*y%1 < .015)
                h = -1.5*seam
                value = 242 - 58*seam
            else:
                h = np.sin(2*np.pi*128*x)*np.cos(2*np.pi*128*y)
                value = 236 + 11*h
            gray = value + rng.normal(0, 3, x.shape)
            save("tex-"+name, np.repeat(gray[...,None], 3, axis=2))
            normal = [128+20*(np.roll(h,1,i)-np.roll(h,-1,i)) for i in (1,0)]
            save("tex-"+name+"-n", np.stack([*normal, np.full_like(h, 174)], -1))
            registry[name] = dict(n=True, scale=.6)
        (data/"textures.json").write_text(json.dumps(registry))
