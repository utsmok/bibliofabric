"""Identifier helpers of the fatcat catalog."""

import base64
import uuid

from bibliofabric.exceptions import ConfigurationError


def legacy_ident(value: str) -> str:
    """Return the ``legacy_ident`` spelling of a fatcat entity id.

    The lookup routes of the catalog accept one alternate identifier for
    an entity whose uuid is known, its "legacy ident": the lower-case
    RFC 4648 base32 of the 16 uuid bytes, 26 characters without padding.
    ``duey2uzvnfce5k3tqmetrpi4we`` and ``1d098d53-3569-444e-ab73-830938bd1cb1``
    name the same work (measured 2026-12-29).

    Raises:
        ConfigurationError: ``value`` is not a uuid.
    """
    try:
        ident = uuid.UUID(value.strip())
    except ValueError as error:
        raise ConfigurationError(
            f"legacy_ident needs a uuid, got {value!r}."
        ) from error
    return base64.b32encode(ident.bytes).decode("ascii").lower().rstrip("=")


__all__ = ["legacy_ident"]
