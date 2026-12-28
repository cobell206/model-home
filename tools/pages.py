"""Assemble the public showcase from the two already packed example homes."""
import argparse
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from housekit.__main__ import env, test
from housekit.project import Project


IMAGES = ("house-2storey-kitchen.webp", "house-2storey-front.webp")
TOURS = {"garden": "house-2storey", "condo": "condo"}


def local(path):
    if path.resolve(strict=True) != path:
        raise ValueError(f"Refusing linked source: {path}")
    return path


def checked_sites():
    sites = {}
    for slug, template in TOURS.items():
        root = ROOT / "projects" / "templates" / template
        site = root / "build" / "site"
        if not site.is_dir():
            raise ValueError(f"Missing {site}. Pack {template} first.")
        sites[slug] = local(site)
        config = tomllib.loads(local(root / "project.toml").read_text())
        if config.get("private"):
            raise ValueError(f"Refusing private template: {template}")
    for site in sites.values():
        print(f"Checking {site.parents[1].name}", flush=True)
        # The CLI checks the entire directory, including notices, links and extra files.
        test(Project(site.parents[1]))
    return sites


def size(path):
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def assemble(output):
    if output.is_symlink() or (output.exists() and (not output.is_dir() or any(output.iterdir()))):
        raise ValueError("Choose a new or empty output directory.")
    sites = checked_sites()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "site"
        (stage / "images").mkdir(parents=True)
        (stage / ".nojekyll").touch()
        for name in ("index.html", "style.css", "scanner-app-qr.svg"):
            shutil.copyfile(local(ROOT / "pages" / name), stage / name)
        for name in IMAGES:
            shutil.copyfile(local(ROOT / "docs" / "images" / name), stage / "images" / name)
        (stage / "media").mkdir()
        for slug in TOURS:
            for suffix in (".mp4", ".webm", "-poster.webp"):
                name = f"{slug}-tour{suffix}"
                shutil.copyfile(local(ROOT / "pages" / "media" / name), stage / "media" / name)
        print(f"Landing page: {size(stage):,} bytes")
        for slug, site in sites.items():
            target = stage / "houses" / slug
            shutil.copytree(site, target, copy_function=shutil.copyfile)
            print(f"houses/{slug}/: {size(target):,} bytes")
        stage.replace(output)
    print(f"Total: {size(output):,} bytes in {output}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path, help="New or empty directory for the complete site")
    args = cli.parse_args()
    env()
    try:
        assemble(args.output)
    except (ValueError, OSError) as error:
        cli.error(str(error))
