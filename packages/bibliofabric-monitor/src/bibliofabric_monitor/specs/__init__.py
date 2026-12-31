"""Spec modules for the monitor, one per included API.

Each ``<api>.py`` here exposes ``BATTERY: ApiBattery`` and
``TARGETED: list[TargetedProbe]``; see the package README for the contract
and the authoring template. APIs whose credential is absent are excluded
with a reason, so a host without a key skips them instead of failing.
"""

#: Credentials each API needs for meaningful probes. An API whose named
#: credential is missing from the loaded mapping is excluded with a
#: reason; APIs absent from this mapping run without credentials.
REQUIRED_CREDENTIALS: dict[str, list[str]] = {
    "base": ["BASE_API_KEY"],
    "core": ["CORE_API_KEY"],
    "nasads": ["NASADS_API_TOKEN"],
    "openpolicyfinder": ["OPENPOLICYFINDER_API_KEY"],
    "wanfang": ["WANFANG_API_KEY"],
}
