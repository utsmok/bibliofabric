"""Model and settings behavior without I/O; runs once, not per variant."""

from bibliofabric.hal import HalDocument, HalSettings


def test_settings_are_env_prefixed_and_explicit():
    settings = HalSettings(_env_file=None, timeout=9.0, mailto="x@example.org")
    assert settings.timeout == 9.0
    assert settings.mailto == "x@example.org"
    assert settings.max_requests_per_second == 3.0
    assert settings.max_concurrency == 2


def test_document_model_defaults():
    document = HalDocument.model_validate({"docid": "1"})
    assert document.docid == "1"
    assert document.hal_id == ""
    assert document.title == []
    assert document.authors == []
    assert document.open_access is None
    assert document.main_title == ""
    assert document.first_abstract == ""


def test_document_model_absorbs_undocumented_keys():
    document = HalDocument.model_validate({"docid": "1", "brandNewField_s": ["later"]})
    assert document.model_extra == {"brandNewField_s": ["later"]}
