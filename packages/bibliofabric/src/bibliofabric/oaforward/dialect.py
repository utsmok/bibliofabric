"""OA Forward Registry constants."""

#: Public Google Sheets CSV export embedded on
#: https://oaforward.org/portfolio/registry-of-open-publishing-agreements/
OAFORWARD_REGISTRY_URL = (
    "https://docs.google.com/spreadsheets/d/e/"
    "2PACX-1vQWVZX-8YWfPcMoOHU3WNzutKrNwMhQ3JXNHhMmkOwP7VSyosKNoinzb2shRHfWwP-FRkVEtdhGUllS"
    "/pub?output=csv"
)

#: Origin URL used as the default client base URL.
OAFORWARD_BASE_URL = "https://oaforward.org"

__all__ = ["OAFORWARD_BASE_URL", "OAFORWARD_REGISTRY_URL"]
