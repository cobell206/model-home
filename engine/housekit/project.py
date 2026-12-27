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


def viewer_settings(cfg, levels, materials):
    """Only public controls and render parameters. Never pass through whole tables."""
    eyes = cfg.get("eyes", [1.6])
    if not eyes or not all(.4 <= h <= 2.4 for h in eyes):
        raise ValueError("Invalid eye heights")
    figures = cfg.get("figures", False)
    sizes = cfg.get("figure_heights", [70, 64])
    if type(figures) is not bool or not sizes or not all(type(n) is int and 12 <= n <= 108 for n in sizes):
        raise ValueError("Expected figures flag and standing heights in inches")
    height = cfg.get("height", {})
    units = cfg.get("units", "metric")
    units = {"m": "metric", "ft": "imperial"}.get(units, units)
    if units not in ("metric", "imperial"):
        raise ValueError("Expected metric or imperial units")
    start = height.get("default", 72 if units == "imperial" else round((eyes[0]+.115)/.0254))
    lo, hi = height.get("min", min(54,start)), height.get("max", max(78,start))
    if not all(type(n) is int for n in (start,lo,hi)) or not 12 <= lo <= start <= hi <= 108 or lo == hi:
        raise ValueError("Invalid standing height range in inches")
    if units == "metric":
        lo, hi, start = (round(n * 2.54) for n in (lo, hi, start))
    hour = cfg.get("solar_time")
    if hour is not None and not 0 <= hour < 24:
        raise ValueError("Expected solar time in hours")
    yard = cfg.get("outside", {})
    base = yard.get("floor", min(levels, key=lambda f: f["elevation"])["id"])
    if base not in {level["id"] for level in levels}:
        raise ValueError("Unknown outside floor")
    bounds, eye, trees = yard.get("bounds"), yard.get("eye"), yard.get("trees", [])
    def vector(row, n):
        return isinstance(row, list) and len(row) == n and all(type(v) in (int,float) and np.isfinite(v) for v in row)
    if bounds is not None and (not vector(bounds,4) or bounds[0] >= bounds[2] or bounds[1] >= bounds[3]):
        raise ValueError("Invalid yard bounds")
    if eye is not None and not vector(eye,3):
        raise ValueError("Invalid outside eye")
    if not all(vector(t,3) and t[2] >= .01 for t in trees):
        raise ValueError("Expected tree centres and positive radii")
    # These surfaces can share a texture batch with other faces. Match their exact encoded tint.
    roles = {}
    for role in ("grass", "glow"):
        name = yard.get("lawn", "grass") if role == "grass" else role
        if name in materials.M:
            tex, color, gloss, metal = materials.M[name]
            roles[role] = dict(tex=tex, tint=[*bytes.fromhex(color[1:]), int(gloss*127+128*metal)])
    outside = dict(enabled=yard.get("enabled", "grass" in roles), label=yard.get("label", "Outside"),
                   floor=base, bounds=bounds, eye=eye, trees=trees, grade=yard.get("grade", 0))
    if type(outside["enabled"]) is not bool or not np.isfinite(outside["grade"]):
        raise ValueError("Invalid outside settings")
    return dict(units=units, eyes=eyes, figures=figures, figureHeights=sizes if figures else [],
                height=dict(min=lo,max=hi,default=start), solarTime=hour, outside=outside, surfaces=roles)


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
        self.manifest = dict(schema=1, id=identifier(cfg["id"]), title=cfg["title"],
                             floors=levels, sun=self.sun.tolist(),
                             mode=cfg.get("mode", "3d"),
                             **viewer_settings(cfg, levels, self.materials))
        if self.manifest["mode"] not in ("3d", "plan", "walk"):
            raise ValueError("Invalid default view")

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
