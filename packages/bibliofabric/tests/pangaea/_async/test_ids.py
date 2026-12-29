"""Dataset ids: numbers, DOIs in any case, and DOI URLs normalize to one form."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.pangaea import oai_identifier, pangaea_doi, pangaea_number


@pytest.mark.parametrize(
    "value",
    [
        962980,
        "962980",
        "PANGAEA.962980",
        "pangaea.962980",
        "10.1594/PANGAEA.962980",
        "10.1594/pangaea.962980",
        "https://doi.org/10.1594/PANGAEA.962980",
        "https://dx.doi.org/10.1594/pangaea.962980",
        "https://doi.pangaea.de/10.1594/PANGAEA.962980",
        "https://doi.pangaea.de/10.1594/PANGAEA.962980?format=textfile",
        " 10.1594/PANGAEA.962980 ",
    ],
)
def test_every_id_form_gives_the_number(value):
    assert pangaea_number(value) == 962980
    assert pangaea_doi(value) == "10.1594/PANGAEA.962980"
    assert oai_identifier(value) == "oai:pangaea.de:doi:10.1594/PANGAEA.962980"


@pytest.mark.parametrize(
    "value",
    [
        "",
        "PANGAEA",
        "10.1594/PANGAEA.",
        "10.1594/PANGAEA.962980a",
        "10.5061/dryad.1234",
        "https://example.org/10.1594/PANGAEA.962980",
        "https://doi.pangaea.de/other/962980",
    ],
)
def test_other_shapes_are_rejected_before_any_request(value):
    with pytest.raises(ConfigurationError, match="not a PANGAEA dataset id"):
        pangaea_number(value)
