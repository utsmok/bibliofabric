"""The DSpace client and the parsing the DOAB and OAPEN clients share.

``bibliofabric.dspace`` was a pure module with that parsing. It is now the
client package for DSpace 7 installations; the parsing moved to
:mod:`bibliofabric.dspace.parsing` and keeps its old names here, so every
import of ``bibliofabric.dspace`` that worked before still works.
"""

from ._async.client import DspaceClient
from ._async.resources.bitstreams import BitstreamsResource
from ._async.resources.items import ItemsResource
from ._sync.client import DspaceSyncClient
from ._sync.resources.bitstreams import BitstreamsSyncResource
from ._sync.resources.items import ItemsSyncResource
from .config import DspaceSettings, api_url
from .ids import HARVARD_DASH_BASE_URL, pid_identifier, split_handle
from .models import (
    DspaceBundle,
    DspaceChecksum,
    DspaceFile,
    DspaceItem,
    DspaceLink,
    DspaceMetadataValue,
)
from .parsing import (
    XOAI_NAMESPACE,
    DspaceBitstream,
    DspaceMetadata,
    DspaceUnwrapper,
    DspaceWork,
    normalize_doi,
    parse_xoai_metadata,
    rest_bitstreams,
    rest_metadata,
    work_fields,
    work_to_record,
)

__all__ = [
    "XOAI_NAMESPACE",
    "BitstreamsResource",
    "BitstreamsSyncResource",
    "DspaceBitstream",
    "DspaceBundle",
    "DspaceChecksum",
    "DspaceClient",
    "DspaceFile",
    "DspaceItem",
    "DspaceLink",
    "DspaceMetadata",
    "DspaceMetadataValue",
    "DspaceSettings",
    "DspaceSyncClient",
    "DspaceUnwrapper",
    "DspaceWork",
    "HARVARD_DASH_BASE_URL",
    "ItemsResource",
    "ItemsSyncResource",
    "api_url",
    "normalize_doi",
    "parse_xoai_metadata",
    "pid_identifier",
    "rest_bitstreams",
    "rest_metadata",
    "split_handle",
    "work_fields",
    "work_to_record",
]
