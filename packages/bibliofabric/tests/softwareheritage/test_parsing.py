"""Model validation against trimmed live payloads."""

from datetime import datetime

import pytest

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.softwareheritage import (
    ArchiveStats,
    Branch,
    OriginSummary,
    OriginVisit,
    Snapshot,
    object_hash,
    swhid_path,
)

from .conftest import load_fixture


async def test_origin_summary_validates_a_search_hit():
    hit = load_fixture("origin_search_page.json")["body"][0]
    origin = OriginSummary.model_validate(hit)
    assert origin.url == hit["url"]
    assert origin.nb_visits == hit["nb_visits"]
    assert origin.last_visit_date == datetime.fromisoformat(hit["last_visit_date"])
    assert origin.has_visits is True


async def test_origin_summary_validates_a_plain_listing_row():
    row = load_fixture("origins_page.json")["body"][0]
    origin = OriginSummary.model_validate(row)
    assert origin.url == row["url"]
    assert origin.nb_visits is None
    assert origin.snapshot_id is None


async def test_origin_visit_validates_a_visit_record():
    visit = OriginVisit.model_validate(load_fixture("visit_latest.json")["body"])
    assert visit.status == "full"
    assert visit.visit == 1935
    assert visit.date == datetime.fromisoformat("2026-11-30T10:16:26.465000+00:00")
    assert visit.metadata == {}


async def test_snapshot_validates_branches_and_alias_targets():
    payload = load_fixture("snapshot.json")["body"]
    snapshot = Snapshot.model_validate(payload)
    assert snapshot.id == payload["id"]
    assert snapshot.branches["1.3.1"].target_type == "directory"
    assert snapshot.branches["HEAD"].target == "1.3.1"
    assert snapshot.next_branch is None


async def test_branch_validates_a_walked_record_with_name():
    branch = Branch.model_validate(
        {"name": "HEAD", "target": "1.3.1", "target_type": "alias"}
    )
    assert branch.name == "HEAD"


async def test_archive_stats_validates_the_counters():
    stats = ArchiveStats.model_validate(load_fixture("stat_counters.json")["body"])
    assert stats.skipped_content == 835825
    assert stats.origin_visit == 2081101695


def test_object_hash_reduces_swhids_and_passes_bare_hashes_through():
    hash_value = "dcb2d732994e615aab0777bfe625bd1f07e486ac"
    assert object_hash(f"swh:1:rev:{hash_value}") == hash_value
    # Uppercase hex arrives lowercased; qualifiers are stripped.
    assert object_hash(f"SWH:1:REV:{hash_value.upper()}") == hash_value
    assert (
        object_hash(f"swh:1:dir:{hash_value};origin=https://example.org/repo")
        == hash_value
    )
    assert object_hash(hash_value) == hash_value
    assert (
        object_hash("../stat/counters/?test=1#")
        == "..%2Fstat%2Fcounters%2F%3Ftest%3D1%23"
    )
    with pytest.raises(ConfigurationError):
        object_hash("swh:1:rev:not-a-hash")
    with pytest.raises(ConfigurationError):
        object_hash("swh:1:ori:" + "0" * 40)
    with pytest.raises(ConfigurationError):
        object_hash("")
    with pytest.raises(ConfigurationError):
        object_hash(".")
    with pytest.raises(ConfigurationError):
        object_hash("..")
    with pytest.raises(ConfigurationError):
        swhid_path("  ")


def test_swhid_path_quotes_spaces_but_keeps_swhid_punctuation():
    # ``quote`` keeps only ``:``, ``;``, and ``=`` raw, so spaces and the
    # slashes of an origin URL arrive escaped.
    assert swhid_path("swh:1:cnt:abc def") == "swh:1:cnt:abc%20def"
    assert swhid_path("swh:1:cnt:abc;origin=https://example.org") == (
        "swh:1:cnt:abc;origin=https:%2F%2Fexample.org"
    )
