"""Constants of the OpenAPC release layout.

The five CSV files that the OpenAPC harvests read live in the ``data``
directory of the ``openapc-de`` repository. Every Zenodo release packs the
whole repository snapshot into one zip file, so the paths here are relative
to that ``data`` directory inside the archive.
"""

#: Directory inside the release archive that holds the CSV files.
DATA_DIR = "data"

#: Entity name -> CSV path relative to :data:`DATA_DIR`. The names follow
#: the files, not the harvest vocabulary of any consumer.
RELEASE_FILES: dict[str, str] = {
    "apc_de": "apc_de.csv",
    "transformative_agreements": "transformative_agreements/transformative_agreements.csv",
    "contracts": "transformative_agreements/contracts.csv",
    "additional_costs": "additional_costs.csv",
    "bpc": "bpc.csv",
}

__all__ = ["DATA_DIR", "RELEASE_FILES"]
