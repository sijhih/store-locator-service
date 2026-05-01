from datetime import datetime, timedelta, timezone
from typing import Any, Optional


class InMemoryTTLCache:
    def __init__(self):
        self.store: dict[str, tuple[Any, datetime]] = {}

    def get(self, key: str) -> Optional[Any]:
        item = self.store.get(key)

        if not item:
            return None

        value, expires_at = item

        if expires_at < datetime.now(timezone.utc):
            del self.store[key]
            return None

        return value

    def set(self, key: str, value: Any, ttl_seconds: int):
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
        self.store[key] = (value, expires_at)

    def delete(self, key: str):
        self.store.pop(key, None)


geocoding_cache = InMemoryTTLCache()
search_cache = InMemoryTTLCache()