# core-cli

The consumer command-line tool for [CORE](https://github.com/DariuszNewecki/CORE): review
and approve proposals, run checks and fixes on the repository CORE governs, onboard a
repository (BYOR), and work the assisted remediation lane. Its binary is called `core`.

`core-cli` is an HTTP client and nothing more. Every command talks to a **running CORE
API**, using only the routes in CORE's published
[OpenAPI contract](https://github.com/DariuszNewecki/CORE/blob/main/docs/reference/openapi.json);
it does not install or import CORE. The operator tool, `core-admin`, ships separately in
`core-runtime` and covers the CORE installation itself: secrets, vector store, database
sync ([which one do I need?](https://dariusznewecki.github.io/CORE/cli-reference/)).

## Prerequisites

- Python 3.12+
- A reachable CORE API, which itself needs PostgreSQL and Qdrant. See CORE's
  [getting started](https://dariusznewecki.github.io/CORE/getting-started/).

> **No identity over TCP.** CORE's API binds to loopback. A TCP caller is not identified: it
> can read and use the open routes, and gets 403 on every governor act (approving, rejecting
> or running a proposal, onboarding a repository). Those need CORE's Unix socket, below, and
> an account CORE knows as its governor
> ([Turn on your approvals](https://dariusznewecki.github.io/CORE/getting-started/#turn-on-your-approvals)).
> Keep the port on `127.0.0.1`.

## Install

```bash
pip install core-cli
```

Its only dependencies are `typer`, `rich`, `httpx` and `PyYAML`.

## Configure

`core` uses `http://127.0.0.1:8000` unless you point it elsewhere:

```bash
export CORE_API_URL=http://127.0.0.1:8000
```

On the machine running CORE, `core` can use CORE's Unix socket instead of TCP. On that socket the kernel tells CORE who is calling; over TCP it cannot:

```bash
export CORE_API_URL=unix:///absolute/path/to/CORE/var/run/core-api.sock  # installed by install-core.sh
export CORE_API_URL=unix:///run/core/api/api.sock                        # separate accounts per role
```

## Use

```bash
core proposals list                 # proposals awaiting a decision
core proposals show <id>            # risk assessment and planned changes
core lane list                      # delegated findings waiting for assisted remediation
core project onboard <path>         # preview delivering the machinery floor (BYOR)
core project onboard <path> --write # deliver it
core <group> <command> --help       # options for any command
```

Commands that change files or data **preview by default** and act only with `--write`.

## Commands

| Group | What it covers |
|---|---|
| `proposals` | `list`, `show`, `create`, `approve`, `reject`, `execute`, `integrate` |
| `lane` | `list`, `next`, `claim`, `propose`: assisted remediation of delegated findings |
| `project` | `onboard`, `scout`, `promote`: bring a repository under governance (BYOR) |
| `code` | quality and verification: `lint`, `format`, `test`, `check-imports`, `audit-duplicates`, … |
| `symbols` | `audit`, `fix-ids`, `resolve-duplicates` |
| `vectors` | `query`: semantic search over the governed repository |

Every command, option and default is in the generated
[`core` command reference](https://dariusznewecki.github.io/CORE/reference/core/).

## Architecture

The split between the consumer CLI (`core`) and the operator CLI (`core-admin`) is
recorded in
ADR-146, in CORE's
[decision record](https://github.com/DariuszNewecki/CORE/blob/main/.specs/DECISIONS.md):
`core` covers operations on the repository CORE governs; `core-admin` covers the CORE
installation. `tests/test_contract.py` checks every route this client calls against CORE's
OpenAPI contract.

## License

MIT. See [LICENSE](LICENSE).
