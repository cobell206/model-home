"""Local-only build pipeline. Projects are trusted code."""
import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid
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


TEMPLATES = ("templates/condo", "templates/house-2storey")
PROJECT_FILES = ("project.toml", "furniture.json", "floors/*.py", "furniture/*.py", "mats/*.json")


def new_project(template, destination):
    """Create an independent project using only the template's model sources."""
    if template not in TEMPLATES:
        raise ValueError("Unknown template")
    package = Path(__file__).resolve().parent
    source = package/template
    if not source.is_dir():
        source = package.parents[1]/"projects"/template
    if not (source/"project.toml").is_file():
        raise FileNotFoundError(f"Missing {template}")
    root = Path(destination)
    root.mkdir(parents=True, exist_ok=False)
    (root/"inputs").mkdir()
    for pattern in PROJECT_FILES:
        for file in source.glob(pattern):
            target = root/file.relative_to(source)
            target.parent.mkdir(exist_ok=True)
            if pattern == "project.toml":
                # Keep local choices separate without deriving a public ID from a private path.
                text = re.sub(r"^id\s*=.*$", f'id = "home_{uuid.uuid4().hex}"',
                              file.read_text(), count=1, flags=re.MULTILINE)
                target.write_text(text)
            else:
                shutil.copyfile(file, target)


def digest(p):
    h = hashlib.sha256()
    for pattern in PROJECT_FILES:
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


def runtime_files(scans):
    viewer = Path(__file__).with_name("viewer")
    if not viewer.exists():
        viewer = Path(__file__).resolve().parents[2]/"viewer"
    sources = {name: viewer/name for name in ("index.html", "app.js", "style.css", "scene.js")}
    sources["lib/LICENSE.earcut"] = viewer/"LICENSE.earcut"
    modules = Path(os.getenv("HOUSEKIT_MODULES", "node_modules"))/"three"
    if json.loads((modules/"package.json").read_text())["version"] != "0.188.0":
        raise ValueError("Use the pinned runtime dependency")
    files = ["LICENSE", "build/three.core.js", "build/three.module.js"]
    files += [f"examples/jsm/lines/{name}.js" for name in
              ("Line2", "LineGeometry", "LineMaterial", "LineSegments2", "LineSegmentsGeometry")]
    if scans:
        sources["lib/LICENSE.meshopt"] = viewer/"LICENSE.meshopt"
        files += ["examples/jsm/"+f for f in ["libs/meshopt_decoder.module.js", "loaders/GLTFLoader.js", "utils/BufferGeometryUtils.js", "utils/SkeletonUtils.js"]]
    sources.update({f"lib/{name}": modules/name for name in files})
    return sources


def site_sources(p, generated):
    """Derive the entire inventory without reading anything from a previous site."""
    baked = p.build/"baked"
    if (baked/"inputs.sha256").read_text() != digest(p):
        raise ValueError("Project changed, bake again")
    sources = runtime_files(p.scans)
    assets = ["textures.json", "daylight.webp"]
    for tex in sorted(json.loads((baked/"textures.json").read_text())):
        if tex not in p.materials.PERIOD:
            raise ValueError(f"Unknown texture {tex}")
        assets.extend([f"tex-{tex}.webp", f"tex-{tex}-n.webp"])
    for uid in p.states:
        assets.extend(uid+s for s in (".json", "-dir.webp", "-light.webp", "-shade.json"))
    data = {name: baked/name for name in assets}
    data.update({key+".glb": path for key, path in p.scans.items()})
    for uid in p.states:
        raw, packed = data[uid+".json"], generated/(uid+".pack.json")
        a, b = pack(raw, packed)
        if unpack(packed) != json.loads(raw.read_text()):
            raise ValueError(f"Failed round trip for {uid}")
        data[packed.name] = packed
        print(uid, a, "bytes to", b)
    files = {name: data[name].stat().st_size for name in sorted(data)}
    manifest = generated/"manifest.json"
    manifest.write_text(json.dumps(dict(p.manifest, files=files), allow_nan=False))
    data[manifest.name] = manifest
    sources.update({f"data/{name}": path for name, path in data.items()})
    return sources


def stage(p):
    with tempfile.TemporaryDirectory(dir=p.build) as tmp:
        root = Path(tmp)/"site"
        data = root/"data"
        data.mkdir(parents=True)
        for name, source in site_sources(p, data).items():
            target = root/name
            if source != target:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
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


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def verify_site(site, sources):
    expected = set(sources)
    directories = {parent for name in expected for parent in Path(name).parents}
    pending = [site]
    while pending:
        path = pending.pop()
        relative = path.relative_to(site)
        if path.is_symlink():
            raise ValueError(f"Symlink in site: {relative}")
        if relative in directories and path.is_dir():
            pending.extend(path.iterdir())
            continue
        name = relative.as_posix()
        if name not in expected or not path.is_file():
            raise ValueError(f"Unexpected site entry: {name}")
        if file_hash(path) != file_hash(sources[name]):
            raise ValueError(f"Staged content mismatch: {name}")
        expected.remove(name)
    if expected:
        raise ValueError(f"Missing site files: {sorted(expected)}")


def test(p):
    check(p)
    with tempfile.TemporaryDirectory() as tmp:
        verify_site(p.build/"site", site_sources(p, Path(tmp)))
    print("Project and staged site passed")


class FreshHandler(SimpleHTTPRequestHandler):
    """Ask the browser to check every file again, so a rebuilt site shows on an ordinary reload."""
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


def main():
    env()
    cli = argparse.ArgumentParser()
    cli.add_argument("--project", default=os.getenv("HOUSEKIT_PROJECT"))
    cli.add_argument("--port", type=int, default=8000)
    actions = cli.add_subparsers(dest="action", required=True)
    new = actions.add_parser("new", help="Copy a built-in template to a new directory")
    new.add_argument("--from", dest="template", choices=TEMPLATES, required=True)
    new.add_argument("destination", type=Path)
    for action in ("build", "bake", "pack", "serve", "test"):
        command = actions.add_parser(action)
        command.add_argument("--project", default=argparse.SUPPRESS)
        if action == "serve":
            command.add_argument("--port", type=int, default=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.action == "new":
        try:
            new_project(args.template, args.destination)
        except FileExistsError:
            cli.error(f"Destination already exists: {args.destination}")
        print(args.destination)
        return
    if not args.project:
        cli.error("Set --project or HOUSEKIT_PROJECT")
    if args.action == "serve":
        site = Path(args.project).resolve()/"build"/"site"
        if not (site/"index.html").is_file():
            cli.error("Pack the site first")
        with ThreadingHTTPServer(("127.0.0.1", args.port), partial(FreshHandler, directory=site)) as server:
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            server.serve_forever()
    else:
        p = Project(args.project)
        {"build":check, "bake":light, "pack":stage, "test":test}[args.action](p)


if __name__ == "__main__":
    main()
