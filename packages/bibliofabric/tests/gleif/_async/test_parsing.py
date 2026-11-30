"""Parsing: real payloads through the resource clients, flattening, meta."""

import pytest

from bibliofabric import ValidationError

from ..conftest import envelope, lei_record, load_fixture

RECORD = load_fixture("lei_record.json")
PAGE = load_fixture("lei_records_list.json")
RELATIONSHIP = load_fixture("relationship_record.json")
ISINS = load_fixture("isins_page.json")
MODIFICATIONS = load_fixture("field_modifications_page.json")
AUTOCOMPLETE = load_fixture("autocompletions.json")
FUZZY = load_fixture("fuzzycompletions.json")
FIELD = load_fixture("field.json")
ISSUER = load_fixture("lei_issuer.json")
ISSUER_JURISDICTIONS = load_fixture("lei_issuer_jurisdictions.json")
COUNTRIES = load_fixture("countries_page.json")
COUNTRY = load_fixture("country.json")
LEGAL_FORM = load_fixture("entity_legal_form.json")
AUTHORITY = load_fixture("registration_authority.json")
AGENT = load_fixture("registration_agent.json")


async def test_lei_record_from_real_payload(client, httpx_mock):
    httpx_mock.add_response(json={"data": RECORD})
    record = await client.lei_records.get("3358006NHDBD9D603178")
    assert record.lei == "3358006NHDBD9D603178"
    assert record.id == "3358006NHDBD9D603178"
    assert record.legal_name == "BARKHA TRADING COMPANY"
    assert record.country == "IN"
    assert record.registration.status == "ISSUED"
    assert record.registration.managing_lou == "335800FVH4MOKZS9VH40"
    assert record.entity.legal_address.city == "HISAR"
    assert record.entity.legal_name.language == "en"


async def test_lei_record_keeps_extra_attributes_and_relationships(client, httpx_mock):
    httpx_mock.add_response(json={"data": RECORD})
    record = await client.lei_records.get("3358006NHDBD9D603178")
    # undocumented attribute keys stay reachable
    assert record.model_extra is not None
    assert record.relationships is not None
    assert set(record.relationships) >= {"managing-lou", "lei-issuer"}


async def test_search_page_parses_and_reads_total(client, httpx_mock):
    httpx_mock.add_response(json=PAGE)
    page = await client.lei_records.search()
    assert page.total == 3511034
    assert page.page == 1
    assert page.next_cursor is None
    assert page.meta["meta"]["goldenCopy"]["publishDate"].startswith("20")
    first = page.results[0]
    assert first.lei == PAGE["data"][0]["attributes"]["lei"]
    assert first.name is not None or first.legal_name is not None


async def test_count_reads_meta_pagination_total(client, httpx_mock):
    httpx_mock.add_response(json=envelope([lei_record()], total=42))
    assert await client.lei_records.count({"country": "DE"}) == 42


async def test_relationship_record_parses(client, httpx_mock):
    httpx_mock.add_response(json={"data": RELATIONSHIP})
    record = await client.lei_records.direct_parent_relationship("549300O2RJD085G2U755")
    assert record is not None
    assert record.relationship.type == "IS_DIRECTLY_CONSOLIDATED_BY"
    assert record.relationship.start_node.id == "549300O2RJD085G2U755"
    assert record.relationship.end_node.id == "529900IYQRX2JSSIZA36"
    assert record.registration.status == "LAPSED"


async def test_isins_page_parses(client, httpx_mock):
    httpx_mock.add_response(json=ISINS)
    isins = await client.lei_records.isins("529900W18LQJJN6SJ336")
    assert [i.isin for i in isins] == ["DE000SX8J0E3", "DE000SX8J0E4"]
    assert isins[0].lei == "529900W18LQJJN6SJ336"


async def test_field_modifications_parse(client, httpx_mock):
    httpx_mock.add_response(json=MODIFICATIONS)
    mods = await client.lei_records.field_modifications("549300O2RJD085G2U755")
    assert mods
    first = mods[0]
    assert first.lei == "549300O2RJD085G2U755"
    assert first.modification_type == "UPDATE"
    assert first.record_type == "LEI"
    assert first.value_old == "ISSUED"


async def test_autocompletions_parse_without_id(client, httpx_mock):
    httpx_mock.add_response(json=AUTOCOMPLETE)
    page = await client.autocompletions.search({"field": "fulltext"}, query="bank")
    assert page.total is None
    first = page.results[0]
    assert first.value == "BANK"
    assert first.highlighting == "<b>BANK</b>"


async def test_fuzzy_completions_parse(client, httpx_mock):
    httpx_mock.add_response(json=FUZZY)
    page = await client.fuzzy_completions.search({"field": "fulltext"}, query="bank")
    assert page.results
    assert page.results[0].value is not None


async def test_code_lists_parse(client, httpx_mock):
    httpx_mock.add_response(json={"data": FIELD})
    field = await client.fields.get("LEIREC_LEI")
    assert field.field == "lei"
    assert field.sortable is True
    assert field.operators == ["MATCH", "NOT_MATCH"]

    httpx_mock.add_response(json={"data": ISSUER})
    issuer = await client.lei_issuers.get("029200067A7K6CH0H586")
    assert issuer.name == "Central Securities Clearing System PLC"

    httpx_mock.add_response(json=ISSUER_JURISDICTIONS)
    jurisdictions = await client.lei_issuers.jurisdictions("029200067A7K6CH0H586")
    assert jurisdictions[0].country_code == "NG"

    httpx_mock.add_response(json=COUNTRIES)
    page = await client.countries.search()
    assert page.results[0].name == "Andorra"

    httpx_mock.add_response(json={"data": COUNTRY})
    country = await client.countries.get("AD")
    assert country.code == "AD"

    httpx_mock.add_response(json={"data": LEGAL_FORM})
    form = await client.entity_legal_forms.get("09K3")
    assert form.names[0].local_name.startswith("Samstarvsfelag")

    httpx_mock.add_response(json={"data": AUTHORITY})
    authority = await client.registration_authorities.get("RA000001")
    assert authority.jurisdictions[0].country_code == "AF"

    httpx_mock.add_response(json={"data": AGENT})
    agent = await client.registration_agents.get("5d10d4dc929ab6.72309473")
    assert agent.name == "CDS Securities Management Solutions"


async def test_batch_get_returns_records_by_lei(client, httpx_mock):
    records = [
        lei_record("529900IYQRX2JSSIZA36"),
        lei_record("549300O2RJD085G2U755"),
    ]
    httpx_mock.add_response(json=envelope(records))
    batch = await client.lei_records.batch_get(
        ["529900IYQRX2JSSIZA36", "549300O2RJD085G2U755"]
    )
    assert set(batch) == {r["id"] for r in records}
    for record in batch.values():
        assert isinstance(record.lei, str)


async def test_invalid_record_raises_with_raw(client, httpx_mock):
    httpx_mock.add_response(
        json={"data": {"id": "x", "type": "lei-records", "attributes": {"lei": 42}}}
    )
    with pytest.raises(ValidationError):
        await client.lei_records.get("529900IYQRX2JSSIZA36")
