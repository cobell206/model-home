"""Local-only build pipeline. Projects are trusted code."""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .pack import pack, unpack
from .project import Project


def env():
    if Path(".env").is_file():
        for line in Path(".env").read_text().splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                key, val = line.split("=", 1)
                os.environ.setdefault(key.strip(), val.strip().strip("\"'"))


def digest(p):
    h = hashlib.sha256()
    for pattern in ("project.toml", "furniture.json", "floors/*.py", "furniture/*.py", "mats/*.json"):
        for f in sorted(p.root.glob(pattern)):
            h.update(f.relative_to(p.root).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def check(p):
    for key in p.states:
        f = p.model(key)
        for g, group in f.options.items():
            for c in group["choices"]:
                p.model(key, {g: c["id"]})
        full = p.model(key, export=True)
        tris = sum(len(a["f"]) for a in full.m.faces+full.m.meshes)
        print(key, len(f.rooms), "rooms,", tris, "triangles,", len(f.walk()), "walk regions")


def light(p):
    from .bake import bake
    from .shade import shade
    data = p.build/"baked"
    data.mkdir(parents=True, exist_ok=True)
    stamp = data/"inputs.sha256"
    stamp.unlink(missing_ok=True)
    before = digest(p)
    p.materials.generate(data, p.sun)
    with tempfile.TemporaryDirectory(dir=p.build) as work:
        for uid in p.states:
            model = p.model(uid, export=True)
            bake(p, model, uid, data, Path(work))
            shade(data, uid, model)
    if before != digest(p):
        raise ValueError("Inputs changed during bake")
    stamp.write_text(before)


def runtime(dest, scans):
    viewer = Path(__file__).with_name("viewer")
    if not viewer.exists():
        viewer = Path(__file__).resolve().parents[2]/"viewer"
    for name in ("index.html", "app.js", "style.css", "scene.js"):
        shutil.copyfile(viewer/name, dest/name)
    modules = Path(os.getenv("HOUSEKIT_MODULES", "node_modules"))/"three"
    if json.loads((modules/"package.json").read_text())["version"] != "0.188.0":
        raise ValueError("Use the pinned runtime dependency")
    files = ["LICENSE", "build/three.core.js", "build/three.module.js", "examples/jsm/controls/OrbitControls.js"]
    if scans:
        files += ["examples/jsm/"+f for f in ["loaders/GLTFLoader.js", "utils/BufferGeometryUtils.js", "utils/SkeletonUtils.js"]]
    for name in files:
        target = dest/"lib"/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(modules/name, target)


def stage(p):
    baked = p.build/"baked"
    if (baked/"inputs.sha256").read_text() != digest(p):
        raise ValueError("Project changed, bake again")
    with tempfile.TemporaryDirectory(dir=p.build) as tmp:
        root = Path(tmp)/"site"
        data = root/"data"
        data.mkdir(parents=True)
        runtime(root, p.scans)
        assets = ["textures.json", "daylight.webp"]
        for tex in sorted({m[0] for m in p.materials.M.values()}-{""}):
            assets.extend([f"tex-{tex}.webp", f"tex-{tex}-n.webp"])
        for key, path in p.scans.items():
            shutil.copyfile(path, data/(key+".glb"))
        for uid in p.states:
            assets.extend(uid+s for s in [".json","-dir.webp","-light.webp","-shade.json"])
        for name in assets:
            shutil.copyfile(baked/name, data/name)
        for uid in p.states:
            raw, packed = data/(uid+".json"), data/(uid+".pack.json")
            a,b = pack(raw, packed)
            if unpack(packed) != json.loads(raw.read_text()):
                raise ValueError(f"Failed round trip for {uid}")
            print(uid, a, "bytes to", b)
        files = {f.name:f.stat().st_size for f in sorted(data.iterdir())}
        (data/"manifest.json").write_text(json.dumps(dict(p.manifest, files=files), allow_nan=False))
        site = p.build/"site"
        previous = Path(tmp)/"previous"
        if site.exists():
            if site.is_symlink() or not (site/"data"/"manifest.json").is_file():
                raise ValueError("Refusing to replace an unrecognized site directory")
            site.rename(previous)
        try:
            root.rename(site)
        except OSError:
            if previous.exists():
                previous.rename(site)
            raise
    print(site)


def test(p):
    check(p)
    data = p.build/"site"/"data"
    manifest = json.loads((data/"manifest.json").read_text())
    files = manifest.pop("files")
    if manifest != p.manifest or (p.build/"baked"/"inputs.sha256").read_text() != digest(p):
        raise ValueError("Stale build")
    if files != {f.name:f.stat().st_size for f in data.iterdir() if f.name != "manifest.json"}:
        raise ValueError("Staged file list or size mismatch")
    for key in p.states:
        rows = json.loads((data/(key+".json")).read_text())
        baked = p.build/"baked"
        for suffix in (".json", "-dir.webp", "-light.webp", "-shade.json"):
            if (data/(key+suffix)).read_bytes() != (baked/(key+suffix)).read_bytes():
                raise ValueError(f"Stale asset {key}{suffix}")
        if unpack(data/(key+".pack.json")) != rows:
            raise ValueError(f"Stale pack for {key}")
    print("Project and staged data passed")


def main():
    env()
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["build","bake","pack","serve","test"])
    cli.add_argument("--project", default=os.getenv("HOUSEKIT_PROJECT"))
    cli.add_argument("--port", type=int, default=8000)
    args = cli.parse_args()
    if not args.project:
        cli.error("Set --project or HOUSEKIT_PROJECT")
    if args.action == "serve":
        site = Path(args.project).resolve()/"build"/"site"
        if not (site/"index.html").is_file():
            cli.error("Pack the site first")
        with ThreadingHTTPServer(("127.0.0.1", args.port), partial(SimpleHTTPRequestHandler, directory=site)) as server:
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            server.serve_forever()
    else:
        p = Project(args.project)
        {"build":check, "bake":light, "pack":stage, "test":test}[args.action](p)


if __name__ == "__main__":
    main()
