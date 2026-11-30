"""Model parsing against trimmed real payloads, offline."""

from datetime import datetime

from bibliofabric.nihreporter import Project, Publication
from bibliofabric.nihreporter.unwrapper import NihReporterUnwrapper

from .conftest import load_fixture

PROJECT = load_fixture("project.json")["results"][0]
PUBLICATION = load_fixture("publication.json")


def test_project_parses_the_live_shape():
    project = Project.model_validate(PROJECT)
    assert project.appl_id == PROJECT["appl_id"]
    assert project.fiscal_year == PROJECT["fiscal_year"]
    assert project.project_start_date == datetime.fromisoformat(
        PROJECT["project_start_date"]
    )
    assert project.arra_funded is False
    assert project.organization is not None
    assert project.organization.org_ipf_code
    assert project.spending_categories
    assert project.principal_investigators
    contact = project.contact_pi
    assert contact is not None and contact.full_name
    assert project.agency_ic_admin is not None
    assert project.agency_ic_admin.abbreviation
    funding = project.agency_ic_fundings[0]
    assert funding.fy is not None
    assert project.geo_lat_lon is not None
    assert project.geo_lat_lon.lat is not None


def test_project_arra_y_n_maps_to_bool():
    funded = Project.model_validate({**PROJECT, "arra_funded": "Y"})
    assert funded.arra_funded is True
    assert Project.model_validate({**PROJECT, "arra_funded": "N"}).arra_funded is False


def test_project_keeps_extra_keys():
    project = Project.model_validate({**PROJECT, "brand_new_field": 1})
    extras = project.model_extra or {}
    assert extras["brand_new_field"] == 1


def test_publication_aliases():
    publication = Publication.model_validate(PUBLICATION)
    assert publication.core_project_num == PUBLICATION["coreproject"]
    assert publication.pmid == PUBLICATION["pmid"]
    assert publication.appl_id == PUBLICATION["applid"]
    # The snake_case spellings are accepted too.
    flipped = Publication.model_validate(
        {
            "core_project_num": PUBLICATION["coreproject"],
            "pmid": PUBLICATION["pmid"],
            "appl_id": PUBLICATION["applid"],
        }
    )
    assert flipped.appl_id == PUBLICATION["applid"]


def test_publication_page_parses_as_a_list():
    records = load_fixture("publication_page.json")["results"]
    publications = [Publication.model_validate(record) for record in records]
    assert len(publications) == 3
    assert all(p.core_project_num is not None for p in publications)


def test_unwrapper_reads_results_total_and_meta():
    unwrapper = NihReporterUnwrapper()
    page = load_fixture("project.json")
    assert unwrapper.total(page) == page["meta"]["total"]
    assert len(unwrapper.results(page)) == 1
    assert unwrapper.meta(page) == {"meta": page["meta"]}
    assert unwrapper.next_cursor(page) is None
    assert unwrapper.item(page) == page["results"][0]
