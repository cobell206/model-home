# Make a clip of your home for a listing

A short, silent video lets someone see the rooms before they open the interactive tour. Try a slow walk from the doorway to the window. Stop once to show how the room looks with a different finish. Leave a second at the end for the view.

## Try the example

Start in the repository root with the [viewer setup](setup.md) and a packed home. Use the same `CHROME` and optional `HOUSEKIT_MODULES` shell settings as the browser checks. You also need `ffmpeg` on your path with the `libx264` and `libvpx-vp9` encoders, or set `FFMPEG` to its executable path. The recorder opens the packed site on a temporary local port and closes it when done. It never bakes the home or publishes the result.

First make a sheet of sample frames. The three arguments are the folder containing the site's `index.html`, a list of shots, and the output path without an extension.

```sh
node tools/record_tour.mjs projects/templates/condo/build/site tools/tours/condo.json ../clips/condo --preview
```

Open `../clips/condo-preview.png`. Read across each row. Look for a clear path, a visible marker and a good view of the change. The sheet includes extra frames around each tap. To record both examples at full speed, use these commands.

```sh
node tools/record_tour.mjs projects/templates/condo/build/site tools/tours/condo.json ../clips/condo
node tools/record_tour.mjs projects/templates/house-2storey/build/site tools/tours/garden.json ../clips/garden --crf 26
```

Use the MP4 for the listing. The WebM is an alternate video for a web page. The file ending in `-poster.webp` is a still picture to show before playback. Running the same command again replaces those files. Keep them outside the packed site so its file checks still pass.

## Plan your own shots

Copy [the condo walk](../tools/tours/condo.json) or [the garden house remodel](../tools/tours/garden.json) and edit the numbers. For example, this walk stops in the condo living room to change the curtains.

```json
[
  {"walk": [4.61, 3.63, 68, -13], "to": [5.25, 4.26, 42, -10], "seconds": 4},
  {"option": "drapes", "choice": "teal"},
  {"pause": 1.5, "poster": true}
]
```

- **Walk** uses `[x, y, heading]` from your floor plan. Start with the floor's `F.eye` setting. Distances are metres. A heading of 0° looks up the plan, 90° looks right and −90° looks left. An optional fourth number tilts the camera in degrees. Negative looks down, with −6° as the default.
- **Move** by giving an end point in `to` and a duration in `seconds`. The camera follows a straight line, easing in and out. Start the next shot at the same point to keep walking. Change just the angles to look around. A blocked path stops the recording. Add a waypoint by splitting the walk into two shots to go around furniture.
- **Orbit** with `{"overview": 45, "to": 20, "seconds": 5}`. The numbers are rotation angles in degrees around the floor. A walk or orbit without a destination holds the view.
- **Show a choice** with `{"option": "bases", "choice": "sage"}`. The recorder clicks the blue marker and then the matching button. Allow about three seconds. If it cannot find the marker, face the item more directly or step back.
- **Switch versions or floors** with `{"state": "remodel"}` or `{"floor": "upper"}`. Use the IDs from `data/manifest.json` in your packed site. Find option and choice IDs in the first object's `options` in `data/<floor>-<state>.json`. Check that the camera has room in both layouts.
- **Hold** with `{"pause": 1.5}`. Add `"poster": true` to the shot whose final frame should be the cover. Otherwise the first shot supplies it.

The recorder renders each frame separately at 1600 × 1000. It can take longer than the clip to finish, even though playback stays at 30 frames per second. For a smaller MP4 try `--crf 26` or `--fps 24`. Higher CRF means more compression. The default is 25.

Watch the whole clip and check the poster before sharing. Follow the [privacy checklist](privacy.md) and clearly identify proposed changes in the listing.
