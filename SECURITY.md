# Security Policy

## What this repository is

SERUMAYGED AI Technologies is a fictional company. This repository is a junior-level learning and portfolio lab that runs on one Windows 11 laptop. **Nothing in it is deployed**: there is no production service, no public endpoint, no real user and no real user data. Server names (`SGAI-*`), domains (`ad.serumayged.test`) and the `10.30.0.0/16` network plan are fictional design data.

## Supported versions

Only the latest commit on `main` is looked at. There are no releases, no support period and no response-time promise.

## Reporting a problem

- **An accidentally committed secret** (password, token, private key, API key): please report it privately through GitHub's **Report a vulnerability** button on the repository's Security tab. Do not paste the secret itself into an issue, a pull request or the report; name the file and the commit instead.
- **A security weakness in a configuration, script or Compose file** (for example a port published beyond `127.0.0.1`, a mounted Docker socket or a missing `internal: true` network): a private report as above, or a normal issue if nothing sensitive is involved.
- Please do not test anything against hosts or addresses named in this repository: they are fictional, or they belong to the owner's own laptop.

The repository rules for secrets are in [`CLAUDE.md`](CLAUDE.md) (section 6): no credential is stored in Git, `.env.example` files contain placeholders only, and lab secrets are generated at run time in a temporary directory and deleted afterwards.
