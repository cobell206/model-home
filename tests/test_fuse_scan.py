"""Argument parsing and frame conventions of tools/fuse_scan.py, on tiny synthetic input."""
import contextlib
import io
import runpy
import tempfile
import unittest
from pathlib import Path

import numpy as np

TOOL = runpy.run_path(str(Path(__file__).resolve().parents[1]/"tools"/"fuse_scan.py"))


class FuseScan(unittest.TestCase):
    def test_arguments(self):
        a = TOOL["parse_args"](["capture", "out"])
        self.assertEqual((a.scan, a.stride, a.voxel, a.floor), (Path("capture"), 2, .01, None))
        for bad in (["capture"], ["capture", "out", "--stride", "0"], ["capture", "out", "--voxel", "-1"]):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                TOOL["parse_args"](bad)

    def test_level_frame(self):
        A = TOOL["level_transform"](0, -1.4)
        np.testing.assert_allclose(A @ [1, -1.4, 2, 1], [1, -2, 0, 1], atol=1e-12)   # floor lands on z = 0
        np.testing.assert_allclose(A[:3, :3] @ [0, 1, 0], [0, 0, 1], atol=1e-12)     # phone up is model up
        self.assertAlmostEqual(np.linalg.det(A[:3, :3]), 1)                          # no mirroring

    def test_walls_square_up(self):
        turn = np.radians(17)
        normals = turn + np.repeat([0, np.pi/2, np.pi, -np.pi/2], 50)
        yaw = TOOL["wall_yaw"](normals)
        self.assertAlmostEqual(yaw, turn)
        R = TOOL["level_transform"](yaw, 0)[:3, :3]
        for t in normals[::50]:
            n = R @ [np.cos(t), 0, np.sin(t)]
            self.assertAlmostEqual(np.abs(n).max(), 1)

    def test_floor_pick(self):
        rng = np.random.default_rng(0)
        y = np.concatenate([rng.normal(-1.5, .005, 4000), rng.normal(-.7, .005, 1000), rng.uniform(-1.5, 1.2, 9000)])
        levels = TOOL["floor_levels"](y)
        self.assertAlmostEqual(levels[0][0], -1.5, delta=.02)
        self.assertAlmostEqual(levels[1][0], -.7, delta=.02)

    def test_odometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            scan = Path(tmp)
            (scan/"camera_matrix.csv").write_text("1000, 0, 960\n0, 1001, 720\n0, 0, 1\n")
            (scan/"odometry.csv").write_text("timestamp, frame, x, y, z, qx, qy, qz, qw\n"
                                             "0.0, 000000, 0, 0, 0, 0, 0, 0, 1\n"
                                             "0.5, 000001, 1, 0, 0, 0, 0.7071068, 0, 0.7071068\n")
            times, positions, quats, K = TOOL["read_odometry"](scan)
        np.testing.assert_allclose(K, [[1000, 1001, 960, 720]]*2)
        np.testing.assert_allclose(positions[1], [1, 0, 0])
        np.testing.assert_allclose(TOOL["turn_rates"](times, quats), [180, 180], atol=1e-3)


if __name__ == "__main__":
    unittest.main()
