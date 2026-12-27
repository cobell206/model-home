"""Private palettes and original, periodic procedural maps."""
import json
import numpy as np
from PIL import Image

from .textures import PERIOD, surface

# Projects can supply their own rows for catalogue finish names.
FINISHES = {
    "china": ["", "#fffaf1", .58, 0],
    "graphite": ["brush", "#323237", .53, 1],
    "screen": ["", "#19222b", .86, 0],
    "shadow": ["", "#222020", .12, 0],
    "smoke": ["", "#40515a", .74, 1],
    "inox": ["brush", "#bdbdb9", .52, 1],
    "alloy": ["brush", "#e3e3da", .8, 1],
    "gilt": ["brush", "#d6aa6b", .66, 1],
    "smoked": ["veneer", "#82553c", .31, 0],
    "ashwood": ["veneer", "#dbb78a", .28, 0],
    "marble": ["mineral", "#fff9ef", .51, 0],
    "canvas": ["cloth", "#f6eddf", .09, 0],
    "indigo": ["silk", "#364e60", .13, 0],
    "cinnamon": ["silk", "#b86143", .15, 0],
    "celadon": ["lime", "#6e9788", .45, 0],
    "ochre": ["lime", "#dfa543", .22, 0],
    "olive": ["lime", "#63834c", .17, 0],
    "pine": ["lime", "#305947", .18, 0],
    "oat": ["lime", "#ecdfc7", .21, 0],
    "pooltile": ["brickwork", "#80afa7", .52, 0],
}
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

        for key, row in FINISHES.items():
            self.M.setdefault(key, row.copy())
        for key, texture in (("ext","lap"), ("paint","lime"), ("door","veneer")):
            self.M[key][0] = texture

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
        for name in sorted({row[0] for row in self.M.values()}-{""}):
            color, normal = surface(name)
            save("tex-"+name, color)
            save("tex-"+name+"-n", normal)
            registry[name] = dict(n=True, scale=.6)
        (data/"textures.json").write_text(json.dumps(registry))
