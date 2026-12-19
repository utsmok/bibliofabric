"""Automatic discovery of spec modules under ``bibliofabric_monitor.specs``."""

import importlib
import pkgutil
from dataclasses import dataclass
from typing import Any

from bibliofabric_monitor.spec import ApiBattery, TargetedProbe
from bibliofabric_monitor.specs import REQUIRED_CREDENTIALS


@dataclass(frozen=True)
class ApiSpec:
    """One included API with its battery and targeted probes."""

    name: str
    battery: ApiBattery
    targeted: list[TargetedProbe]


def excluded_apis(credentials: dict[str, str] | None = None) -> dict[str, str]:
    """Return excluded API names with their reasons.

    An API is excluded when a required credential is absent from the
    loaded mapping; the reason names the missing credential.
    """
    credentials = credentials or {}
    return {
        api: f"no credential configured: {names[0]} is missing"
        for api, names in REQUIRED_CREDENTIALS.items()
        if any(name not in credentials for name in names)
    }


def discover(
    only: list[str] | None = None,
    credentials: dict[str, str] | None = None,
) -> dict[str, ApiSpec]:
    """Import spec modules and validate their exports.

    A module is included when its name is not excluded by missing
    credentials. It must expose ``BATTERY: ApiBattery`` with a matching
    ``api`` name and ``TARGETED: list[TargetedProbe]``; anything else is a
    setup error. With ``only``, the registry imports just those modules, so
    a run of a few APIs does not depend on every other spec module importing
    cleanly.
    """
    excluded = excluded_apis(credentials)
    specs: dict[str, ApiSpec] = {}
    package = importlib.import_module("bibliofabric_monitor.specs")
    for module_info in sorted(
        pkgutil.iter_modules(package.__path__), key=lambda m: m.name
    ):
        name = module_info.name
        if name in excluded or name.startswith("_"):
            continue
        if only is not None and name not in only:
            continue
        module = importlib.import_module(f"bibliofabric_monitor.specs.{name}")
        battery = _require(module, name, "BATTERY", ApiBattery)
        targeted = _require(module, name, "TARGETED", list)
        if battery.api != name:
            raise ValueError(
                f"specs/{name}.py: BATTERY.api is {battery.api!r}, expected {name!r}"
            )
        for entry in targeted:
            if not isinstance(entry, TargetedProbe):
                raise ValueError(
                    f"specs/{name}.py: TARGETED holds a non-TargetedProbe entry: {type(entry).__name__}"
                )
            if entry.api != name:
                raise ValueError(
                    f"specs/{name}.py: targeted probe {entry.probe_id!r} has api {entry.api!r}"
                )
        specs[name] = ApiSpec(name=name, battery=battery, targeted=list(targeted))
    return specs


def _require(module: Any, name: str, attr: str, kind: type) -> Any:
    value = getattr(module, attr, None)
    if value is None:
        raise ValueError(f"specs/{name}.py does not define {attr}")
    if not isinstance(value, kind):
        raise ValueError(
            f"specs/{name}.py: {attr} is {type(value).__name__}, expected {kind.__name__}"
        )
    return value
