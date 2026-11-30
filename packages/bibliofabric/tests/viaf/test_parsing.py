"""Model and parser checks against trimmed live payloads."""

import json
from xml.etree.ElementTree import fromstring

import pytest

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.viaf import (
    ViafBriefCluster,
    ViafCluster,
    ViafExplain,
    ViafSuggestion,
    cql,
)
from bibliofabric.viaf.cluster import parse_cluster
from bibliofabric.viaf.sru import parse_explain, parse_search_response

from .conftest import load_fixture


def suggestion(json_body: str) -> list[ViafSuggestion]:
    """Parse the AutoSuggest payload the way the resource does."""
    hits = json.loads(json_body)["result"] or []
    known = {"term", "displayForm", "nametype", "viafid", "score", "recordID"}
    out = []
    for hit in hits:
        known_part = {k: v for k, v in hit.items() if k in known}
        rest = {k: v for k, v in hit.items() if k not in known}
        out.append(ViafSuggestion(**known_part, source_ids=rest))
    return out


def test_cluster_model_reads_the_trimmed_live_record():
    cluster = ViafCluster.model_validate(
        parse_cluster(fromstring(load_fixture("cluster.xml")))
    )
    assert cluster.viaf_id == 102333412
    assert cluster.name_type == "Personal"
    assert cluster.url == "https://viaf.org/viaf/102333412"
    assert "Austen, Jane, 1775-1817." in cluster.headings
    assert cluster.birth_date == "1775-12-16"
    assert cluster.death_date == "1817-07-18"
    assert cluster.fixed is not None and cluster.fixed.gender == "a"
    assert "WKP" in cluster.source_codes
    source = next(s for s in cluster.sources if s.code == "WKP")
    assert source.id == "Q36322"
    assert cluster.x400s and cluster.x400s[0].heading
    assert cluster.history and cluster.history[0].recid
    assert cluster.isbns
    variants = [v.heading for v in cluster.x400s if v.heading]
    assert variants


def test_full_search_answer_parses_records_and_envelope():
    body = parse_search_response(fromstring(load_fixture("sru_full.xml")))
    assert body["numberOfRecords"] == 93
    assert body["nextRecordPosition"] == 3
    assert body["echoed"]["query"].startswith("local.personalNames")
    clusters = [ViafCluster.model_validate(r["cluster"]) for r in body["records"]]
    assert len(clusters) == 2
    assert clusters[0].name_type == "Personal"


def test_brief_record_keeps_only_the_brief_fields():
    body = parse_search_response(fromstring(load_fixture("sru_brief.xml")))
    cluster = ViafBriefCluster.model_validate(body["records"][0]["cluster"])
    assert cluster.viaf_id
    assert cluster.name_type == "Personal"
    assert cluster.headings


def test_empty_answer_parses_to_zero_and_no_records():
    body = parse_search_response(fromstring(load_fixture("sru_empty.xml")))
    assert body["numberOfRecords"] == 0
    assert body["records"] == []


def test_explain_parses_server_facts_and_indexes():
    explain = ViafExplain.model_validate(
        parse_explain(fromstring(load_fixture("explain.xml")))
    )
    assert explain.host == "viafpews-m1.prod.oclc.org"
    assert explain.num_records == 41_582_598
    assert "cql.any" in explain.indexes
    assert "local.personalNames" in explain.indexes


def test_suggestions_carry_the_source_ids():
    hits = suggestion(load_fixture("autosuggest.json"))
    assert len(hits) == 3
    assert hits[0].term == "Austen, Jane, 1775-1817"
    assert hits[0].viaf_id == "102333412"
    assert hits[0].source_ids.get("lc") == "n79032879"
    assert hits[0].nametype == "personal"


def test_cql_builder_quotes_and_rejects():

    assert cql("local.personalNames", "all", "tolkien") == (
        'local.personalNames all "tolkien"'
    )
    assert cql("local.names", "=", "george", "martin") == (
        'local.names = "george" "martin"'
    )
    with pytest.raises(ConfigurationError):
        cql("local.names", "like", "x")
    with pytest.raises(ConfigurationError):
        cql("local.names")
