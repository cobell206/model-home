import tempfile
import unittest
from pathlib import Path

from housekit.__main__ import TEMPLATES, new_project
from housekit.floors import door_meta
from housekit.project import Project


class Templates(unittest.TestCase):
    def test_copy_sources_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in TEMPLATES:
                with self.subTest(template=name):
                    source = Path(__file__).resolve().parents[1]/"projects"/name
                    dest = Path(tmp)/name
                    new_project(name, dest)
                    original, copy = Project(source), Project(dest)
                    self.assertNotEqual(copy.manifest["id"], original.manifest["id"])
                    self.assertEqual(copy.states.keys(), original.states.keys())
                    self.assertEqual(set(p.name for p in dest.iterdir()),
                                     {"project.toml","furniture.json","floors","mats","furniture","inputs"})
                    self.assertEqual(list((dest/"inputs").iterdir()), [])
                    self.assertFalse(copy.scans)
                    with self.assertRaises(FileExistsError):
                        new_project(name, dest)
                    self.assertEqual(copy.manifest, Project(dest).manifest)

    def test_paths_and_levels(self):
        for name in TEMPLATES:
            p = Project(Path(__file__).resolve().parents[1]/"projects"/name)
            condo = name == "templates/condo"
            if condo:
                self.assertEqual(list(p.states), ["main-current"])
            for key in p.states:
                with self.subTest(template=name, state=key):
                    f = p.model(key, export=True)
                    self.assertEqual(len(f.walk()), 1)
                    self.assertEqual(f.holes is not None, key.startswith("upper-"))
                    if condo:
                        self.assertTrue(all(isinstance(r.ceil, str) for r in f.rooms))
                        self.assertEqual(len(f.rooms), 4)
                    for d in door_meta(f).values():
                        self.assertGreater(abs(d["open"]-d["closed"]), 75)
                    for group, opt in f.options.items():
                        for choice in opt["choices"]:
                            self.assertEqual(len(p.model(key, {group:choice["id"]}).walk()), 1)
