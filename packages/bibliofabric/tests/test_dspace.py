"""The shared DSpace parsing for the DOAB and OAPEN clients."""

import pytest

from bibliofabric.dspace import (
    DspaceMetadata,
    DspaceUnwrapper,
    DspaceWork,
    normalize_doi,
    parse_xoai_metadata,
    rest_bitstreams,
    rest_metadata,
    work_to_record,
)
from bibliofabric.exceptions import APIError
from bibliofabric.oai import OaiHeader

#: Values of a real DOAB ``xoai`` record (directory.doabooks.org,
#: handle 20.500.12854/62823), trimmed to the fields the tests read.
DOAB_XOAI = """
<metadata xmlns="http://www.openarchives.org/OAI/2.0/">
  <xoai:metadata xmlns:xoai="http://www.lyncode.com/xoai">
    <xoai:element name="dc">
      <xoai:element name="contributor">
        <xoai:element name="author">
          <xoai:element name="*">
            <xoai:field name="value">Cinzia Pieruccini</xoai:field>
            <xoai:field name="value">Paola M. Rossi</xoai:field>
          </xoai:element>
        </xoai:element>
        <xoai:element name="editor">
          <xoai:element name="*">
            <xoai:field name="value">Maria Patera</xoai:field>
          </xoai:element>
        </xoai:element>
      </xoai:element>
      <xoai:element name="date">
        <xoai:element name="issued">
          <xoai:element name="*">
            <xoai:field name="value">2016</xoai:field>
          </xoai:element>
        </xoai:element>
      </xoai:element>
      <xoai:element name="identifier">
        <xoai:element name="uri">
          <xoai:element name="none">
            <xoai:field name="value">https://directory.doabooks.org/handle/20.500.12854/62823</xoai:field>
          </xoai:element>
        </xoai:element>
      </xoai:element>
      <xoai:element name="language">
        <xoai:element name="*">
          <xoai:field name="value">eng</xoai:field>
        </xoai:element>
      </xoai:element>
      <xoai:element name="subject">
        <xoai:element name="*">
          <xoai:field name="value">PK1-9601</xoai:field>
        </xoai:element>
      </xoai:element>
      <xoai:element name="title">
        <xoai:element name="*">
          <xoai:field name="value">A World of Nourishment</xoai:field>
        </xoai:element>
        <xoai:element name="en_US">
          <xoai:field name="value">A World of Nourishment (US spelling)</xoai:field>
        </xoai:element>
      </xoai:element>
      <xoai:element name="type">
        <xoai:element name="none">
          <xoai:field name="value">book</xoai:field>
        </xoai:element>
      </xoai:element>
    </xoai:element>
    <xoai:element name="oapen">
      <xoai:element name="identifier">
        <xoai:element name="doi">
          <xoai:element name="*">
            <xoai:field name="value">10.36253/979-12-215-0376-0</xoai:field>
          </xoai:element>
        </xoai:element>
      </xoai:element>
      <xoai:element name="relation">
        <xoai:element name="isbn">
          <xoai:element name="*">
            <xoai:field name="value">9788867055432</xoai:field>
          </xoai:element>
        </xoai:element>
      </xoai:element>
      <xoai:element name="pages">
        <xoai:element name="*">
          <xoai:field name="value">352</xoai:field>
        </xoai:element>
      </xoai:element>
    </xoai:element>
    <xoai:element name="bundles">
      <xoai:element name="bundle">
        <xoai:field name="name">ORIGINAL</xoai:field>
        <xoai:element name="bitstreams">
          <xoai:element name="bitstream">
            <xoai:field name="name">book.pdf</xoai:field>
            <xoai:field name="format">application/pdf</xoai:field>
            <xoai:field name="size">274114</xoai:field>
            <xoai:field name="url">https://directory.doabooks.org/bitstream/20.500.12854/62823/1/book.pdf</xoai:field>
            <xoai:field name="rights">CC-BY-NC-SA</xoai:field>
            <xoai:field name="rightsuri">https://creativecommons.org/licenses/by-nc-sa/4.0/</xoai:field>
          </xoai:element>
        </xoai:element>
      </xoai:element>
    </xoai:element>
  </xoai:metadata>
</metadata>
"""


class FakeRecord:
    """Stand-in for ``OaiRecord`` with the two attributes ``from_oai`` reads."""

    def __init__(self, header: OaiHeader, metadata: str | None) -> None:
        self.header = header
        self.metadata = metadata


def doab_record(metadata: str | None) -> FakeRecord:
    """Return the DOAB record fixture wrapped as an OAI record."""
    header = OaiHeader(
        identifier="oai:directory.doabooks.org:20.500.12854/62823",
        datestamp="2022-01-31T19:40:09Z",
    )
    return FakeRecord(header, metadata)


def test_parse_xoai_merges_locale_variants() -> None:
    meta = parse_xoai_metadata(DOAB_XOAI)
    assert meta.first("dc.title") == "A World of Nourishment"
    assert meta.values("dc.title") == [
        "A World of Nourishment",
        "A World of Nourishment (US spelling)",
    ]


def test_parse_xoai_reads_bitstreams() -> None:
    meta = parse_xoai_metadata(DOAB_XOAI)
    assert len(meta.bitstreams) == 1
    bitstream = meta.bitstreams[0]
    assert bitstream.name == "book.pdf"
    assert bitstream.format == "application/pdf"
    assert bitstream.size_bytes == 274114
    assert bitstream.rights == "CC-BY-NC-SA"
    assert bitstream.rights_uri == "https://creativecommons.org/licenses/by-nc-sa/4.0/"


def test_from_oai_maps_the_work() -> None:
    work = DspaceWork.from_oai(doab_record(DOAB_XOAI))
    assert work.title == "A World of Nourishment"
    assert work.authors == ["Cinzia Pieruccini", "Paola M. Rossi"]
    assert work.editors == ["Maria Patera"]
    assert work.year == 2016
    assert work.doi == "10.36253/979-12-215-0376-0"
    assert work.isbns == ["9788867055432"]
    assert work.handle == "20.500.12854/62823"
    assert work.url == "https://directory.doabooks.org/handle/20.500.12854/62823"
    assert work.work_type == "book"
    assert work.language == "eng"
    assert work.license == "CC-BY-NC-SA"
    assert work.pages == "352"


def test_from_oai_takes_handle_from_oai_identifier() -> None:
    work = DspaceWork.from_oai(doab_record("<metadata/>"))
    assert work.handle == "20.500.12854/62823"


def test_from_oai_rejects_deleted_record() -> None:
    record = doab_record(DOAB_XOAI)
    record.header = OaiHeader(
        identifier="oai:directory.doabooks.org:20.500.12854/62823", status="deleted"
    )
    with pytest.raises(ValueError, match="flagged deleted"):
        DspaceWork.from_oai(record)


def test_from_oai_rejects_empty_metadata() -> None:
    with pytest.raises(ValueError, match="no metadata"):
        DspaceWork.from_oai(doab_record(None))


def test_rest_item_validates_into_the_work() -> None:
    item = {
        "uuid": "5f2d16a5-1",
        "name": "A World of Nourishment",
        "handle": "20.500.12854/62823",
        "metadata": [
            {"key": "dc.title", "value": "A World of Nourishment"},
            {"key": "dc.contributor.author", "value": "Cinzia Pieruccini"},
            {
                "key": "oapen.identifier.doi",
                "value": "https://doi.org/10.36253/979-12-215-0376-0",
            },
            {"key": "dc.date.issued", "value": "2016"},
        ],
        "bitstreams": [
            {
                "name": "book.pdf",
                "mimeType": "application/pdf",
                "sizeBytes": 274114,
                "retrieveLink": "/bitstreams/1/retrieve",
            }
        ],
    }
    work = DspaceWork.model_validate(item)
    assert work.uuid == "5f2d16a5-1"
    assert work.handle == "20.500.12854/62823"
    assert work.title == "A World of Nourishment"
    assert work.doi == "10.36253/979-12-215-0376-0"
    assert work.bitstreams[0].url == "/bitstreams/1/retrieve"


def test_rest_metadata_helpers() -> None:
    meta = rest_metadata(
        [{"key": "dc.title", "value": "T"}, {"key": "dc.language.iso", "value": "eng"}]
    )
    assert meta == DspaceMetadata(
        fields={"dc.title": ["T"], "dc.language.iso": ["eng"]}
    )
    bits = rest_bitstreams(
        [{"name": "b.pdf", "mimeType": "application/pdf", "sizeBytes": 5}]
    )
    assert bits[0].size_bytes == 5


def test_normalize_doi_spellings() -> None:
    assert normalize_doi("10.36253/ABC") == "10.36253/abc"
    assert normalize_doi("https://doi.org/10.36253/abc") == "10.36253/abc"
    assert normalize_doi("doi:10.36253/abc") == "10.36253/abc"


def test_work_to_record_maps_a_chapter() -> None:
    work = DspaceWork.model_validate(
        {
            "handle": "20.500.12657/60401",
            "metadata": [
                {"key": "dc.title", "value": "Chapter Immersive teaching"},
                {"key": "dc.contributor.author", "value": "Marco Vieri"},
                {"key": "dc.type", "value": "chapter"},
                {
                    "key": "linkedItemsMetadata.oapen.relation.isPartOfBook.dc.title",
                    "value": "Il video a 360 gradi",
                },
                {"key": "oapen.pages", "value": "97-150"},
                {
                    "key": "oapen.identifier.doi",
                    "value": "10.36253/978-88-5518-646-9.13",
                },
                {"key": "dc.date.issued", "value": "2022"},
            ],
        }
    )
    record = work_to_record(work, source="oapen")
    assert record.type == "chapter"
    assert record.venue == "Il video a 360 gradi"
    assert record.first_page == "97"
    assert record.last_page == "150"
    assert record.doi == "10.36253/978-88-5518-646-9.13"
    assert record.source == "oapen"
    assert record.source_id == "20.500.12657/60401"
    assert record.authors[0].name == "Marco Vieri"


def test_work_to_record_maps_a_book() -> None:
    work = DspaceWork.model_validate(
        {
            "handle": "20.500.12854/62823",
            "metadata": [
                {"key": "dc.title", "value": "A World of Nourishment"},
                {"key": "dc.type", "value": "book"},
            ],
        }
    )
    record = work_to_record(work, source="doab")
    assert record.type == "book"
    assert record.venue is None
    assert record.first_page is None


def test_unwrapper_reads_arrays_and_rejects_envelopes() -> None:
    unwrapper = DspaceUnwrapper()
    assert unwrapper.results([{"name": "x"}]) == [{"name": "x"}]
    assert unwrapper.total([]) is None
    assert unwrapper.next_cursor([]) is None
    assert unwrapper.meta([]) == {}
    with pytest.raises(APIError, match="JSON array"):
        unwrapper.results({"objects": []})
