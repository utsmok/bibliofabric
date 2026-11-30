"""Model parsing against trimmed real-API payloads."""

import pytest

from bibliofabric.dryad import (
    DryadDataset,
    DryadFile,
    DryadRole,
    DryadVersion,
    normalize_dryad_doi,
)
from bibliofabric.dryad.unwrapper import DryadUnwrapper
from bibliofabric.exceptions import ConfigurationError

from ..conftest import DOI, VERSION_ID, load_fixture

DATASET = load_fixture("dataset.json")
VERSION = load_fixture("version.json")
FILE = load_fixture("file.json")
BROWSE_PAGE = load_fixture("browse_page.json")
SEARCH_PAGE = load_fixture("search_page.json")


def test_dataset_detail_parses():
    got = DryadDataset.model_validate(DATASET)
    assert got.doi == DOI
    assert got.id == DATASET["id"]
    assert got.title == DATASET["title"]
    assert got.version_number == 2
    assert got.version_id == int(
        DATASET["_links"]["stash:version"]["href"].rstrip("/").rsplit("/", 1)[-1]
    )
    assert got.license == "https://spdx.org/licenses/CC0-1.0.html"
    assert got.metrics is not None
    assert got.authors[0].name == "Borja Figueirido"
    assert got.keywords[0] == DATASET["keywords"][0]


def test_search_and_browse_items_parse():
    for item in BROWSE_PAGE["_embedded"]["stash:datasets"]:
        got = DryadDataset.model_validate(item)
        assert got.identifier
    for item in SEARCH_PAGE["_embedded"]["stash:datasets"]:
        got = DryadDataset.model_validate(item)
        assert got.title


def test_browse_item_without_changed_fields():
    """A list item without ``changedFields`` still validates to an empty list."""
    item = dict(BROWSE_PAGE["_embedded"]["stash:datasets"][0])
    item.pop("changedFields", None)
    got = DryadDataset.model_validate(item)
    assert got.changed_fields == []


def test_version_parses_and_reads_id_from_links():
    got = DryadVersion.model_validate(VERSION)
    assert got.id == VERSION_ID
    assert got.title == VERSION["title"]
    assert got.version_number == 1


def test_file_parses_and_reads_ids_from_links():
    got = DryadFile.model_validate(FILE)
    assert got.id == 1
    assert got.version_id == VERSION_ID
    assert got.digest_type == "md5"
    assert got.path == "Crocuta_bite.inp"


def test_author_roles_accept_strings_and_objects():
    payload = {
        "authors": [
            {
                "firstName": "Ada",
                "lastName": "Lovelace",
                "roles": [
                    {
                        "role": "Investigation",
                        "identifier": "https://credit.niso.org/contributor-roles/investigation",
                    },
                    "Software",
                ],
            }
        ]
    }
    dataset = DryadDataset.model_validate(payload)
    roles = dataset.authors[0].roles
    assert isinstance(roles[0], DryadRole)
    assert roles[0].role == "Investigation"
    assert roles[1] == "Software"


def test_extra_keys_are_absorbed():
    payload = dict(DATASET)
    payload["brandNewUpstreamField"] = {"a": 1}
    got = DryadDataset.model_validate(payload)
    assert got.model_dump()["brandNewUpstreamField"] == {"a": 1}


def test_unwrapper_rejects_a_non_object_item():
    unwrapper = DryadUnwrapper()
    with pytest.raises(Exception, match="instead of a JSON object"):
        unwrapper.item([1, 2])
    assert unwrapper.results({"_embedded": {"missing": True}}) == []
    assert unwrapper.results({"_embedded": "nope"}) == []
    assert unwrapper.total({"total": "bogus"}) is None
    assert unwrapper.next_cursor({"anything": 1}) is None


def test_normalize_dryad_doi_spellings():
    for value in (
        "10.5061/dryad.7rh4625",
        "doi:10.5061/dryad.7rh4625",
        "DOI:10.5061/DRYAD.7RH4625",
        "https://doi.org/10.5061/dryad.7rh4625",
        "http://datadryad.org/dataset/doi:10.5061/dryad.7rh4625",
        "https://datadryad.org/datasets/doi%3A10.5061%2Fdryad.7rh4625",
        "https://datadryad.org/dryad.7rh4625",
    ):
        assert normalize_dryad_doi(value) == DOI


def test_normalize_dryad_doi_rejects_foreign_values():
    for value in (
        "10.1234/other.123",
        "https://example.com/datasets/1",
        "doi:10.5061/dryad.",
        "",
    ):
        with pytest.raises(ConfigurationError):
            normalize_dryad_doi(value)
