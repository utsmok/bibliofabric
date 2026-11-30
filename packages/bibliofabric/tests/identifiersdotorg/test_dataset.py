"""The dataset reader against a trimmed real snapshot, without I/O."""

import json

import pytest

from bibliofabric.exceptions import ValidationError
from bibliofabric.identifiersdotorg import iter_resolver_dataset

from .conftest import FIXTURES, load_fixture


def test_iter_resolver_dataset_reads_nested_resources():
    datasets = list(iter_resolver_dataset(FIXTURES / "dataset_trimmed.json"))
    assert len(datasets) == 3
    by_prefix = {n.prefix: n for n in datasets}
    assert len(by_prefix) == 3
    assert all(n.resources for n in datasets)


def test_iter_resolver_dataset_rejects_a_foreign_file(tmp_path):
    foreign = tmp_path / "foreign.json"
    foreign.write_text(json.dumps({"not_the_dataset": True}))
    with pytest.raises(ValueError, match="not a resolver dataset"):
        list(iter_resolver_dataset(foreign))


def test_iter_resolver_dataset_wraps_validation_failures(tmp_path):
    body = load_fixture("dataset_trimmed.json")
    body["payload"]["namespaces"][0]["pattern"] = 12345
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(body))
    with pytest.raises(ValidationError):
        list(iter_resolver_dataset(broken))
