"""Readers of Link headers and link set bodies, against captured payloads."""

from bibliofabric.signposting import (
    link_urls,
    linkset_from_links,
    parse_links,
)
from bibliofabric.signposting.models import SignpostingLinkset

from .conftest import LANDING_URL, load_json, load_text


def test_zenodo_header_parses_every_entry_and_attribute():
    links = parse_links(load_text("zenodo_link_header.txt"), LANDING_URL)
    assert len(links) == 20
    items = [link for link in links if link.rel == "item"]
    assert len(items) == 1
    assert items[0].media_type == "application/zip"
    describedby = [link for link in links if link.rel == "describedby"]
    assert len(describedby) == 15
    profiles = [link.profile for link in describedby if link.profile]
    assert profiles == ["https://datapackage.org/profiles/2.0/datapackage.json"]
    types = [link.href for link in links if link.rel == "type"]
    assert types == [
        "https://schema.org/SoftwareSourceCode",
        "https://schema.org/AboutPage",
    ]


def test_dataverse_compact_header_parses():
    links = parse_links(load_text("dataverse_link_header.txt"), LANDING_URL)
    assert len(links) == 10
    assert [link.rel for link in links[:3]] == ["cite-as", "item", "item"]
    assert [link.media_type for link in links if link.rel == "item"] == [
        "application/x-spss-sav",
        "application/pdf",
    ]
    assert [link.href for link in links if link.rel == "license"] == [
        "http://creativecommons.org/publicdomain/zero/1.0"
    ]


def test_relative_references_resolve_against_the_base_url():
    links = parse_links(
        '<files/data.pdf>; rel="item"; anchor="/a/b/"', "https://example.org/a/b/"
    )
    assert links[0].href == "https://example.org/a/b/files/data.pdf"
    assert links[0].anchor == "https://example.org/a/b/"


def test_multiple_rel_tokens_produce_one_link_each():
    links = parse_links(
        '<https://example.org/x>; rel="item collection"', "https://example.org/"
    )
    assert [link.rel for link in links] == ["item", "collection"]
    assert links[0].href == links[1].href == "https://example.org/x"


def test_empty_and_malformed_values_contribute_nothing():
    assert parse_links(None, "https://example.org/") == []
    assert parse_links("", "https://example.org/") == []
    assert parse_links("nonsense", "https://example.org/") == []
    assert parse_links("<https://example.org/x>", "https://example.org/") == []


def test_unquoted_and_quoted_attributes_and_extras():
    links = parse_links(
        '<https://example.org/x>; rel=item; type="application/pdf";'
        ' title="A, comma"; datetime="Thu, 13 Jun 2019 09:34:33 GMT"',
        "https://example.org/",
    )
    link = links[0]
    assert link.rel == "item"
    assert link.media_type == "application/pdf"
    assert link.model_extra == {
        "title": "A, comma",
        "datetime": "Thu, 13 Jun 2019 09:34:33 GMT",
    }


def test_link_urls_keep_the_first_entry_per_token():
    header = load_text("dataverse_link_header.txt")
    mapping = link_urls(header)
    assert mapping["cite-as"] == "https://doi.org/10.34894/SRSB8I"
    assert mapping["item"] == "https://dataverse.nl/api/access/datafile/192733"
    assert mapping["linkset"].endswith("linkset?persistentId=doi:10.34894/SRSB8I")
    assert link_urls(None) == {}


def test_dataverse_json_linkset_validates_with_license_object_quirk():
    linkset = SignpostingLinkset.model_validate(load_json("dataverse_linkset.json"))
    assert len(linkset.groups) == 3
    group = linkset.groups[0]
    assert (
        group.anchor
        == "https://dataverse.nl/dataset.xhtml?persistentId=doi:10.34894/SRSB8I"
    )
    assert len(group.links) == 19
    assert [link.href for link in group.licenses] == [
        "http://creativecommons.org/publicdomain/zero/1.0"
    ]
    assert len(group.items) == 2
    assert len(group.describedby) == 13


def test_zenodo_json_linkset_validates():
    linkset = SignpostingLinkset.model_validate(load_json("zenodo_linkset.json"))
    assert len(linkset.groups) == 3
    group = linkset.groups[0]
    assert [link.href for link in group.cite_as] == [
        "https://doi.org/10.5281/zenodo.1238808"
    ]
    assert len(group.describedby) == 15
    # The zip file points back at the record with ``collection``, and the
    # record API answers ``describes`` from its own anchor.
    assert [group.anchor for group in linkset.groups[1:]] == [
        "https://zenodo.org/records/1238808/files/SJCross/ModularImageAnalysis-v0.5.1.zip",
        "https://zenodo.org/api/records/1238808",
    ]
    assert len(linkset.groups[1].collections) == 1
    assert len(linkset.groups[2].describes) == 1


def test_unknown_document_members_stay_on_the_linkset_model():
    data = load_json("dataverse_linkset.json")
    assert isinstance(data, dict)
    data["linkset+json-profile"] = "https://signposting.org/profiles/linkset+json/2023"
    linkset = SignpostingLinkset.model_validate(data)
    extra = linkset.model_extra or {}
    assert extra["linkset+json-profile"] == (
        "https://signposting.org/profiles/linkset+json/2023"
    )


def test_citef_body_groups_links_by_anchor():
    body = (
        "<https://authors.example.net/johndoe>\n"
        '   ; rel="author"\n'
        '   ; type="application/rdf+xml"\n'
        '   ; anchor="https://example.org/resource1",\n'
        "<https://example.org/resource1?version=3>\n"
        '   ; rel="latest-version"\n'
        '   ; type="text/html"\n'
        '   ; anchor="https://example.org/resource1",\n'
        "<https://example.org/resource1>\n"
        '   ; rel="collection"\n'
        '   ; anchor="https://example.org/resource1?version=3"'
    )
    document_url = "https://example.org/links/resource1"
    linkset = linkset_from_links(parse_links(body, document_url), document_url)
    assert [group.anchor for group in linkset.groups] == [
        "https://example.org/resource1",
        "https://example.org/resource1?version=3",
    ]
    first = linkset.groups[0]
    assert [(link.rel, link.media_type) for link in first.links] == [
        ("author", "application/rdf+xml"),
        ("latest-version", "text/html"),
    ]


def test_citef_links_without_anchor_default_to_the_document_url():
    body = '<https://example.org/resource1.pdf>; rel="item"; type="application/pdf"'
    document_url = "https://example.org/links/resource1"
    linkset = linkset_from_links(parse_links(body, document_url), document_url)
    assert linkset.groups[0].anchor == document_url
