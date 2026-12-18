# Verify the original Block F delivery

The [Block F v1.0 release](https://github.com/susayold/financial-risk-analytics-portfolio/releases/tag/block-f-v1.0-final)
and the current live site are different review surfaces. The original release
tag points to `3b440a3791381022f607a87f272399a36d112e5e`. Its manifest and
artifact index certify the 40 listed historical Git files, not later edits to
the public pages.

Start at the [current CRD.PI overview](https://susayold.github.io/financial-risk-analytics-portfolio/).
Its Delivery tile opens the [current architecture page](https://susayold.github.io/financial-risk-analytics-portfolio/architecture/),
not the historical package. **Original Block F v1.0 release notes** opens the
GitHub announcement, whose live-site link still points to the current website.
**Archived artifact index · 40 files (CSV)** opens the
[pinned inventory](https://raw.githubusercontent.com/susayold/financial-risk-analytics-portfolio/3b440a3791381022f607a87f272399a36d112e5e/block-f/BLOCK_F_PUBLIC_ARTIFACT_INDEX.csv)
directly. The CSV lists paths, byte lengths and SHA-256 digests; it is not a
download of the listed files.

Run from a Git clone:

```sh
git fetch origin tag block-f-v1.0-final
python -B -m scripts.verify_block_f_archive
python -B -m scripts.verify_block_f_archive --compare-ref HEAD
```

The first check compares every listed size and SHA-256 against the pinned tag
without running a build. The second additionally compares another committed
tree with the *same* archived index. For main at `be41f412`, the archived tag
matches 40 of 40 files; main matches 29 of 40. The changed paths are reported
separately as `DIFFERS_FROM_ARCHIVE`, without failing the historical check.
Exit 1 means the *tag's* listed bytes did not match; exit 2 means the requested
evidence or reference could not be verified. Neither comparison modifies
your checkout, the tag, the manifest, or a release.

This verifies archived bytes only. It does not validate current website
delivery, an organizational signature, original analytical results, or a
production/regulatory claim.
