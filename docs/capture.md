# Capturing your home

You need less than you might think. A floor plan and a few measurements are enough to start. Photos make it look like your home. A phone scan is optional and helps with accuracy.

If you are working with Claude, it will ask for these one room at a time and tell you what is missing.

## Before you start

- Get permission from whoever owns or lives in the home.
- Put away anything you would not want seen: mail and documents, family photos, certificates, medicine, keys, valuables. Turn screens off. Ask people and pets to step out of the room.
- Open the blinds and turn the lights on.

## Photos

For each room:

- One photo from each corner, showing as much floor and ceiling as you can.
- A straight-on photo of each wall with a door, window, fireplace, cabinets or built-ins.
- Close-ups of floors, tile, countertops, paint and fixtures you want to match.
- For furniture you want included, a front and a side view.

Use the normal lens rather than the widest one, which bends straight lines. Listing photos often belong to the photographer, so ask before using them.

## Measuring with a tape

A tape measure and a sheet of paper are enough. Draw each room roughly as seen from above and write the numbers on the drawing. In order of importance:

1. **Wall lengths.** Measure from corner to corner, just above the floor or baseboard.
2. **Ceiling height.** Note slopes, beams and lowered sections.
3. **Doors and windows.** For each: the distance from the nearest corner, the width and the height. For windows, also the height of the bottom edge above the floor. For doors, which side the hinges are on and which way they swing.
4. **Stairs, wall thickness and anything fixed**, such as cabinets, counters, tubs and fireplaces.

Write down the unit (feet and inches, or metres). Measure at least one long wall in each direction twice. If you have a floor plan, send it too, and still check a few of its numbers against the real walls.

## Phone scan (optional)

The free tool [tools/fuse_scan.py](../tools/fuse_scan.py) reads captures from the [Stray Scanner app](https://apps.apple.com/us/app/stray-scanner/id1557051662). The app needs a phone or tablet with a LiDAR depth sensor: an iPhone 12 Pro or a later Pro model, or an iPad Pro with LiDAR.

**Scanning**

- Make **one capture per floor**, and capture stairs separately.
- Open inside doors first.
- Walk **slowly** along the walls, a few steps back from them where you can. Turn gently. Quick turns blur the picture.
- Point the phone so it sees where the wall meets the floor, and tilt up now and then to catch the ceiling and the tops of windows.
- Go into every room, then finish back where you started.
- Stay within about 4 metres (13 feet) of what you are scanning. Glass and mirrors often leave holes, which is normal.

**Getting it onto the computer**

1. In the Files app on the phone, open On My iPhone (or On My iPad), then the Stray Scanner folder. Each capture is its own folder.
2. Press and hold the capture's folder and choose Compress. A .zip file appears next to it.
3. Press and hold the .zip, choose Share, then AirDrop, and pick your Mac. Keep both devices close and awake; it is large, so give it a few minutes. It arrives in the Mac's Downloads folder. Without AirDrop, connect the phone with a cable and drag the folder across in Finder.
4. Unzip it and put it in your project's `inputs/` folder and name it after the floor, such as `inputs/ground`. It should contain `rgb.mp4`, `depth`, `confidence`, `odometry.csv` and `camera_matrix.csv`.

Claude can find the folder and move it for you.

**Turning it into a 3D surface**

From the repository root, with [setup](setup.md) done:

```sh
python -I tools/fuse_scan.py path/to/inputs/ground path/to/inputs/ground-fused
```

This writes `scan-full.ply`, a top view `plan.png` to look over, and `scan-alignment.json`. For a quick preview add `--stride 10 --voxel 0.03`. See `--help` for the rest. The scan is a guide for building the model and is not part of the finished tour.

## Keep it private

Plans, photos and scans can identify a home and the people in it. Keep them in your project's `inputs/`, outside this repository or in an ignored `projects/` path, and never publish them. See [privacy](privacy.md).

## For the modeler: calibration

**Scans.** Check that the files belong to one session, and inspect the plan view, a vertical slice and a height histogram. Choose the intended walking surface if there are several. The fused mesh is leveled. Record a second transform from it to the plan using two nonparallel walls and a distinctive corner, and apply only that one. Check a withheld doorway and a far wall for scale drift, reflection and vertical offset. Record residuals privately.

**Drawings.** Record revision, floor, units, crop and orientation for each. For a horizontal reference of length L metres from pixels a to b, set scale to L / |b − a|. With origin (u₀,v₀) on an upright raster, convert pixels using x = (u − u₀) × scale and y = (v₀ − v) × scale. Rotate into project axes as needed. One foot is 0.3048 m. Check another dimension perpendicular to the first. Overlay room polygons and inspect the section before tracing details.

**Gaps.** With plans alone, measure ceiling heights, openings and undocumented changes. With scans alone, use wall planes and at least one independent length. Prefer recent measurements for current conditions and approved drawings for proposed ones. Label guesses privately.

Drawing extraction and registration to the plan are manual. An optional private comparison in the viewer accepts an already registered self-contained, uncompressed, Y-up GLB. See [the data format](data-format.md).
