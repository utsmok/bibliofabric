"""Regression tests for live CORE v3 schema drift."""

from bibliofabric.core.models import Work


def test_work_accepts_dict_and_string_data_providers():
    work = Work.model_validate(
        {
            "id": 1,
            "dataProviders": [
                {
                    "id": 324,
                    "name": "ZENODO",
                    "url": "https://api.core.ac.uk/v3/data-providers/324",
                    "logo": "https://api.core.ac.uk/data-providers/324/logo",
                },
                "Legacy Provider Name",
            ],
        }
    )
    assert isinstance(work.data_providers[0], dict)
    assert work.data_providers[0]["name"] == "ZENODO"
    assert work.data_providers[1] == "Legacy Provider Name"
