# unraid-templates

Unraid Community Applications (CA) templates for the owner's self-hosted tools, plus one packaging-only template for
a third-party app (homebox-companion). No application code lives here; each app has its own repo.

## How it is used

- CA reads `main` directly through `raw.githubusercontent.com` URLs (`ca_profile.xml`, `<TemplateURL>`, `<Icon>`).
  A merge to `main` reaches users as soon as CA refreshes, so `main` must always be valid.
- `main` is protected: changes go through a pull request.

## Check

`make check` (Python 3, standard library only) runs the checker's tests and then checks `ca_profile.xml` and
`templates/`. It must pass before a pull request.

## Template changes

- One branch and one pull request per app and version, for example `claude-unraid-manager/0.3.0-beta.1`.
- A new app version adds an entry at the top of `<Changes>`: `### <version> (YYYY-MM-DD)`, then bullet points written
  for the user.
- `<Icon>` and `<TemplateURL>` point to `main` in this repo (homebox-companion uses the upstream icon).
- Beta images use the `:beta` tag and `<Beta>true</Beta>`.

## Commits

A commit that touches one app's template or icon starts with the app name: `<app>: <subject>`, or for a release
`<app> <version>: <summary>`. Other commits have no prefix. The subject stays short, lower case and imperative.

## Exceptions from the conventions

- No CI workflow: the owner decided against it for this repo. Run `make check` locally instead.
- No formatter or linter: the repo holds hand-written XML and one small icon script; no new tools for now.
- `images/claude-unraid-manager-guardian.py` stays in `images/` next to the icon it draws (the README names it
  there), not in `scripts/`. Regenerate the icon with
  `python3 images/claude-unraid-manager-guardian.py images/claude-unraid-manager-guardian.png` (needs Pillow).
- Public repo: `.scratch/` (specs, tickets, `parked.md`) is git-ignored and stays local.
