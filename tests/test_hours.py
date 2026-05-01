from datetime import datetime

from app.utils.hours import (
    is_open_now_for_hours,
    validate_hours_value,
)


def test_validate_normal_hours():
    assert validate_hours_value("08:00-22:00") is True


def test_validate_closed():
    assert validate_hours_value("closed") is True


def test_validate_24_hour_close():
    assert validate_hours_value("07:00-24:00") is True


def test_invalid_hour_format():
    assert validate_hours_value("25:00-26:00") is False


def test_invalid_reverse_hours():
    assert validate_hours_value("22:00-08:00") is False


def test_invalid_same_open_close_time():
    assert validate_hours_value("08:00-08:00") is False


def test_is_open_now_true():
    current_time = datetime(2026, 5, 1, 12, 0)
    assert is_open_now_for_hours("08:00-22:00", current_time) is True


def test_is_open_now_false_before_open():
    current_time = datetime(2026, 5, 1, 7, 0)
    assert is_open_now_for_hours("08:00-22:00", current_time) is False


def test_is_open_now_false_when_closed():
    current_time = datetime(2026, 5, 1, 12, 0)
    assert is_open_now_for_hours("closed", current_time) is False


def test_is_open_now_before_24_close():
    current_time = datetime(2026, 5, 1, 23, 30)
    assert is_open_now_for_hours("07:00-24:00", current_time) is True