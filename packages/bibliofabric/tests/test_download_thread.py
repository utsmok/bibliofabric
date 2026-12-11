"""Download chunk writes happen off the event loop (async-only; not twinned)."""

import threading
from pathlib import Path

from bibliofabric import BaseApiClient

from ._async.conftest import BASE_URL, FakeSettings, FakeUnwrapper


class _RecordingHandle:
    """File handle proxy that records the thread of every write."""

    def __init__(self, handle):
        self._handle = handle
        self.write_threads = []

    def __enter__(self):
        self._handle.__enter__()
        return self

    def __exit__(self, *exc_info):
        return self._handle.__exit__(*exc_info)

    def write(self, chunk):
        self.write_threads.append(threading.get_ident())
        return self._handle.write(chunk)

    def __getattr__(self, name):
        return getattr(self._handle, name)


async def test_download_writes_chunks_off_the_event_loop(
    httpx_mock, tmp_path, monkeypatch
):
    httpx_mock.add_response(url=f"{BASE_URL}/export.csv", content=b"a,b\n1,2\n")
    loop_thread = threading.get_ident()
    recording: list[_RecordingHandle] = []
    real_open = Path.open

    def recording_open(self, mode="r", *args, **kwargs):
        handle = _RecordingHandle(real_open(self, mode, *args, **kwargs))
        recording.append(handle)
        return handle

    monkeypatch.setattr(Path, "open", recording_open)
    client = BaseApiClient(
        base_url=BASE_URL, settings=FakeSettings(), unwrapper=FakeUnwrapper()
    )
    try:
        target = tmp_path / "export.csv"
        assert await client.download("export.csv", target) == target
    finally:
        await client.aclose()
    assert target.read_bytes() == b"a,b\n1,2\n"
    assert recording and recording[0].write_threads
    assert all(thread != loop_thread for thread in recording[0].write_threads)
