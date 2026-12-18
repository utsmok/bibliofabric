"""The ORCID conformance battery and targeted probes.

The ORCID Public API v3.0 reports errors by HTTP status (404 for a
missing record, 400 for an out-of-range start, 500 for a search field
it does not know), so the convention is HTTP_STATUS and
``native_error`` always reports None. Every bare request sends
``Accept: application/json``; without it the API answers XML. The
battery runs on ``/expanded-search/``, whose answers carry
``expanded-result`` and ``num-found``; the route has no typed filter
parameter and no cursor, so P1 does not apply and there is no next
link to report. The search routes are unauthenticated; a bearer token
from ``ORCID_ACCESS_TOKEN`` lifts the daily read quota when present.
ORCID records are not CC0, so the run stores no body excerpts.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric.orcid import OrcidClient
from bibliofabric.orcid.config import OrcidSettings
from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.spec import (
    ApiBattery,
    AuthResult,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Probe,
    ProbeContext,
    Req,
)
from bibliofabric_monitor.transport import RecordedResponse

BASE_URL = "https://pub.orcid.org/v3.0"
EXPANDED_SEARCH = f"{BASE_URL}/expanded-search/"

#: The expanded-search dialect of bibliofabric.orcid keeps rows at 100.
DOCUMENTED_ROWS_MAX = 100
#: The bearer token header, set only when the host holds an access token.
ACCEPT_JSON = {"Accept": "application/json"}

#: A checksum-valid ORCID iD whose record does not exist, verified live
#: against pub.orcid.org (404).
MISSING_ORCID = "0000-0003-9876-5433"

HTTP_OK = 200


def _auth(credentials: Mapping[str, str]) -> AuthResult | None:
    """Send the bearer token when the host holds one."""
    token = credentials.get("ORCID_ACCESS_TOKEN")
    return AuthResult(headers={"Authorization": f"Bearer {token}"}) if token else None


def _client(credentials: Mapping[str, str]) -> OrcidClient:
    """Build an OrcidClient from the host credentials."""
    return OrcidClient(
        OrcidSettings(
            access_token=credentials.get("ORCID_ACCESS_TOKEN"),
            client_id=credentials.get("ORCID_CLIENT_ID"),
            client_secret=credentials.get("ORCID_CLIENT_SECRET"),
            _env_file=None,
        )
    )


def _body(response: RecordedResponse) -> dict:
    body = response.json()
    return body if isinstance(body, dict) else {}


def _count(response: RecordedResponse) -> int | None:
    value = _body(response).get("num-found")
    return value if isinstance(value, int) else None


def _ids(response: RecordedResponse) -> list[str]:
    results = _body(response).get("expanded-result") or []
    return [
        str(entry.get("orcid-id"))
        for entry in results
        if isinstance(entry, dict) and entry.get("orcid-id")
    ]


def _native_error(response: RecordedResponse) -> None:
    """ORCID reports errors by status, not in a 200 body."""
    return


def _echoed_page_size(response: RecordedResponse) -> None:
    """The expanded-search answer echoes no page size."""
    return


def _has_next_link(response: RecordedResponse) -> bool:
    """ORCID search pages by start and rows; there is no cursor."""
    return False


async def _page_observation(note: str, page: Any) -> ClientObservation:
    return ClientObservation(
        count=page.total,
        returned_count=len(page.results),
        ids=[str(record.orcid_id) for record in page.results[:10]],
        note=note,
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.records.expanded_search(query="twente", page_size=1000)
    return await _page_observation(
        "records.expanded_search(query='twente', page_size=1000); the client "
        "clamps rows to the dialect maximum of 100",
        page,
    )


async def _p4_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.records.expanded_search(
            query="twente", page=100000, page_size=1
        )
    return await _page_observation(
        "records.expanded_search(query='twente', page=100000, page_size=1)", page
    )


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.records.get(MISSING_ORCID)
    return ClientObservation(
        count=1,
        ids=[str(record.orcid_id) if hasattr(record, "orcid_id") else MISSING_ORCID],
        note=f"records.get({MISSING_ORCID!r})",
    )


BATTERY = ApiBattery(
    api="orcid",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=_auth,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(
                url=EXPANDED_SEARCH,
                params={"q": "twente", "rows": "1"},
                headers=ACCEPT_JSON,
            ),
            na_reason="the search routes take one free-text q only; there is no "
            "typed filter parameter to give an invalid value",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=EXPANDED_SEARCH,
                params={"q": "family-namez:twente", "rows": "1"},
                headers=ACCEPT_JSON,
            ),
            baselines={
                "unfiltered": Req(
                    url=EXPANDED_SEARCH,
                    params={"q": "twente", "rows": "1"},
                    headers=ACCEPT_JSON,
                ),
                "filtered": Req(
                    url=EXPANDED_SEARCH,
                    params={"q": "family-name:twente", "rows": "1"},
                    headers=ACCEPT_JSON,
                ),
            },
            notes="Typo of a real search field name in q; ORCID answers an "
            "unknown field name with HTTP 500, which classifies as "
            "inconclusive rather than as a verdict.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(
                url=EXPANDED_SEARCH,
                params={"q": "twente", "rows": "1000"},
                headers=ACCEPT_JSON,
            ),
            requested_size=1000,
            documented_max=DOCUMENTED_ROWS_MAX,
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
            notes="Ten times the dialect maximum of 100 rows; the upstream "
            "documented maximum is also above the safe value.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=EXPANDED_SEARCH,
                params={"q": "twente", "start": "100000", "rows": "1"},
                headers=ACCEPT_JSON,
            ),
            baselines={
                "first_page": Req(
                    url=EXPANDED_SEARCH,
                    params={"q": "twente", "start": "0", "rows": "1"},
                    headers=ACCEPT_JSON,
                ),
            },
            client_call=_p4_client,
            notes="A deep start beyond the result count; ORCID documents no "
            "paging window.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=f"{BASE_URL}/0000-0003-9876-5433/record", headers=ACCEPT_JSON
            ),
            client_call=_p5_client,
            notes="Checksum-valid ORCID iD with no record; the live route answers 404.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=EXPANDED_SEARCH,
                params={"q": "twente", "rows": "1"},
                headers=ACCEPT_JSON,
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED: list = []
