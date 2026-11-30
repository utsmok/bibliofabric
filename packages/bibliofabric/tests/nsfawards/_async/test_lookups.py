"""The v2 lookup routes."""

from ..conftest import load_fixture


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_code_maps(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("org_names.json"))
    httpx_mock.add_response(json=load_fixture("states.json"))
    httpx_mock.add_response(json=load_fixture("instruments.json"))
    org_names = await client.lookups.org_names()
    states = await client.lookups.states()
    instruments = await client.lookups.instruments()
    assert (
        org_names["06020000"] == "AGS - Division of Atmospheric and Geospace Sciences"
    )
    assert states["DE"] == "Delaware"
    assert instruments["0"] == "Standard Grant"
    paths = [request.url.path for request in httpx_mock.get_requests()]
    assert paths == [
        "/services/v2/orgNames",
        "/services/v2/states",
        "/services/v2/instruments",
    ]


async def test_countries(client, httpx_mock):
    httpx_mock.add_response(json={"AE": "United Arab Emirates", "AL": "Albania"})
    countries = await client.lookups.countries()
    assert countries["AL"] == "Albania"


async def test_congressional_districts(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("cong_dist.json"))
    districts = await client.lookups.congressional_districts("MT")
    assert districts == ["00", "01", "02"]
    assert last_request(httpx_mock).url.path == "/services/v2/congDistCodeByState/MT"


async def test_principal_investigators(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("pi_lookup.json"))
    people = await client.lookups.principal_investigators("smith")
    assert len(people) == 2
    person = people[0]
    assert person.last_name == "Smith"
    assert person.first_name == "Brittany"
    assert person.institution_id == "0029728000"
    assert person.email_address.strip() == "bsmith27@ncsu.edu"
    assert last_request(httpx_mock).url.path == "/services/v2/piLookup/smith/300"


async def test_principal_investigators_take_a_limit(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.lookups.principal_investigators("smith", limit=25)
    assert last_request(httpx_mock).url.path == "/services/v2/piLookup/smith/25"


async def test_institutions(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("institutions.json"))
    institutions = await client.lookups.institutions("montana")
    assert len(institutions) == 2
    assert "Montana" in institutions[0].name
    assert institutions[0].state_code == "MT"


async def test_programs(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("programs.json"))
    programs = await client.lookups.programs("ADVANCE")
    assert programs[0].code == "016Y00"
    assert programs[0].long_name == "ADVANCE"
    assert programs[1].long_name is None


async def test_program_elements(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("pgm_eles.json"))
    elements = await client.lookups.program_elements("antarctic")
    assert elements[0].element_id == "529400"
    assert elements[0].long_name == "Antarctic Education"
    assert (
        last_request(httpx_mock).url.path
        == "/services/v2/pgmElesLookup/antarctic/false/300"
    )


async def test_program_elements_include_admin(client, httpx_mock):
    httpx_mock.add_response(json=[])
    await client.lookups.program_elements("antarctic", include_admin=True)
    assert (
        last_request(httpx_mock).url.path
        == "/services/v2/pgmElesLookup/antarctic/true/300"
    )


async def test_program_references_answer_an_empty_list(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("pgm_refs.json"))
    assert await client.lookups.program_references("LSIS") == []
