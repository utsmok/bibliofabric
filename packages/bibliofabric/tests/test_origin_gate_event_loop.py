"""An origin gate serves one event loop."""

import asyncio

import pytest

from bibliofabric import ConfigurationError
from bibliofabric._async._concurrency import OriginGate


def test_an_origin_gate_rejects_a_second_event_loop() -> None:
    gate = OriginGate(0.01)

    async def use() -> None:
        await gate.wait()

    asyncio.run(use())
    with pytest.raises(ConfigurationError, match="event"):
        asyncio.run(use())
