"""Конфигурация системы ScaleGuard AI."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "settings.json"


@dataclass
class ScalingConfig:
    """Параметры политики мониторинга, прогнозирования и автомасштабирования."""

    system_name: str = "ScaleGuard AI"
    cluster_name: str = "prod-eu-west-web"
    forecast_horizon_minutes: int = 15
    history_window_points: int = 60
    tick_interval_ms: int = 2000
    min_replicas: int = 2
    max_replicas: int = 16
    initial_replicas: int = 4
    node_capacity_rps: int = 350
    target_cpu_percent: float = 68.0
    scale_out_threshold_cpu: float = 75.0
    scale_in_threshold_cpu: float = 38.0
    sla_latency_p95_ms: float = 200.0
    cooldown_ticks: int = 3
    proactive_weight: float = 0.65
    ewma_alpha: float = 0.35
    ewma_beta: float = 0.18
    anomaly_z_threshold: float = 2.6
    circuit_breaker_error_rate: float = 5.0

    @classmethod
    def load(cls, path: Path | None = None) -> "ScalingConfig":
        """Загружает конфигурацию из JSON-файла или возвращает значения по умолчанию."""
        cfg_path = path or DEFAULT_CONFIG_PATH
        if not cfg_path.exists():
            return cls()
        with cfg_path.open("r", encoding="utf-8") as fh:
            raw: dict[str, Any] = json.load(fh)
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in raw.items() if k in valid_keys}
        return cls(**filtered)

    def save(self, path: Path | None = None) -> None:
        """Сохраняет текущую конфигурацию в JSON-файл."""
        cfg_path = path or DEFAULT_CONFIG_PATH
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        with cfg_path.open("w", encoding="utf-8") as fh:
            json.dump(asdict(self), fh, ensure_ascii=False, indent=2)
