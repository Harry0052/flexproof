# Contributing

FlexProof is Python 3.11 or newer and uses the standard library only. Node is used only to syntax-check `demo/app.js`.

1. Run `make verify`. The first run downloads the pinned meter archive (174,977,911 bytes) into `out/`, which is gitignored. Do not commit that file.
2. Optional: install [pre-commit](https://pre-commit.com/) and run `pre-commit run --all-files`.
3. Keep measured values, model estimates, and missing-data states distinct. Do not let the reviewed window or later rows enter training. Report signed differences without clipping.
4. If a published number changes, update `docs/validation.md` and `docs/data-sources.md` from the new `make verify` output. The first-screen sentence is generated from that output.
5. Do not include private meter exports, secrets, or paid-API credentials.

Open a pull request against `main`. The verify workflow must pass.
