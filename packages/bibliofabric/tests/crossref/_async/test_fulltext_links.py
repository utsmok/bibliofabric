"""The full-text link helpers on ``Work``: tdm_links, elsevier_pii, preprint_dois.

The Elsevier record is the answer Crossref gave for
``10.1016/j.jclinepi.2021.02.003`` on 2026-07-26 (fetchpdf fixture).
"""

from bibliofabric.crossref import Work

from .conftest import fixture

ELSEVIER = fixture("work_elsevier_tdm_links.json")["message"]

ELSEVIER_XML = (
    "https://api.elsevier.com/content/article/PII:S0895435621000408?httpAccept=text/xml"
)
ELSEVIER_TEXT = "https://api.elsevier.com/content/article/PII:S0895435621000408?httpAccept=text/plain"


def link(
    url: str,
    *,
    application: str = "text-mining",
    version: str = "vor",
    content_type: str = "application/xml",
) -> dict:
    """Build one ``link`` entry."""
    return {
        "URL": url,
        "intended-application": application,
        "content-version": version,
        "content-type": content_type,
    }


# --- tdm_links ---------------------------------------------------------


def test_recorded_elsevier_links_are_text_mining_in_record_order():
    work = Work.model_validate(ELSEVIER)
    # Crossref served the XML as "text/xml", not "application/xml".
    assert [
        (entry.url, entry.content_type, entry.content_version)
        for entry in work.tdm_links
    ] == [
        (ELSEVIER_XML, "text/xml", "vor"),
        (ELSEVIER_TEXT, "text/plain", "vor"),
    ]


def test_tdm_links_skip_similarity_checking_and_put_vor_first():
    # 10.1371/journal.pone.0000308 exposes exactly one link, marked
    # similarity-checking, and it is a landing page.
    landing = link(
        "https://dx.plos.org/landing",
        application="similarity-checking",
        content_type="unspecified",
    )
    accepted = link(
        "https://publisher.example/accepted.pdf",
        version="am",
        content_type="application/pdf",
    )
    final = link("https://publisher.example/final.pdf", content_type="application/pdf")
    work = Work.model_validate(
        {"DOI": "10.1371/journal.pone.0000308", "link": [landing, accepted, final]}
    )
    assert [entry.url for entry in work.tdm_links] == [final["URL"], accepted["URL"]]


def test_tdm_links_is_empty_without_links():
    assert Work.model_validate({"DOI": "10.1000/x"}).tdm_links == []


# --- elsevier_pii ------------------------------------------------------


def test_recorded_elsevier_link_carries_the_pii():
    assert Work.model_validate(ELSEVIER).elsevier_pii == "S0895435621000408"


def test_elsevier_pii_is_none_without_an_elsevier_link():
    work = Work.model_validate(
        {
            "DOI": "10.1016/j.x",
            "link": [
                link(
                    "https://www.sciencedirect.com/science/article/pii/S0895435621000408"
                )
            ],
        },
    )
    assert work.elsevier_pii is None


# --- preprint_dois -----------------------------------------------------


def test_recorded_elsevier_record_names_its_preprint():
    assert Work.model_validate(ELSEVIER).preprint_dois == ["10.31222/osf.io/jb4dx"]


def test_preprint_dois_reads_both_preprint_relations_only():
    work = Work.model_validate(
        {
            "DOI": "10.1093/xxx/x",
            "relation": {
                "has-preprint": [
                    {
                        "id": "https://doi.org/10.1101/2020.09.09.20191205",
                        "id-type": "doi",
                    }
                ],
                "is-preprint-of": [
                    {"id": "10.1093/XXX/X", "id-type": "doi"},
                    {"id": "10.1101/2020.09.09.20191205"},
                ],
                "has-version": [{"id": "10.1111/other-version", "id-type": "doi"}],
                "is-part-of": [{"id": "isbn:978-0-123456-78-9", "id-type": "isbn"}],
            },
        }
    )
    # The work's own DOI, the duplicate, the version, and the non-DOI id drop out.
    assert work.preprint_dois == ["10.1101/2020.09.09.20191205"]


def test_preprint_dois_is_empty_without_relations():
    assert Work.model_validate({"DOI": "10.1000/x"}).preprint_dois == []
