# APBS release procedure

## 1. Prepare the release

- Update `VERSION`. The value uses `MAJOR_MINOR_PATCH` format.
- Add the release notes to `docs/releases.rst` under a heading matching the new
  version.
- Update copyright or license dates only where they are no longer accurate.
- Open and merge a pull request into `main`.

## 2. Run a package dry run

- Open the **Build APBS** workflow in GitHub Actions.
- Select **Run workflow** on `main` and leave `fast` unchecked.
- Confirm that all compile, CTest, package, and packaged-example jobs pass for
  Ubuntu, macOS, and Windows.
- Confirm that **Validate Release Inputs** succeeds.
- Download the `release-candidate` artifact and inspect its release notes and
  four ZIP packages: Ubuntu, Intel macOS, Apple Silicon macOS, and Windows.

Manual workflow runs never publish a GitHub release.

### Fast native CI rollout

The optional fast gate requires Ubuntu with and without OpenMP, Windows, and the dedicated PBAM/PBSAM job.
Apple Silicon macOS runs as a separate advisory check, so runner availability does not delay or fail the fast gate.
It does not create release packages or run the packaged examples.
Scheduled and tag builds always use the full matrix.

To trial the fast matrix before merging, manually dispatch **Build APBS** on the rollout branch with `fast` checked.
Confirm **Native CI (manual trial)** passes and packaging jobs are skipped.
Check **Apple Silicon (advisory)** separately; it is not a dependency of the trial gate.
The trial is separate from the pull request checks and does not replace a full release dry run.
Before setting the repository Actions variable `APBS_FAST_CI` to `true`, verify the **Native CI** check on a pull request and make it required in place of the individual native build, packaged-example, and **Validate Release Inputs** checks.
Leave unrelated required checks in place.
Once enabled, the fast matrix is used for pull requests and pushes to `main`.
To revert to full CI, unset `APBS_FAST_CI`; **Native CI** checks the package results too when the full matrix runs.

## 3. Publish the release

After the package dry run passes, create an annotated tag at the tested `main`
commit. The tag must match `VERSION`; for example, `VERSION` value `3_5_0`
requires tag `v3.5.0`.

```shell
git switch main
git pull --ff-only
git tag -a v3.5.0 -m "APBS 3.5.0"
git push origin v3.5.0
```

The tag starts the same three-platform build, test, package, and packaged-example
jobs. After they pass, the workflow creates the GitHub release, converts the
matching section of `docs/releases.rst` to Markdown, and attaches all four ZIP
packages.

## 4. Verify publication

- Confirm that the GitHub release notes and all four ZIP assets are present.
- Download and inspect each published archive.
- Update the APBS release history on `www.poissonboltzmann.org`.
