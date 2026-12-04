"""Thread-safe Server-Sent Events (SSE) publish-subscribe broker."""

from __future__ import annotations

import json
import queue
import threading
import uuid

from app.database.db import utc_now_iso


class SSEBroker:
    """In-memory pub/sub broker pushing real-time JSON events to SSE clients."""

    def __init__(self):
        self._lock = threading.Lock()
        self._subscribers: dict[str, queue.Queue] = {}

    def subscribe(self) -> tuple[str, queue.Queue]:
        client_id = str(uuid.uuid4())
        q: queue.Queue = queue.Queue(maxsize=200)
        with self._lock:
            self._subscribers[client_id] = q
        return client_id, q

    def unsubscribe(self, client_id: str) -> None:
        with self._lock:
            self._subscribers.pop(client_id, None)

    def subscriber_count(self) -> int:
        with self._lock:
            return len(self._subscribers)

    def publish(self, event_type: str, data: dict) -> None:
        envelope = {
            "event": event_type,
            "data": data,
            "ts": utc_now_iso(),
        }
        payload_json = json.dumps(envelope, ensure_ascii=False)
        with self._lock:
            dead_clients: list[str] = []
            for cid, q in self._subscribers.items():
                try:
                    q.put_nowait((event_type, payload_json))
                except queue.Full:
                    dead_clients.append(cid)
            for cid in dead_clients:
                self._subscribers.pop(cid, None)
