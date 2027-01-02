# bibliofabric-monitor

An external contract monitor for scholarly metadata APIs. It sends bare
HTTP requests with httpx, repeats the equivalent calls through the
bibliofabric client, and stores every run as evidence. Comparing the two
views separates upstream contract changes from library regressions.

The package is a workspace member of this repository but ships in no
release: the publish job builds `--package bibliofabric` only, and
nothing here is uploaded to PyPI.

## Install and run

Run everything from the repository root:

```bash
uv sync --all-packages --all-groups
uv run bibliofabric-monitor list
uv run bibliofabric-monitor run --suite all --apis openalex,crossref \
    --run-id my-run --out ~/.local/share/bibliofabric-monitor/runs/my-run
uv run bibliofabric-monitor compare RUN_A RUN_B
uv run bibliofabric-monitor report --runs-dir <store>/runs --out docs/monitor
uv run bibliofabric-monitor guard --run-dir <run-dir>
```

Credentials come from environment variables and the repository root
`.env` (git-ignored); the `--env` flag overrides the location. Real
environment variables override file values. The monitor reads the
values, never prints them, and redacts known credential names before
writing anything to disk. Redaction removes values by name; it cannot
catch a credential embedded in an unexpected field, so a fail-closed
scan (below) checks every run before it is published. Set
`MONITOR_MAILTO` to a project contact (for example the repository's
configured address, or a CI variable), not a personal one. Its value is
allowed only in the `User-Agent` request header; anywhere else in a run
directory the guard reports it as a leak.

The nightly GitHub Actions run (`.github/workflows/monitor.yml`) passes
the repository secrets as environment variables to the run step and the
guard step only; the setup actions never see them. The workflow lists
every credential name the bibliofabric settings read; add a repository
secret under the same name to enable it. An API whose required
credential is absent is excluded from the run with a reason instead of
failing; `list` shows the exclusions. The guard scans for every value
whose name matches the credential pattern in `transport.py`.

Non-secret host overrides are passed via repository variables rather than
secrets: `DATAVERSE_BASE_URL` overrides the Dataverse monitor host
(default `https://dataverse.harvard.edu/api/v1`) for both raw probes and
`DataverseClient` calls. Harvard Dataverse throttles or blocks anonymous
requests from cloud IPs with HTTP 429 or HTTP 403, so CI can set the
`DATAVERSE_BASE_URL` repository variable to another public Dataverse
installation (such as `https://dataverse.nl/api/v1` or
`https://borealisdata.ca/api/v1`), or keep Harvard and set the
`DATAVERSE_API_KEY` secret (sent as `X-Dataverse-key`). The monitor sends
the key to whichever host is configured, so a key must belong to that
host: when you change `DATAVERSE_BASE_URL`, replace or remove the key. Because `DATAVERSE_BASE_URL` is
public configuration, it is not loaded into `credentials` and is not
passed to the secret guard step.

Commands:

- `list` prints each included API with its battery size, and the excluded
  APIs with their reasons.
- `run --suite battery|targeted|all --apis all|a,b --out DIR --run-id ID
  [--concurrency N]` runs against the live APIs. APIs run concurrently
  (default 6); requests within one API are sequential and paced to the
  API's `min_interval`.
- `compare RUN_A RUN_B [--out DIR]` joins two runs and writes
  `compare.json` and `compare.md`.
- `report --runs-dir DIR --out docs/monitor [--data-ref REF]` generates the
  browsable Markdown report (overview, one page per API, glossary) from a
  run store. Data links point at the `monitor-data` branch on GitHub;
  pass `--data-ref` with a commit to pin them. Deployed with the docs on
  every nightly run.
- `guard --run-dir DIR` scans every file in a run directory, including
  decompressed gz bodies, for every credential value (and its
  URL-encoded and base64 variants) and for every contact address. The
  `User-Agent` header in `requests.jsonl` is the one allowed place for a
  contact address. It exits 1 on any hit; the nightly workflow deletes
  the run and fails without publishing in that case, and every local
  `run` invocation runs the same scan on itself at the end.

## Run directory layout

| File | Contents |
|---|---|
| `run.json` | run id, suite, UTC start and end, host, monitor version, bibliofabric version and worktree git SHA, Python version, credentials present (names only), included and excluded APIs with reasons |
| `requests.jsonl` | one row per HTTP request: probe ref, attempt, method, redacted URL and params, redacted response headers (without Set-Cookie), status, body sha256, size, elapsed ms, and a redacted 500-byte body excerpt only when the API's license allows excerpts |
| `raw/<sha256>.gz` | the raw response bodies, deduplicated by hash |
| `results.jsonl` | one classified row per probe: raw outcome, silent kind, client outcome, matched expectations, details (credentials scrubbed) |
| `summary.json` | per-probe outcome counts and silent and inconclusive rates over applicable APIs, and a per-API profile |
| `compare/` | `compare.json` and `compare.md` versus the previous run, when written |

Nightly runs are published to the orphan `monitor-data` branch:
`runs/<run-id>/` holds the run directories, `runs/raw/` holds one
shared body pool across runs, and `index.json` lists the runs. Raw
bodies exist only for sources whose license allows excerpts (CC0).

## Backlog

Work on this list is not release-blocking. Pick from the top.

### Probes to add

One targeted probe each, no new credentials:

- datacite: a junk DOI and an unresolvable prefix.
- opencitations: an empty citation list for a well-formed DOI.
- europepmc: an invalid external-id query shape.
- openlibrary: an edition key with a trailing slash.
- wikidata: a malformed entity id (P2 covers the size clamp).
- dblp: a query with only stop words (zero hits).

### Classifier gaps

Places where the bare classifier returns something weaker than the
contract deserves:

- hkdir P6 answers 204 with no body; the count extractor cannot read
  anything, so the row lands on the inconclusive side.
- viaf P3 has documented_max 250 against a requested 10, so the clamp
  path cannot fire; the row always reads honored.
- dblp answers an anti-bot page with HTTP 202 and `text/html` (checked
  2026-12-19), so every battery row reads transport errors, not the
  gate. The `api.dblp.org` v1 endpoint needs a challenge-safe approach
  before its battery means anything.
- crossref answers a deep-offset request with a cursor echo; the
  next-link check can misread the echo as a clamp signal
  (classify.py, the p4 next-link branch).
- OAI_PMH resumption tokens and SRU startRecord use response-side
  paging; the offset extractor covers only request-side offsets, so
  those P4 rows read honored without checking.
- A battery whose API key is missing or refused reads inconclusive
  across the board. semanticscholar answered 403 to every request on
  2026-12-20 with the key from `.env` set, so that key needs replacing.

### Alerts wanted

The nightly gate fails only on the rules listed in the gate header.
Worth adding as data lands:

- a new contract break that repeats across two runs (NEW_CONTRACT_BREAK
  is printed, not fatal, today).
- a battery change repeated in the same direction twice.
- an api_crash row or an API missing from a run (an API-wide crash
  produces one api_crash row today; the gate does not see it).
- an inconclusive jump: a probe inconclusive in the new run when it was
  definite in the baseline.

### Known recording gaps

- The client leg records outcomes but not the requests the client sent,
  so a silent client answer cannot be replayed from the run data.
- Schema and help endpoints are not diffed; a new required field or a
  renamed filter on an upstream API surfaces only as a client error.

## The battery: six uniform probes

Each included API runs the same six probes.

- **P1** sends an invalid value for a typed filter (date, year, number,
  boolean, or enum; never free text, where zero hits is a correct
  answer). Equal count to the unfiltered baseline within 0.1 percent is
  SILENT ignored_filter; zero is SILENT false_empty. A count above the
  baseline is INCONCLUSIVE, because a filter can only narrow and the two
  answers came from copies of the index that disagree.
- **P2** misspells a real filter key. Equal to unfiltered is SILENT
  ignored_filter; equal to the correctly filtered baseline is
  INCONCLUSIVE autocorrected.
- **P3** requests about ten times the documented maximum page size, on a
  query whose total exceeds the request. Fewer items with no echoed page
  size and no next link is SILENT clamp; a disclosed cap is
  SIGNALLED_CLAMP.
- **P4** pages past the documented window. At least 50 percent overlap
  with the first page is wrap; with the last in-window page is repeat; an
  empty answer whose reported total still exceeds the offset is
  empty_past_window; new IDs is HONORED. An empty answer that reports no
  total is INCONCLUSIVE: nothing shows whether the page lay past the end of
  the result set or past a silent cap.
- **P5** looks up a syntactically valid nonexistent ID on a by-ID route.
  A 2xx empty or null answer with no error is SILENT empty_lookup.
- **P6** reads the quota headers of an ordinary 200. Descriptive only.

The runner sends each case's named baseline requests first (`unfiltered`,
`filtered`, `first_page`, `last_in_window_page`), and reuses identical
baseline requests across cases within one API.

## Spec modules

Each API gets one module `bibliofabric_monitor/specs/<api>.py` exposing
`BATTERY: ApiBattery` and `TARGETED: list[TargetedProbe]`. The registry
imports every module in that package and validates that `BATTERY.api`
matches the module name and every targeted probe carries the same `api`.
`REQUIRED_CREDENTIALS` in `specs/__init__.py` names the credentials an
API cannot run without; when one is missing, the API is excluded with a
reason instead of probing blind.

### Contract types (`bibliofabric_monitor.spec`)

- `Probe`: the StrEnum P1 to P6.
- `ErrorConvention`: HTTP_STATUS, OAI_PMH, SRU, GRAPHQL, SPARQL,
  AD_HOC_BODY. Errors inside a 200 body count as protocol-native and
  conformant for OAI_PMH, SRU, GRAPHQL, and SPARQL; AD_HOC_BODY errors
  inside a 200 classify as BODY_SIGNALLED.
- `Req(method, url, params, headers, json, data)`: one bare request. The
  runner merges the battery's auth into every request, so `params` holds
  only what the probe needs.
- `ApiBattery`: `api`, `error_convention`, `auth` (callable from the
  credentials mapping to `AuthResult(params, headers)`, or None),
  `min_interval` seconds, `license_allows_excerpt` (true only for CC0
  sources; when false, upstream body fragments such as `body_error`,
  warnings text, and exception messages are dropped from the row as
  well), `follow_redirects` (only where the API's contract needs it),
  five extractors, and `cases`.
- The extractors read a `RecordedResponse`: `count` (items or reported
  total), `ids` (record identifiers of the page), `native_error` (the
  error string the 200 body reports, or None), `echoed_page_size`, and
  `has_next_link` (next link, cursor, or page marker). Extractors may
  raise; the runner records the failure as inconclusive.
- `BatteryCase`: `probe`, `request`, `baselines`, `requested_size`,
  `documented_max`, `window`, `na_reason` (marks a probe that does not
  apply), `client_call` (async callable returning `ClientObservation`,
  or None), `expected_client_outcome`, and `notes`.
- `TargetedProbe`: `probe_id` (`<api>.<slug>`, stable across runs),
  `api`, `item_ids` (optional metadata; whatever IDs the probe covers),
  `description`, `expected_upstream_defect`, `expected_client_outcome`,
  `raw` (async, takes `ProbeContext`, returns `Observation(reproduced,
  details)`), `client` (async, returns `ClientObservation`, or None),
  and `repeats` (default 1).
- `ProbeContext`: `client` (the recording, rate-limited httpx client;
  use it for bare requests so each lands in `requests.jsonl`),
  `credentials` (the loaded credential mapping), and `api`.
- `ClientOutcome`: CLIENT_GUARDED (raised before sending, for example a
  ConfigurationError), CLIENT_RAISED (a bibliofabric exception from the
  response), CLIENT_RETURNED_CORRECT, CLIENT_RETURNED_SILENT,
  CLIENT_ERROR_UNTYPED (a non-bibliofabric exception; a library bug),
  CLIENT_NA.

Build client calls from the credentials mapping, for example
`OpenAlexClient(OpenAlexSettings(api_key=credentials.get("OPENALEX_API_KEY"), _env_file=None))`,
and close them with `async with`. Exceptions propagate: the runner maps
them to CLIENT_GUARDED, CLIENT_RAISED, or CLIENT_ERROR_UNTYPED. The
runner scrubs every string in `details`, `notes`, and `client_note`
with the shared redaction before writing a row.

### Authoring template

```python
"""The <api> conformance battery and targeted probes."""

from collections.abc import Mapping

from bibliofabric.<api> import <Api>Client          # if the case has client calls
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery, AuthResult, BatteryCase, ClientObservation,
    ErrorConvention, Observation, Probe, ProbeContext, Req, TargetedProbe,
)
from bibliofabric_monitor.transport import RecordedResponse

WORKS = "https://api.example.org/v1/works"


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    value = credentials.get("EXAMPLE_API_KEY")
    return AuthResult(params={"api_key": value}) if value else None


def _count(response: RecordedResponse) -> int | None:
    return response.json().get("total")


def _ids(response: RecordedResponse) -> list[str]:
    return [str(item.get("id")) for item in response.json().get("results", [])]


def _native_error(response: RecordedResponse) -> None:
    return None  # the API signals errors by status only


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with Client(context.credentials) as client:
        record = await client.works.get("example-missing-id")
    return ClientObservation(count=1, ids=[str(record.id)], note="works.get(missing)")


BATTERY = ApiBattery(
    api="<api>",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=_auth,                      # or None for an open API
    min_interval=1.0,
    license_allows_excerpt=False,    # true only for CC0 sources
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=WORKS, params={"year": "notanumber", "page_size": "1"}),
            baselines={"unfiltered": Req(url=WORKS, params={"page_size": "1"})},
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=WORKS, params={"yaer": "2024", "page_size": "1"}),
            baselines={
                "unfiltered": Req(url=WORKS, params={"page_size": "1"}),
                "filtered": Req(
                    url=WORKS, params={"year": "2024", "page_size": "1"}
                ),
            },
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=WORKS, params={"page_size": "1000"}),
            requested_size=1000,
            documented_max=100,
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=WORKS, params={"offset": "20000", "page_size": "20"}),
            baselines={
                "first_page": Req(url=WORKS, params={"offset": "0", "page_size": "20"}),
                "last_in_window_page": Req(
                    url=WORKS, params={"offset": "9980", "page_size": "20"}
                ),
            },
            window=10000,
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{WORKS}/example-missing-id"),
            client_call=_p5_client,
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=WORKS, params={"page_size": "1"}),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


async def _quirk_raw(context: ProbeContext) -> Observation:
    auth = _auth(context.credentials)
    req = Req(url=WORKS, params={**(auth.params if auth else {}), "filter": "quirk"})
    outcome = await context.client.send("<api>.<slug>.raw", req)
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    count = _count(outcome.response)
    return Observation(
        reproduced=bool(count == 0) if status == 200 else None,
        details={"status": status, "count": count},
    )


TARGETED = [
    TargetedProbe(
        probe_id="<api>.<slug>",
        api="<api>",
        description="What the defect looks like.",
        expected_upstream_defect="What the API does wrong.",
        raw=_quirk_raw,
        client=None,
        expected_client_outcome=None,
    ),
]
```

Rules for spec modules:

- Bare requests go through `context.client.send(ref, Req(...))` so the
  run records them; merge the auth params yourself, the way `_quirk_raw`
  above does. Name the ref `<probe_id>.raw` so the report can join the
  evidence to the probe.
- Read `docs/<api>/upstream-quirks.md` and the client's `AGENTS.md` before
  choosing requests. Use routes and filter spellings the live API serves,
  not the ones a stale spec describes.
- Cite the probe id from the quirk's docs page when one exists, on a line
  of the form ``probe: <probe_id>``; the report links each probe to the
  docs heading that cites it, and a drift test keeps every cited id in
  the registry.
- Keep request budgets small: one battery is about 10 to 16 requests.
- `reproduced` means the documented defect happened. Use None when the
  transport could not answer, so compare treats the run as inconclusive.
- Never log or store a credential value; redaction happens in the
  transport and again over probe-authored text, but do not put secrets
  in `notes` or `description`.

## Comparison verdicts

`compare` joins targeted probes across runs on their stable `probe_id`
with set semantics for IDs. Verdicts: CONFIRMED_QUIRK (reproduced in both
runs), UPSTREAM_FIXED (reproduced in A, not in B, client outcome not
worse), WORKAROUND_HARM (fixed upstream, client outcome got worse),
MITIGATION_REGRESSION (defect persists, client outcome got worse),
NEW_CONTRACT_BREAK (not in A, reproduced in B), INCONCLUSIVE, and
SKIPPED (a run lacks the probe). A worse client outcome is
CLIENT_RETURNED_CORRECT or CLIENT_GUARDED dropping to
CLIENT_RETURNED_SILENT, CLIENT_RAISED, or CLIENT_ERROR_UNTYPED, and
CLIENT_RAISED dropping to CLIENT_ERROR_UNTYPED. The report also lists
every battery case whose raw outcome changed.

The release gate (`scripts/monitor_gate.sh` and the nightly workflow)
fails only on bibliofabric-attributable regressions: any targeted
verdict with a worse client outcome, and any client_error_untyped row.
Upstream-only changes are reported but never fail.

## Retry and politeness policy

The transport paces requests per API (`min_interval`, default one per
second), sends a descriptive User-Agent, and retries a 429 or 5xx once,
honoring Retry-After up to 60 seconds. Timeouts, exhausted retries, and
429 or 5xx statuses classify as INCONCLUSIVE, never as a verdict about
the API's contract. Set `MONITOR_MAILTO` to add a `mailto <address>`
contact to the User-Agent; without it the User-Agent carries the project
URL only.
