# Contributing

This is a personal learning and portfolio project, so pull requests are not expected and may not be merged. Issues are welcome: questions, corrections to the documents, or a note that something does not work as described.

## Running the offline tests

The tests are static: they read files and check them against each other. They do not start Docker, WSL or any service, and they need no network access. Python 3.12 with the standard library is enough.

```bash
python tests/final_validation.py
```

The same command runs in the `offline-validation` GitHub Actions workflow. A single test file can also be run on its own, for example `python tests/phase_21/test_adr_register.py`.

## Ground rules if you do send a change

- Never commit a password, token, private key or real `.env` file (see [`SECURITY.md`](SECURITY.md)).
- Keep the status labels honest: a configuration that was only checked by the offline tests is `STATICALLY_VALIDATED`, not running. The labels are defined in [`CLAUDE.md`](CLAUDE.md) (section 7).
- Lab Compose files follow [`labs/README.md`](labs/README.md): internal networks, host ports on `127.0.0.1` only, pinned image tags, memory and CPU limits.
