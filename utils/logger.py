"""Журнал оперативных событий системы ScaleGuard AI."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List


@dataclass(frozen=True)
class SystemEvent:
    """Запись события контура управления или мониторинга."""

    timestamp: str
    level: str  # INFO | SCALE | WARN | ALERT
    source: str
    message: str


class EventLogger:
    """Кольцевой буфер событий для отображения в GUI и аналитики."""

    def __init__(self, max_events: int = 200) -> None:
        self.max_events = max_events
        self._events: List[SystemEvent] = []

    def log(self, level: str, source: str, message: str, ts: str | None = None) -> SystemEvent:
        stamp = ts or datetime.now().strftime("%H:%M:%S")
        event = SystemEvent(timestamp=stamp, level=level, source=source, message=message)
        self._events.append(event)
        if len(self._events) > self.max_events:
            self._events = self._events[-self.max_events :]
        return event

    @property
    def events(self) -> List[SystemEvent]:
        return list(self._events)

    def clear(self) -> None:
        self._events.clear()
