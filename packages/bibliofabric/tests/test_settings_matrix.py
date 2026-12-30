"""The settings behavior every client shares, checked once per settings class.

Every ``<Name>Settings`` class reads ``<MODULE>_*`` variables on top of the
``BaseApiSettings`` fields. The table below holds the per-client facts (the
class, its default pace, its default timeout, and its secret fields); the
tests hold the shared behavior, including the three clients that slow one
request class below the overall pace. Behavior that belongs to one client
alone (Crossref pools, OpenAIRE token endpoints) is tested next to that
client.
"""

import json
import os
from dataclasses import dataclass

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.arxiv import ArxivSettings
from bibliofabric.base import BaseSettings
from bibliofabric.clinicaltrials import ClinicalTrialsSettings
from bibliofabric.config import BaseApiSettings, resolve_settings
from bibliofabric.core import CoreSettings
from bibliofabric.crossref import CrossrefSettings
from bibliofabric.datacite import DataCiteSettings
from bibliofabric.dataverse import DataverseSettings
from bibliofabric.dblp import DblpSettings
from bibliofabric.doaj import DoajSettings
from bibliofabric.doi import DoiSettings
from bibliofabric.dryad import DryadSettings
from bibliofabric.europepmc import EuropePmcSettings
from bibliofabric.figshare import FigshareSettings
from bibliofabric.gleif import GleifSettings
from bibliofabric.hal import HalSettings
from bibliofabric.hkdir import HkdirSettings
from bibliofabric.identifiersdotorg import IdentifiersDotOrgSettings
from bibliofabric.inspirehep import InspireHepSettings
from bibliofabric.issn import IssnSettings
from bibliofabric.jufo import JufoSettings
from bibliofabric.lobidgnd import LobidGndSettings
from bibliofabric.mesh import MeshSettings
from bibliofabric.mirabel import MirabelSettings
from bibliofabric.nasads import NasAdsSettings
from bibliofabric.nihreporter import NihReporterSettings
from bibliofabric.nsfawards import NsfAwardsSettings
from bibliofabric.openaire import OpenAireSettings
from bibliofabric.openalex import OpenAlexSettings
from bibliofabric.opencitations import OpenCitationsSettings
from bibliofabric.openpolicyfinder import OpenPolicyFinderSettings
from bibliofabric.orcid import OrcidSettings
from bibliofabric.osfpreprints import OsfPreprintsSettings
from bibliofabric.pubmed import PubmedSettings
from bibliofabric.raid import RaidSettings
from bibliofabric.re3data import Re3dataSettings
from bibliofabric.ror import RorSettings
from bibliofabric.rxiv import RxivSettings
from bibliofabric.semanticscholar import SemanticScholarSettings
from bibliofabric.signposting import SignpostingSettings
from bibliofabric.softwareheritage import SoftwareHeritageSettings
from bibliofabric.ukrigtr import UkriGtrSettings
from bibliofabric.viaf import ViafSettings
from bibliofabric.wikidata import WikidataSettings
from bibliofabric.zenodo import ZenodoSettings


@dataclass(frozen=True)
class SettingsCase:
    """One client's settings class and the defaults that differ per client."""

    settings: type[BaseApiSettings]
    module: str
    requests_per_second: float | None
    concurrency: int
    timeout: float = 30.0
    secrets: tuple[str, ...] = ()


CASES = [
    SettingsCase(OpenAlexSettings, "openalex", 10.0, 5),
    SettingsCase(
        OpenAireSettings,
        "openaire",
        2.0,
        4,
        secrets=("client_secret", "refresh_token"),
    ),
    SettingsCase(CrossrefSettings, "crossref", 3.0, 1),
    SettingsCase(RorSettings, "ror", 0.15, 1),
    SettingsCase(ZenodoSettings, "zenodo", 2.0, 5),
    SettingsCase(DataCiteSettings, "datacite", 1.5, 3),
    SettingsCase(OpenCitationsSettings, "opencitations", 3.0, 3),
    SettingsCase(DoiSettings, "doi", 2.0, 2, timeout=60.0),
    SettingsCase(
        SemanticScholarSettings, "semanticscholar", 1.0, 1, secrets=("api_key",)
    ),
    SettingsCase(
        OrcidSettings, "orcid", 4.0, 4, secrets=("access_token", "client_secret")
    ),
    SettingsCase(EuropePmcSettings, "europepmc", 3.0, 2),
    SettingsCase(WikidataSettings, "wikidata", 2.0, 1),
    SettingsCase(DoajSettings, "doaj", 1.0, 2),
    SettingsCase(IssnSettings, "issn", 1.0, 2),
    SettingsCase(ArxivSettings, "arxiv", 1 / 3, 1),
    SettingsCase(ViafSettings, "viaf", 2.0, 2),
    SettingsCase(RxivSettings, "rxiv", 1.0, 1),
    SettingsCase(ClinicalTrialsSettings, "clinicaltrials", 0.5, 2),
    SettingsCase(InspireHepSettings, "inspirehep", 2.0, 2),
    SettingsCase(HalSettings, "hal", 3.0, 2),
    SettingsCase(DblpSettings, "dblp", 1.0, 1),
    SettingsCase(GleifSettings, "gleif", 0.95, 3),
    SettingsCase(DryadSettings, "dryad", 0.5, 2, secrets=("client_secret",)),
    SettingsCase(FigshareSettings, "figshare", 0.9, 4),
    SettingsCase(NihReporterSettings, "nihreporter", 1.0, 1),
    SettingsCase(DataverseSettings, "dataverse", 1.0, 5),
    SettingsCase(SoftwareHeritageSettings, "softwareheritage", 1 / 30, 1),
    SettingsCase(
        OpenPolicyFinderSettings, "openpolicyfinder", None, 10, secrets=("api_key",)
    ),
    SettingsCase(OsfPreprintsSettings, "osfpreprints", 1.0, 2, secrets=("api_key",)),
    SettingsCase(UkriGtrSettings, "ukrigtr", 2.0, 2),
    SettingsCase(CoreSettings, "core", 0.15, 1, secrets=("api_key",)),
    SettingsCase(RaidSettings, "raid", 2.0, 2),
    SettingsCase(NsfAwardsSettings, "nsfawards", 2.0, 2),
    SettingsCase(MirabelSettings, "mirabel", 1.0, 2),
    SettingsCase(MeshSettings, "mesh", 2.0, 2),
    SettingsCase(LobidGndSettings, "lobidgnd", 2.0, 2),
    SettingsCase(IdentifiersDotOrgSettings, "identifiersdotorg", 1.0, 2),
    SettingsCase(HkdirSettings, "hkdir", 1.0, 2),
    SettingsCase(SignpostingSettings, "signposting", 2.0, 2, timeout=60.0),
    SettingsCase(JufoSettings, "jufo", 2.0, 2),
    SettingsCase(PubmedSettings, "pubmed", 3.0, 2, secrets=("api_key",)),
    SettingsCase(Re3dataSettings, "re3data", 2.0, 1),
    SettingsCase(NasAdsSettings, "nasads", 1.0, 1, secrets=("api_token",)),
    SettingsCase(BaseSettings, "base", 1.0, 1, secrets=("api_key",)),
]


IDS = [case.module for case in CASES]
SECRET_CASES = [case for case in CASES if case.secrets]
SECRET_IDS = [case.module for case in SECRET_CASES]
# Clients with one request class slower than the overall pace: settings,
# module, class name, class limit.
RATE_CLASSES = [
    (RorSettings, "ror", "zenodo", 0.5),
    (ZenodoSettings, "zenodo", "search", 0.5),
    (WikidataSettings, "wikidata", "sparql", 0.5),
]
# The clients whose settings drop the class limit when the caller sets the
# overall pace alone (``uniform_pace_clears_rate_limits``).
UNIFORM_PACE = [
    (settings, module, rate_class)
    for settings, module, rate_class, _ in RATE_CLASSES
    if settings.uniform_pace_clears_rate_limits
]


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch, tmp_path):
    """Settings read neither the developer's shell nor a ``.env`` file."""
    modules = {case.module.upper() for case in CASES}
    for name in list(os.environ):
        if name.partition("_")[0] in modules:
            monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_env_prefix_is_the_module_name(case: SettingsCase):
    assert case.settings.model_config["env_prefix"] == f"{case.module.upper()}_"


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_defaults(case: SettingsCase):
    settings = case.settings()
    assert settings.max_requests_per_second == case.requests_per_second
    assert settings.max_concurrency == case.concurrency
    assert settings.timeout == case.timeout
    assert settings.max_retries == 3
    assert settings.follow_redirects is False
    for name in case.secrets:
        assert getattr(settings, name) is None


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_environment_prefix(case: SettingsCase, monkeypatch):
    prefix = f"{case.module.upper()}_"
    monkeypatch.setenv(f"{prefix}MAX_REQUESTS_PER_SECOND", "0.5")
    monkeypatch.setenv(f"{prefix}MAX_CONCURRENCY", str(case.concurrency + 1))
    monkeypatch.setenv(f"{prefix}TIMEOUT", "12")
    monkeypatch.setenv(f"{prefix}FOLLOW_REDIRECTS", "true")
    for name in case.secrets:
        monkeypatch.setenv(f"{prefix}{name.upper()}", "token-from-env")

    settings = case.settings()

    assert settings.max_requests_per_second == 0.5
    assert settings.max_concurrency == case.concurrency + 1
    assert settings.timeout == 12.0
    assert settings.follow_redirects is True
    for name in case.secrets:
        assert getattr(settings, name).get_secret_value() == "token-from-env"


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_unrelated_prefix_is_ignored(case: SettingsCase, monkeypatch):
    other = "ROR" if case.module == "openalex" else "OPENALEX"
    monkeypatch.setenv(f"{case.module.upper()}X_MAX_CONCURRENCY", "7")
    monkeypatch.setenv(f"{other}_MAX_CONCURRENCY", "7")
    assert case.settings().max_concurrency == case.concurrency


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_user_agent_names_the_package(case: SettingsCase):
    user_agent = case.settings().effective_user_agent()
    assert user_agent.startswith(f"bibliofabric.{case.module}/")


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_environment_sets_the_shared_fields(
    case: SettingsCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    prefix = f"{case.module.upper()}_"
    monkeypatch.setenv(f"{prefix}MAX_RETRIES", "0")
    monkeypatch.setenv(f"{prefix}USER_AGENT", "custom/9")
    monkeypatch.setenv(f"{prefix}MAILTO", "team@example.org")

    settings = case.settings()

    assert settings.max_retries == 0
    assert settings.effective_user_agent() == "custom/9"
    assert settings.mailto == "team@example.org"


@pytest.mark.parametrize("case", SECRET_CASES, ids=SECRET_IDS)
def test_secrets_stay_out_of_repr_and_str(
    case: SettingsCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    prefix = f"{case.module.upper()}_"
    for name in case.secrets:
        monkeypatch.setenv(f"{prefix}{name.upper()}", "token-from-env")

    settings = case.settings()

    assert "token-from-env" not in repr(settings)
    assert "token-from-env" not in str(settings)


@pytest.mark.parametrize(
    ("settings", "module", "rate_class", "limit"),
    RATE_CLASSES,
    ids=[module for _, module, _, _ in RATE_CLASSES],
)
def test_rate_class_default_and_overrides(
    settings: type[BaseApiSettings],
    module: str,
    rate_class: str,
    limit: float,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert settings(_env_file=None).rate_limits == {rate_class: limit}
    slower = settings(_env_file=None, rate_limits={rate_class: 0.2})
    assert slower.rate_limits == {rate_class: 0.2}
    monkeypatch.setenv(f"{module.upper()}_RATE_LIMITS", json.dumps({rate_class: 0.25}))
    assert settings().rate_limits == {rate_class: 0.25}


@pytest.mark.parametrize(
    ("settings", "module", "rate_class"),
    UNIFORM_PACE,
    ids=[module for _, module, _ in UNIFORM_PACE],
)
def test_overall_pace_replaces_the_rate_classes(
    settings: type[BaseApiSettings],
    module: str,
    rate_class: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A caller who sets the overall pace alone means it for every request class."""
    paced = settings(_env_file=None, max_requests_per_second=1_000_000.0)
    assert paced.rate_limits == {}
    explicit = settings(
        _env_file=None, max_requests_per_second=None, rate_limits={rate_class: None}
    )
    assert explicit.max_requests_per_second is None
    assert explicit.rate_limits == {rate_class: None}
    monkeypatch.setenv(f"{module.upper()}_MAX_REQUESTS_PER_SECOND", "2.5")
    assert settings().rate_limits == {}


def test_resolve_settings_rejects_unknown_override_keys():
    with pytest.raises(ConfigurationError, match="not_a_setting"):
        resolve_settings(None, ArxivSettings, not_a_setting="x")


def test_resolve_settings_applies_valid_overrides():
    resolved = resolve_settings(None, ArxivSettings, mailto="a@example.org")
    assert resolved.mailto == "a@example.org"
