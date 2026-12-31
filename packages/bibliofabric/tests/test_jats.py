"""The JATS reader on real Europe PMC documents and on small hand-written shapes.

Fixture provenance, each captured from the live Europe PMC route
``https://www.ebi.ac.uk/europepmc/webservices/rest/{id}/fullTextXML``:

- ``europepmc/fixtures/fulltext_valid.xml`` is the answer for ``PMC1817752``,
  the PLoS ONE article ``10.1371/journal.pone.0000308`` (CC BY), copied from
  fetchpdf ``tests/fixtures/epmc_fulltext_valid.xml`` (75,444 bytes). It has
  37 references with 27 DOIs, 4 contributors, 2 affiliations, one ``corresp``
  link and 4 supplementary files. It has no ORCID, ROR or funding elements.
- ``europepmc/fixtures/fulltext_modern.xml`` is the answer for ``PMC13898786``,
  a Journal of Biomedical Optics article (``10.1117/1.JBO.32.1.016002``, CC
  BY), captured on 2026-12-28. The full document is 428,759 bytes, so the
  fixture keeps the front matter and the first five of its 100 references and
  drops the body. It carries ``contrib-id``, ``funding-group`` and both
  corresponding-author markers, but no ``institution-id``.
- ``europepmc/fixtures/fulltext_ror.xml`` is the answer for ``PMC13895754``,
  an eLife article (``10.7554/eLife.113717``, CC BY), captured on
  2026-12-29 (77,975 bytes). It is the document with real ROR identifiers:
  six affiliations each carry one, eight authors of whom six carry an ORCID
  and one is corresponding, three funding groups with a ROR each, and 27
  references with a DOI each.
"""

import re
from collections.abc import Iterator
from pathlib import Path
from typing import cast
from xml.etree import ElementTree

import pytest

from bibliofabric import jats as jats_module
from bibliofabric.exceptions import ValidationError
from bibliofabric.jats import (
    JatsAff,
    JatsArticle,
    JatsContrib,
    JatsFunding,
    JatsSection,
    JatsSupplement,
    localname,
    parse_jats,
    text,
)
from bibliofabric.references.fields import reference_fields
from bibliofabric.references.matching import compare
from bibliofabric.references.models import WorkFields, family_names

FIXTURES = Path(__file__).parent / "europepmc" / "fixtures"

#: A PMC ``xlink:href`` is a bare filename; this link is the absolute form LWW uses.
LWW_HREF = "http://links.lww.com/PR9/A213"

WITH_ROR = f"""<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="en">
<front><article-meta>
  <article-id pub-id-type="doi">10.1000/abcd.1234</article-id>
  <contrib-group>
    <contrib contrib-type="Author" corresp="yes">
      <contrib-id contrib-id-type="isni">0000 0001 2223 3335</contrib-id>
      <contrib-id contrib-id-type="orcid">https://orcid.org/0000-0002-1825-0097</contrib-id>
      <name-alternatives>
        <name><prefix>Sir</prefix><given-names>John</given-names><surname>Jackson</surname><suffix>Jr.</suffix></name>
      </name-alternatives>
      <xref ref-type="aff" rid="aff1">1</xref>
      <aff><institution>Inline University</institution><email>john@example.org</email></aff>
    </contrib>
  </contrib-group>
  <aff-alternatives>
    <aff id="aff1"><label>1</label><sup>1</sup>
      <institution-wrap>
        <institution-id institution-id-type="ror">https://ror.org/01ajb9ve3</institution-id>
        <institution-id institution-id-type="isni">0000000121563313</institution-id>
        <institution>An Institution</institution></institution-wrap>, <addr-line>City</addr-line>
    </aff>
    <aff id="aff2">A second rendition of the same affiliation</aff>
  </aff-alternatives>
  <abstract><title>Summary</title><p>One paragraph.</p></abstract>
  <trans-abstract xml:lang="es"><p>Resumen.</p></trans-abstract>
  <kwd-group><title>Keywords:</title><kwd>one</kwd><kwd>two</kwd></kwd-group>
  <funding-group>
    <funding-statement>Supported by the NIH.</funding-statement>
    <award-group>
      <funding-source>
        <institution-wrap>
          <institution-id institution-id-type="fundref">100000001</institution-id>
          <institution>National Institutes of Health</institution>
        </institution-wrap>
      </funding-source>
      <award-id>R01-GM123</award-id>
      <country>United States</country>
    </award-group>
  </funding-group>
  <funding-group><funding-statement><funding-source>ACS style</funding-source></funding-statement></funding-group>
</article-meta></front>
<body>
  <supplementary-material id="S1"><label>Additional file 1</label>
    <p>See <ext-link xlink:href="{LWW_HREF}">the supplement</ext-link>.</p>
  </supplementary-material>
  <supplementary-material id="MOESM1" xlink:href="MOESM1.docx" mimetype="application" mime-subtype="vnd.openxmlformats-officedocument.wordprocessingml.document">
    <label>Additional file 2</label>
  </supplementary-material>
</body></article>"""


def load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def valid() -> JatsArticle:
    return parse_jats(load("fulltext_valid.xml"))


@pytest.fixture(scope="module")
def modern() -> JatsArticle:
    return parse_jats(load("fulltext_modern.xml"))


@pytest.fixture(scope="module")
def ror() -> JatsArticle:
    return parse_jats(load("fulltext_ror.xml"))


def test_real_document_with_ror_affiliations(ror):
    assert ror.doi == "10.7554/elife.113717"
    assert ror.year == 2026
    assert ror.has_body is True
    assert [affiliation.ror for affiliation in ror.affiliations] == [
        "02hwc1z56",
        "029brtt94",
        "04zmssz18",
        "04byxyr05",
        "00qqv6244",
        "04cvxnb49",
    ]
    authors = ror.authors
    assert len(authors) == 8
    assert sum(1 for author in authors if author.orcid) == 6
    assert authors[0].orcid == "0009-0007-6890-6924"
    assert [author.text for author in authors if author.corresponding] == [
        "Lucie Bergdoll"
    ]
    # The first affiliation xref resolves to the first declared affiliation.
    assert authors[0].affiliations == ror.affiliations[:1]
    assert ror.funding[0] == JatsFunding(
        funding_source="Aix-Marseille Université",
        award_ids=["AMX-21-PEP-022"],
        institution_ids={"ror": "035xkbk20"},
        country=None,
    )
    assert len(ror.references) == 27
    assert all(reference.doi for reference in ror.references)
    assert ror.supplements[0].label == "MDAR checklist"
    assert ror.supplements[0].href == "elife-113717-mdarchecklist1.pdf"


def test_valid_document_reads_front_matter_and_references(valid):
    assert valid.title == (
        "Sharing Detailed Research Data Is Associated with Increased Citation Rate"
    )
    assert valid.doi == "10.1371/journal.pone.0000308"
    assert valid.article_ids["pmcid"] == "PMC1817752"
    assert valid.article_ids["pmid"] == "17375194"
    assert valid.year == 2007
    assert valid.has_body is True
    assert [section.title for section in valid.abstract_sections] == [
        "Background",
        "Principal Findings",
        "Significance",
    ]
    assert {section.lang for section in valid.abstract_sections} == {"en"}
    assert len(valid.references) == 37
    assert sum(1 for reference in valid.references if reference.doi) == 27


def test_valid_document_reads_contributors(valid):
    assert [contributor.type for contributor in valid.contributors] == [
        "author",
        "author",
        "author",
        "editor",
    ]
    first = valid.contributors[0]
    # The document links the first author to ``<corresp>`` with an xref.
    assert first.corresponding is True
    assert (first.given, first.family) == ("Heather A.", "Piwowar")
    assert first.text == "Heather A. Piwowar"
    assert [affiliation.text for affiliation in first.affiliations] == [
        "Department of Biomedical Informatics, University of Pittsburgh School "
        "of Medicine, Pittsburgh, Pennsylvania, United States of America"
    ]
    assert [contributor.corresponding for contributor in valid.contributors[1:]] == [
        False,
        False,
        False,
    ]
    assert valid.authors == valid.contributors[:3]
    assert valid.keywords == []
    assert valid.funding == []


def test_valid_document_reads_affiliations_and_supplements(valid):
    assert [affiliation.id for affiliation in valid.affiliations] == ["aff1", "edit1"]
    assert (
        valid.affiliations[1].text
        == "University of Ioannina School of Medicine, Greece"
    )
    assert [supplement.href for supplement in valid.supplements] == [
        "pone.0000308.s001.doc",
        "pone.0000308.s002.doc",
        "pone.0000308.s003.txt",
        "pone.0000308.s004.xls",
    ]
    assert [supplement.label for supplement in valid.supplements] == [
        "Text S1",
        "Text S2",
        "Text S3",
        "Data S1",
    ]
    assert valid.supplements[0].id == "pone.0000308.s001"
    assert valid.supplements[0].text == (
        "Cohort Publication Bibliography (0.05 MB DOC) Click here for additional data file."
    )
    assert valid.supplements[0].mime_types == []


def test_reference_fields_compare_with_crossref_as_they_are(valid):
    """The page string and the author strings must match what the checker compares."""
    reference = valid.references[2]
    assert (
        reference.title == "Mandating Sharing: Journal Policies in the Natural Sciences"
    )
    assert reference.authors == ("McCain, KW",)
    assert reference.year == 1995
    assert reference.venue == "Science Communication"
    assert reference.volume == "16"
    # Crossref prints ``page`` as ``first-last`` with a hyphen.
    assert reference.pages == "403-431"
    crossref = WorkFields(
        source="crossref",
        title=reference.title,
        authors=family_names(reference.authors),
        year=1995,
        venue="Science Communication",
        volume="16",
        pages="403-431",
    )
    assert compare(reference_fields(reference), crossref) == ()


def test_default_namespace_parses_identically(valid):
    """PMC article sets and Europe PMC disagree on a default JATS namespace."""
    namespaced = load("fulltext_valid.xml").replace(
        "<article ", '<article xmlns="https://ncbi.nlm.nih.gov/pmc/jats" ', 1
    )
    assert parse_jats(namespaced).model_dump() == valid.model_dump()


def test_localname_strips_the_namespace_and_lower_cases():
    assert localname("{http://www.w3.org/1998/Math/MathML}math") == "math"
    assert localname("ARTICLE") == "article"


def test_abstract_only_document_has_no_body():
    article = parse_jats(
        "<article><front><article-meta>"
        "<abstract><p>Only an abstract.</p></abstract>"
        "</article-meta></front></article>"
    )
    assert article.has_body is False
    assert article.supplements == []
    assert article.abstract_sections == [
        JatsSection(title=None, lang=None, text="Only an abstract.")
    ]
    assert article.doi is None


def test_document_with_xml_declaration_parses():
    article = parse_jats('<?xml version="1.0" encoding="UTF-8"?><article/>')
    assert article == JatsArticle()


@pytest.mark.parametrize("prefix", ["mml:", ""])
def test_mathml_title_is_stripped_to_its_alttext(prefix):
    article = parse_jats(
        "<article><front><article-meta><title-group><article-title>"
        "Observation of "
        f'<{prefix}math xmlns:mml="http://www.w3.org/1998/Math/MathML" alttext="x^2">'
        f"<{prefix}msup><{prefix}mi>x</{prefix}mi><{prefix}mn>2</{prefix}mn>"
        f"</{prefix}msup></{prefix}math> in a title"
        "</article-title></title-group></article-meta></front></article>"
    )
    assert article.title == "Observation of x^2 in a title"


def test_mathml_without_alttext_keeps_its_rendered_characters():
    root = ElementTree.fromstring(
        '<p>a <mml:math xmlns:mml="http://www.w3.org/1998/Math/MathML">'
        '<mml:mrow><mml:mo form="prefix">&lt;</mml:mo><mml:mn>2</mml:mn>'
        "<mml:mtext> </mml:mtext><mml:mi>cm</mml:mi></mml:mrow>"
        '<mml:annotation encoding="application/x-tex">&lt;2\\,\\mathrm{{cm}}</mml:annotation>'
        "</mml:math> apart</p>"
    )
    assert text(root) == "a <2 cm apart"


def test_text_brackets_sup_and_leaves_xref_bare():
    root = ElementTree.fromstring(
        "<p>Significant<sup><xref ref-type='fn' rid='fn1'>1</xref></sup> at "
        "<italic>p</italic> &lt; 0.05<sup>a</sup> (see "
        "<xref ref-type='bibr' rid='ref1'>12</xref>)</p>"
    )
    assert text(root) == "Significant[1] at p < 0.05[a] (see 12)"


def test_non_article_root_raises_validation_error():
    xml = "<pmc-articleset><article/></pmc-articleset>"
    with pytest.raises(
        ValidationError, match="root element is 'pmc-articleset'"
    ) as error:
        parse_jats(xml)
    assert error.value.raw is xml
    assert error.value.model_name == "JatsArticle"


def test_malformed_xml_raises_validation_error():
    xml = "<article><front>"
    with pytest.raises(ValidationError, match="not well-formed XML") as error:
        parse_jats(xml)
    assert isinstance(error.value.error, ElementTree.ParseError)
    assert error.value.raw == xml


def test_typeset_mixed_citation_wins_over_element_citation():
    """A ref with both kinds carries the citation twice; the typeset one counts."""
    article = parse_jats(
        '<article><back><ref-list><ref id="r1"><label>1.</label>'
        '<mixed-citation publication-type="journal">J. Smith, “'
        "<article-title>Typeset title</article-title>,” <source>Nature</source> "
        "<volume>1</volume> (<year>1999</year>).</mixed-citation>"
        '<element-citation publication-type="journal"><name><surname>Smith</surname>'
        "<given-names>J</given-names></name>"
        "<article-title>Element title</article-title><source>Science</source>"
        "<year>2001</year></element-citation></ref></ref-list></back></article>"
    )
    (reference,) = article.references
    assert (reference.title, reference.venue, reference.year) == (
        "Typeset title",
        "Nature",
        1999,
    )


def test_doi_comes_from_pub_id_then_from_a_link_that_holds_one():
    article = parse_jats(
        '<article xmlns:xlink="http://www.w3.org/1999/xlink"><back><ref-list>'
        '<ref><element-citation publication-type="journal">'
        "<article-title>A title.</article-title>"
        '<pub-id pub-id-type="pmid">1234</pub-id><pub-id pub-id-type="doi">doi:10.1/a</pub-id>'
        "</element-citation></ref>"
        '<ref><element-citation publication-type="webpage">'
        "<article-title>B title</article-title>"
        '<ext-link xlink:href="https://doi.org/10.1002/B.C">link</ext-link>'
        "</element-citation></ref>"
        '<ref><element-citation publication-type="webpage">'
        "<article-title>C title</article-title>"
        '<uri xlink:href="https://github.com/a/b">code</uri>'
        "</element-citation></ref>"
        "</ref-list></back></article>"
    )
    assert [reference.doi for reference in article.references] == [
        "10.1/a",
        "10.1002/b.c",
        None,
    ]
    assert article.references[0].title == "A title"


def test_reference_without_structured_fields_falls_back_to_its_text():
    article = parse_jats(
        "<article><back><ref-list>"
        "<ref><label>1.</label><element-citation>Smith J. Printed title only. "
        "Nature. 2020;1:2-3.</element-citation></ref>"
        "<ref><label>2.</label></ref>"
        "</ref-list></back></article>"
    )
    (reference,) = article.references
    assert reference.title == "Printed title only"
    assert reference.raw == "Smith J. Printed title only. Nature. 2020;1:2-3."


def test_modern_document_reads_orcids_and_corresponding_authors(modern):
    assert [
        (contributor.given, contributor.family) for contributor in modern.contributors
    ] == [
        ("Pauliina", "Hirvi"),
        ("Jaakko", "Olkkonen"),
        ("Qianqian", "Fang"),
        ("Ilkka", "Nissilä"),
    ]
    # The fourth ORCID arrives as ``https://orcid.org//0000-...`` with a doubled slash.
    assert [contributor.orcid for contributor in modern.contributors] == [
        "0000-0002-4516-5736",
        "0009-0007-9874-3919",
        "0000-0003-0805-935X",
        "0000-0001-6534-8436",
    ]
    # ``corresp="yes"`` and ``xref ref-type="corresp"`` both mark the first two.
    assert [contributor.corresponding for contributor in modern.contributors] == [
        True,
        True,
        False,
        False,
    ]
    assert modern.authors == modern.contributors
    # The document prints an ``email`` inside every contributor; none is read.
    assert all("@" not in contributor.text for contributor in modern.contributors)
    assert all("@" not in affiliation.text for affiliation in modern.affiliations)


def test_modern_document_reads_labels_keywords_and_funding(modern):
    assert modern.year == 2027  # the ppub date of 2027 wins over epub 2026
    assert modern.has_body is False  # the fixture drops the body
    assert modern.title.startswith(
        "Computation of frequency- and time-domain Jacobians"
    )
    assert modern.keywords == [
        "diffusion approximation",
        "frequency-domain",
        "optical fibers",
        "Monte Carlo simulations",
        "optical tomography",
        "time-domain",
    ]
    assert [affiliation.label for affiliation in modern.affiliations] == [
        "a",
        "b",
        "c",
        "d",
    ]
    assert modern.affiliations[0].text == (
        "Aalto University, Department of Mathematics and Systems Analysis, "
        "Espoo, Finland"
    )
    assert [
        affiliation.label for affiliation in modern.contributors[0].affiliations
    ] == ["a", "b"]
    assert modern.contributors[0].affiliations[0] is modern.affiliations[0]
    assert [(entry.funding_source, entry.award_ids) for entry in modern.funding] == [
        ("Emil Aaltonen Foundation", []),
        ("Alfred Kordelin Foundation", []),
        (
            "National Institutes of Health",
            ["R01-EB026998", "R01-CA204443", "R01-GM114365"],
        ),
        ("Päivikki and Sakari Sohlberg Foundation", []),
        ("Research Council of Finland", ["359249", "359181"]),
        (
            "the Finnish Ministry of Education and Culture’s Pilot for Doctoral "
            "Programmes (Mathematics of Sensing, Imaging and Modelling)",
            [],
        ),
    ]
    assert all(entry.institution_ids == {} for entry in modern.funding)


def test_modern_references_keep_their_typeset_fields(modern):
    assert len(modern.references) == 5
    assert modern.references[0].title == "Optical tomography in medical imaging"
    assert modern.references[0].doi == "10.1088/0266-5611/15/2/022"
    assert modern.references[0].pages == "R41-R93"
    # The editor group of a book chapter is not an author list.
    assert modern.references[1].authors == ("Nissilä, I.",)
    assert modern.references[1].pages == "77-129"
    # A single page number is printed once.
    assert modern.references[2].pages == "051101"


def test_ror_inline_affiliation_and_link_supplement():
    article = parse_jats(WITH_ROR)

    (contributor,) = article.contributors
    assert contributor.type == "author"
    assert contributor.orcid == "0000-0002-1825-0097"
    assert contributor.corresponding is True
    assert contributor.text == "Sir John Jackson Jr."
    # The xref rid resolves to the first alternative; the inline aff follows it.
    assert [affiliation.id for affiliation in contributor.affiliations] == [
        "aff1",
        None,
    ]
    assert contributor.affiliations[1].text == "Inline University"  # no email

    # The article list holds the alternative and the inline aff, in document order.
    inline, first = article.affiliations
    assert inline == contributor.affiliations[1]
    affiliation = first
    assert affiliation.id == "aff1"
    assert affiliation.label == "1"
    assert affiliation.text == "An Institution, City"
    assert affiliation.institution_ids == {
        "ror": "01ajb9ve3",
        "isni": "0000000121563313",
    }
    assert affiliation.ror == "01ajb9ve3"
    assert JatsAff().ror is None

    assert article.abstract_sections == [
        JatsSection(title="Summary", lang="en", text="One paragraph."),
        JatsSection(title=None, lang="es", text="Resumen."),
    ]
    assert article.keywords == ["one", "two"]
    assert article.funding == [
        JatsFunding(
            funding_source="National Institutes of Health",
            award_ids=["R01-GM123"],
            institution_ids={"fundref": "100000001"},
            country="United States",
        ),
        JatsFunding(funding_source="ACS style"),
    ]
    assert article.supplements == [
        JatsSupplement(
            id="S1",
            label="Additional file 1",
            href=LWW_HREF,
            text="See the supplement.",
        ),
        JatsSupplement(
            id="MOESM1",
            label="Additional file 2",
            href="MOESM1.docx",
            mime_types=[
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ],
        ),
    ]
    assert article.has_body is True
    assert article.doi == "10.1000/abcd.1234"
    assert article.year is None


def test_collab_and_string_name_contributors():
    article = parse_jats(
        "<article><front><article-meta><contrib-group>"
        "<contrib><collab><named-content>Group</named-content> One</collab></contrib>"
        '<contrib contrib-type="editor"><string-name namesake="1">E. Editor</string-name></contrib>'
        "</contrib-group></article-meta></front></article>"
    )
    assert [
        (contributor.text, contributor.type) for contributor in article.contributors
    ] == [
        ("Group One", "author"),
        ("E. Editor", "editor"),
    ]
    assert article.authors == [article.contributors[0]]
    assert isinstance(article.contributors[0], JatsContrib)


def _uppercase_tags(xml: str) -> str:
    """Return ``xml`` with every element tag name converted to mixed/upper case."""
    return re.sub(
        r"<(/?)([A-Za-z][A-Za-z0-9:_-]*)",
        lambda match: f"<{match.group(1)}{match.group(2).upper()}",
        xml,
    )


def test_mixed_case_tags_parse_identically():
    baseline = parse_jats(WITH_ROR).model_dump()
    mixed_case = _uppercase_tags(WITH_ROR)
    assert parse_jats(mixed_case).model_dump() == baseline


def test_namespaced_sub_article_front_stub_and_body_supplements_parse_identically():
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="en">'
        "<front><article-meta>"
        '<article-id pub-id-type="doi">10.1000/sub.1</article-id>'
        '<aff id="aff1"><institution>Main University</institution></aff>'
        '<trans-abstract xml:lang="fr"><p>Résumé.</p></trans-abstract>'
        "<abstract><p>English abstract.</p></abstract>"
        "<kwd-group><kwd>first</kwd><kwd>   </kwd><kwd>second</kwd></kwd-group>"
        "</article-meta></front>"
        "<body><p>Body prose.</p>"
        '<supplementary-material id="S1" xlink:href="body_file.csv" mimetype="text" mime-subtype="csv">'
        "<label>Table S1</label><p>Data inside body.</p></supplementary-material>"
        "</body>"
        "<sub-article><front-stub>"
        '<aff id="aff2"><institution>Sub-article Institute</institution></aff>'
        "<contrib-group><contrib>"
        "<name><surname>Sub</surname><given-names>Author</given-names></name>"
        '<xref ref-type="aff" rid="aff2">2</xref>'
        "</contrib></contrib-group>"
        "</front-stub></sub-article>"
        "</article>"
    )
    namespaced = xml.replace(
        "<article ", '<article xmlns="https://ncbi.nlm.nih.gov/pmc/jats" ', 1
    )
    article = parse_jats(xml)
    assert article.has_body is True
    assert [aff.id for aff in article.affiliations] == ["aff1", "aff2"]
    assert [section.lang for section in article.abstract_sections] == ["fr", "en"]
    assert article.keywords == ["first", "second"]
    assert [supp.id for supp in article.supplements] == ["S1"]
    assert article.supplements[0].href == "body_file.csv"
    assert parse_jats(namespaced).model_dump() == article.model_dump()


def test_flat_is_called_once_per_keyword_and_award_id(monkeypatch: pytest.MonkeyPatch):
    xml = (
        "<article><front><article-meta>"
        "<kwd-group>"
        "<kwd>alpha</kwd><kwd>   </kwd><kwd>beta</kwd>"
        "</kwd-group>"
        "<funding-group><award-group>"
        "<funding-source>Test Funder</funding-source>"
        "<award-id>A1</award-id><award-id>  </award-id><award-id>A2</award-id>"
        "</award-group></funding-group>"
        "</article-meta></front></article>"
    )
    original_flat = jats_module._flat
    calls: dict[str, int] = {}

    def counting_flat(element: ElementTree.Element) -> str:
        tag = localname(element.tag)
        calls[tag] = calls.get(tag, 0) + 1
        return original_flat(element)

    monkeypatch.setattr(jats_module, "_flat", counting_flat)
    article = parse_jats(xml)

    assert article.keywords == ["alpha", "beta"]
    assert article.funding[0].award_ids == ["A1", "A2"]
    assert calls["kwd"] == 3
    assert calls["award-id"] == 3


def test_parse_jats_traverses_root_tree_in_single_pass(
    monkeypatch: pytest.MonkeyPatch,
):
    original_fromstring = ElementTree.fromstring
    original_named = jats_module._named
    root_iter_calls = 0
    named_on_root = 0

    class _RootProxy:
        def __init__(self, element: ElementTree.Element) -> None:
            self._element = element
            self.tag = element.tag

        def get(self, key: str, default: str | None = None) -> str | None:
            return self._element.get(key, default)

        def __iter__(self) -> Iterator[ElementTree.Element]:
            return iter(self._element)

        def iter(self, tag: str | None = None) -> Iterator[ElementTree.Element]:
            nonlocal root_iter_calls
            root_iter_calls += 1
            return self._element.iter(tag)

    def wrapped_fromstring(text_input: str | bytes) -> ElementTree.Element:
        return cast(ElementTree.Element, _RootProxy(original_fromstring(text_input)))

    def spying_named(
        element: ElementTree.Element, *names: str
    ) -> list[ElementTree.Element]:
        nonlocal named_on_root
        if isinstance(element, _RootProxy) or localname(element.tag) == "article":
            named_on_root += 1
        return original_named(element, *names)

    monkeypatch.setattr(jats_module.ElementTree, "fromstring", wrapped_fromstring)
    monkeypatch.setattr(jats_module, "_named", spying_named)

    article = parse_jats(load("fulltext_valid.xml"))

    assert article.doi == "10.1371/journal.pone.0000308"
    assert root_iter_calls == 1
    assert named_on_root == 0
