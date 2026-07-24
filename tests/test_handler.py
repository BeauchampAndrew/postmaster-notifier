import pytest

from handler import validate_mode


def test_valid_modes():
    assert validate_mode({"mode": "daily-check"}) == "daily-check"
    assert validate_mode({"mode": "weekly-recap"}) == "weekly-recap"


def test_unknown_mode_raises():
    with pytest.raises(ValueError, match="unknown mode"):
        validate_mode({"mode": "nope"})


def test_missing_mode_raises():
    with pytest.raises(ValueError, match="unknown mode"):
        validate_mode({})
