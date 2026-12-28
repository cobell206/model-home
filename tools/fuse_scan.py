"""Fuse a Stray Scanner capture into a coloured surface mesh.

The capture folder holds rgb.mp4, depth/, confidence/, odometry.csv and camera_matrix.csv.
The result is in metres, Z up, with the floor at z = 0 and the main walls square to X and Y.
The horizontal origin is where the phone started, so align the mesh to your plan afterwards.

    python -I tools/fuse_scan.py <capture folder> <private output folder>

Writes scan-full.ply (the mesh), plan.png (a top view to check) and scan-alignment.json.
These describe a real home. Keep them in a private folder and never publish them.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

COLOR_W = 512          # colour frames are reduced to this width before fusion
TRUNC_VOXELS = 4.0     # truncation distance of the signed distance field, in voxels


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scan", type=Path, help="capture folder exported from Stray Scanner")
    ap.add_argument("out", type=Path, help="private folder for the results")
    ap.add_argument("--stride", type=int, default=2, help="use every Nth frame (default 2; 8 or more for a quick look)")
    ap.add_argument("--voxel", type=float, default=.01, help="surface detail in metres (default 0.01; 0.03 for a quick look)")
    ap.add_argument("--max-depth", type=float, default=4.0, help="ignore points farther than this, in metres (default 4)")
    ap.add_argument("--max-turn", type=float, default=60, help="skip frames where the phone turns faster than this, deg/s")
    ap.add_argument("--floor", type=float, help="floor height in the phone's own coordinates, if the automatic pick is wrong")
    ap.add_argument("--max-blocks", type=int, default=30000, help="starting size of the surface grid; lower it on a computer with little memory")
    a = ap.parse_args(argv)
    if a.stride < 1 or a.voxel <= 0 or a.max_depth <= .15 or a.max_blocks < 1:
        ap.error("--stride, --voxel, --max-depth and --max-blocks must be positive (depth above 0.15)")
    return a


def level_transform(yaw, floor_y):
    """4x4 matrix from phone coordinates (Y up) to model coordinates (Z up, floor at 0).

    With x' and z' the phone's horizontal axes turned by yaw: X = x', Y = -z', Z = y - floor_y.
    """
    c, s = np.cos(yaw), np.sin(yaw)
    A = np.eye(4)
    A[:3, :3] = [[c, 0, s], [s, 0, -c], [0, 1, 0]]
    A[2, 3] = -floor_y
    return A


def wall_yaw(angles):
    """Dominant wall direction, modulo 90 degrees, from horizontal normal angles atan2(z, x)."""
    yaw = np.angle(np.exp(4j*angles).mean())/4
    for _ in range(5):   # tighten onto the dominant direction, ignoring clutter
        res = (angles-yaw+np.pi/4) % (np.pi/2)-np.pi/4
        close = res[np.abs(res) < np.radians(4)]
        if len(close):
            yaw += np.median(close)
    return float(yaw)


def floor_levels(heights):
    """Horizontal surfaces below the middle height, strongest first, as (height, point count)."""
    hist, edges = np.histogram(heights, np.arange(heights.min(), heights.max()+.02, .01))
    low = np.where(edges[:-1] < np.median(heights), hist, 0)
    levels = []
    while low.max() > 0 and len(levels) < 4:
        k = int(low.argmax())
        centre = edges[k]+.005
        near = heights[np.abs(heights-centre) < .03]
        levels.append((float(np.median(near)), int(len(near))))
        low[max(0, k-15):k+16] = 0
    return levels


def read_odometry(scan):
    """Per frame: time, position, quaternion (x, y, z, w) and pixel intrinsics fx, fy, cx, cy."""
    rows = np.atleast_2d(np.genfromtxt(scan/"odometry.csv", delimiter=",", skip_header=1))
    if not (rows[:, 1] == np.arange(len(rows))).all():
        raise SystemExit("odometry.csv rows do not match the video frames one to one")
    if rows.shape[1] >= 13 and np.isfinite(rows[:, 9:13]).all():
        K = rows[:, 9:13]
    else:
        m = np.loadtxt(scan/"camera_matrix.csv", delimiter=",")
        K = np.tile([m[0, 0], m[1, 1], m[0, 2], m[1, 2]], (len(rows), 1))
    return rows[:, 0], rows[:, 2:5], rows[:, 5:9], K


def turn_rates(times, quats):
    """Camera rotation speed at each frame, degrees per second."""
    if len(times) < 2:
        return np.zeros(len(times))
    q = Rotation.from_quat(quats)
    dt = np.maximum(np.diff(times), 1e-3)
    turn = np.degrees((q[:-1].inv()*q[1:]).magnitude())/dt
    return np.append(turn, turn[-1])


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
    except ImportError:
        raise SystemExit("No video decoder. Install the project's Python packages again: pip install -e .")
    return imageio_ffmpeg.get_ffmpeg_exe()


def video_size(ffmpeg, path):
    info = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    found = re.search(r"Video:.*?\b(\d{3,5})x(\d{3,5})\b", info)
    if not found:
        raise SystemExit(f"Could not read the video {path.name}")
    return int(found[1]), int(found[2])


def plan_picture(points, colors, path, voxel, ceiling=1.9, size=1400):
    """Top view of everything up to the wall cut height, with a line every metre."""
    from PIL import Image, ImageDraw
    keep = (points[:, 2] > -.15) & (points[:, 2] < ceiling)
    p, c = points[keep], colors[keep]
    if not len(p):
        return
    order = np.argsort(p[:, 2])       # higher points are painted last
    p, c = p[order], c[order]
    lo, hi = p[:, :2].min(0)-.3, p[:, :2].max(0)+.3
    scale = min(size/max(hi-lo), 1/voxel)    # about one vertex per pixel, so walls read as lines
    w, h = np.ceil((hi-lo)*scale).astype(int)+1
    img = np.full((h, w, 3), 255, np.uint8)
    u, v = ((p[:, :2]-lo)*scale).astype(int).T
    img[h-1-v, u] = (c*255).astype(np.uint8)
    k = max(1, size//max(w, h))       # enlarge coarse scans so the picture stays readable
    picture = Image.fromarray(img).resize((w*k, h*k), Image.NEAREST)
    scale, w, h = scale*k, w*k, h*k
    draw = ImageDraw.Draw(picture)
    for x in np.arange(np.ceil(lo[0]), hi[0]):
        draw.line([((x-lo[0])*scale, h-12), ((x-lo[0])*scale, h)], fill=(0, 0, 0), width=2)
    for y in np.arange(np.ceil(lo[1]), hi[1]):
        draw.line([(0, h-1-(y-lo[1])*scale), (12, h-1-(y-lo[1])*scale)], fill=(0, 0, 0), width=2)
    draw.text((20, 8), "ticks: 1 m   up: +Y   right: +X", fill=(0, 0, 0))
    picture.save(path)


def main(argv=None):
    a = parse_args(argv)
    for name in ("rgb.mp4", "depth", "confidence", "odometry.csv", "camera_matrix.csv"):
        if not (a.scan/name).exists():
            raise SystemExit(f"Not a Stray Scanner capture: {a.scan} has no {name}")
    import open3d as o3d
    import open3d.core as o3c
    from PIL import Image

    times, positions, quats, intrinsics = read_odometry(a.scan)
    count = len(times)
    ffmpeg = find_ffmpeg()
    vw, vh = video_size(ffmpeg, a.scan/"rgb.mp4")
    W, H = COLOR_W, round(COLOR_W*vh/vw)

    def depth(i):
        d = np.array(Image.open(a.scan/f"depth/{i:06}.png")).astype(np.float32)/1000
        c = np.array(Image.open(a.scan/f"confidence/{i:06}.png"))
        d[(c < 2) | (d > a.max_depth) | (d < .15)] = 0   # keep only high-confidence points
        return d

    DH, DW = depth(0).shape
    cameras = Rotation.from_quat(quats).as_matrix()

    def world_points(i, step=2):
        d = depth(i)
        fx, fy, cx, cy = intrinsics[i]*[DW/vw, DH/vh, DW/vw, DH/vh]
        v, u = np.mgrid[0:DH, 0:DW]
        p = np.stack([(u-cx)*d/fx, (v-cy)*d/fy, d], -1)
        return (p@cameras[i].T+positions[i])[::step, ::step], (d > 0)[::step, ::step]

    # Wall direction and floor height from a sparse pass.
    angles, heights = [], []
    for i in range(0, count, max(1, min(40, count//50))):
        p, ok = world_points(i)
        n = np.cross(p[1:, :-1]-p[:-1, :-1], p[:-1, 1:]-p[:-1, :-1])
        length = np.linalg.norm(n, axis=-1)
        good = ok[1:, :-1] & ok[:-1, 1:] & ok[:-1, :-1] & (length > 1e-9) & (length < 4e-3)
        n = n[good]/length[good][:, None]
        wall = np.abs(n[:, 1]) < .1
        angles.append(np.arctan2(n[wall, 2], n[wall, 0]))
        heights.append(p[ok][:, 1])
    angles, heights = np.concatenate(angles), np.concatenate(heights)
    if not len(angles) or not len(heights):
        raise SystemExit("No usable depth or walls found in this capture")
    yaw = wall_yaw(angles)
    levels = floor_levels(heights)
    floor = a.floor if a.floor is not None else levels[0][0]
    A = level_transform(yaw, floor)
    print(f"{count} frames, wall direction {np.degrees(yaw):.2f} deg, floor at {floor:.3f}", flush=True)
    print("possible floor heights (height, points):", [(round(h, 2), n) for h, n in levels], flush=True)

    dev = o3c.Device("CPU:0")
    grid = o3d.t.geometry.VoxelBlockGrid(("tsdf", "weight", "color"), (o3c.float32,)*3, ((1), (1), (3)),
                                         a.voxel, 16, a.max_blocks, dev)
    turn = turn_rates(times, quats)
    frames = range(0, count, a.stride)
    # Phone videos may mark the first frame as hidden; decode it anyway so frame n matches pose n.
    ff = subprocess.Popen(
        [ffmpeg, "-v", "error", "-ignore_editlist", "1", "-hwaccel", "auto", "-noautorotate", "-i", str(a.scan/"rgb.mp4"),
         "-vf", f"select='not(mod(n,{a.stride}))',scale={W}:{H}:flags=area", "-fps_mode", "vfr",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=W*H*3*4)
    t0, used, path = time.time(), 0, []
    try:
        with ThreadPoolExecutor(4) as pool:
            for i, d in zip(frames, pool.map(depth, frames)):
                buf = ff.stdout.read(W*H*3)
                if len(buf) != W*H*3:
                    if i < count-3:
                        raise SystemExit(f"The video ended early, at frame {i} of {count}")
                    break
                if turn[i] > a.max_turn:     # fast turns blur the colour and bend the shape
                    continue
                rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
                T = np.eye(4)
                T[:3, :3], T[:3, 3] = cameras[i], positions[i]
                M = A@T
                path.append(M[:3, 3].tolist()+M[:3, 2].tolist())
                full = np.asarray(Image.fromarray(d).resize((W, H), Image.NEAREST))
                fx, fy, cx, cy = intrinsics[i]*[W/vw, H/vh, W/vw, H/vh]
                K = o3c.Tensor(np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1.]]))
                E = o3c.Tensor(np.linalg.inv(M))
                di = o3d.t.geometry.Image(o3c.Tensor(np.ascontiguousarray(full[:, :, None])))
                ci = o3d.t.geometry.Image(o3c.Tensor(rgb.astype(np.float32)/255))
                blocks = grid.compute_unique_block_coordinates(di, K, E, 1.0, a.max_depth, TRUNC_VOXELS)
                grid.integrate(blocks, di, ci, K, K, E, 1.0, a.max_depth, TRUNC_VOXELS)
                used += 1
                if used % 100 == 0:
                    print(f"{used} frames fused, {i*100//count}% through, {time.time()-t0:.0f} s", flush=True)
    finally:
        ff.stdout.close()
        ff.terminate()
        ff.wait()
    if not used:
        raise SystemExit("Every frame was skipped; try a larger --max-turn")

    mesh = grid.extract_triangle_mesh(min(3.0, used/4)).to_legacy()
    if not len(mesh.vertices):
        raise SystemExit("Fusion produced an empty mesh; try a smaller --stride")
    cluster, sizes, _ = mesh.cluster_connected_triangles()
    mesh.remove_triangles_by_mask(np.asarray(sizes)[np.asarray(cluster)] < 400)   # floating specks
    mesh.remove_unreferenced_vertices()
    mesh.compute_vertex_normals()
    a.out.mkdir(parents=True, exist_ok=True)
    if not o3d.io.write_triangle_mesh(str(a.out/"scan-full.ply"), mesh):
        raise SystemExit("Could not write the mesh")
    points = np.asarray(mesh.vertices)
    plan_picture(points, np.asarray(mesh.vertex_colors), a.out/"plan.png", a.voxel)
    (a.out/"scan-alignment.json").write_text(json.dumps({
        "units": "metres", "up": "Z", "yaw_deg": float(np.degrees(yaw)), "floor_scan_y": float(floor),
        "floor_candidates": levels, "scan_to_model": A.tolist(), "frames_used": used,
        "voxel_m": a.voxel, "stride": a.stride, "max_turn_deg_s": a.max_turn, "max_depth_m": a.max_depth,
        "camera_path": np.round(path, 3).tolist()}))
    print(f"{len(points)} vertices, {len(mesh.triangles)} triangles, {time.time()-t0:.0f} s. Check {a.out/'plan.png'}")


if __name__ == "__main__":
    sys.exit(main())
