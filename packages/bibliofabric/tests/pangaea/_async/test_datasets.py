"""The DOI landing: JSON-LD records, citations, downloads, and the errors."""

import pytest

from bibliofabric import AuthError, ConfigurationError, NotFoundError
from bibliofabric.pangaea import downloadable_renditions

from ..conftest import BINARY_URL, LANDING, load_bytes, load_fixture

LEAF = load_fixture("jsonld_leaf.json")
PARENT = load_fixture("jsonld_parent.json")
MORATORIUM = load_fixture("jsonld_moratorium.json")
BINARY = load_fixture("jsonld_binary.json")
UNPUBLISHED = load_fixture("jsonld_unpublished.json")
NOT_FOUND = load_fixture("not_found.html")
UNAUTHORIZED = load_fixture("unauthorized_401.html")
TAB = load_fixture("textfile_962980.tab")
ZIP = load_bytes("parent_910198.zip")
TEXTFILE_URL = f"{LANDING}?format=textfile"
ZIP_URL = "https://doi.pangaea.de/10.1594/PANGAEA.910198?format=zip"


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_get_asks_for_jsonld_under_the_upper_case_doi(client, httpx_mock):
    httpx_mock.add_response(json=LEAF, url=LANDING)
    ds = await client.datasets.get("10.1594/pangaea.962980")
    request = last_request(httpx_mock)
    assert str(request.url) == LANDING
    assert request.headers["accept"] == "application/ld+json"
    assert ds.doi == "10.1594/PANGAEA.962980"
    assert ds.name is not None and ds.name.startswith("Benthic")
    assert len(ds.creator) == 2


async def test_get_accepts_every_id_form(client, httpx_mock):
    httpx_mock.add_response(json=LEAF, url=LANDING, is_reusable=True)
    for value in (962980, "PANGAEA.962980", "https://doi.org/10.1594/PANGAEA.962980"):
        assert (await client.datasets.get(value)).number == 962980


async def test_get_of_an_unknown_number_is_not_found(client, httpx_mock):
    missing = "https://doi.pangaea.de/10.1594/PANGAEA.52"
    httpx_mock.add_response(
        status_code=404,
        text=NOT_FOUND,
        headers={"Content-Type": "text/html"},
        url=missing,
    )
    with pytest.raises(NotFoundError):
        await client.datasets.get("52")


async def test_get_rejects_select_and_foreign_ids_before_any_request(
    client, httpx_mock
):
    with pytest.raises(ConfigurationError, match="does not support field selection"):
        await client.datasets.get("962980", select=["name"])
    with pytest.raises(ConfigurationError, match="not a PANGAEA dataset id"):
        await client.datasets.get("10.5061/dryad.1234")
    assert not httpx_mock.get_requests()


async def test_exists_probes_the_landing(client, httpx_mock):
    httpx_mock.add_response(status_code=200, url=LANDING)
    httpx_mock.add_response(status_code=404, url=LANDING.replace("962980", "52"))
    assert await client.datasets.exists("962980") is True
    assert await client.datasets.exists("52") is False
    assert last_request(httpx_mock).method == "HEAD"


async def test_an_unpublished_record_still_answers(client, httpx_mock):
    url = "https://doi.pangaea.de/10.1594/PANGAEA.925226"
    httpx_mock.add_response(json=UNPUBLISHED, url=url)
    ds = await client.datasets.get("925226")
    assert ds.doi is None and ds.creative_work_status == "validated"


@pytest.mark.parametrize(
    "output_format, parameter, accept, fixture",
    [
        ("text", "citation_text", "text/x-bibliography", "citation_text.txt"),
        ("bibtex", "citation_bibtex", "application/x-bibtex", "citation_bibtex.bib"),
        (
            "ris",
            "citation_ris",
            "application/x-research-info-systems",
            "citation_ris.ris",
        ),
    ],
)
async def test_citation_serves_three_styles(
    client, httpx_mock, output_format, parameter, accept, fixture
):
    text = load_fixture(fixture)
    httpx_mock.add_response(text=text, url=f"{LANDING}?format={parameter}")
    assert await client.datasets.citation("962980", output_format=output_format) == text
    request = last_request(httpx_mock)
    assert dict(request.url.params) == {"format": parameter}
    assert request.headers["accept"] == accept


async def test_download_streams_a_table_from_a_record(client, httpx_mock, tmp_path):
    httpx_mock.add_response(content=TAB.encode("utf-8"), url=TEXTFILE_URL)
    record = client.datasets.model.model_validate(LEAF)
    path = await client.datasets.download(
        record, "text/tab-separated-values", tmp_path / "out" / "data.tab"
    )
    assert path.read_bytes() == TAB.encode("utf-8")
    request = last_request(httpx_mock)
    assert str(request.url) == TEXTFILE_URL
    assert request.headers["accept"] == "text/tab-separated-values"


async def test_download_by_id_fetches_the_record_first(client, httpx_mock, tmp_path):
    httpx_mock.add_response(
        json=BINARY, url="https://doi.pangaea.de/10.1594/PANGAEA.995426"
    )
    httpx_mock.add_response(content=b"PK\x03\x04zip", url=BINARY_URL)
    path = await client.datasets.download(
        "10.1594/PANGAEA.995426", "application/zip", tmp_path / "f.zip"
    )
    assert path.read_bytes() == b"PK\x03\x04zip"
    assert [str(r.url) for r in httpx_mock.get_requests()] == [
        "https://doi.pangaea.de/10.1594/PANGAEA.995426",
        BINARY_URL,
    ]


async def test_download_takes_a_distribution_object_and_a_zip(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(content=ZIP, url=ZIP_URL)
    record = client.datasets.model.model_validate(PARENT)
    rendition = downloadable_renditions(record)[0]
    path = await client.datasets.download(record, rendition, tmp_path / "series.zip")
    assert path.read_bytes() == ZIP
    assert last_request(httpx_mock).headers["accept"] == "application/zip"


async def test_download_refuses_a_media_type_the_record_does_not_offer(
    client, httpx_mock, tmp_path
):
    httpx_mock.add_response(json=LEAF, url=LANDING, is_reusable=True)
    with pytest.raises(NotFoundError, match="no rendition of type 'application/zip'"):
        await client.datasets.download("962980", "application/zip", tmp_path / "x.zip")
    with pytest.raises(NotFoundError, match="no rendition of type 'text/html'"):
        await client.datasets.download("962980", "text/html", tmp_path / "x.html")
    assert len(httpx_mock.get_requests()) == 2


async def test_a_moratorium_download_answers_401_and_leaves_no_file(
    client, httpx_mock, tmp_path
):
    url = "https://doi.pangaea.de/10.1594/PANGAEA.996035"
    httpx_mock.add_response(json=MORATORIUM, url=url)
    httpx_mock.add_response(
        status_code=401,
        text=UNAUTHORIZED,
        headers={
            "Content-Type": "text/html",
            "WWW-Authenticate": 'Bearer realm="https://www.pangaea.de/user/login.php"',
        },
        url=f"{url}?format=textfile",
    )
    target = tmp_path / "data.tab"
    with pytest.raises(AuthError, match="401"):
        await client.datasets.download("996035", "text/tab-separated-values", target)
    assert not target.exists()
    assert not list(tmp_path.iterdir())


async def test_the_landing_pages_not(client):
    resource = client.datasets
    for name in ("search", "iterate", "collect", "first", "count"):
        with pytest.raises(ConfigurationError, match=f"does not support {name}\\(\\)"):
            await getattr(resource, name)("Mg/Ca")
    with pytest.raises(ConfigurationError, match="does not support batch_get"):
        await resource.batch_get(["962980"])
