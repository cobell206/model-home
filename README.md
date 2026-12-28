# Model Home

**[Try it live](https://cobell206.github.io/model-home/)**: walk through two example homes in your browser, no install needed.

**Turn a floor plan into a furnished 3D home that anyone can walk through in a web browser.**

Share a link and people can tour the rooms at eye level, see the layout from above, open doors, measure a wall, and try different furniture, finishes and remodel ideas, all without installing anything.

[![Garden house kitchen with a stone island, four stools and brass pendants](docs/images/house-2storey-kitchen.webp)](docs/images/house-2storey-kitchen.webp)

> ### Start with Claude
>
> Install [Claude Code](https://claude.com/claude-code), then paste this in:
>
> ```text
> Clone https://github.com/cobell206/model-home and help me model my home. Start by reading CLAUDE.md.
> ```
>
> Claude sets up your computer, asks about your home, coaches you through photos and measurements, builds the tour and helps you share it. For a scan, it uses the free [Stray Scanner](https://apps.apple.com/us/app/stray-scanner/id1557051662) app on an iPhone Pro or iPad Pro with LiDAR (optional).

[See a room change](docs/images/condo-tour.mp4) · [Browse the example homes](#example-homes) · [Get started](#get-started)

## Who it's for

- **Real estate agents and sellers.** Give buyers a walk-through of the home, staged the way you want, with a second furniture layout they can switch to. It works on phones and laptops.
- **Homeowners planning a remodel.** Show the house as it is today next to the proposed version. Family, designers and contractors can flip between tile, cabinet and fixture choices in the room itself.
- **Anyone documenting a home.** Keep an accurate, measurable record of a house and its furniture: check whether a table fits, or how a room looks from your own height.

See [project setups](docs/use-cases.md) for how each of these is set up.

## What visitors can do

- Walk through every room at eye level, and set their own height.
- See each floor from above as a 3D cutaway or a flat plan.
- Switch between "today" and "proposed" versions of a remodel.
- Tap the blue markers to change paint, tile, cabinets, fabrics or furniture.
- Open and close doors, and measure distances between walls or any two points.

## Get started

**The easiest way: build it with Claude**, using the prompt [above](#start-with-claude). Already have the folder? Open it in Claude Code and say *"help me model my home."* Claude follows [CLAUDE.md](CLAUDE.md) and the [modeling guide](.claude/skills/model-house/SKILL.md).

**What you need:**
- A Mac (that's what it's tested on) and about 30 minutes for a one-time setup. Someone comfortable with the Terminal can follow [the setup guide](docs/setup.md), or Claude can do it with you.
- Room measurements or a floor plan. Photos of each room help with furniture and finishes, and an optional phone depth scan helps with accuracy (see [capturing a home](docs/capture.md)).
- Somewhere to host the finished tour if you want to share it: it's a plain folder of web files (see [sharing](docs/sharing.md)).

**Start from an example.** Copy one of the [example homes](docs/templates.md) below and change it to match your place: the condo suits a single-level listing, the two-storey house suits a before-and-after remodel.

**Privacy.** Your home's files stay on your computer until you choose to publish. Read the [privacy checklist](docs/privacy.md) before sharing a tour, because everything in it is visible to anyone with the link.

## Example homes

| [Two-storey house](docs/templates.md#two-storey-house) | [Condo](docs/templates.md#condo) |
| --- | --- |
| [![House cutaway in the 3D viewer](docs/images/house-2storey-3d.webp)](docs/images/house-2storey-3d.webp) | [![Condo cutaway in the 3D viewer](docs/images/condo-3d.webp)](docs/images/condo-3d.webp) |
| Try sofa fabrics and kitchen cabinet colors. In Proposed, compare kitchen layouts and change the bath tile upstairs. | Try different curtains and dining set finishes, then swap the sofa for two armchairs. |

Both homes are invented. A smaller [loft demo](projects/demo/project.toml) is also included.

## Gallery

The images above the template descriptions are live viewer captures. The kitchen at the top and the room studies below are [path-traced stills](docs/templates.md#render-stills) made from the same models.

| Garden house | Above the city |
| --- | --- |
| [![Fireplace, shelving and sofa](docs/images/house-2storey-living.webp)](docs/images/house-2storey-living.webp) | [![Living space and open kitchen](docs/images/condo-living.webp)](docs/images/condo-living.webp) |
| [![Double vanity and soaking tub](docs/images/house-2storey-bath.webp)](docs/images/house-2storey-bath.webp) | [![Bedroom overlooking the skyline](docs/images/condo-bedroom.webp)](docs/images/condo-bedroom.webp) |
| [![Driveway and timber carport](docs/images/house-2storey-front.webp)](docs/images/house-2storey-front.webp) | [![Balcony at dusk](docs/images/condo-balcony.webp)](docs/images/condo-balcony.webp) |
| [Plan](docs/images/house-2storey-plan.webp) · [Walk](docs/images/house-2storey-walk-kitchen.webp) · [Layout picker](docs/images/house-2storey-picker.webp) | [Plan](docs/images/condo-plan.webp) · [Walk](docs/images/condo-walk-living.webp) · [Bath](docs/images/condo-bath.webp) |

## For developers

Follow [Install once](docs/setup.md#install-once) to set up the two Python environments and JavaScript dependencies. In the activated model environment at the repository root, try the small demo.

```sh
for step in build bake pack test serve; do
  python -I -m housekit "$step" --project projects/demo || break
done
```

Open [the local tour](http://127.0.0.1:8000/) and try Plan and Walk. Stop the server with Ctrl+C. The command and Python package are named `housekit`.

### Limitations

- Tested locally on macOS with Python 3.11. The viewer requires WebGL 2.
- Measure rooms and calibrate plans by hand. The included scan tool reads Stray Scanner captures and levels them; matching the result to your plan is still manual.
- Project files run Python code. Only open trusted projects.
- CPU lighting runs one state at a time. Allow seconds for a small demo state and several minutes for a complete house, depending on hardware. Editing any part of `project.toml` invalidates the bake.
- Serve the packed directory over HTTP. Static hosting exposes every included file to its visitors. [Review the site](docs/privacy.md) before sharing.

### Working on a home

- [Capture and calibration](docs/capture.md) · [Sharing](docs/sharing.md) · [Model contract](docs/model-contract.md) · [Furniture catalogue](docs/catalog.md) · [Walkthrough videos](docs/tour-video.md)
- [File formats](docs/data-format.md) · [Change checklist](docs/change-checklist.md) · [Viewer synchronization](docs/viewer-sync.md)
- [Privacy](docs/privacy.md) · [Asset provenance](docs/asset-provenance.md) · [License](LICENSE)

Keep private projects separate, run only trusted project code and review the entire staged site before distributing it.

## License

MIT, see [LICENSE](LICENSE): use, change and share it freely, including commercially. This covers the code, documentation, templates and gallery images. Bundled third-party code keeps its own permissive license; see [third-party notices](THIRD_PARTY_NOTICES.md). The lighting and still-render scripts run inside Blender, which is GPL; Blender itself is not included, and MIT is compatible with the GPL.
