# Releasing: GitHub + PyPI (automated)

Push a version tag and `.github/workflows/release.yml` does everything:
offline tests → tag↔version check → `uv build` (sdist + wheel) →
standalone binaries (Linux x86_64/arm64, Windows x64) + release
metadata → PyPI publish (Trusted Publishing) and a GitHub Release with
all artifacts attached. Binary layout/install/update design:
`docs/12-binary-install-update.md`. `.github/workflows/ci.yml` runs the
same suite on every push/PR (Python 3.11/3.12/3.13).

## Cutting a release

```sh
# 1. bump version in pyproject.toml, refresh the lockfile
uv lock
# 2. verify locally
uv run python -m unittest discover -s tests -t .
uv build                       # dist/*.whl + dist/*.tar.gz
# 3. commit, tag (tag MUST equal the pyproject version), push the tag
git commit -am "release: v0.1.0"
git tag v0.1.0
git push origin master v0.1.0
```

The workflow then publishes to PyPI and creates the GitHub Release
(`v0.1.0`) with `dist/*` attached. A manual *workflow_dispatch* run only
tests + builds (publishes nothing). Users install with
`uv add skillrack` / `pip install skillrack`, then `import skillrack`.
The CLI binary stays `skillrack-cli`.

## One-time PyPI setup (Trusted Publishing, no stored token)

Publishing uses OIDC (`id-token: write` + the `pypi` environment), so no
API token lives in GitHub secrets. Configure it once on PyPI:

1. Create the PyPI account / sign in at <https://pypi.org>.
2. *Publishing* → *Add a pending publisher*:
   - PyPI project name: `skillrack`
   - Owner: your GitHub username/org
   - Repository name: this repo (`skillrack-cli`)
   - Workflow name: `release.yml`
   - Environment name: `pypi`
3. In the GitHub repo: *Settings → Environments → `pypi`* (the workflow
   references it; create it if prompted) — no protection rules needed.

First publish creates the project; later publishes are tied to the
pending-publisher claim. Alternative if you prefer a token: create a
PyPI API token, store it as repo secret `PYPI_API_TOKEN`, and add
`with: { password: ${{ secrets.PYPI_API_TOKEN }} }` to the
`gh-action-pypi-publish` step in `release.yml`.

## If a release goes wrong

- **Bad upload:** yank the version on PyPI (project → Releases → Yank) —
  never reuse a version number; bump and re-tag.
- **Workflow failed before publish:** fix, delete the tag, re-tag.
- **GitHub Release created but PyPI failed:** re-run the workflow; the
  publish action is safe to retry for an unpublished version.

## Notes

- The `skillrack` name on PyPI was verified unclaimed (404) when the
  package was renamed; PyPI names are first-come, so publish `0.1.0`
  promptly to claim it.
- Release assets are the wheel + sdist (`pip install`) plus standalone
  onedir binaries per platform with `version.txt`/`SHA256SUMS`/
  `manifest.json` metadata for the installers + `skillrack-cli update`
  (core deps incl. Pillow — no Playwright; Android uses the pip wheel).
  See `docs/12-binary-install-update.md`.
