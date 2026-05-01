import re
from datetime import datetime


HOURS_PATTERN = re.compile(
    r"^([01]\d|2[0-3]):([0-5]\d)-(?:([01]\d|2[0-3]):([0-5]\d)|24:00)$"
)


def time_to_minutes(value: str) -> int:
    if value == "24:00":
        return 24 * 60

    dt = datetime.strptime(value, "%H:%M")
    return dt.hour * 60 + dt.minute


def validate_hours_value(value: str) -> bool:
    if value == "closed":
        return True

    match = HOURS_PATTERN.match(value)
    if not match:
        return False

    open_time, close_time = value.split("-")

    open_minutes = time_to_minutes(open_time)
    close_minutes = time_to_minutes(close_time)

    return open_minutes < close_minutes


def validate_weekly_hours(hours: dict[str, str]) -> bool:
    return all(validate_hours_value(value) for value in hours.values())


def is_open_now_for_hours(hours_value: str, current_time: datetime) -> bool:
    if hours_value == "closed":
        return False

    if not validate_hours_value(hours_value):
        return False

    open_time, close_time = hours_value.split("-")

    current_minutes = current_time.hour * 60 + current_time.minute
    open_minutes = time_to_minutes(open_time)
    close_minutes = time_to_minutes(close_time)

    return open_minutes <= current_minutes < close_minutes


def get_today_hours(store, current_time: datetime) -> str:
    weekday = current_time.weekday()

    mapping = {
        0: store.hours_mon,
        1: store.hours_tue,
        2: store.hours_wed,
        3: store.hours_thu,
        4: store.hours_fri,
        5: store.hours_sat,
        6: store.hours_sun,
    }

    return mapping[weekday]


def is_store_open_now(store, current_time: datetime) -> bool:
    today_hours = get_today_hours(store, current_time)
    return is_open_now_for_hours(today_hours, current_time)