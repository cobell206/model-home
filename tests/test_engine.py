import base64
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from shapely.geometry import Polygon, Point

from housekit import __main__ as cli
from housekit import Model, Room, Floor, Opening
from housekit.floors import door_meta
from housekit.pack import ARRAYS, pack, unpack
from housekit.project import Project

DEMO = Path(__file__).resolve().parents[1]/"projects"/"demo"


class Contract(unittest.TestCase):
    def setUp(self):
        self.p = Project(DEMO)

    def test_pack(self):
        row = {k: base64.b64encode(bytes(range(13+i))).decode() for i,k in enumerate(ARRAYS)}
        raw = [{"room":"Room ①"}, dict(row, opt="seat:bench"), row]
        with tempfile.TemporaryDirectory() as tmp:
            a,b = Path(tmp)/"raw", Path(tmp)/"packed"
            a.write_text(json.dumps(raw))
            pack(a,b)
            self.assertEqual(raw, unpack(b))
            original = b.read_bytes()
            pack(a,b)
            self.assertEqual(original,b.read_bytes())

    def test_box_transform(self):
        m = Model()
        with m.at(1,2,0,90):
            m.box(0,0,0,2,1,1,"paint")
        self.assertEqual(len(m.faces),6)
        for a in m.faces:
            self.assertGreater((a["pos"].mean(0)-[.5,3,.5]) @ a["n"],0)
        np.testing.assert_equal(m.xf,np.eye(4))

    def test_opening_miss(self):
        r = Room("a","Room",[(.2,.2),(2,.2),(2,2),(.2,2)],2.5)
        with self.assertRaises(ValueError):
            Floor([(0,0),(2.2,0),(2.2,2.2),(0,2.2)],[r],[Opening("x",(.5,1.5),1,0,2)])

    def test_walk_and_doors(self):
        self.assertEqual([f["elevation"] for f in self.p.manifest["floors"]],[0,2.88])
        for key in self.p.states:
            f = self.p.model(key,export=True)
            self.assertEqual(len(f.walk()),1)
            self.assertTrue(f.portals)
            self.assertTrue(f.doors)
            for d in door_meta(f).values():
                self.assertGreater(abs(d["open"]-d["closed"]),75)

    def test_options(self):
        def free(f):
            return any(Polygon(a,h).contains(Point(5.92,2.55)) for a,*h in f.walk())
        self.assertFalse(free(self.p.model("lower-current")))
        self.assertTrue(free(self.p.model("lower-current",{"preparation":"clear"})))
        all_items = self.p.model("lower-current",export=True)
        self.assertTrue(free(all_items))
        self.assertEqual(len(all_items.optFoot["preparation:island"]),1)
        with self.assertRaises(ValueError):
            self.p.model("lower-current",{"preparation":"other"})

    def test_finish(self):
        a = self.p.model("upper-current")
        b = self.p.model("upper-current",{"splash":"earth"})
        self.assertEqual(a.walk(), b.walk())
        self.assertTrue(any(i["mat"]=="blue" and j["mat"]=="clay"
                            for i,j in zip(a.m.faces,b.m.faces,strict=True)))
        for i,j in zip(a.m.faces,b.m.faces,strict=True):
            np.testing.assert_equal(i["pos"],j["pos"])

    def test_private_renamed_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"private"
            shutil.copytree(DEMO,root,ignore=shutil.ignore_patterns("build","inputs","__pycache__"))
            for f in [root/"project.toml", root/"furniture.json"]:
                f.write_text(f.read_text().replace("lower","entry").replace("upper","studio"))
            for old,new in [("lower","entry"),("upper","studio")]:
                (root/"floors"/(old+".py")).rename(root/"floors"/(new+".py"))
            p = Project(root)
            self.assertEqual(len(p.model("studio-current").rooms),3)
            self.assertEqual(len(p.model("entry-remodel").rooms),2)
            (root/"mats"/"duplicate.json").write_text('{"ink":["","#442222",0,0]}')
            with self.assertRaises(ValueError):
                Project(root)

    def test_scan_requires_explicit_private_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"sample"
            shutil.copytree(DEMO,root,ignore=shutil.ignore_patterns("build","inputs","__pycache__"))
            cfg = root/"project.toml"
            source = cfg.read_text().replace('id = "lower"', 'id = "lower"\nscan = "sample"')
            for prefix in ["", 'private = "false"\n']:
                cfg.write_text(prefix+source)
                with self.assertRaisesRegex(ValueError, "private project"):
                    Project(root)
            cfg.write_text("private = true\n"+source)
            p = Project(root)
            self.assertEqual(p.manifest["floors"][0]["scan"], "lower.glb")
            self.assertNotIn(str(root),json.dumps(p.manifest))


class StagedSite(unittest.TestCase):
    """Use a small synthetic bake and dependency tree to exercise pack and test."""

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, HOUSEKIT_MODULES=str(root)))
        self.enterContext(patch.object(cli, "check"))
        modules = root/"three"
        modules.mkdir()
        (modules/"package.json").write_text('{"version":"0.188.0"}')
        for name, path in cli.runtime_files(True).items():
            if path.is_relative_to(modules):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)

        p = self.project = Project(DEMO)
        p.build = root/"build"
        self.site = p.build/"site"
        baked = p.build/"baked"
        baked.mkdir(parents=True)
        (baked/"inputs.sha256").write_text(cli.digest(p))
        (baked/"textures.json").write_text("{}")
        (baked/"daylight.webp").write_bytes(b"sky")
        for key in p.states:
            (baked/(key+".json")).write_text("[{}]")
            for suffix in ("-dir.webp", "-light.webp", "-shade.json"):
                (baked/(key+suffix)).write_text(suffix)
        cli.stage(p)

    def test_extra_root_file(self):
        (self.site/"extra.txt").touch()
        with self.assertRaisesRegex(ValueError, "Unexpected site entry: extra.txt"):
            cli.test(self.project)

    def test_moved_license(self):
        (self.site/"lib/LICENSE").rename(self.site.parent/"LICENSE")
        with self.assertRaisesRegex(ValueError, "Missing site files.*lib/LICENSE"):
            cli.test(self.project)

    def test_equal_length_corruption(self):
        sky = self.site/"data/daylight.webp"
        sky.write_bytes(bytes(sky.stat().st_size))
        with self.assertRaisesRegex(ValueError, "content mismatch: data/daylight.webp"):
            cli.test(self.project)

    def test_link_to_identical_directory(self):
        lib = self.site/"lib"
        original = lib.rename(self.site.parent/"lib")
        lib.symlink_to(original, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Symlink in site: lib"):
            cli.test(self.project)

    def test_notices_and_scan_source(self):
        p = self.project
        cli.test(p)
        self.assertTrue((self.site/"lib/LICENSE.earcut").is_file())
        notice = self.site/"lib/LICENSE.meshopt"
        self.assertFalse(notice.exists())
        scan = p.build/"sample.glb"
        scan.write_bytes(b"sample")
        p.scans["lower"] = scan
        cli.stage(p)
        cli.test(p)
        self.assertTrue(notice.is_file())
        scan.write_bytes(b"change")
        with self.assertRaisesRegex(ValueError, "content mismatch: data/lower.glb"):
            cli.test(p)

    def test_packed_bytes(self):
        packed = self.site/"data/lower-current.pack.json"
        packed.write_text(packed.read_text()+" ")
        with self.assertRaisesRegex(ValueError, "content mismatch: data/lower-current.pack.json"):
            cli.test(self.project)
