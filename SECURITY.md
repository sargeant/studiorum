# Security policy

## Reporting a vulnerability

Report it privately through [GitHub's security advisory form](https://github.com/sargeant/studiorum/security/advisories/new), not in a public issue. Include the version or commit, what an attacker could do, and the steps or input file that show it.

## Supported versions

Fixes go into `develop` and the next release. Older releases don't get them.

## What to know when running studiorum

- The MCP server has no authentication of its own. If you serve it over HTTP beyond your own machine, put a proxy that handles access in front of it.
- Homebrew files are input you choose to trust. If a crafted one can run code or read files outside its own content, please report it.

## Dependencies

`pip-audit` checks the locked dependencies every week and on pull requests that change them. Advisories we have looked at and ignored are in [`scripts/pip-audit-ignore.txt`](scripts/pip-audit-ignore.txt), each with a reason and a review date.
