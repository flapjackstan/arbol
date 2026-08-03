# Releasing

**A version number on PyPI can never be reused**, even after deleting the
release. If `0.2.0` goes up broken, the fix ships as `0.2.1`. Everything below
is shaped by that asymmetry.

The distribution is **`arbol-tree`**; the import name and command are `arbol`.
`arbol` on PyPI is an unrelated package.

## The normal path: push a tag

`.github/workflows/release.yml` does the release. Bump, commit, tag:

```bash
uv version --bump minor
```

```bash
git commit -am "release 0.2.0" && git push
```

```bash
git tag -a v0.2.0 -m "arbol-tree 0.2.0" && git push origin v0.2.0
```

The tag push runs four jobs in order, each gating the next:

1. **test** — the suite plus ruff on 3.11, 3.12, 3.13 and 3.14
2. **build** — checks the tag matches `pyproject.toml`, then `uv build` and
   `twine check`
3. **publish** — uploads to PyPI over Trusted Publishing
4. **github-release** — `gh release create` with the artifacts attached

Nothing reaches PyPI unless every test passes, and a tag that disagrees with
the project version fails the build rather than publishing something nobody
asked for.

The version bump and the tag stay manual on purpose. Those are the decisions;
everything after them is mechanical.

### One-time setup for it

Add the Trusted Publisher at **pypi.org → arbol-tree → Manage → Publishing**:

| Field | Value |
| --- | --- |
| Owner | `flapjackstan` |
| Repository | `arbol` |
| Workflow name | `release.yml` |
| Environment | `pypi` |

That is what lets the workflow authenticate with a short-lived OIDC token
instead of an API token kept as a repository secret — nothing long-lived exists
to leak, and there is nothing to rotate.

Optionally add required reviewers to the `pypi` environment under
**Settings → Environments**. The run then pauses before the upload and waits for
your approval — a last look while the decision is still reversible.

### When it fails

- **Tests fail** — nothing was published; fix, delete the tag
  (`git push --delete origin v0.2.0`), and tag again.
- **Tag/version mismatch** — the build job says so explicitly. Same fix.
- **Publish fails on authentication** — the Trusted Publisher entry does not
  match. All four fields above are exact, including the environment name.
- **Publish succeeded but a later job failed** — the PyPI upload is done and
  permanent. Do not re-tag; finish by hand with `gh release create`.

## Doing it by hand

Still worth knowing: this is the path for a first release of a new
distribution, for rehearsing packaging changes on TestPyPI, and for finishing a
release whose automation broke partway.

### One-time setup

1. A PyPI account, and a separate **TestPyPI** account — they are different
   sites with separate registrations and separate tokens.
   - <https://pypi.org/account/register/>
   - <https://test.pypi.org/account/register/>
2. Enable 2FA on both. PyPI requires it for uploads.
3. Create an API token on each. Scope it to this project once the project
   exists; the first upload needs an account-wide token, since the project is
   not there yet to scope against.

Tokens are passwords. Keep them out of the repo and out of your shell history —
prefer an environment variable read from a password manager. The automated path
above needs no token at all, which is the better reason to use it.

### Pre-flight

Everything green, from the project directory:

```bash
uv run pytest
```

```bash
uv run ruff check .
```

```bash
uv run ruff format --check .
```

Then confirm the version is the one you mean to publish. `uv version` reads it,
and `--bump` edits `pyproject.toml` in place:

```bash
uv version
```

```bash
uv version --bump patch
```

Check `[project.urls]` points at a repo that exists. Those links are baked into
the published metadata and cannot be corrected without a new version.

### Build

Always from a clean `dist/`, so a stale artifact from an earlier version cannot
be uploaded by a glob:

```bash
rm -rf dist && uv build
```

Validate the metadata and the README rendering before anything leaves the
machine:

```bash
uvx twine check dist/*
```

Both files must say `PASSED`.

### Rehearse on TestPyPI

Upload to TestPyPI:

```bash
uv publish --publish-url https://test.pypi.org/legacy/ dist/*
```

It will prompt for credentials; the username is `__token__` and the password is
the TestPyPI token, including its `pypi-` prefix. To avoid the prompt:

```bash
UV_PUBLISH_TOKEN="pypi-..." uv publish --publish-url https://test.pypi.org/legacy/ dist/*
```

Now install it back in a throwaway environment, which is the part that actually
catches packaging mistakes:

```bash
uv venv /tmp/arbol-check && uv pip install --python /tmp/arbol-check/bin/python --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ arbol-tree
```

The two index flags are both needed. `--index-url` points at TestPyPI for
`arbol-tree` itself; `--extra-index-url` lets `rich` and `typer` resolve from
real PyPI, where TestPyPI's copies are stale or missing.

Then confirm it actually runs, rather than merely installing:

```bash
/tmp/arbol-check/bin/arbol .
```

```bash
/tmp/arbol-check/bin/python -c "import arbol; print(arbol.__version__)"
```

That last line is a real check, not a formality: `arbol/__init__.py` looks up
the version under the distribution name `arbol-tree`, and falls back to
`0.0.0.dev0` when the lookup fails. Seeing `0.0.0.dev0` means the packaging is
wrong even though the install appeared to succeed.

Finally, open the TestPyPI project page and read it as a stranger would —
the README renders there exactly as it will on PyPI, and the sidebar links come
from `[project.urls]`.

### Publish for real

Only once the TestPyPI copy installs, runs, and reads correctly:

```bash
uv publish dist/*
```

Same credentials rule: username `__token__`, password the **PyPI** token — not
the TestPyPI one. `uv publish` defaults to real PyPI, so there is no URL flag
here; that default is what makes the TestPyPI command the one that needs the
explicit `--publish-url`.

Verify from a clean environment, this time with no index flags at all:

```bash
uvx --from arbol-tree arbol --version
```

Then tag the commit that produced it:

```bash
git tag -a v0.1.0 -m "arbol-tree 0.1.0" && git push origin v0.1.0
```

### Cut the GitHub release

The tag records *which commit* shipped. The release is the human-facing side of
it — notes, and downloadable artifacts on the repo's Releases page. Tag first;
`gh release create` expects the tag to already be pushed.

Attach the same files that went to PyPI, so anyone can verify the two match:

```bash
gh release create v0.1.0 --title "v0.1.0" --generate-notes dist/*
```

`--generate-notes` writes the notes from the commits since the previous tag,
which is why the first release reads thinner than later ones — there is no
earlier tag to diff against.

To review the notes before they go public, draft it first and publish from the
web UI once it reads well:

```bash
gh release create v0.1.0 --title "v0.1.0" --generate-notes --draft dist/*
```

Write the notes yourself instead with `--notes "..."`, or `--notes-file
CHANGELOG.md`. Since the tag above is annotated, `--notes-from-tag` reuses the
message you already wrote for it rather than making you write it twice. For a
pre-release, add `--prerelease` so it does not show as *Latest*.

Check it landed:

```bash
gh release view v0.1.0
```

A release is editable and deletable, unlike a PyPI version — `gh release edit`
and `gh release delete` both work after the fact. Only PyPI is one-way.


## If something is wrong after upload

You cannot overwrite a version. Yanking (`pip install` skips a yanked release
unless it is pinned exactly) is the tool for a broken release that is already
out — it is reversible, where deleting is not. Either way the fix goes out as a
new version number.
