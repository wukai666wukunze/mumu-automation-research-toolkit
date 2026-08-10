# Automation Research Toolkit

Automation Research Toolkit is a small, offline-first Python library for
validating evidence and planning safe follow-up work in stateful automation
systems.

It is designed for research and maintainer workflows where a command should
be accepted only when its captured state is fresh, internally consistent, and
bound to the exact build, process, session, generation, and business key that
produced it.

This repository contains no emulator driver, account automation, device
connector, network client, Frida agent, or resource-changing route. It does
not connect to a game or authorize an action. The public interface consumes
JSON fixtures and produces deterministic validation reports.

## Why this exists

Stateful automation is easy to make look successful: a process can exit with
status zero while the intended business effect is unknown, stale, or attached
to the wrong session. This toolkit makes the evidence boundary explicit:

- read-only observations must be fresh and identity-bound;
- resource effects must be checked against one exact business key;
- expected numeric deltas must be verified from before/after snapshots;
- unknown or mismatched evidence is rejected rather than retried or guessed;
- catalog planning produces read-only follow-up plans and never dispatches them.

The ideas are distilled from a larger private automation system. The private
system is intentionally not included here; this repository is the reusable,
offline research core.

## Quick start

Requires Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
\.\.venv\Scripts\python.exe -m automation_research_toolkit validate examples/fixtures/read_only_probe.json
\.\.venv\Scripts\python.exe -m pytest
```

The installed console entry point is also available:

```powershell
art-validate examples/fixtures/resource_action.json
```

The validator exits with code `0` for accepted evidence, `2` for rejected or
unknown evidence, and `1` for malformed input or an invocation error.

## Public interface

```python
from automation_research_toolkit import plan_catalog, validate_document

report = validate_document(document)
plan = plan_catalog(catalog, states)
```

`validate_document` accepts one versioned JSON document with a `kind` of
`read_only_probe` or `resource_action`. It returns a JSON-serializable report
with a stable status, reason, and normalized evidence summary.

`plan_catalog` accepts a fresh catalog and per-domain snapshots. It returns
read-only `inspect` or `refresh` recommendations when a domain is missing,
stale, unknown, or identity-inconsistent. It never starts a process, calls a
device, writes a business state, or retries a command.

See [docs/设计说明.md](docs/设计说明.md) for the corresponding Chinese
design notes and [examples/fixtures](examples/fixtures) for complete inputs.

## Security boundary

Do not place credentials, account exports, runtime logs, screenshots, APKs,
binary dumps, device identifiers, private host paths, or proprietary game
materials in this repository. See [SECURITY.md](SECURITY.md).

The project deliberately rejects unknown evidence. It is safer for a caller to
stop and collect a new scoped observation than to treat an ambiguous result as
success.

## Development

The test suite is offline and fixture-driven:

```powershell
python -m pytest
```

The GitHub Actions workflow runs the same tests on supported Python versions.
It does not start an emulator, access ADB, load a runtime agent, or call an
external service.

## Status

This is an initial public research toolkit (`0.1.0`). It is not an official
OpenAI project and does not imply endorsement by OpenAI or any game vendor.

## License

MIT. See [LICENSE](LICENSE).

