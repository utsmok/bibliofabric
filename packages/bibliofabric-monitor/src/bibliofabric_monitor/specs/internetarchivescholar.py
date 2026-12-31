"""The Internet Archive Scholar (fatcat v2) conformance battery and targeted probes.

Internet Archive Scholar serves the fatcat v2 catalog at
``https://scholar.archive.org/api/fatcat/v2`` without credentials for read
routes. Errors arrive with HTTP statuses, so the convention is HTTP_STATUS.
Catalog metadata carries mixed licenses, so body excerpts stay off.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.internetarchivescholar import (
    InternetArchiveScholarClient,
    InternetArchiveScholarSettings,
)
from bibliofabric.internetarchivescholar.dialect import (
    API_PATH,
    INTERNET_ARCHIVE_SCHOLAR_BASE_URL,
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
    status_unobserved,
)
from bibliofabric_monitor.transport import RecordedResponse

API_URL = f"{INTERNET_ARCHIVE_SCHOLAR_BASE_URL}/{API_PATH}"
RELEASE_URL = f"{API_URL}/release"
RELEASE_LOOKUP_URL = f"{RELEASE_URL}/lookup"
RELEASE_FULLTEXT_URL = f"{RELEASE_URL}/lookup/fulltext"
HEALTH_URL = f"{API_URL}/health"

#: Known PLOS ONE DOI indexed in fatcat.
EXAMPLE_DOI = "10.1371/journal.pone.0000308"
#: Syntactically valid UUID that does not exist in fatcat.
MISSING_RELEASE_ID = "00000000-0000-0000-0000-000000000000"

HTTP_OK = 200
HTTP_FOUND = 302


def _body(response: RecordedResponse) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    body = _body(response)
    count = body.get("count")
    if isinstance(count, int):
        return count
    if body.get("id") is not None:
        return 1
    return None


def _ids(response: RecordedResponse) -> list[str]:
    body = _body(response)
    items = body.get("items")
    if isinstance(items, list):
        return [
            str(item["id"])
            for item in items
            if isinstance(item, dict) and item.get("id") is not None
        ]
    if body.get("id") is not None:
        return [str(body["id"])]
    return []


def _native_error(response: RecordedResponse) -> str | None:
    """Fatcat v2 reports errors by HTTP status."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> InternetArchiveScholarClient:
    return InternetArchiveScholarClient(
        InternetArchiveScholarSettings(_env_file=None),
        mailto=credentials.get("MONITOR_MAILTO"),
    )


async def _p1_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        release = await client.releases.lookup("notavalidtype", EXAMPLE_DOI)
    return ClientObservation(
        count=1,
        ids=[str(release.id)] if release.id is not None else [],
        note=f"releases.lookup('notavalidtype', {EXAMPLE_DOI!r})",
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        release = await client.releases.get(MISSING_RELEASE_ID)
    return ClientObservation(
        count=1,
        ids=[str(release.id)] if release.id is not None else [],
        note=f"releases.get({MISSING_RELEASE_ID!r})",
    )


async def _fulltext_redirect_raw(context: ProbeContext) -> Observation:
    """Verify /release/lookup/fulltext answers HTTP 302 with a Wayback Location."""
    outcome = await context.client.send(
        "internetarchivescholar.fulltext-redirect.raw",
        Req(
            url=RELEASE_FULLTEXT_URL,
            params={"id_type": "doi", "id_value": EXAMPLE_DOI},
            headers={"Accept": "application/json"},
        ),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    status = outcome.response.status_code
    location = outcome.response.headers.get("location")
    content_type = outcome.response.headers.get("content-type", "")
    if status_unobserved(status) or (
        status == HTTP_OK and "text/html" in content_type.lower()
    ):
        return Observation(
            reproduced=None,
            details={
                "status": status,
                "location": location,
                "content_type": content_type,
            },
        )
    reproduced = status == HTTP_FOUND and bool(
        location and "web.archive.org" in location
    )
    return Observation(
        reproduced=reproduced,
        details={"status": status, "location": location},
    )


async def _fulltext_redirect_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        capture = await client.releases.lookup_fulltext("doi", EXAMPLE_DOI)
    return ClientObservation(
        count=1,
        ids=[capture.capture_url] if capture.capture_url else [],
        returned_silent=False,
        note=f"releases.lookup_fulltext('doi', {EXAMPLE_DOI!r})",
    )


BATTERY = ApiBattery(
    api="internetarchivescholar",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=False,
    follow_redirects=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=RELEASE_LOOKUP_URL,
                params={"id_type": "notavalidtype", "id_value": EXAMPLE_DOI},
            ),
            baselines={
                "unfiltered": Req(
                    url=RELEASE_LOOKUP_URL,
                    params={"id_type": "doi", "id_value": EXAMPLE_DOI},
                )
            },
            client_call=_p1_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
            notes="Invalid id_type enum value on /release/lookup; client validates locally.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=RELEASE_LOOKUP_URL,
                params={"id_typ": "doi", "id_value": EXAMPLE_DOI},
            ),
            baselines={
                "unfiltered": Req(
                    url=RELEASE_LOOKUP_URL,
                    params={"id_type": "doi", "id_value": EXAMPLE_DOI},
                )
            },
            notes="Misspelled query parameter id_typ instead of id_type on /release/lookup.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=RELEASE_LOOKUP_URL,
                params={"id_type": "doi", "id_value": EXAMPLE_DOI},
            ),
            na_reason="Fatcat v2 exposes entity lookup and small per-entity lists "
            "only; large container/creator lists time out server-side.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=RELEASE_LOOKUP_URL,
                params={"id_type": "doi", "id_value": EXAMPLE_DOI},
            ),
            na_reason="Fatcat v2 has no global catalog search route with a deep offset window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{RELEASE_URL}/{MISSING_RELEASE_ID}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes="Syntactically valid UUID that does not exist; upstream answers 404.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=RELEASE_LOOKUP_URL,
                params={"id_type": "doi", "id_value": EXAMPLE_DOI},
            ),
            notes="Descriptive: quota headers on an ordinary 200 release lookup.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="internetarchivescholar.fulltext-redirect",
        api="internetarchivescholar",
        description="/release/lookup/fulltext answers HTTP 302 with a Wayback Machine "
        "Location header rather than a JSON payload.",
        expected_upstream_defect=(
            "Callers expecting JSON from /release/lookup/fulltext receive a 302 "
            "redirect to web.archive.org."
        ),
        raw=_fulltext_redirect_raw,
        client=_fulltext_redirect_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
    ),
]
