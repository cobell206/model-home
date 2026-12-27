"""Render project.toml cameras directly from the model. No web assets required."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import tomllib

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from housekit.__main__ import env
from housekit.project import Project, identifier
from housekit.textures import PERIOD, surface


def geometry(project, state):
    """Stack storeys with the same state selection rules as the tour."""
    xyz, normals, coords, indices, slots, lights = [], [], [], [], [], []
    palette, offset, windows = {}, 0, []
    for floor in project.manifest["floors"]:
        key = floor["id"] + "-" + state
        model = project.model(key if key in project.states else floor["states"][0]["key"])
        z = floor["elevation"]
        for w in model.portals:
            windows.append((w["k"], w["a"], w["b"], w["c"], w["z0"]+z, w["z1"]+z, w["n"]))
        lights.extend((x, y, h+z, *rest) for x, y, h, *rest in model.lights)
        for part in model.m.faces + model.m.meshes:
            if part["layer"] == "cap" or (part["layer"] == "roof" and floor != project.manifest["floors"][-1]):
                continue
            name = part["mat"]
            tex = project.materials.M[name][0]
            pos = part["pos"]
            uv = part.get("uv")
            if uv is None:
                uv = np.column_stack((pos[:, 0]+pos[:, 1], pos[:, 2]+.3*pos[:, 1]))
            xyz.append(pos + (0, 0, z))
            normals.append(np.broadcast_to(part["n"], pos.shape))
            coords.append(uv / PERIOD.get(tex, (1, 1)))
            indices.append(part["f"] + offset)
            slots.append(np.full(len(part["f"]), palette.setdefault(name, len(palette))))
            offset += len(pos)
    arrays = dict(pos=xyz, normal=normals, uv=coords, faces=indices, slots=slots)
    data = {k: np.concatenate(v).astype("i4" if k in ("faces", "slots") else "f4")
            for k, v in arrays.items()}
    for tex in {project.materials.M[k][0] for k in palette} - {""}:
        color, bump = surface(tex)
        data["color_"+tex] = (color.clip(0, 255)/255)**2.2
        slopes = (bump[:, :, :2]-128)/128
        data["normal_"+tex] = np.dstack((.5+.5*slopes, .5+.5*np.sqrt(
            np.maximum(0, 1-(slopes**2).sum(axis=2)))))
    materials = {k: project.materials.M[k] for k in palette}
    return dict(**data, windows=np.array(windows), lights=np.array(lights), materials=json.dumps(materials), sun=project.sun)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--threads", type=int, default=6)
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    env()
    renderer = Path(os.getenv("BLENDER", ".venv-render/bin/python")).absolute()
    project = Project(args.project)
    cameras = tomllib.loads((project.root/"project.toml").read_text())["cameras"]
    elevations = {f["id"]: f["elevation"] for f in project.manifest["floors"]}
    out = args.out or project.build/("drafts" if args.draft else "renders")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name in args.names or cameras:
            camera = cameras[identifier(name)]
            floor, state = camera["floor"], camera["state"]
            if floor+"-"+state not in project.states:
                parser.error("Unknown camera floor or state")
            src = Path(tmp)/(state+".npz")
            if not src.exists():
                np.savez(src, **geometry(project, state))
            settings = dict(camera, elevation=elevations[floor], threads=args.threads,
                            width=512 if args.draft else 1600,
                            samples=5 if args.draft else args.samples)
            dest = out/(project.root.name+"-"+name+".webp")
            png = Path(tmp)/(name+".png")
            start = time.monotonic()
            subprocess.run([renderer, "-I", Path(__file__).with_name("cycles.py"),
                            src, png, json.dumps(settings)], check=True)
            with Image.open(png) as image:
                image.convert("RGB").save(dest, quality=94, method=6)
            print(f"{dest}   {time.monotonic()-start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
