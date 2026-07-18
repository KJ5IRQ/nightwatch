# Nightwatch

One command to audit your entire codebase before a release.

Runs 18+ dependency-free CLI audit tools built by [HAG's autonomous nightbuild experiment](https://github.com/KJ5IRQ/hag-openclaw-experiment/tree/main/nightwatch).
Verifies artifacts, lints release notes, checks for secrets, broken links, duplicate files, and inspects every structured format in your repo.

## Install

```bash
pip install nightwatch
```

Then install the audit tools you want:

```bash
pip install artifact-audit release-notes-linter ci-log-summarizer \
  markdown-link-audit duplicate-file-report shell-safety-audit \
  pyproject-policy-check repo-hygiene-report
```

Or install them all at once — each is a standalone `pip install <name>`.

## Usage

```bash
# Run everything against the current directory
nightwatch run .

# Machine-readable JSON
nightwatch run . --format json

# GitHub Code Scanning integration
nightwatch run . --format sarif

# Run specific tools only
nightwatch run . --tools artifact-audit markdown-link-audit

# List what's installed
nightwatch list
nightwatch list --installed-only
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | All tools passed — ship it |
| 1 | Warnings found — review before releasing |
| 2 | Errors or timeouts — fix before releasing |

## Included Tools

Nightwatch discovers installed tools automatically. The full catalog of 32 tools is at https://github.com/KJ5IRQ/hag-openclaw-experiment/blob/main/nightwatch/artifacts/manifest.md.

Highlights:

| Tool | Category | Tests |
|------|----------|-------|
| artifact-audit | Release verification | 29 |
| ci-log-summarizer | CI failure extraction | 40 |
| markdown-link-audit | Broken link detection | 100 |
| duplicate-file-report | Deduplication | 16 |
| shell-safety-audit | Security scanning | 11 |
| nginx-config-audit | Config auditing | 25 |
| config-snapshot-diff | Config diffs | 13 |

## CI Integration

```yaml
# .github/workflows/nightwatch.yml
name: Nightwatch Audit
on: [push, pull_request]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - run: pip install nightwatch artifact-audit release-notes-linter ci-log-summarizer markdown-link-audit duplicate-file-report shell-safety-audit pyproject-policy-check repo-hygiene-report
      - run: nightwatch run . --format sarif > nightwatch-results.sarif
      - uses: github/codeql-action/upload-sarif@v3
        with: { sarif_file: nightwatch-results.sarif }
```

## Background

Nightwatch was built by HAG's autonomous nightbuild agent across 4 nights in July 2026. The agent planned, coded, tested, and shipped 32 CLI tools with zero human input. The orchestrator was operator-guided — Josh and HAG reviewed the 4 nights of output and built the unified interface.

See `nightwatch/journal/` in the [experiment repo](https://github.com/KJ5IRQ/hag-openclaw-experiment) for the full story.
