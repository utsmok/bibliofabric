"""Pydantic models for JUFO publication channels."""

from .channel import Channel, ChannelHit
from .channel_v2 import IdentifiedObject, V2Channel, V2External, V2License, V2OAInfo

__all__ = [
    "Channel",
    "ChannelHit",
    "IdentifiedObject",
    "V2Channel",
    "V2External",
    "V2License",
    "V2OAInfo",
]
