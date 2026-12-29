"""Constants of Science Data Bank and of the DataCite read.

``SUCCESS_CODE`` is the ``code`` of a successful envelope; the resource that
consumes these constants lives in
:mod:`bibliofabric.sciencedatabank._async.resources` (its sync twin is
generated from it). Every value was measured on 2026-12-29.
"""

#: Host of the file tree listing. Every request is anonymous.
DEFAULT_BASE_URL = "https://www.scidb.cn"

#: Route of the listing, a POST whose body names the dataset, the version,
#: the folder, and the page. ``.../file/children`` answers 404.
LISTING_PATH = "/api/gin-sdb-filetree/public/file/childrenFileListByPath"

#: Host the repository's own ``getAllUrl`` route names for single files.
DEFAULT_DOWNLOAD_BASE_URL = "https://download.scidb.cn/download"

#: DataCite REST route behind every ``10.57760/sciencedb.`` DOI. The landing
#: URL of the DOI record carries the dataSetId; the DOI alone does not.
DATACITE_DOI_URL = "https://api.datacite.org/dois"

#: ``code`` of a successful answer. Any other code is an error, also when
#: the HTTP status is 200.
SUCCESS_CODE = 20000

#: Entries one listing page holds; a page with fewer entries ends a folder.
PAGE_SIZE = 100

#: DOI prefixes of the repository. The ``10.11922`` prefix is registered as
#: Handles outside DataCite, so ``resolve`` cannot read those DOIs.
DOI_PREFIXES = ("10.57760/sciencedb.", "10.11922/sciencedb.")

__all__ = [
    "DATACITE_DOI_URL",
    "DEFAULT_BASE_URL",
    "DEFAULT_DOWNLOAD_BASE_URL",
    "DOI_PREFIXES",
    "LISTING_PATH",
    "PAGE_SIZE",
    "SUCCESS_CODE",
]
