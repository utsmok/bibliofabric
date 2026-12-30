"""The DBH Nivå battery and targeted probes.

The HK-dir kanalregister API (kanalregister.hkdir.no) takes POST requests
to ``hentJSONTabellData`` whose JSON body names a table (``tabell_id``),
``variabler`` (``["*"]`` for every column), and a ``filter`` list of
clauses ``{"variabel": ..., "selection": {"filter": <kind>, "values": [...],
"exclude": [...]}}`` where the kind is one of all/item/between/like/top/
greaterthan/lessthan and ``values`` travel as strings. It
answers a bare JSON list of records and has no paging. A bad variable
name or selection kind answers 400 with a text/plain echo of the request
body. Errors arrive with HTTP statuses, so the convention is
HTTP_STATUS. The metadata is licensed CC BY, so body excerpts stay off.
Live checks on 2026-12-06 answered 502 Bad Gateway from the Azure
application gateway (provider outage), so the observations from that run
describe the outage; the requests follow the provider documentation and
the bibliofabric client's wire format.
"""

from collections.abc import Mapping

from bibliofabric.hkdir import HkdirClient
from bibliofabric.hkdir.config import HkdirSettings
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

BASE_URL = "https://kanalregister.hkdir.no/api/krtabeller"
QUERY_URL = f"{BASE_URL}/hentJSONTabellData"

PUBLISHERS_TABLE_ID = "850"
JOURNALS_TABLE_ID = "851"

PUBLISHER_VARIABLE = "Forlag id"
JOURNAL_VARIABLE = "Tidsskrift id"
#: The variable the client's match-all default clause uses.
DEFAULT_VARIABLE = "Original tittel"

#: The item id the provider documentation and client docstrings use as
#: their example.
EXAMPLE_JOURNAL_ID = "478900"
#: Elsevier in the publishers table; a filter on it returns one row.
EXAMPLE_PUBLISHER_ID = "18173"

#: HTTP status the battery treats as success.
HTTP_OK = 200
#: Two or more Nivå year columns show the dynamic-column shape.
MIN_NIVA_COLUMNS = 2

#: A well-formed item id that is not registered; the 502 gateway outage
#: prevented a live check, so P5 remains to verify once the endpoint
#: recovers.
MISSING_ITEM_ID = "99999999"


def _records(response: RecordedResponse) -> list:
    body = response.json()
    return body if isinstance(body, list) else []


def _count(response: RecordedResponse) -> int | None:
    return len(_records(response))


def _ids(response: RecordedResponse) -> list[str]:
    values: list[str] = []
    for record in _records(response):
        if isinstance(record, dict):
            for key in (JOURNAL_VARIABLE, PUBLISHER_VARIABLE, "id"):
                if record.get(key) is not None:
                    values.append(str(record[key]))
                    break
    return values


def _native_error(response: RecordedResponse) -> str | None:
    """Errors arrive with HTTP statuses; there is no in-body error field."""
    return None


def _echoed_page_size(response: RecordedResponse) -> int | None:
    return None


def _has_next_link(response: RecordedResponse) -> bool:
    return False


def _clause(variabel: str, kind: str = "item", values: list[str] | None = None) -> dict:
    """One DBH filter clause matching ``DbhFilter.model_dump(mode='json')``."""
    return {
        "variabel": variabel,
        "selection": {
            "filter": kind,
            "values": values if values is not None else ["*"],
            "exclude": [],
        },
    }


def _body(table_id: str, clauses: list[dict]) -> dict:
    """One DBH query body; variabler * keeps every column."""
    return {
        "tabell_id": int(table_id),
        "api_versjon": 1,
        "variabler": ["*"],
        "sortBy": [],
        "filter": clauses,
    }


def _client(credentials: Mapping[str, str]) -> HkdirClient:
    return HkdirClient(HkdirSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.publishers.get(MISSING_ITEM_ID)
    return ClientObservation(
        count=1,
        ids=[str(record.get("Forlag id"))]
        if isinstance(record, dict) and record.get("Forlag id")
        else [],
        note=f"publishers.get({MISSING_ITEM_ID!r}); 204/empty answers raise "
        "NotFoundError",
    )


async def _dynamic_columns_raw(context: ProbeContext) -> Observation:
    """List the column names of one journals-table record."""
    outcome = await context.client.send(
        "hkdir.dynamic-columns.raw",
        Req(
            url=QUERY_URL,
            method="POST",
            json=_body(
                JOURNALS_TABLE_ID,
                [_clause(JOURNAL_VARIABLE, "item", [EXAMPLE_JOURNAL_ID])],
            ),
        ),
    )
    response = outcome.response
    if response is None or response.status_code != HTTP_OK:
        status = response.status_code if response else None
        return Observation(
            reproduced=None,
            details={"problem": "transport_or_status", "status": status},
        )
    records = _records(response)
    columns = sorted(records[0].keys()) if records else []
    niva_columns = [name for name in columns if name.startswith("Nivå")]
    return Observation(
        reproduced=len(niva_columns) >= MIN_NIVA_COLUMNS,
        details={"columns": columns, "niva_columns": niva_columns},
    )


BATTERY = ApiBattery(
    api="hkdir",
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
            request=Req(
                url=QUERY_URL,
                method="POST",
                json=_body(
                    PUBLISHERS_TABLE_ID,
                    [_clause(PUBLISHER_VARIABLE, "notafilter", ["1"])],
                ),
            ),
            baselines={
                "unfiltered": Req(
                    url=QUERY_URL,
                    method="POST",
                    json=_body(
                        PUBLISHERS_TABLE_ID,
                        [_clause(DEFAULT_VARIABLE, "all")],
                    ),
                )
            },
            notes="Invalid value for the typed selection-kind field of a "
            "filter clause; the documented vocabulary is all/item/between/"
            "like/top/greaterthan/lessthan. The documentation says a bad "
            "clause answers 400 with a text/plain echo of the body. The "
            "2026-12-06 live check answered 502 (gateway outage).",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=QUERY_URL,
                method="POST",
                json={
                    "tabell_id": 850,
                    "api_versjon": 1,
                    "variabler": ["*"],
                    "sortBy": [],
                    "filter": [
                        {
                            "variabel": PUBLISHER_VARIABLE,
                            "selection": {
                                "filter": "item",
                                "values": [EXAMPLE_PUBLISHER_ID],
                                "exlude": [],
                            },
                        }
                    ],
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=QUERY_URL,
                    method="POST",
                    json=_body(
                        PUBLISHERS_TABLE_ID,
                        [_clause(DEFAULT_VARIABLE, "all")],
                    ),
                ),
                "filtered": Req(
                    url=QUERY_URL,
                    method="POST",
                    json=_body(
                        PUBLISHERS_TABLE_ID,
                        [_clause(PUBLISHER_VARIABLE, "item", [EXAMPLE_PUBLISHER_ID])],
                    ),
                ),
            },
            notes="Typo of the exclude key inside a filter clause; the "
            "documentation spells it exclude. The 2026-12-06 live check "
            "answered 502 (gateway outage).",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=QUERY_URL, method="POST"),
            na_reason="The API has no page-size parameter: answers are whole "
            "JSON lists carrying every matching record and the documentation "
            "defines no maximum.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=QUERY_URL, method="POST"),
            na_reason="The API has no paging at all, so no paging window "
            "exists to page past.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=QUERY_URL,
                method="POST",
                json=_body(
                    PUBLISHERS_TABLE_ID,
                    [_clause(PUBLISHER_VARIABLE, "item", [MISSING_ITEM_ID])],
                ),
            ),
            client_call=_p5_client,
            notes="Well-formed item id that is not registered, filtered on "
            "the id column of table 850; the client maps an empty answer to "
            "NotFoundError. Every stored run answers 400, which the "
            "classifier records as a loud rejection of the missing id. The "
            "502 gateway outage prevented the live existence check, so "
            "verify the id really is unregistered once the endpoint "
            "recovers.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=QUERY_URL,
                method="POST",
                json=_body(
                    JOURNALS_TABLE_ID,
                    [_clause(JOURNAL_VARIABLE, "item", [EXAMPLE_JOURNAL_ID])],
                ),
            ),
            notes="Descriptive: which quota headers an ordinary 200 carries.",
        ),
    ],
)

TARGETED = [
    TargetedProbe(
        probe_id="hkdir.dynamic-columns",
        api="hkdir",
        item_ids=["hkdir-03"],
        description=(
            "The Nivå <year> columns of tables 850 and 851 grow one column "
            "per year without notice; the probe lists the column names of a "
            "record and expects a Nivå 2026 column alongside the earlier "
            "years."
        ),
        expected_upstream_defect=(
            "Consumers with fixed schemas silently miss the new year column "
            "and store incomplete level data."
        ),
        raw=_dynamic_columns_raw,
        client=None,
        expected_client_outcome=None,
    ),
]
