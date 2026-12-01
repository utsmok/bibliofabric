"""Unit tests for dblp review fixes."""

import pytest

from bibliofabric import ConfigurationError, ValidationError
from bibliofabric.dblp.record import parse_record


async def test_records_first_is_unsupported(client):
    with pytest.raises(ConfigurationError):
        await client.records.first()


def test_parse_record_inline_title_and_root_check():
    xml = '<dblp><article key="k/1"><title>Study of <i>H</i><sub>2</sub>O</title></article></dblp>'
    parsed = parse_record(xml)
    assert parsed["title"] == "Study of H2O"

    with pytest.raises(ValidationError):
        parse_record("<other><article key='k/1'/></other>")


async def test_records_get_attaches_request_and_response_on_xml_error(
    client, httpx_mock
):
    httpx_mock.add_response(text="<other><article/></other>")
    with pytest.raises(ValidationError) as exc_info:
        await client.records.get("journals/biodb/JoshiMKJIS25")
    assert exc_info.value.request is not None
    assert exc_info.value.response is not None
