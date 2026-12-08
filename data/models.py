"""Модели данных телеметрии, узлов кластера и решений масштабирования."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class ServerNode:
    """Представление одного экземпляра (реплики) веб-сервера в кластере."""

    node_id: str
    zone: str
    status: str  # ACTIVE | PROVISIONING | DRAINING | DEGRADED
    cpu_percent: float
    ram_percent: float
    rps: float
    latency_ms: float
    error_rate: float
    uptime_minutes: int = 120


@dataclass
class TelemetryPoint:
    """Точка временного ряда агрегированных метрик кластера (шаг t)."""

    tick: int
    timestamp: str
    total_rps: float
    cpu_avg: float
    ram_avg: float
    latency_p95_ms: float
    error_rate_pct: float
    active_replicas: int
    forecast_rps: float
    forecast_cpu: float
    forecast_lower_rps: float
    forecast_upper_rps: float
    regime: str = "NORMAL"


@dataclass
class ForecastResult:
    """Выход гибридного прогностического модуля на горизонте H."""

    predicted_rps: float
    predicted_cpu: float
    lower_bound_rps: float
    upper_bound_rps: float
    horizon_points: List[float] = field(default_factory=list)
    confidence: float = 0.90
    mape_pct: float = 6.4
    rmse_rps: float = 42.0
    anomaly_detected: bool = False
    z_score: float = 0.0


@dataclass
class ScalingDecision:
    """Управляющее воздействие U_scale(t) контроллера масштабирования."""

    action: str  # HOLD | SCALE_OUT | SCALE_IN | CIRCUIT_BREAKER
    current_replicas: int
    target_replicas: int
    reason: str
    recommended_by_forecast: bool = False
    estimated_hourly_cost_usd: float = 0.0
