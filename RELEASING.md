# Core67 release procedure

GitHub Actions builds every release from source. Only the release owner can create tags and start these workflows.

## Steps

1. Merge the changes into `master` through a pull request and wait for all checks to pass.
2. Run **Actions → Release image → Run workflow** on `master` with the new version. This builds and checks a candidate without creating a release. Download it from the workflow run within seven days.
3. Test the candidate on the board and review its results. Tag the commit of the candidate, not a later one. Once publication is approved, set `VERSION` to the approved release version and `COMMIT` to the reviewed full commit ID. Stop if the tag exists locally or remotely. Pushing an annotated version tag triggers publication.

   ```bash
   set -eu
   : "${VERSION:?set the approved version}" "${COMMIT:?set the approved commit}"
   git fetch origin master --tags
   test "$(git rev-parse origin/master)" = "$COMMIT"
   remote_tag=$(git ls-remote --tags origin "refs/tags/$VERSION")
   test -z "$remote_tag"
   if git show-ref --verify --quiet "refs/tags/$VERSION"; then exit 1; fi
   git tag -a "$VERSION" "$COMMIT" -m "$VERSION"
   git push origin "refs/tags/$VERSION"
   ```

4. The tag starts **Release image**. It compiles the SDK, checks the images, generates both changelogs, uploads everything to a draft and compares the checksums. It then publishes the release automatically.
5. Download the SDFLASH image from the release, compare it with `SHA256SUMS` and test it on a board.
6. Run **Actions → Record board test** from `master`. Enter the version, the SHA-256 of the tested SDFLASH file, the tests that passed and the functions not tested. The workflow adds `validation.json` and updates `release.json`, `SHA256SUMS` and the release notes.

## Rules

- A new release shows `hardwareBootTest: false` until its own image passes a board test. Another build has a different digest and needs a new test.
- The images of a public release are never replaced. Fix problems in a new version.
- Published tags cannot be moved or deleted.
- If a job fails, rerun it. The tag stays in place. A code change needs a new tag.
- Do not enter serial numbers, addresses or tester names in the workflow inputs.

## Release files

| File | Content |
| --- | --- |
| `Core67-SDFLASH-*.img.xz` | SD card installer |
| `Core67-BURN-*.img.xz` | eMMC user area image |
| `Core67-*.raucb` | Signed A/B update |
| `Core67-*-packages.tsv` | Debian packages and source versions |
| `Core67-*-notices.txt` | BSP source revision and component license notices |
| `CHANGELOG.en.md`, `CHANGELOG.zh.md` | Changelogs generated from the commit messages |
| `release.json` | Metadata used by the developer website |
| `validation.json` | Board test result, added after testing |
| `SHA256SUMS` | Checksums of all files above |

The images use the public TI `custMpk` development key. Products need their own keys, as described in the [README](README.md#92-signing-keys).
