# Privacy and branches

## Important

On GitHub, **every branch in a public repository is public**. A branch named `private` does **not** hide content. Real secrets need:

- a **private repository**, or
- files that are **never pushed** (gitignored / local only)

This repo (`mem-constant`) is intended to stay **private** for full history and ledgers.

## Branches

| Branch | Purpose |
|--------|---------|
| `main` | Full private working tree (minus secrets / runtime state). |
| `public` | Anonymized snapshot suitable if you later open-source a subset. |

## Before making the repo public

1. Run the privacy scan and review the report
2. Confirm no secrets, tokens, Discord IDs, or live Tailscale IPs
3. Prefer a **new public repo** that only contains `public` history, instead of flipping this repo to public (history may still contain old PII)

## Local workshop folder

A Pixel/adb workshop tree is **not** the same tree as this hub repo. Do not force-merge large firmware images into this repository.
