"""Генератор реалистичных потоковых метрик нагрузки веб-кластера."""

from __future__ import annotations

import math
import random
from typing import Dict

TRAFFIC_PROFILES: Dict[str, str] = {
    "normal": "Суточный профиль (штатный)",
    "spike": "Flash-crowd (резкий всплеск ×2.5)",
    "ddos": "DDoS / аномальный шторм запросов",
    "degradation": "Утечка памяти / деградация узла",
}


class WorkloadGenerator:
    """Имитирует входной поток HTTP-трафика X(t) и внешние возмущения."""

    def __init__(self, seed: int = 42) -> None:
        self._rng = random.Random(seed)
        self.profile: str = "normal"
        self._spike_Countdown: int = 0
        self._base_rps: float = 920.0

    def set_profile(self, profile_key: str) -> None:
        if profile_key in TRAFFIC_PROFILES:
            self.profile = profile_key
            if profile_key in ("spike", "ddos"):
                self._spike_Countdown = 12

    def trigger_flash_spike(self, duration_ticks: int = 10) -> None:
        """Запускает кратковременный всплеск трафика (возмущение из П4)."""
        self.profile = "spike"
        self._spike_Countdown = duration_ticks

    def next_workload(self, tick: int) -> dict[str, float]:
        """Возвращает входящий RPS и параметры возмущения на шаге tick."""
        # Суточная и внутричасовая гармоники
        diurnal = 280.0 * math.sin(2.0 * math.pi * tick / 36.0)
        micro_wave = 95.0 * math.cos(2.0 * math.pi * tick / 11.0)
        noise = self._rng.gauss(0.0, 32.0)

        rps = max(240.0, self._base_rps + diurnal + micro_wave + noise)
        memory_pressure = 0.0
        anomaly_error_boost = 0.0

        if self.profile == "spike":
            rps *= 2.15
            if self._spike_Countdown > 0:
                self._spike_Countdown -= 1
                if self._spike_Countdown == 0:
                    self.profile = "normal"
        elif self.profile == "ddos":
            rps *= 2.85 + self._rng.uniform(-0.15, 0.25)
            anomaly_error_boost = 2.4
        elif self.profile == "degradation":
            memory_pressure = 24.0
            anomaly_error_boost = 1.1

        return {
            "incoming_rps": round(rps, 1),
            "memory_pressure": memory_pressure,
            "anomaly_error_boost": anomaly_error_boost,
        }
