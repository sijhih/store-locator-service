from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request, status


REQUEST_LOGS: dict[str, deque[datetime]] = defaultdict(deque)


MINUTE_LIMIT = 10
HOUR_LIMIT = 100


def get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")

    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    if request.client:
        return request.client.host

    return "unknown"


def check_rate_limit(request: Request):
    client_ip = get_client_ip(request)
    now = datetime.now(timezone.utc)

    one_hour_ago = now - timedelta(hours=1)
    one_minute_ago = now - timedelta(minutes=1)

    request_times = REQUEST_LOGS[client_ip]

    while request_times and request_times[0] < one_hour_ago:
        request_times.popleft()

    requests_last_hour = len(request_times)
    requests_last_minute = sum(t >= one_minute_ago for t in request_times)

    if requests_last_minute >= MINUTE_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded: maximum 10 requests per minute",
            headers={
                "X-RateLimit-Limit": str(MINUTE_LIMIT),
                "X-RateLimit-Window": "60 seconds",
            },
        )

    if requests_last_hour >= HOUR_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded: maximum 100 requests per hour",
            headers={
                "X-RateLimit-Limit": str(HOUR_LIMIT),
                "X-RateLimit-Window": "3600 seconds",
            },
        )

    request_times.append(now)