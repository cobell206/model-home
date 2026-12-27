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


def contact_gaps(parts, points):
    """Cast downward from just above each contact point, including on sloped tops."""
    import numpy as np
    points = np.asarray(points)
    lo,hi = points.min(axis=0),points.max(axis=0)
    gaps = np.full(len(points),np.inf)
    for part in parts:
        p = part["pos"]
        if (hi[0] < p[:,0].min() or lo[0] > p[:,0].max() or
                hi[1] < p[:,1].min() or lo[1] > p[:,1].max()):
            continue
        a,b,c = p[part["f"]].transpose(1,0,2)
        u,v = b-a,c-a
        area = np.cross(u,v)[:,2]
        up = area > 1e-10
        if not up.any():
            continue
        # Barycentric coordinates in plan. Ignore vertical and downward faces.
        q = points[:,None,:]-a[up]
        i = np.cross(q,v[up])[:,:,2]/area[up]
        j = np.cross(u[up],q)[:,:,2]/area[up]
        inside = (i >= -1e-7) & (j >= -1e-7) & (i+j <= 1+1e-7)
        gap = q[:,:,2]-i*u[up,2]-j*v[up,2]
        # Start 25 mm above the foot to catch a base sunk into its support.
        hits = np.where(inside & (gap >= -.025),gap,np.inf)
        gaps = np.minimum(gaps,hits.min(axis=1))
    return gaps


class Placement(unittest.TestCase):
    def test_contact_limit(self):
        from housekit.geom import Model
        m = Model()
        m.box(0,0,0,1,1,.25,"oat")
        for x,z,expected in ((.5,.254,True),(.5,.256,False),(.5,.243,False),(1.1,.25,False)):
            self.assertEqual(abs(contact_gaps(m.faces,[(x,.5,z)])[0]) <= .005,expected)

    def test_supported_objects(self):
        """Measure geometry against previously built surfaces, including nested props."""
        from contextlib import ExitStack
        from unittest.mock import patch
        import numpy as np
        from housekit import catalog_furniture as c, catalog_kitchen as k, catalog_living as life

        def observe(fn):
            def draw(m,*args,**kwargs):
                nf,nm = len(m.faces),len(m.meshes)
                fn(m,*args,**kwargs)
                p = np.vstack([a["pos"] for a in m.faces[nf:]+m.meshes[nm:]])
                base = p[p[:,2] < p[:,2].min()+.0001]
                centre = (base.max(axis=0)+base.min(axis=0))/2
                corners = base[[base[:,0].argmin(),base[:,0].argmax(),
                                base[:,1].argmin(),base[:,1].argmax()]]
                points = np.vstack([centre,.9*corners+.1*centre])
                samples.append((fn.__name__,points,nf,nm))
            return draw

        with ExitStack() as stack:
            for module,names in (
                (c,"books lamp bowl plant"),
                (k,"espresso toaster microwave cup preparation induction"),
                (life,"vase tumbler bottle candle folded boot_tray toothbrushes pen_cup detergent "
                      "speaker cutting_board dish_rack citrus runner basket umbrella_stand "
                      "salt_cellar herb_box reading_light")):
                for name in names.split():
                    stack.enter_context(patch.object(module,name,observe(getattr(module,name))))
            for template in TEMPLATES:
                project = Project(Path(__file__).resolve().parent.parent/"projects"/template)
                for key in project.states:
                    samples = []
                    m = project.model(key,export=True).m
                    self.assertGreater(len(samples),8)
                    for name,points,nf,nm in samples:
                        with self.subTest(state=key,item=name,centre=points[0].round(4)):
                            gaps = contact_gaps(m.faces[:nf]+m.meshes[:nm],points)
                            self.assertGreaterEqual(gaps.min(),-.005)
                            self.assertLessEqual(gaps[0],.005)
                            # Knitwear rests on a crowned cushion with its edges free.
                            if name != "folded":
                                self.assertLessEqual(gaps.max(),.005)
