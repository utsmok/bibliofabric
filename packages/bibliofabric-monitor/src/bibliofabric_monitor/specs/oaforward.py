"""The OA Forward Registry conformance battery and targeted probes.

The OA Forward Registry of Open Publishing Agreements is published as a single
public Google Sheets CSV export (``OAFORWARD_REGISTRY_URL``), which redirects
through ``googleusercontent.com``. There are no query, filter, paging, or
by-ID routes, so P1 through P5 are marked not applicable and P6 checks the
ordinary 200 CSV download. Because the export does not declare CC0 metadata
licensing, body excerpts stay off.
"""

import csv
import io
from collections.abc import Mapping

from bibliofabric.oaforward import (
    OAFORWARD_REGISTRY_URL,
    OaForwardClient,
    OaForwardSettings,
)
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
)
from bibliofabric_monitor.transport import RecordedResponse

HTTP_OK = 200


def _csv_rows(response: RecordedResponse) -> list[dict[str, str]]:
    text = response.body.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return []
    return [
        row for row in reader if any((value or "").strip() for value in row.values())
    ]


def _count(response: RecordedResponse) -> int | None:
    rows = _csv_rows(response)
    return len(rows) if rows else None


def _ids(response: RecordedResponse) -> list[str]:
    return [
        row["Agreement ID"].strip()
        for row in _csv_rows(response)
        if row.get("Agreement ID") and row["Agreement ID"].strip()
    ]


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> OaForwardClient:
    return OaForwardClient(
        OaForwardSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _csv_fetch_raw(context: ProbeContext) -> Observation:
    """Verify the published Google Sheets export resolves to a non-empty CSV."""
    outcome = await context.client.send(
        "oaforward.csv-export-available.raw",
        Req(url=OAFORWARD_REGISTRY_URL, headers={"Accept": "text/csv, */*"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    if status != HTTP_OK:
        return Observation(reproduced=None, details={"status": status})
    rows = _csv_rows(outcome.response)
    return Observation(
        reproduced=bool(rows),
        details={"status": status, "row_count": len(rows)},
    )


async def _csv_fetch_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        registry = await client.agreements.fetch()
    return ClientObservation(
        count=len(registry.rows),
        ids=[
            row.agreement_id
            for row in registry.rows[:5]
            if row.agreement_id is not None
        ],
        returned_silent=False,
        note=f"agreements.fetch() returned {len(registry.rows)} rows",
    )


BATTERY = ApiBattery(
    api="oaforward",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=False,
    follow_redirects=True,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=OAFORWARD_REGISTRY_URL),
            na_reason="The OA Forward Registry is a single static CSV export with no "
            "typed filter parameters.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=OAFORWARD_REGISTRY_URL),
            na_reason="The OA Forward Registry CSV export has no filter keys to misspell.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=OAFORWARD_REGISTRY_URL),
            na_reason="The OA Forward Registry CSV export returns all rows in one file "
            "and has no page-size parameter.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=OAFORWARD_REGISTRY_URL),
            na_reason="The OA Forward Registry CSV export has no paging or offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=OAFORWARD_REGISTRY_URL),
            na_reason="The OA Forward Registry has no per-agreement lookup route.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=OAFORWARD_REGISTRY_URL,
                headers={"Accept": "text/csv, */*"},
            ),
            notes="Descriptive: quota headers on an ordinary 200 CSV export fetch "
            "(following Google Sheets redirect).",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="oaforward.csv-export-available",
        api="oaforward",
        description="The OA Forward Registry CSV export on Google Sheets redirects "
        "through googleusercontent.com and parses into non-empty agreement rows.",
        expected_upstream_defect=(
            "Callers that do not follow redirects fail to retrieve the CSV export."
        ),
        raw=_csv_fetch_raw,
        client=_csv_fetch_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
