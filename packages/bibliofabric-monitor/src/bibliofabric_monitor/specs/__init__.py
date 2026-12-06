"""Spec modules for the monitor, one per included API.

Each ``<api>.py`` here exposes ``BATTERY: ApiBattery`` and
``TARGETED: list[TargetedProbe]``; see the package README for the contract
and the authoring template. APIs without a usable credential on this host
are excluded here so the registry skips them.
"""

EXCLUDED: dict[str, str] = {
    "base": "no credential configured on this host",
    "core": "no credential configured on this host",
    "nasads": "no credential configured on this host",
    "openpolicyfinder": "no credential configured on this host",
}
