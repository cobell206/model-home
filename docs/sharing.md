# Sharing your tour

A finished tour is a plain folder of web files: your project's `build/site/`. Anyone who can open it can see **everything** in it, including furniture layouts and choices that are hidden at first.

## Before you share, every time

1. Rebuild and check: run `bake`, `pack`, then `test` for your project.
2. Go through the [privacy checklist](privacy.md). Look at every room and every choice.
3. Decide who should see it, and whether the owner agrees.

If you are working with Claude, it does the first step, helps with the second and asks you before anything goes public.

Share only `build/site/`. Never share the project folder, `inputs/` or scans. A project marked `private = true` with scans is for your own computer only.

## Ways to share

### A Claude artifact

If your Claude app can publish artifacts, ask Claude to publish the tour as one. You get a link. Check the artifact's sharing setting to choose who can open it. Large tours may need to be uploaded in parts, with `index.html` in the first part; open the link only after the last one.

### GitHub Pages

A free way to get a web address if you have a GitHub account. Put **only the contents of `build/site/`** in a new, separate repository, add an empty file named `.nojekyll`, and in the repository's settings choose to publish from that branch. On a free account the repository must be public, so anyone can see its files and their history. The published page is public either way.

### Another web host

Many static web hosts let you drag a folder onto a page and get a link. Drag `build/site/` itself. Check whether the host offers a password if the tour should not be open to everyone, and read its terms.

Opening `index.html` directly from your computer, or emailing the folder, will not work: the tour has to be served by a web host. To look at it locally, use `python -I -m housekit serve --project <your project>`.

## Changing or removing it

After any change, rebuild, test, review and upload again. To take a tour down, delete the artifact, turn off Pages or delete the site at your host. People may already have saved copies.
