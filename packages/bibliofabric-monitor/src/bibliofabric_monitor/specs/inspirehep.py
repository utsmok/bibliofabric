"""The INSPIRE-HEP conformance battery and targeted probes.

INSPIRE-HEP signals errors by HTTP status: an invalid page size or a
window past 10000 answers a documented 400, so the battery probes land
on the loud side. The count extractor reads the reported total of the
search envelope; the record-route 404 keeps P5 conformant.
"""

from collections.abc import Mapping

from bibliofabric.inspirehep import InspireHepClient, InspireHepSettings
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

LITERATURE_URL = "https://inspirehep.net/api/literature"

#: INSPIRE rejects size above 1000 with a documented 400 message.
DOCUMENTED_SIZE_MAX = 1000

#: The search window past which INSPIRE answers the documented 400.
SEARCH_WINDOW = 10000

#: A recid that does not exist; confirmed live 2026-12-06: the route
#: answers 404 PIDDoesNotExistRESTError.
MISSING_RECID = "99999999"


#: Ordinary-success status for descriptive checks.
HTTP_OK = 200


def _json(response: RecordedResponse) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _hits(response: RecordedResponse) -> dict:
    body = _json(response)
    hits = body.get("hits") if isinstance(body, dict) else None
    return hits if isinstance(hits, dict) else {}


def _reported_total(hits: dict) -> int | None:
    total = hits.get("total")
    if isinstance(total, dict):
        total = total.get("value")
    return total if isinstance(total, int) else None


def _count(response: RecordedResponse) -> int | None:
    return _reported_total(_hits(response))


def _ids(response: RecordedResponse) -> list[str]:
    records = _hits(response).get("hits")
    if not isinstance(records, list):
        return []
    return [
        str(record["id"])
        for record in records
        if isinstance(record, dict) and record.get("id") is not None
    ]


def _native_error(response: RecordedResponse) -> str | None:
    body = _json(response)
    if isinstance(body, dict) and isinstance(body.get("message"), str):
        return body["message"]
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    body = _json(response)
    links = body.get("links") if isinstance(body, dict) else None
    return isinstance(links, dict) and links.get("next") is not None


def _client(credentials: Mapping[str, str]) -> InspireHepClient:
    """Build an InspireHepClient from the host credentials (none needed)."""
    return InspireHepClient(
        InspireHepSettings(_env_file=None), mailto=credentials.get("MONITOR_MAILTO")
    )


async def _p3_client(context: ProbeContext) -> ClientObservation:
    """The client clamps the page size to 1000 before sending."""
    async with _client(context.credentials) as client:
        page = await client.literature.search(query="electron", page_size=10000)
    return ClientObservation(count=len(page), note="literature.search(size=10000)")


async def _p4_client(context: ProbeContext) -> ClientObservation:
    """The client rejects the window past record 10000 before sending."""
    async with _client(context.credentials) as client:
        page = await client.literature.search(query="electron", page=600, page_size=20)
    return ClientObservation(count=len(page), note="literature.search(page=600)")


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.literature.get(MISSING_RECID)
    return ClientObservation(
        count=1, ids=[str(record.id)], note=f"literature.get({MISSING_RECID})"
    )


async def _spires_example_raw(context: ProbeContext) -> Observation:
    spires = await context.client.send(
        "inspirehep.spires-example-zero.spires",
        Req(url=LITERATURE_URL, params={"q": "a E.Witten.1", "size": "1"}),
    )
    field_path = await context.client.send(
        "inspirehep.spires-example-zero.fieldpath",
        Req(url=LITERATURE_URL, params={"q": "recid:4328", "size": "1"}),
    )
    if spires.response is None or field_path.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})

    def _total(outcome) -> int | None:
        return _count(outcome.response)

    spires_total = _total(spires)
    field_total = _total(field_path)
    return Observation(
        # An unreadable total says nothing about the defect.
        reproduced=(
            None
            if spires_total is None or field_total is None
            else spires_total == 0 and field_total > 0
        ),
        details={
            "spires_status": spires.response.status_code,
            "spires_total": spires_total,
            "fieldpath_status": field_path.response.status_code,
            "fieldpath_total": field_total,
            "count": spires_total,
        },
    )


async def _invalid_q_raw(context: ProbeContext) -> Observation:
    outcome = await context.client.send(
        "inspirehep.invalid-q-empty.raw",
        Req(url=LITERATURE_URL, params={"q": "((", "size": "1"}),
    )
    if outcome.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    total = _count(outcome.response)
    return Observation(
        reproduced=outcome.response.status_code == HTTP_OK and total == 0,
        details={
            "status": outcome.response.status_code,
            "total": total,
            "count": total,
        },
    )


async def _invalid_q_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        page = await client.literature.search(query="(((", page_size=1)
    return ClientObservation(count=len(page), note="literature.search(q='(((')")


async def _unknown_param_raw(context: ProbeContext) -> Observation:
    clean = await context.client.send(
        "inspirehep.unknown-param-ignored.clean",
        Req(url=LITERATURE_URL, params={"q": "electron", "size": "1"}),
    )
    poisoned = await context.client.send(
        "inspirehep.unknown-param-ignored.poisoned",
        Req(
            url=LITERATURE_URL,
            params={"q": "electron", "size": "1", "bogusfilter": "1"},
        ),
    )
    if clean.response is None or poisoned.response is None:
        return Observation(reproduced=None, details={"problem": "transport_error"})
    clean_total = _count(clean.response)
    poisoned_total = _count(poisoned.response)
    return Observation(
        reproduced=(
            clean_total is not None
            and poisoned_total is not None
            and clean_total == poisoned_total
        ),
        details={
            "clean_status": clean.response.status_code,
            "clean_total": clean_total,
            "poisoned_status": poisoned.response.status_code,
            "poisoned_total": poisoned_total,
            "count": poisoned_total,
        },
    )


BATTERY = ApiBattery(
    api="inspirehep",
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
            request=Req(url=LITERATURE_URL, params={"q": "electron", "size": "abc"}),
            baselines={
                "unfiltered": Req(
                    url=LITERATURE_URL, params={"q": "electron", "size": "1"}
                )
            },
            notes="size is a number parameter capped at 1000; invalid "
            "values answer 400 Invalid pagination parameters.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(url=LITERATURE_URL, params={"qq": "electron", "size": "1"}),
            baselines={
                "unfiltered": Req(url=LITERATURE_URL, params={"size": "1"}),
                "filtered": Req(
                    url=LITERATURE_URL, params={"q": "electron", "size": "1"}
                ),
            },
            notes="INSPIRE ignores unknown parameters, so the misspelled q "
            "key silently returns the unfiltered total.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=LITERATURE_URL, params={"q": "electron", "size": "10000"}),
            requested_size=10000,
            documented_max=DOCUMENTED_SIZE_MAX,
            notes="INSPIRE answers 400 with the documented maximum-size "
            "message; the client clamps page_size to 1000 before sending.",
            client_call=_p3_client,
            expected_client_outcome=ClientOutcome.CLIENT_RETURNED_CORRECT,
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(
                url=LITERATURE_URL,
                params={"q": "electron", "size": "20", "page": "600"},
            ),
            baselines={
                "first_page": Req(
                    url=LITERATURE_URL,
                    params={"q": "electron", "size": "20", "page": "1"},
                ),
                "last_in_window_page": Req(
                    url=LITERATURE_URL,
                    params={"q": "electron", "size": "20", "page": "500"},
                ),
            },
            window=SEARCH_WINDOW,
            notes="Page 600 at size 20 passes record 10000; INSPIRE "
            "answers 400 SearchPaginationRESTError. The client rejects the "
            "window before sending.",
            client_call=_p4_client,
            expected_client_outcome=ClientOutcome.CLIENT_GUARDED,
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(url=f"{LITERATURE_URL}/{MISSING_RECID}"),
            client_call=_p5_client,
            expected_client_outcome=ClientOutcome.CLIENT_RAISED,
            notes=MISSING_RECID
            + " confirmed nonexistent live on 2026-12-06: the record route "
            "answers 404 PIDDoesNotExistRESTError.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(url=LITERATURE_URL, params={"q": "electron", "size": "1"}),
            notes="Descriptive: quota headers on an ordinary 200.",
        ),
    ],
)


TARGETED = [
    TargetedProbe(
        probe_id="inspirehep.spires-example-zero",
        api="inspirehep",
        item_ids=["inspirehep-05"],
        description="The SPIRES-style query a E.Witten.1, used as an "
        "example in the official documentation, answers 0 results while a "
        "field-path query answers records.",
        expected_upstream_defect="Documentation-endorsed syntax silently "
        "matches nothing.",
        raw=_spires_example_raw,
        client=None,
    ),
    TargetedProbe(
        probe_id="inspirehep.invalid-q-empty",
        api="inspirehep",
        item_ids=["inspirehep-06"],
        description="An invalid q expression answers HTTP 200 with an "
        "empty result instead of an error.",
        expected_upstream_defect="A failed query reads as no literature.",
        raw=_invalid_q_raw,
        client=_invalid_q_client,
        expected_client_outcome=ClientOutcome.CLIENT_RETURNED_SILENT,
    ),
    TargetedProbe(
        probe_id="inspirehep.unknown-param-ignored",
        api="inspirehep",
        item_ids=["inspirehep-07"],
        description="Unknown query parameters are silently ignored, so a "
        "misspelt facet filter returns the unfiltered total.",
        expected_upstream_defect="Identical totals with and without the "
        "bogus filter parameter.",
        raw=_unknown_param_raw,
        client=None,
    ),
]
