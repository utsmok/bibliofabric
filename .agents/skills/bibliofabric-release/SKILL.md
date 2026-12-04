---
hide: true
name: bibliofabric-release
description: "Cut and verify a PyPI release of bibliofabric (core plus every client subpackage) via tag-driven CI with a v<version> tag, including release-day gotchas: pinned ty strictness, uv cache staleness after publish, pre-commit PATH breakage, main+tag push racing the docs deploy, wheel-content proof"
---

# bibliofabric release procedure

Cut and verify a PyPI release of `bibliofabric` in `utsmok/bibliofabric`. The
package carries the core and every client subpackage, so one tag releases
A `v<version>` tag (example `v0.9.0`) runs lint and the test
matrix, then a publish job (`uv build --package bibliofabric`, then
`pypa/gh-action-pypi-publish` on `dist/` with the GitHub environment `pypi`
and OIDC `id-token: write`; the action signs a PEP 740 attestation for each
file), then a release job that creates the GitHub Release from
`packages/bibliofabric/CHANGELOG.md` (with a `--generate-notes` fallback).
The tag version must equal `version` in
`packages/bibliofabric/pyproject.toml`; CI fails the publish job otherwise.

## Sequence

1. Confirm the tree is clean and every fix that should ship is committed AND pushed (a local-only fix tag silently releases without it — happened once; the tag builds the pushed tree, not your working directory).
2. Re-run the CI type gate locally with the tool CI uses: `uv run ty check packages/bibliofabric/src packages/bibliofabric/tests packages/bibliofabric/examples tests scripts/unasync.py conftest.py` (`ty` is pinned exactly in the root `dev` group, so local and CI agree). Fix findings properly (declare the missing attributes); prefer structural fixes over `# ty: ignore` suppressions.
3. Bump `version` in `packages/bibliofabric/pyproject.toml`, then run `uv lock` so that `uv.lock` records the new version (CI installs with `uv sync --locked`; the 0.12.1 bump commit failed every job because the lock still said 0.12.0). Turn the `## [Unreleased]` section of `packages/bibliofabric/CHANGELOG.md` into `## [<version>] - YYYY-MM-DD`. Commit the three files together (`chore(release): bump bibliofabric to X`), push main, then `git tag vX.Y.Z && git push origin vX.Y.Z`.
4. `gh run watch <run-id> --exit-status`, then verify the release is actually visible: `uv run --no-project python -c "import httpx; print(httpx.get('https://pypi.org/pypi/bibliofabric/json').json()['info']['version'])"`. Then check provenance: for each `urls[].filename` of that version, `https://pypi.org/integrity/bibliofabric/<ver>/<filename>/provenance` must return a non-empty `attestation_bundles`. An empty list means the publish step uploaded the files unsigned.
5. Wheel-content proof for feature releases: `uv cache clean bibliofabric`, then `uv run --no-project --with bibliofabric==<ver> python -c "..."` in /tmp and import the client subpackages the release touches (for example `from bibliofabric.openalex import OpenAlexClient`). Confirms the published wheel — not just the tag — carries the features.

## Release-day gotchas (2026-09-04 session, still true)

- **uv's simple-index cache goes stale after a fresh publish** for minutes: `uv add bibliofabric>=newver` fails with "only <=oldver available" and `--refresh-package` does NOT fix it (revalidation gets a 304 from a stale CDN edge). Fix: `uv cache clean bibliofabric`, then add again. If the index is STILL stale after cleaning (can persist alongside a fresh JSON API), bypass the index entirely: pull the wheel URL from `https://pypi.org/pypi/bibliofabric/json` (`urls[].url`) and `uv run --no-project --with <direct-wheel-url> python -c "..."` — proves the published artifact without waiting for the index edge.
- **pre-commit hook shims break silently**: the installed hook's templated python path goes stale, and the `command -v pre-commit` fallback needs `~/.local/bin` on PATH — the persistent shell drops it mid-session. Prefix `export PATH="$HOME/.local/bin:$PATH";` on commit chains (or `--no-verify` for trivial release commits; CI re-runs the same gates).
- **A failed-looking `gh run watch` exit may be an API blip** (especially with output redirected) — re-check with `gh run view <id> --json jobs` before diagnosing or re-tagging.
- **Pushing main and the release tag together races the docs deploy**: both events trigger `mkdocs gh-deploy --force` on the same commit; one run wins, the other fails on the gh-pages ref update. The release itself is fine (tag run's publish + docs succeed) — just `gh run rerun <main-run-id> --failed` to green the main branch run. Durable fix shipped 2026-09-05: `concurrency: {group: gh-pages-deploy, cancel-in-progress: false}` on the docs job (still in `ci.yml`).
- **Never re-publish to fix a bad release**: the tag builds whatever commit it points at; delete + re-cut a tag ONLY when the tagged commit itself was wrong and the release never landed.
- **`uv publish` uploads files without provenance**: it only uploads `*.publish.attestation` files that already exist and generates none, so swapping out the pypa action loses the Sigstore attestations on PyPI (0.7.0 to 0.9.0 shipped that way and PyPI shows "Loss of provenance"). Keep `pypa/gh-action-pypi-publish`, which signs by default when the job has `id-token: write`.

## Repository notes

- One version and one PyPI name. Client subpackages ship with the package; there is no per-client version or tag.
- Trusted publishing is registered once, for `bibliofabric`, pointing at `utsmok/bibliofabric` workflow `ci.yml` and environment `pypi`.
- A release is a minor version when it adds clients or API surface, a patch when it only fixes. The package follows Semantic Versioning; a breaking change needs a major version.
