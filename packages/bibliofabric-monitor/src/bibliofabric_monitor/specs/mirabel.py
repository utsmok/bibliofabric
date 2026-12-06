"""The Mirabel journal battery and targeted probes.

Mirabel's API (reseau-mirabel.info) answers JSON arrays; the titres list
caps at 1000 records per answer, the ``limit`` parameter enforces the cap
with HTTP 400, and ``offset`` walks further in steps of 1000 with no
total. Errors arrive with HTTP statuses (400 naming an unknown parameter
or an over-cap limit, 404 with a small JSON body for a missing revue), so
the convention is HTTP_STATUS and ``native_error`` always reports None.
The metadata is not CC0, so body excerpts stay off. Every request stays
in the first 2000 records to keep timings small.
"""

from collections.abc import Mapping

from bibliofabric.mirabel import MirabelClient
from bibliofabric.mirabel.config import MirabelSettings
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

#: HTTP status the battery treats as success.
HTTP_OK = 200

BASE_URL = "https://reseau-mirabel.info/api"
TITRES = f"{BASE_URL}/titres"
REVUES = f"{BASE_URL}/revues"

#: One titres answer carries at most 1000 records.
LIST_CAP = 1000

#: A well-formed revue id that is not registered (checked live 2026-12-06).
MISSING_REVUE_ID = "99999999"


def _records(response: RecordedResponse) -> list:
    body = response.json()
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        for key in ("data", "results", "titres"):
            value = body.get(key)
            if isinstance(value, list):
                return value
    return []


def _id_of(record: object) -> str | None:
    if isinstance(record, dict):
        for key in ("id", "ID", "_id", "revue_id"):
            if record.get(key) is not None:
                return str(record[key])
    return None


def _count(response: RecordedResponse) -> int | None:
    return len(_records(response))


def _ids(response: RecordedResponse) -> list[str]:
    values = [_id_of(record) for record in _records(response)]
    return [value for value in values if value]


def _first_id(response: RecordedResponse) -> str | None:
    ids = _ids(response)
    return ids[0] if ids else None


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with statuses; the 404 body is a plain code/status pair."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _client(credentials: Mapping[str, str]) -> MirabelClient:
    return MirabelClient(MirabelSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        revue = await client.revues.get(MISSING_REVUE_ID)
    return ClientObservation(
        count=1,
        ids=[str(revue.id)] if revue.id else [],
        note=f"revues.get({MISSING_REVUE_ID!r})",
    )


async def _list_cap_raw(context: ProbeContext) -> Observation:
    """An unfiltered list answers exactly 1000 records with no total."""
    outcome = await context.client.send("mirabel.list-cap.raw", Req(url=TITRES))
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    records = (
        _records(outcome.response) if outcome.response.status_code == HTTP_OK else []
    )
    return Observation(
        reproduced=(
            outcome.response.status_code == HTTP_OK and len(records) == LIST_CAP
        ),
        details={
            "status": outcome.response.status_code,
            "records": len(records),
            "first_id": _first_id(outcome.response) if records else None,
        },
    )


BATTERY = ApiBattery(
    api="mirabel",
    error_convention=ErrorConvention.HTTP_STATUS,
    count=_count,
    ids=_ids,
    native_error=_native_error,
    echoed_page_size=_echoed_page_size,
    has_next_link=_has_next_link,
    auth=None,
    min_interval=1.0,
    license_allows_excerpt=False,
    cases=[
        BatteryCase(
            probe=Probe.P1,
            request=Req(url=TITRES, params={"limit": "notanumber"}),
            baselines={"unfiltered": Req(url=TITRES)},
            notes="Invalid value for the limit parameter on the titres list; "
            "live check answered 400.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=TITRES, params={"offset": "0", "limt": "20"}),
            baselines={
                "unfiltered": Req(url=TITRES),
                "filtered": Req(url=TITRES, params={"limit": "20"}),
            },
            notes="Typo of the limit key on the titres list; Mirabel rejects "
            "unknown parameters with 400 naming the parameter (live check).",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=TITRES, params={"limit": "50000"}),
            requested_size=50000,
            documented_max=LIST_CAP,
            notes="Fifty times the 1000-record answer cap on the match-all "
            "titres list, whose total exceeds the request; the API enforces "
            "the cap with 400 (live check), so over-cap limits are loud, not "
            "truncating.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=TITRES, params={}),
            na_reason="No paging window is documented: the list answers carry "
            "no total, so there is no count that a deep offset could be "
            "measured against (the offset+1000 boundary request is in P1's "
            "baseline family).",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{REVUES}/{MISSING_REVUE_ID}"),
            client_call=_p5_client,
            notes="Well-formed revue id that is not registered; live check "
            "answered 404 with a JSON code/status body, so the miss is loud.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=TITRES),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="mirabel.list-cap",
        api="mirabel",
        item_ids=["mirabel-04"],
        description=(
            "The titres list answers exactly 1000 records with no total, no "
            "next marker, and no paging beyond offset, so anything past the "
            "cap needs manual offset walking with no end signal."
        ),
        expected_upstream_defect=(
            "A list consumer that stops when a page looks short or when no "
            "next marker exists silently truncates the catalogue at 1000 "
            "records."
        ),
        raw=_list_cap_raw,
        client=None,
        expected_client_outcome=None,
    ),
]
