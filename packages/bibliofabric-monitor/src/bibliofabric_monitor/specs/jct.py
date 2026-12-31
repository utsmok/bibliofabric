"""The cOAlition S Journal Checker Tool (JCT) conformance battery and targeted probes.

The JCT agreement index and per-agreement sheets are published CC0 CSV
exports on Google Sheets (following a 307 redirect), while the public
compliance API lives at ``https://api.journalcheckertool.org``.
Because the published CSV exports have no filter, page-size, or paging
parameters, P1 through P4 are marked not applicable. P5 probes
``/tj/0000-0000``, which answers HTTP 404 with plain-text ``TJ Not
Found`` (live 2026-12-31; the coded 200 claim no longer reproduces), and
P6 checks the ordinary 200 response of the published agreement index CSV.
The data is licensed CC0, so body excerpts are allowed.
"""

import csv
import io
from collections.abc import Mapping

from bibliofabric.jct import JCT_API_BASE_URL, JCT_INDEX_URL, JctClient, JctSettings
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

TJ_URL = f"{JCT_API_BASE_URL}/tj"
MISSING_ISSN = "0000-0000"
HTTP_OK = 200

#: Required columns of the published Transformative Agreement Index CSV.
REQUIRED_INDEX_COLUMNS = frozenset(
    {"ESAC ID", "End Date", "Data URL", "Last Reviewed", "C/A Only"}
)


def _csv_rows(response: RecordedResponse) -> list[dict[str, str]]:
    text = response.body.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "ESAC ID" not in reader.fieldnames:
        return []
    return [
        row for row in reader if any((value or "").strip() for value in row.values())
    ]


def _count(response: RecordedResponse) -> int | None:
    rows = _csv_rows(response)
    if rows:
        return len(rows)
    text = response.body.decode("utf-8", errors="replace").strip()
    if text == "TJ Not Found":
        return 0
    return None


def _ids(response: RecordedResponse) -> list[str]:
    return [
        row["ESAC ID"].strip()
        for row in _csv_rows(response)
        if row.get("ESAC ID") and row["ESAC ID"].strip()
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """JCT signals transport errors via HTTP status; TJ Not Found is silent 200."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> JctClient:
    """Build a JctClient from host credentials (none needed)."""
    return JctClient(
        JctSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _tj_not_found_200_raw(context: ProbeContext) -> Observation:
    """/tj/{issn} answers HTTP 200 with plain-text 'TJ Not Found' for missing ISSNs."""
    outcome = await context.client.send(
        "jct.tj-not-found-200.raw",
        Req(url=f"{TJ_URL}/{MISSING_ISSN}"),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status_unobserved(status):
        return Observation(reproduced=None, details={"status": status})
    text = outcome.response.body.decode("utf-8", errors="replace").strip()
    return Observation(
        reproduced=status == HTTP_OK and text == "TJ Not Found",
        details={"status": status, "body_text": text[:80]},
    )


async def _index_missing_data_url_raw(context: ProbeContext) -> Observation:
    """The published index CSV carries at least one agreement row with an empty Data URL."""
    outcome = await context.client.send(
        "jct.index-missing-data-url.raw",
        Req(url=JCT_INDEX_URL),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status != HTTP_OK:
        return Observation(reproduced=None, details={"status": status})
    rows = _csv_rows(outcome.response)
    if not rows:
        return Observation(
            reproduced=None,
            details={"status": status, "problem": "empty_or_unparseable_csv"},
        )
    missing = [
        row.get("ESAC ID", "").strip()
        for row in rows
        if not (row.get("Data URL") or "").strip()
    ]
    return Observation(
        reproduced=bool(missing),
        details={
            "status": status,
            "count": len(rows),
            "missing_data_url_count": len(missing),
            "sample_missing": missing[:5],
        },
    )


async def _index_missing_data_url_client(context: ProbeContext) -> ClientObservation:
    """The client parses the full index CSV including rows without a Data URL."""
    async with _client(context.credentials) as client:
        index = await client.agreements.fetch()
    return ClientObservation(
        count=len(index.rows),
        ids=[row.esac_id for row in index.rows[:5]],
        returned_silent=False,
        note=f"agreements.fetch() returned {len(index.rows)} rows",
    )


BATTERY = ApiBattery(
    api="jct",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    # Google Sheets throttles bursts; JctSettings paces at 1 req/s.
    min_interval=1.0,
    # cOAlition S publishes JCT agreement data under CC0.
    license_allows_excerpt=True,
    follow_redirects=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=JCT_INDEX_URL),
            na_reason="The JCT transformative-agreement index is a static "
            "published CSV export with no typed filter parameters.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=JCT_INDEX_URL),
            na_reason="The JCT published CSV export has no filter keys to misspell.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=JCT_INDEX_URL),
            na_reason="The JCT published CSV export returns the entire index in "
            "one file and has no page-size parameter.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=JCT_INDEX_URL),
            na_reason="The JCT published CSV export has no paging or offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{TJ_URL}/{MISSING_ISSN}"),
            notes="Nonexistent ISSN on /tj/{issn}; upstream answers HTTP 404 "
            "with plain-text 'TJ Not Found'.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=JCT_INDEX_URL),
            notes="Descriptive: quota headers on an ordinary 200 fetch of the "
            "published Transformative Agreement Index CSV (after 307 redirect).",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="jct.tj-not-found-200",
        api="jct",
        description="GET /tj/{issn} answers HTTP 404 with plain-text "
        "'TJ Not Found' when an ISSN is not a transformative journal "
        "(live 2026-12-31; the coded HTTP 200 claim no longer "
        "reproduces).",
        expected_upstream_defect=None,
        raw=_tj_not_found_200_raw,
        client=None,
        expected_client_outcome=None,
    ),
    TargetedProbe(
        probe_id="jct.index-missing-data-url",
        api="jct",
        description="The published Transformative Agreement Index CSV carries "
        "agreement rows with an empty Data URL column.",
        expected_upstream_defect=(
            "Harvesters that blindly fetch every index row's Data URL fail on "
            "rows with an empty URL."
        ),
        raw=_index_missing_data_url_raw,
        client=_index_missing_data_url_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
