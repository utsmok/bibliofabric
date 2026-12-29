"""The models against trimmed live records: the JSON-LD dataset and the search hit."""

from datetime import date, datetime

import pytest
from pydantic import ValidationError as PydanticValidationError

from bibliofabric import APIError
from bibliofabric.pangaea import (
    PangaeaAgent,
    PangaeaDataset,
    PangaeaDistribution,
    PangaeaGeo,
    PangaeaSearchHit,
    PangaeaVariable,
    downloadable_renditions,
)
from bibliofabric.pangaea.thumb import flatten_hit

from ..conftest import BINARY_URL, load_fixture

LEAF = load_fixture("jsonld_leaf.json")
PARENT = load_fixture("jsonld_parent.json")
MORATORIUM = load_fixture("jsonld_moratorium.json")
BINARY = load_fixture("jsonld_binary.json")
SINGLE = load_fixture("jsonld_single_creator.json")
UNPUBLISHED = load_fixture("jsonld_unpublished.json")
SIGNUP = load_fixture("jsonld_signup.json")
BOX = load_fixture("jsonld_box.json")
SEARCH = load_fixture("search_foraminifera.json")
UNPUBLISHED_HITS = load_fixture("search_unpublished.json")


def dataset(payload: dict) -> PangaeaDataset:
    return PangaeaDataset.model_validate(payload)


def geo_of(ds: PangaeaDataset) -> PangaeaGeo:
    assert ds.spatial_coverage is not None and ds.spatial_coverage.geo is not None
    return ds.spatial_coverage.geo


def test_leaf_dataset_reads_the_record():
    ds = dataset(LEAF)
    assert ds.type_ == ["Dataset"]
    assert ds.doi == "10.1594/PANGAEA.962980"
    assert ds.number == 962980
    assert ds.id is None
    assert ds.url == "https://doi.pangaea.de/10.1594/PANGAEA.962980"
    assert ds.name is not None and ds.name.startswith("Benthic foraminiferal")
    assert ds.publication_year == 2023
    assert ds.date_published == "2023-10-23"
    assert ds.license == "https://creativecommons.org/licenses/by/4.0/"
    assert ds.is_accessible_for_free is True
    assert ds.conditions_of_access == "unrestricted"
    assert ds.is_series is False
    assert ds.additional_type == "dataset"
    assert ds.conforms_to == "http://mlcommons.org/croissant/1.0"
    assert ds.in_language == "en"
    assert ds.context is not None and ds.context["@vocab"] == "https://schema.org/"
    assert ds.publisher is not None and ds.publisher.name == "PANGAEA"
    catalog = ds.included_in_data_catalog
    assert catalog is not None and catalog.url == "https://www.pangaea.de/"
    assert ds.parent_doi is None


def test_creators_are_agents_even_for_one_creator():
    first = dataset(LEAF).creator[0]
    assert isinstance(first, PangaeaAgent)
    assert first.is_person
    assert first.orcid == "0000-0002-5899-9959"
    assert first.family_name == "Hollstein"
    assert first.affiliation is not None
    assert first.affiliation.identifier == "https://ror.org/04ers2y35"
    single = dataset(SINGLE).creator
    assert len(single) == 1
    assert single[0].name == "EPICA Community Members"
    assert single[0].is_person is False


def test_citations_reverse_links_and_keywords():
    ds = dataset(LEAF)
    assert ds.description == ds.abstract
    assert ds.keyword_list == [
        "Benthic foraminifera",
        "stable oxygen isotopes",
        "Western Pacific Warm Pool",
        "δ18O",
    ]
    assert len(ds.citation) == 1
    assert ds.citation[0].doi == "10.1594/PANGAEA.910198"
    assert ds.citation[0].additional_type == "dataset publication series"
    reverse = ds.reverse
    assert reverse is not None
    article = reverse["isBasedOn"]
    assert article["@type"] == ["CreativeWork", "ScholarlyArticle"]
    assert article["isPartOf"]["volumeNumber"] == "35(6)"
    example = dataset(SINGLE).work_example
    assert example is not None and example.doi == "10.1594/PANGAEA.552270"
    assert len(dataset(BINARY).citation) == 5


def test_coverage_and_size():
    point = geo_of(dataset(LEAF))
    assert point.type_ == ["GeoCoordinates"]
    assert (point.latitude, point.longitude) == (-2.1878333333333, 150.8605)
    assert point.bounds is None
    assert dataset(LEAF).temporal_range == (datetime(2013, 6, 4, 2, 3),) * 2
    size = dataset(LEAF).size
    assert size is not None and (size.value, size.unit_text) == (239.0, "data points")
    box_ds = dataset(BOX)
    box = geo_of(box_ds)
    assert box.type_ == ["GeoShape"]
    assert box.bounds == (-89.983, -156.607, 82.49, 169.6816)
    assert box.elevation == "0.0m/3233.0m"
    temporal = box_ds.temporal_range
    assert temporal is not None
    assert temporal[0].year == 1992 and temporal[1].year == 2024
    assert temporal[0] < temporal[1]
    assert dataset(UNPUBLISHED).temporal_range is None
    assert geo_of(dataset(BINARY)).elevation == "11.0m"
    grants = dataset(BINARY).funding
    assert grants[0].funder is not None
    assert grants[0].funder.name == "German Research Foundation"


def test_variables_carry_their_ontology_terms():
    variable = dataset(LEAF).variable_measured[0]
    assert variable.name == "DEPTH, sediment/rock"
    assert variable.unit_text == "m"
    terms = variable.subject_of
    assert terms is not None
    assert terms.has_defined_term[0].name == "depth"
    assert terms.has_defined_term[0].identifier == "urn:obo:pato:term:0001595"
    bare = PangaeaVariable.model_validate({"@type": "PropertyValue", "name": "AGE"})
    assert bare.subject_of is None and bare.unit_text is None


def test_a_table_offers_one_download_next_to_the_html_view():
    ds = dataset(LEAF)
    assert len(ds.distribution) == 2
    downloads = downloadable_renditions(ds)
    assert [d.encoding_format for d in downloads] == ["text/tab-separated-values"]
    tab = downloads[0]
    assert tab.content_url == (
        "https://doi.pangaea.de/10.1594/PANGAEA.962980?format=textfile"
    )
    assert tab.file_name == "data_matrix.tab"
    assert tab.type_ == ["cr:FileObject", "DataDownload"]
    assert ds.distribution[1].is_html_view
    assert ds.distribution[1].file_name is None


def test_a_series_offers_one_zip_and_an_upload_its_absolute_url():
    parent = dataset(PARENT)
    assert parent.is_series
    parent_size = parent.size
    assert parent_size is not None and parent_size.unit_text == "datasets"
    assert len(parent.distribution) == 1
    zip_rendition = parent.distribution[0]
    assert zip_rendition.encoding_format == "application/zip"
    assert zip_rendition.content_url.endswith("?format=zip")
    assert zip_rendition.file_name is None
    binary = downloadable_renditions(dataset(BINARY))[0]
    assert binary.content_url == BINARY_URL
    assert binary.file_name == "mwr_processed_2025.zip"
    binary_size = dataset(BINARY).size
    assert binary_size is not None and binary_size.unit_text == "MBytes"


def test_restricted_records_say_how():
    moratorium = dataset(MORATORIUM)
    assert moratorium.is_accessible_for_free is False
    assert moratorium.conditions_of_access == "access rights needed"
    assert moratorium.parent_doi == "10.1594/PANGAEA.996025"
    assert moratorium.is_part_of == "https://doi.org/10.1594/PANGAEA.996025"
    signup = dataset(SIGNUP)
    assert signup.is_accessible_for_free is False
    assert signup.conditions_of_access == "signup required"
    source = signup.source_organization
    assert source is not None and source.name == "Qualiservice"
    assert signup.license is not None and signup.license.endswith(".pdf")


def test_an_unpublished_record_has_a_number_but_no_doi():
    ds = dataset(UNPUBLISHED)
    assert ds.doi is None
    assert ds.identifier is None
    assert ds.number == 925226
    assert ds.date_published is None
    assert ds.publication_year is None
    assert ds.license is None
    assert ds.creative_work_status == "validated"
    assert ds.is_accessible_for_free is False
    renditions = downloadable_renditions(ds)
    assert renditions[0].content_url.endswith("?format=textfile")


def test_unknown_keys_are_kept_and_bad_payloads_raise():
    ds = dataset({**LEAF, "schemaVersion": "1.0"})
    extra = ds.model_extra
    assert extra is not None and extra["schemaVersion"] == "1.0"
    with pytest.raises(PydanticValidationError):
        dataset({"@type": "Dataset", "distribution": [{"encodingFormat": "text/html"}]})


def test_search_hits_merge_the_source_and_the_thumbnail():
    hits = [flatten_hit(hit) for hit in SEARCH["hits"]["hits"]]
    parent = PangaeaSearchHit.model_validate(hits[1])
    assert parent.id == 910309
    assert parent.score == 18.66893
    assert parent.doi == "10.1594/PANGAEA.910309"
    assert parent.title is not None and parent.title.startswith("δ18O and Mg/Ca")
    assert parent.author_line is not None
    assert parent.author_line.startswith("Salgueiro, E; Voelker, AHL")
    assert parent.authors[0] == "Salgueiro, Emilia"
    assert (parent.year, parent.dataset_type) == (2019, "dataset publication series")
    assert parent.is_series and parent.is_published and not parent.is_restricted
    assert parent.children == [910277, 910305, 910308, 910311, 936245, 936247, 936253]
    assert (parent.size_value, parent.size_unit, parent.data_points) == (
        7.0,
        "datasets",
        None,
    )
    assert (parent.west, parent.south, parent.north) == (-10.1892, 41.551, 42.9194)
    assert parent.published == datetime(2019, 12, 20, 10, 47, 48)
    assert parent.mime_type == "application/zip"
    assert parent.technical_info["hierarchyLevel"] == "parent"
    assert "citable" in parent.oai_sets and parent.project == []
    landing = parent.landing_page
    assert landing is not None and landing.endswith("PANGAEA.910309")
    started = parent.min_date_time
    assert started is not None and started.year == 2006
    assert parent.locations == ["North Atlantic Ocean", "Atlantic Ocean"]


def test_unpublished_hits_report_status_access_and_moratorium():
    record = flatten_hit(UNPUBLISHED_HITS["hits"]["hits"][0])
    hit = PangaeaSearchHit.model_validate(record)
    assert hit.id == 999231
    assert hit.status == "in review"
    assert hit.status_num == 2
    assert hit.doi is None
    assert hit.uri == "https://doi.pangaea.de/10.1594/PANGAEA.999231"
    assert hit.doi_registry_status == "not to be registered"
    assert hit.login_option == "access rights needed"
    assert hit.moratorium_until == date(2027, 6, 22)
    assert hit.is_published is False
    assert hit.is_restricted


def test_a_hit_without_thumbnail_still_validates_and_a_broken_one_raises():
    bare = flatten_hit({"_id": "962980", "_score": None, "_source": {"URI": "x"}})
    hit = PangaeaSearchHit.model_validate(bare)
    assert hit.title is None and hit.technical_info == {}
    with pytest.raises(APIError, match="unreadable xml-thumb"):
        flatten_hit({"_id": "1", "_source": {"xml-thumb": "<md:SearchResult>"}})


def test_distribution_file_name_rules():
    uploaded = PangaeaDistribution(
        content_url=f"{BINARY_URL}?x=1", encoding_format="application/zip"
    )
    assert uploaded.file_name == "mwr_processed_2025.zip"
    named = PangaeaDistribution.model_validate(
        {"@id": "a.tab", "contentUrl": "https://x/?format=textfile"}
    )
    assert named.file_name == "a.tab"
