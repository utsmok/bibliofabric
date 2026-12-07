# bibliofabric-monitor

An external contract monitor for scholarly metadata APIs. It sends bare
HTTP requests with httpx, repeats the equivalent calls through the
bibliofabric client, and stores every run as evidence. The paper uses it
to compare how each API and the library behave at T0, T1, and T2. The
distribution is private and never published.

## Install and run

Everything runs from the repository root with `uv`:

```bash
uv sync --all-packages --all-groups
uv run bibliofabric-monitor list
uv run bibliofabric-monitor run --suite all --apis openalex,crossref \
    --run-id t0 --out runs/t0
uv run bibliofabric-monitor compare runs/t0 runs/t1
```

Credentials come from the repository root `.env`. The `--env` flag
overrides the location. The monitor reads the file, never prints its
values, and redacts every credential before writing anything to disk.

Commands:

- `list` prints each included API with its battery size, and the excluded
  APIs with their reasons.
- `run --suite battery|targeted|all --apis all|a,b --out DIR --run-id ID
  [--concurrency N]` runs against the live APIs. APIs run concurrently
  (default 6); requests within one API are sequential and paced to the
  API's `min_interval`.
- `compare RUN_A RUN_B [--out DIR]` joins two runs and writes
  `compare.json` and `compare.md`.

## Run directory layout

| File | Contents |
|---|---|
| `run.json` | run id, suite, UTC start and end, host, monitor version, bibliofabric version and worktree git SHA, Python version, credentials present (names only), included and excluded APIs with reasons |
| `requests.jsonl` | one row per HTTP request: probe ref, attempt, method, redacted URL and params, redacted response headers (without Set-Cookie), status, body sha256, size, elapsed ms, and a 500-byte body excerpt only when the API's license allows excerpts |
| `raw/<sha256>.gz` | the raw response bodies, deduplicated by hash |
| `results.jsonl` | one classified row per probe: raw outcome, silent kind, client outcome, matched expectations, details |
| `summary.json` | per-probe outcome counts and silent and inconclusive rates over applicable APIs, and a per-API profile |

## The battery: six uniform probes

Each included API runs the same six probes.

- **P1** sends an invalid value for a typed filter (date, year, number,
  boolean, or enum; never free text, where zero hits is a correct
  answer). Equal count to the unfiltered baseline within 0.1 percent is
  SILENT ignored_filter; zero is SILENT false_empty.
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
imports every module in that package, skips names in `EXCLUDED` (see
`specs/__init__.py`: base, core, nasads, and openpolicyfinder, because no
credential for them is configured on this host), and validates that
`BATTERY.api` matches the module name and every targeted probe carries
the same `api`.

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
  sources), five extractors, and `cases`.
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
  `api`, `item_ids` (codebook item IDs from the oa-paper
  `data/coding/items.csv`, format `<api>-NN`), `description`,
  `expected_upstream_defect`, `expected_client_outcome`, `raw` (async,
  takes `ProbeContext`, returns `Observation(reproduced, details)`),
  `client` (async, returns `ClientObservation`, or None), and `repeats`
  (default 1).
- `ProbeContext`: `client` (the recording, rate-limited httpx client;
  use it for bare requests so each lands in `requests.jsonl`),
  `credentials` (the parsed `.env` mapping), and `api`.
- `ClientOutcome`: CLIENT_GUARDED (raised before sending, for example a
  ConfigurationError), CLIENT_RAISED (a bibliofabric exception from the
  response), CLIENT_RETURNED_CORRECT, CLIENT_RETURNED_SILENT,
  CLIENT_ERROR_UNTYPED (a non-bibliofabric exception; a library bug),
  CLIENT_NA.

Build client calls from the credentials mapping, for example
`OpenAlexClient(OpenAlexSettings(api_key=credentials.get("OPENALEX_API_KEY"), _env_file=None))`,
and close them with `async with`. Exceptions propagate: the runner maps
them to CLIENT_GUARDED, CLIENT_RAISED, or CLIENT_ERROR_UNTYPED.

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
        item_ids=["<api>-NN"],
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
  above does.
- Read `docs/<api>/upstream-quirks.md` and the client's `AGENTS.md` before
  choosing requests. Use routes and filter spellings the live API serves,
  not the ones a stale spec describes.
- Keep request budgets small: one battery is about 10 to 16 requests.
- `reproduced` means the documented defect happened. Use None when the
  transport could not answer, so compare treats the run as inconclusive.
- Never log or store a credential value; redaction happens in the
  transport, but do not put secrets in `notes` or `description`.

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

## Retry and politeness policy

The transport paces requests per API (`min_interval`, default one per
second), sends a descriptive User-Agent, and retries a 429 or 5xx once,
honoring Retry-After up to 60 seconds. Timeouts, exhausted retries, and
429 or 5xx statuses classify as INCONCLUSIVE, never as a verdict about
the API's contract. Set `MONITOR_MAILTO` in the repository root `.env`
to add a `mailto <address>` contact to the User-Agent; without it the
User-Agent carries the project URL only.
