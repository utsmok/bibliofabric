"""The DBH Nivå battery and targeted probes.

The Nivå API takes POST requests whose JSON body names a table
(``tabell_id``), the variables to read, and a ``filter`` list of
``{"variabel": ..., "selection": {"filter": ..., "values": [...]}}``
rows; it answers a JSON array of records and has no paging. Errors arrive
with HTTP statuses, so the convention is HTTP_STATUS. The metadata is
licensed CC BY, so body excerpts stay off. The whole endpoint answered
502 Bad Gateway during the 2026-12-06 live checks, so the battery
observations from that run describe the outage, not the API's own
behaviour; the requests follow the provider documentation.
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

#: HTTP status the battery treats as success.
HTTP_OK = 200
#: Two or more Nivå year columns show the dynamic-column shape.
MIN_NIVA_COLUMNS = 2

BASE_URL = "https://api.dbh.fsdh.no/v1/hkdir"
PUBLISHERS_TABLE_ID = "850"
JOURNALS_TABLE_ID = "851"
PUBLISHERS_URL = f"{BASE_URL}/tabell/{PUBLISHERS_TABLE_ID}"
JOURNALS_URL = f"{BASE_URL}/tabell/{JOURNALS_TABLE_ID}"

PUBLISHER_VARIABLE = "Forlag id"
JOURNAL_VARIABLE = "Tidsskrift id"

#: The item id the provider documentation uses as its example.
EXAMPLE_JOURNAL_ID = "478900"

#: A well-formed item id that is not registered; the 502 outage prevented a
#: live check, so P5 remains to verify once the endpoint recovers.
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


def _body(table_id: str, *variables: str, values: list[str] | None = None) -> dict:
    filter_rows = [
        {
            "variabel": variable,
            "selection": {
                "filter": "item" if values else "all",
                "values": values or [],
                "exclude": [],
            },
        }
        for variable in variables
    ]
    return {
        "tabell_id": int(table_id),
        "api_versjon": 1,
        "variabler": list(variables),
        "sortBy": [],
        "filter": filter_rows,
    }


def _client(credentials: Mapping[str, str]) -> HkdirClient:
    return HkdirClient(HkdirSettings(_env_file=None))


async def _p5_client(context: ProbeContext) -> ClientObservation:
    async with _client(context.credentials) as client:
        record = await client.publishers.get(int(MISSING_ITEM_ID))
    return ClientObservation(
        count=1,
        ids=[str(record["Forlag id"])]
        if isinstance(record, dict) and record.get("Forlag id")
        else [],
        note=f"publishers.get({MISSING_ITEM_ID!r})",
    )


async def _dynamic_columns_raw(context: ProbeContext) -> Observation:
    """List the column names of one journals-table record."""
    outcome = await context.client.send(
        "hkdir.dynamic-columns.raw",
        Req(
            url=JOURNALS_URL,
            method="POST",
            json=_body(
                JOURNALS_TABLE_ID, JOURNAL_VARIABLE, values=[EXAMPLE_JOURNAL_ID]
            ),
        ),
    )
    if outcome.response is None or outcome.response.status_code != HTTP_OK:
        status = outcome.response.status_code if outcome.response else None
        return Observation(
            reproduced=None,
            details={"problem": "transport_or_status", "status": status},
        )
    records = _records(outcome.response)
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
                url=PUBLISHERS_URL,
                method="POST",
                json={
                    "tabell_id": 850,
                    "api_versjon": 1,
                    "variabler": [PUBLISHER_VARIABLE],
                    "sortBy": [],
                    "filter": [
                        {
                            "variabel": PUBLISHER_VARIABLE,
                            "selection": {
                                "filter": "notafilter",
                                "values": ["1"],
                                "exclude": [],
                            },
                        }
                    ],
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=PUBLISHERS_URL,
                    method="POST",
                    json=_body(
                        PUBLISHERS_TABLE_ID, PUBLISHER_VARIABLE, values=["478900"]
                    ),
                )
            },
            notes="Invalid value for the typed selection filter name; the "
            "filter vocabulary (item/all/between) is documented. The 502 "
            "outage prevented a live check on 2026-12-06.",
        ),
        BatteryCase(
            probe=Probe.P2,
            request=Req(
                url=PUBLISHERS_URL,
                method="POST",
                json={
                    "tabell_id": 850,
                    "api_versjon": 1,
                    "variabler": [PUBLISHER_VARIABLE],
                    "sortBy": [],
                    "filter": [
                        {
                            "variabel": PUBLISHER_VARIABLE,
                            "selection": {
                                "filter": "item",
                                "values": ["478900"],
                                "exlude": [],
                            },
                        }
                    ],
                },
            ),
            baselines={
                "unfiltered": Req(
                    url=PUBLISHERS_URL,
                    method="POST",
                    json=_body(
                        PUBLISHERS_TABLE_ID, PUBLISHER_VARIABLE, values=["478900"]
                    ),
                ),
                "filtered": Req(
                    url=PUBLISHERS_URL,
                    method="POST",
                    json=_body(
                        PUBLISHERS_TABLE_ID, PUBLISHER_VARIABLE, values=["478900"]
                    ),
                ),
            },
            notes="Typo of the exclude key inside the selection object; the "
            "documentation spells it exclude. The 502 outage prevented a live "
            "check on 2026-12-06.",
        ),
        BatteryCase(
            probe=Probe.P3,
            request=Req(url=PUBLISHERS_URL, method="POST"),
            na_reason="The API has no page-size parameter: answers are whole "
            "JSON arrays and the documentation defines no maximum.",
        ),
        BatteryCase(
            probe=Probe.P4,
            request=Req(url=PUBLISHERS_URL, method="POST"),
            na_reason="The API has no paging at all, so no paging window "
            "exists to page past.",
        ),
        BatteryCase(
            probe=Probe.P5,
            request=Req(
                url=PUBLISHERS_URL,
                method="POST",
                json=_body(
                    PUBLISHERS_TABLE_ID, PUBLISHER_VARIABLE, values=[MISSING_ITEM_ID]
                ),
            ),
            client_call=_p5_client,
            notes="Well-formed item id that is not registered on the by-item "
            "filter route; the client maps a 204 empty answer to NotFoundError. "
            "The 502 outage prevented the live existence check, so verify the "
            "id really is unregistered once the endpoint recovers.",
        ),
        BatteryCase(
            probe=Probe.P6,
            request=Req(
                url=JOURNALS_URL,
                method="POST",
                json=_body(
                    JOURNALS_TABLE_ID, JOURNAL_VARIABLE, values=[EXAMPLE_JOURNAL_ID]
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
            "The Nivå <year> columns of tables 850 and 851 grow one column per "
            "year without notice; the probe lists the column names of a record "
            "and expects a Nivå 2026 column alongside the earlier years."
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
