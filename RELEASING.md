# Release Procedure

DataVault releases are automated via [`.github/workflows/release.yml`](.github/workflows/release.yml) using **PyPI Trusted Publishing (OIDC)** and GitHub's protected `pypi` environment. No long-lived PyPI API tokens are stored in repository secrets.

## One-Time Manual Setup

1. **GitHub environment `pypi` (configured):**
   - Protected environment `pypi` on `ayjed/DataVault` with `ayjed` as required reviewer (self-review allowed) and deployment restricted to tags matching `v*`.
2. **PyPI Trusted Publishing (configured):**
   - Pending Publisher registered on PyPI (**Account → Publishing**) with:
     - **PyPI project name:** `datavault-toolkit` (Python import namespace remains `datavault`)
     - **Owner:** `ayjed`
     - **Repository name:** `DataVault`
     - **Workflow name:** `release.yml`
     - **Environment name:** `pypi`

## Dataset checks

Run `python -m tools.verify_datasets` from the checkout root. After a clean
`python -m build`, run `python -m tools.verify_datasets --dist dist`. CI and
the release build check the complete CLDR and IANA snapshots, bundled notices
and project license offline. File hashes normalize CRLF to LF for Windows.
The public `verify_reference_integrity()` separately checks the loaded tables
against embedded hashes. The independent file pins also detect a changed table
with a recomputed embedded hash.

For an intentional update, verify the upstream release, source URL, input
digests and licensing against the original distribution. Update the generator
pins, regenerate the snapshots, and compare the complete notices with upstream,
retaining attribution and exceptions. Review the diff before updating the
corresponding SHA-256 values and filenames in `tools/verify_datasets.py`, loaders,
tests and packaging checks. Never refresh pins simply to clear a failure.

## Workflow Stages

Pushing a version tag matching `v*` runs four sequential jobs:

1. **`validate`** (`contents: read`): Verifies `v*` tag format and exact match with `pyproject.toml` (`name == "datavault-toolkit"` and `version`), then runs `python -m pytest -W error::ResourceWarning`, `ruff check .`, and `mypy src/datavault`.
2. **`build`** (`contents: read`): Builds fresh wheel and sdist via `python -m build`, runs `twine check --strict`, verifies required metadata/data/license/`py.typed` entries, runs isolated `venv` install and CLI `hash` smoke tests for both artifacts, generates and verifies `SHA256SUMS.txt`, and uploads `dist-artifacts`.
3. **`publish-pypi`** (`id-token: write`, protected `pypi` environment): Re-verifies checksums, stages only `*.whl` and `*.tar.gz` into a clean `dist-pypi/` directory (so `SHA256SUMS.txt` is never passed to PyPI), aborts if the version already exists on PyPI, and publishes using `pypa/gh-action-pypi-publish` (`packages-dir: dist-pypi/`, `skip-existing: false`, `verify-metadata: true`, `print-hash: true`).
4. **`github-release`** (`contents: write`, runs only after `publish-pypi` succeeds): Re-verifies checksums, aborts if the release already exists, and creates the GitHub Release attaching the wheel, sdist, and `SHA256SUMS.txt` (marking `a`/`b`/`rc` tags as prereleases).

All third-party actions are pinned to immutable commit SHAs.

## Cutting a Release

1. Update `version` in `pyproject.toml` and finalize the dated entry in `CHANGELOG.md` on a release-preparation PR.
2. Wait for CI to pass and merge the PR into `main`.
3. Pull `main`, create an annotated tag matching `pyproject.toml`, and push it:

   ```bash
   git checkout main
   git pull origin main
   git tag -a v0.2.0 -m "DataVault v0.2.0"
   git push origin v0.2.0
   ```

4. Approve the pending `pypi` environment deployment in GitHub Actions once `validate` and `build` succeed.
5. Verify the published release on PyPI (`https://pypi.org/project/datavault-toolkit/`), the GitHub Release page, and the attached `SHA256SUMS.txt`.

## Duplicate Publication & Recovery

- Never delete, move, or force-push a tag once `publish-pypi` has succeeded.
- Re-running a release for an already published version is blocked both by the explicit PyPI check and `skip-existing: false`.
- If a bad release reaches PyPI, yank the broken version on PyPI and ship a new patch release (e.g., `v0.2.1`).
