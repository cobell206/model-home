# Contributing

Read the [code of conduct](CODE_OF_CONDUCT.md) first. Contributions are accepted under the [MIT license](LICENSE); only contribute material you have the right to share that way. Use the [private reporting route](SECURITY.md) for security issues.

## Make a focused change

1. Follow [local setup](docs/setup.md). Reproduce the issue in the fictional demo or a template. Project modules execute Python, so review unfamiliar code before running it.
2. Keep source changes small. Follow the [model contract](docs/model-contract.md) and [viewer conventions](docs/viewer-sync.md). Add a regression test for a bug.
3. Run the Python tests. Build, bake, pack and test the demo as described in setup. With the browser configured, run the quick groups.

```sh
python -I -m unittest discover -s tests -v
node tests/browser/interact.mjs projects/demo/build/site projects/demo/build/shots floors options finishes
```

Run the affected groups on both templates for shared viewer changes. Inspect the screenshots. Describe what changed, how to reproduce it, which checks passed and what remains untested.

## Protect private work

Use invented examples throughout issues, patches and screenshots. Follow the [privacy checklist](docs/privacy.md) and review the staged diff, file list and metadata. Keep real plans, captures, project files, credentials, logs, build trees and local paths out of submissions. Preserve dependency notices and document the provenance of new assets.
