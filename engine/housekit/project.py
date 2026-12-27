"""Project code is trusted. Only explicit public fields leave this loader."""
import json
import re
import runpy
import tomllib
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, Point

from .furnish import choices, furnish
from .materials import Materials, unique


def identifier(value):
    if not re.fullmatch("[a-z][a-z0-9_]*", value) or value in {"constructor", "prototype", "options"}:
        raise ValueError(f"Invalid ID {value}")
    return value


def index(rows):
    return unique((identifier(r["id"]), r) for r in rows)


class Project:
    def __init__(self, path):
        self.root = Path(path).resolve()
        self.build = self.root/"build"
        cfg = tomllib.loads((self.root/"project.toml").read_text())
        self.materials = Materials(self.root)
        self.quality = cfg.get("bake", {})
        solar = np.array(cfg["sun"], float)
        if solar.shape != (3,) or not np.isfinite(solar).all() or solar[2] <= 0:
            raise ValueError("Expected a direction above the horizon")
        self.sun = solar/np.linalg.norm(solar)
        self.data = json.loads((self.root/"furniture.json").read_text(), object_pairs_hook=unique)
        self.items = {}
        for file in sorted((self.root/"furniture").glob("*.py")):
            mod = runpy.run_path(str(file))
            for key, (fn, kw) in mod.get("ITEMS", {}).items():
                if key in self.items:
                    raise ValueError(f"Duplicate item {key}")
                self.items[key] = mod[fn], kw, mod.get("FOOT", {}).get(key)

        self.states = {}
        self.scans = {}
        levels = []
        for key, floor in index(cfg["floors"]).items():
            factory = runpy.run_path(str(self.root/"floors"/(key+".py")))["build"]
            variants = []
            index(self.data.get(key, []))
            for state, label in floor["states"].items():
                uid = key+"-"+identifier(state)
                self.states[uid] = key, state, factory
                variants.append(dict(id=state, label=label, key=uid))
            if not variants:
                raise ValueError("Empty floor")
            level = dict(id=key, label=floor["label"], elevation=floor["elevation"], states=variants)
            if "scan" in floor:
                if cfg.get("private") is not True:
                    raise ValueError("Scans require a private project")
                self.scans[key] = self.root/"inputs"/(identifier(floor["scan"])+".glb")
                level["scan"] = key+".glb"
            levels.append(level)
        if not levels:
            raise ValueError("A project needs at least one floor")
        declared = index(self.data.get("options", []))
        for group, g in declared.items():
            if g["default"] not in index(g["choices"]):
                raise ValueError(f"Missing default for {group}")
            for state in g["states"]:
                if g["floor"]+"-"+state not in self.states:
                    raise ValueError(f"Unknown state in {group}")
        for level in levels:
            for placement in self.data.get(level["id"], []):
                opt = placement.get("option")
                if opt:
                    group = declared.get(opt["group"])
                    if (not group or group["floor"] != level["id"] or
                            group.get("kind") == "material" or opt["choice"] not in index(group["choices"])):
                        raise ValueError(f"Invalid placement option for {placement['id']}")
        eyes = cfg.get("eyes", [1.6])
        if not eyes or not all(.4 <= h <= 2.4 for h in eyes):
            raise ValueError("Invalid eye heights")
        if cfg.get("figures", False) and len(set(eyes)) < 2:
            raise ValueError("Supply two eye levels for scale figures")
        self.manifest = dict(schema=1, id=identifier(cfg["id"]), title=cfg["title"],
                             floors=levels, sun=self.sun.tolist(), eyes=eyes,
                             figures=cfg.get("figures", False), dog=False,
                             units=cfg.get("units", "m"), mode=cfg.get("mode", "3d"))
        if self.manifest["mode"] not in ("3d", "plan", "walk") or self.manifest["units"] not in ("m","ft"):
            raise ValueError("Invalid default view or units")

    def model(self, uid, picks=None, *, export=False):
        floor, state, make = self.states[uid]
        groups = {g["id"]: g for g in self.data.get("options", [])
                  if floor == g["floor"] and state in g["states"]}
        for key, value in (picks or {}).items():
            if key not in groups or value not in index(groups[key]["choices"]):
                raise ValueError(f"Unknown pick {key}={value}")
        with choices(groups, picks, export):
            F = make(state)
            furnish(F, floor, state, self.items, self.data)
        F.sun = True
        validate(F, self.materials)
        return F


def validate(F, materials):
    outer = Polygon(F.outline)
    if not outer.is_valid or len({r.id for r in F.rooms}) != len(F.rooms):
        raise ValueError("Invalid outline or duplicate room")
    for i, room in enumerate(F.rooms):
        if not room.poly.is_valid or not outer.covers(room.poly) or room.h <= 0:
            raise ValueError(f"Invalid room {room.id}")
        if any(room.poly.intersection(r.poly).area > 1e-6 for r in F.rooms[:i]):
            raise ValueError(f"Overlapping room {room.id}")
    for a in F.m.faces + F.m.meshes:
        if "finish" in a and a["finish"] not in F.options:
            raise ValueError("Inactive finish on geometry")
        for mat in [a["mat"], *a.get("swap", (None, {}))[1].values()]:
            if mat not in materials.M:
                raise ValueError(f"Unknown material {mat}")
        if not np.isfinite(a["pos"]).all() or not np.allclose(np.linalg.norm(a["n"],axis=-1), 1, atol=.005):
            raise ValueError("Invalid vertices or normals")
    if len(F.eye) != 3 or not any(Polygon(ring, holes).covers(Point(*F.eye[:2])) for ring,*holes in F.walk()):
        raise ValueError("Walk start obstructed")
