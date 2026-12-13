# Desktop distribution

The game uses `1.0.0-rc.1` in [project.godot](../client/project.godot). The Python package retains its independent version. Candidate tags start with `v`. Keep the game version, platform metadata in [export_presets.cfg](../client/export_presets.cfg), notes and archive names aligned.

## Recommended path · GitHub Actions

1. **Choose the audience.** Releases inherit repository access. Use the private project for internal testing. For public downloads with private source, review distribution rights and create a separate public releases repository. The Windows and Linux packages contain the Python simulation source and all builds contain scenario data. Review this before sharing any binary.
2. **Integrate the candidate.** Review the commits on a branch and merge them into the default branch. The [workflow](../.github/workflows/release.yml) must exist on that branch. Keep the archives out of the Git history.
3. **Run a rehearsal.** In **Actions → Desktop release candidate → Run workflow**, select the reviewed branch and leave **draft** off. The build job downloads the pinned editor and templates, checks their SHA-512 digests, runs the source tests and produces the desktop archives. A second job extracts each archive on the matching OS and starts all 28 missions and three sandbox maps. Download the **PatchPanel-desktop** artifact to inspect the results.
4. **Tag the reviewed revision.** From a clean checkout of that exact commit, create and push the annotated tag below. If a candidate already exists, bump the version and issue a new tag. Preserve every previously distributed tag.
5. **Create the draft.** Trigger the workflow on the tag using the command below. After the native checks, the final job checks the tag against the game version and commit. It creates a draft prerelease with the [notes](release-notes.md), the three archives and SHA256SUMS. This job needs repository contents write permission. It never clicks Publish.
6. **Review and distribute.** In **Releases → Edit**, confirm that the selected tag, notes, asset sizes and checksums match. Leave **Set as a pre-release** selected. Click **Publish release** only when testers should receive the candidate. A draft is visible to maintainers with the appropriate permission.
7. **Promote separately.** After the checks in the [audit](audit.md), set the game to `1.0.0`, update the platform versions, sign the builds and regenerate checksums after signing. Run the workflow with **draft** off. Verify the signed final archives again. Use a new `v1.0.0` tag and a separate draft without the prerelease flag. The automated draft job deliberately accepts RC tags only.

```sh
git status --short
git log -1 --oneline
git tag -a v1.0.0-rc.1 -m "PatchPanel 1.0.0 release candidate 1"
git push origin refs/tags/v1.0.0-rc.1
gh workflow run release.yml --ref v1.0.0-rc.1 -f draft=true
gh run list --workflow release.yml --limit 3
```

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
python tools/smoke_clean_install.py dist/releases/PatchPanel-1.0.0-rc.1-Linux-x86_64.tar.gz
python tools/smoke_clean_install.py dist/releases/PatchPanel-1.0.0-rc.1-Windows-x86_64.zip
```

Each native test runs the exported executable with `--headless -- --verify-package` from outside the game folder. Success requires a fresh world and matching role for every scenario, plus all sandbox presets. The final marker is `PATCHPANEL_PACKAGE_OK 31`. The `--contents-only` switch checks a foreign Windows or Linux archive without starting it. It cannot certify playability.

## Manual GitHub draft

Use this route if the packages have already been checked on each native OS. In a checkout matching the pushed tag, run the following once. Do not combine this with the workflow's draft option.

```sh
(cd dist/releases && shasum -a 256 -c SHA256SUMS)
gh release create v1.0.0-rc.1 \
  dist/releases/PatchPanel-1.0.0-rc.1-macOS-arm64.zip \
  dist/releases/PatchPanel-1.0.0-rc.1-Windows-x86_64.zip \
  dist/releases/PatchPanel-1.0.0-rc.1-Linux-x86_64.tar.gz \
  dist/releases/SHA256SUMS \
  --draft --prerelease --verify-tag \
  --title "PatchPanel 1.0.0-rc.1" --notes-file docs/release-notes.md
```

On Windows use `Get-FileHash -Algorithm SHA256 <archive>` and compare against SHA256SUMS. On Linux use `sha256sum --check SHA256SUMS`. Never replace a published archive silently. Document the fix and make a fresh release.

## Public distribution

For an external Mac release sign bundled code and the application with Developer ID, enable the hardened runtime as appropriate, notarize, staple and verify on a clean Mac. Sign Windows executables with Authenticode where available. Do not ask players to disable OS protections. Review all redistributable components and service notices. If your source must stay private, the portable runtime layout needs a separate code-distribution review.

[GitHub releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) · [Release CLI](https://cli.github.com/manual/gh_release_create) · [Manual workflow runs](https://cli.github.com/manual/gh_workflow_run) · [Godot macOS export](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_macos.html)
