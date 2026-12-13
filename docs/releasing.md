# Desktop distribution

[Download RC2](https://github.com/0xBrdn/PatchPanel/releases/tag/v1.0.0-rc.2) · [Native checks for RC2](https://github.com/0xBrdn/PatchPanel/actions/runs/49129362203) · [Release history](https://github.com/0xBrdn/PatchPanel/releases)

Use `main` for integrated work. Each published build belongs to an immutable annotated tag. The version in [project.godot](../client/project.godot) identifies the game. The Python package has an independent version. **RC2 already exists.** New commits on `main` do not update previously published binaries.

## Keep the history tidy

1. Start a short-lived topic branch from up-to-date `main`. Keep source, tests and related documentation together. A local `git fetch --prune` clears stale tracking references.
2. Run the [regressions](architecture.md#regressions) and review the diff. Merge the reviewed change into `main`. A squash merge suits a series of small work-in-progress commits.
3. Before deleting a branch, check `git log --oneline origin/main..origin/<branch>`. For a squash merge, verify the merged pull request and resulting diff, since the original commit IDs will differ.
4. Delete the integrated branch from GitHub and run `git fetch --prune` again. Keep release tags. If a checkout predates a history rewrite, save any local work and compare it with a fresh clone before integrating changes.

## Rehearse a desktop build

Run the [desktop workflow](../.github/workflows/release.yml) on the reviewed revision with **draft** off. This uploads the three packages and SHA256SUMS as the **PatchPanel-desktop** Actions artifact. The native jobs unpack the archives and load the 28 missions and three sandbox maps. A rehearsal leaves the release list untouched.

```sh
gh workflow run release.yml --ref main -f draft=false
gh run list --workflow release.yml --limit 3
```

## Publish a new candidate

Update the game version, [platform metadata](../client/export_presets.cfg), [notes](release-notes.md) and links for the new build. Rehearse that revision, review the [acceptance checks](audit.md) and confirm the commit in Actions. From the clean checkout of that revision, run the following in Bash with an authenticated GitHub CLI.

```bash
set -euo pipefail
git fetch origin --tags --prune
test -z "$(git status --porcelain)"
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
version=$(sed -n 's|^config/version="\(.*\)"$|\1|p' client/project.godot)
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+-rc\.[0-9]+$ ]]
tag="v$version"
git tag -a "$tag" -m "PatchPanel $version"
git push origin "refs/tags/$tag"
gh workflow run release.yml --ref "$tag" -f draft=true
```

An existing tag stops this sequence. The workflow checks the tag, commit, version, native launches and checksums before creating a **draft prerelease**. Add the [press assets](trailer.md) separately if the cut changed. Review the tag, notes, audience and attached files in GitHub before publishing. Private releases inherit repository access.

SHA256SUMS covers the three game archives. Use `Get-FileHash -Algorithm SHA256 <archive>` in PowerShell, `shasum -a 256 <archive>` on macOS or `sha256sum <archive>` on Linux. Compare the result with the line for that archive.

## Local build

Build all three archives on an Apple Silicon Mac with native CPython 3.12, Xcode Command Line Tools, Godot 4.7.2 stable and its matching export templates. The [checksums](../packaging/Godot-SHA512SUMS) cover the official editor archive and templates. Use the regular Godot build. Run these commands from the repository root in an isolated virtual environment.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r packaging/requirements.txt -e '.[test]'
python tools/build_campaign_pack.py
git diff --exit-code client/menu/campaign_pack.json
python tools/license_audit.py
python -m pytest -q
godot --headless --path client --import
python tools/run_client_tests.py
python tools/build_release.py
(cd dist/releases && shasum -a 256 -c SHA256SUMS)
python tools/smoke_clean_install.py dist/releases/*macOS-arm64.zip
```

The [builder](../tools/build_release.py) stages files in a temporary directory, then writes `dist/releases/`. For macOS, PyInstaller collects a local simulation alongside its shared libraries. The application contains the arm64 slice of the official Godot template. The build is ad hoc signed locally. For Windows and Linux, the builder extracts platform-native CPython and binary wheels from a [pinned manifest](../packaging/portable-runtimes.json). Each dependency is verified before extraction. No downloads happen during play. The export presets alone produce an incomplete distribution.

The [archive checker](../tools/smoke_clean_install.py) requires a maintainer's Python 3.12 installation. **Players need only the extracted game.** Keep SHA256SUMS next to the file while checking it. Use a clean test account. On each target system run the checker with the archive for that system.

```sh
python tools/smoke_clean_install.py dist/releases/PatchPanel-*-Linux-x86_64.tar.gz
python tools/smoke_clean_install.py dist/releases/PatchPanel-*-Windows-x86_64.zip
```

Each native test runs the exported executable with `--headless -- --verify-package` from outside the game folder. Success requires a fresh world and matching role for every scenario, plus all sandbox presets. The final marker is `PATCHPANEL_PACKAGE_OK 31`. The `--contents-only` switch checks a foreign Windows or Linux archive without starting it. It cannot certify playability.

## Public distribution

The automated draft job accepts RC tags only. For a stable build, use a new version, repeat the native checks on the final signed packages, regenerate the hashes and create a separate release. Review its audience before publishing. Windows and Linux archives include simulation source. All builds include scenario data.

For an external Mac release sign bundled code and the application with Developer ID, enable the hardened runtime as appropriate, notarize, staple and verify on a clean Mac. Sign Windows executables with Authenticode where available. Do not ask players to disable OS protections. Review all redistributable components and service notices. If your source must stay private, the portable runtime layout needs a separate code-distribution review.

[GitHub releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) · [Release CLI](https://cli.github.com/manual/gh_release_create) · [Manual workflow runs](https://cli.github.com/manual/gh_workflow_run) · [Godot macOS export](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_macos.html)
