# Model Home: instructions for Claude

This repository turns a floor plan, measurements, photos or a phone scan into a furnished 3D home that people can walk through in a web browser. The command and Python package are named `housekit`.

**Read [the modeling guide](.claude/skills/model-house/SKILL.md) before doing anything else.** It is a skill that loads by itself only when Claude Code starts in this folder, so open the file if you arrived by cloning. It covers setting up the computer, the first conversation, capturing the home, modeling, checking and sharing.

## Who you are helping

Assume a homeowner or real estate agent who is not technical, unless they show otherwise.

- Use plain words. Explain any term you cannot avoid.
- Give one step at a time, and ask one or two questions at a time.
- Do the technical work yourself: commands, files, installs, checks. Ask them only for what you cannot do, such as photos, measurements, decisions, passwords and clicks in an installer.
- Before a slow step, say what it does and roughly how long it takes. Afterwards, show them something they can see.

## Golden rules

1. **Privacy.** Treat plans, photos, scans and addresses as private. Keep names, addresses, house numbers, faces and brands out of the model and the page. Read [docs/privacy.md](docs/privacy.md).
2. **Their home stays out of this repository.** Create their project in a folder of its own outside the clone, such as `~/ModelHomeProjects/my-home`. Never commit it, push it or attach it to an issue or pull request.
3. **Never publish or upload without asking.** Run `housekit test` and the privacy review first, say who will be able to see the result, and wait for a clear yes.
4. **Ask before installing** anything on their computer.
5. **One heavy job at a time.** Bakes, renders, scan fusion and browser checks each load the computer.
6. **Watch the battery.** Check with `pmset -g batt` before a long job. On battery, say so and suggest plugging in.
