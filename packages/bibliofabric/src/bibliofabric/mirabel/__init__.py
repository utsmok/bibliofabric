"""bibliofabric.mirabel: Python interface for the Mir@bel API."""

from . import models
from ._async.client import MirabelClient
from ._async.mes import MesResource
from ._async.resources import (
    AccesResource,
    EditeursResource,
    RevuesResource,
    ThemesResource,
    TitresResource,
)
from ._sync.client import MirabelSyncClient
from ._sync.mes import MesSyncResource
from ._sync.resources import (
    AccesSyncResource,
    EditeursSyncResource,
    RevuesSyncResource,
    ThemesSyncResource,
    TitresSyncResource,
)
from .config import MirabelSettings
from .dialect import MAX_FILTER_IDS, MIRABEL_API_BASE_URL, TITRES_WINDOW_SIZE
from .filters import AccesRevueFilters, AccesTitreFilters, TitreFilters
from .models import (
    Acces,
    AccesChanges,
    Collection,
    Editeur,
    EditeurDetail,
    EditeurTitre,
    Evaluation,
    Issn,
    Redirection,
    Revue,
    Theme,
    ThemeParRevue,
    Titre,
    TitreCommittee,
)

__all__ = [
    "Acces",
    "AccesChanges",
    "AccesRevueFilters",
    "AccesResource",
    "AccesSyncResource",
    "AccesTitreFilters",
    "Collection",
    "Editeur",
    "EditeurDetail",
    "EditeursResource",
    "EditeursSyncResource",
    "EditeurTitre",
    "Evaluation",
    "Issn",
    "MAX_FILTER_IDS",
    "MIRABEL_API_BASE_URL",
    "MirabelClient",
    "MirabelSettings",
    "MirabelSyncClient",
    "MesResource",
    "MesSyncResource",
    "Redirection",
    "Revue",
    "RevuesResource",
    "RevuesSyncResource",
    "Theme",
    "ThemeParRevue",
    "ThemesResource",
    "ThemesSyncResource",
    "Titre",
    "TitreCommittee",
    "TitreFilters",
    "TitresResource",
    "TitresSyncResource",
    "TITRES_WINDOW_SIZE",
    "models",
]
