from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from typing import Any, Dict


class TTLCache:
    def __init__(self, ttl_seconds: int = 3600, max_entries: int = 1000):
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._items: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Any | None:
        async with self._lock:
            item = self._items.get(key)
            if not item:
                return None
            expires_at, value = item
            if expires_at < time.time():
                del self._items[key]
                return None
            self._items.move_to_end(key)
            return value

    async def set(self, key: str, value: Any) -> None:
        async with self._lock:
            self._items[key] = (time.time() + self.ttl_seconds, value)
            self._items.move_to_end(key)
            while len(self._items) > self.max_entries:
                self._items.popitem(last=False)

    async def values(self) -> list[Any]:
        async with self._lock:
            now = time.time()
            expired = [key for key, (expires_at, _) in self._items.items() if expires_at < now]
            for key in expired:
                del self._items[key]
            return [value for _, value in self._items.values()]


class AppState:
    def __init__(self) -> None:
        self.incidents = TTLCache()
        self.analyses = TTLCache()
        self.recoveries = TTLCache()
        self.processed_webhooks = TTLCache(ttl_seconds=86400, max_entries=5000)
        self.monitoring = {"enabled": False, "started_at": None}
        self.websocket_clients: set = set()


state = AppState()
