# Release Procedure

DataVault releases are automated via [`.github/workflows/release.yml`](.github/workflows/release.yml) using **PyPI Trusted Publishing (OIDC)** and GitHub's protected `pypi` environment. No long-lived PyPI API tokens are stored in repository secrets.

## One-Time Manual Setup

1. **Create the GitHub environment `pypi`:**
   - Go to **Settings → Environments → New environment** and name it `pypi`.
   - Enable **Required reviewers** and add repository maintainers so publication requires explicit approval.
   - Under **Deployment branches and tags**, restrict deployments to tags matching `v*` (or selected tags).
2. **Configure PyPI Trusted Publishing:**
   - On PyPI (**Account → Publishing**), add a **Pending Publisher** (or Trusted Publisher on the existing `datavault` project) with:
     - **PyPI project name:** `datavault`
     - **Owner:** `ayjed`
     - **Repository name:** `DataVault`
     - **Workflow name:** `release.yml`
     - **Environment name:** `pypi`
   - Note: `datavault` is not yet registered on PyPI; configuring it as a pending publisher claims the name on the first approved publish (subject to PyPI's naming rules).

## Workflow Stages

Pushing a version tag matching `v*` runs four sequential jobs:

1. **`validate`** (`contents: read`): Verifies `v*` tag format and exact match with `pyproject.toml` (`name == "datavault"` and `version`), then runs `python -m pytest -W error::ResourceWarning`, `ruff check .`, and `mypy src/datavault`.
2. **`build`** (`contents: read`): Builds fresh wheel and sdist via `python -m build`, runs `twine check --strict`, verifies required metadata/data/license/`py.typed` entries, runs isolated `venv` install and CLI `hash` smoke tests for both artifacts, generates and verifies `SHA256SUMS.txt`, and uploads `dist-artifacts`.
3. **`publish-pypi`** (`id-token: write`, protected `pypi` environment): Re-verifies checksums, aborts if the version already exists on PyPI, and publishes using `pypa/gh-action-pypi-publish` (`skip-existing: false`, `verify-metadata: true`, `print-hash: true`).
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
5. Verify the published release on PyPI (`https://pypi.org/project/datavault/`), the GitHub Release page, and the attached `SHA256SUMS.txt`.

## Duplicate Publication & Recovery

- Never delete, move, or force-push a tag once `publish-pypi` has succeeded.
- Re-running a release for an already published version is blocked both by the explicit PyPI check and `skip-existing: false`.
- If a bad release reaches PyPI, yank the broken version on PyPI and ship a new patch release (e.g., `v0.2.1`).
