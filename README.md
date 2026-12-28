# Housekit

Turn a measured floor plan into a furnished home you can walk through in a browser. Model in Python, bake the lighting locally and serve the tour as a static directory.

[![Garden house kitchen with a stone island, four stools and brass pendants](docs/images/house-2storey-kitchen.webp)](docs/images/house-2storey-kitchen.webp)

[Set up locally](docs/setup.md) · [Copy a template](docs/templates.md) · [Watch a room change](docs/images/condo-tour.mp4)

## Quick start

Follow [Install once](docs/setup.md#install-once) to set up the two Python environments and JavaScript dependencies. In the activated model environment at the repository root, try the small demo.

```sh
for step in build bake pack test serve; do
  python -I -m housekit "$step" --project projects/demo || break
done
```

Open [the local tour](http://127.0.0.1:8000/) and try Plan and Walk. Stop the server with Ctrl+C. For a guided modeling workflow, see the [Claude skill](.claude/skills/model-house/SKILL.md).

## Limitations

- Tested locally on macOS with Python 3.11. The viewer requires WebGL 2.
- Measure rooms and calibrate plans or scans manually. Scan fusion requires separate tools.
- Project files run Python code. Only open trusted projects.
- CPU lighting runs one state at a time. Allow seconds for a small demo state and several minutes for a complete house, depending on hardware. Editing any part of `project.toml` invalidates the bake.
- Serve the packed directory over HTTP. Static hosting exposes every included file to its visitors. [Review the site](docs/privacy.md) before sharing.

## What you can do

- **Document a current home.** Trace the rooms in metres, record openings and ceiling heights, then check distances in Plan or step inside at your own eye level.
- **Prepare a sale listing.** Start the tour in Walk, open doors and let visitors try a second furniture arrangement. Review the layout and every visible detail before sharing.
- **Compare a remodel.** Switch between Today and Proposed, then use the markers on the model to try cabinetry, tile or furniture without leaving the room.

See [project setups](docs/use-cases.md) for each workflow.

## Templates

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

## Working on a home

- [Capture and calibration](docs/capture.md) · [Model contract](docs/model-contract.md) · [Furniture catalogue](docs/catalog.md)
- [File formats](docs/data-format.md) · [Change checklist](docs/change-checklist.md) · [Viewer synchronization](docs/viewer-sync.md)
- [Privacy](docs/privacy.md) · [Asset provenance](docs/asset-provenance.md) · [License](LICENSE)

Keep private projects separate, run only trusted project code and review the entire staged site before distributing it.

## License

MIT, see [LICENSE](LICENSE): use, change and share it freely, including commercially. This covers the code, documentation, templates and gallery images. Bundled third-party code keeps its own permissive license; see [third-party notices](THIRD_PARTY_NOTICES.md). The lighting and still-render scripts run inside Blender, which is GPL; Blender itself is not included, and MIT is compatible with the GPL.
