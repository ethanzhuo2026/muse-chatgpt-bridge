# Contributing

A short report about the first point of friction is useful. You can test the
[preview](docs/PREVIEW.md) without signing in to ChatGPT. Choose the installation
template in Issues and report only what you observed. Label simulations.

For suspected exposure of private data or a vulnerability, use the
[private reporting instructions](docs/SECURITY.md). Keep personal data, credentials,
logs, local paths and screenshots out of public issues and pull requests.

## Run the checks

Use a local POSIX filesystem, Python 3.9 or newer, SQLite 3.30 or newer,
system timezone data and a temporary directory where test fixtures can run.
The Python code uses the standard library. Git is needed to check a checkout.
Run these commands at the project root.

```sh
python3 -I -B .github/check_source.py
python3 -I -B -m unittest discover -s tests -v
```

The first command reads tracked paths, or the extracted files outside a checkout.
Stage any newly linked files first. It checks common private data patterns, local
Markdown links, data formats and release versions. Review your diff and history
for personal information too. Pattern checks cannot identify every secret.

The tests exercise temporary installations, removal, simulated CLI responses,
quota decisions, recovery and concurrency. They need no authenticated account.
The workflow runs the same commands on Linux with Python 3.12 and 3.13.

## Propose a change

1. Start from the latest main branch. Keep changes focused and use fictional data.
2. Include a regression test for behavior changes. Cover a failure path, especially
   for permissions, data retention, budget checks or recovery.
3. Update English and Chinese quick starts if the user experience changes.
4. Describe the change, tests run, unverified behavior and upgrade implications.
   Never ask maintainers to run code with their production credentials.

Contribute only material you can share under the [MIT license](LICENSE).
Please follow the [community guidelines](CODE_OF_CONDUCT.md).
