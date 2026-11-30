"""Every exported name of the package resolves."""

from bibliofabric import nsfawards


def test_every_exported_name_is_importable():
    missing = [name for name in nsfawards.__all__ if not hasattr(nsfawards, name)]
    assert missing == [], f"__all__ names without a binding: {missing}"
