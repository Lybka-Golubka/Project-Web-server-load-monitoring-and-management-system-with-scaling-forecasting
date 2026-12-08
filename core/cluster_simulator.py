"""Симулятор динамики веб-кластера и балансировщика нагрузки S(t+1) = F(S(t), U(t))."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import List

from core.autoscaler import AutoScalerController
from core.forecaster import LoadForecaster
from data.models import ForecastResult, ScalingDecision, ServerNode, TelemetryPoint
from data.telemetry_generator import WorkloadGenerator
from utils.config import ScalingConfig
from utils.logger import EventLogger


class ClusterEngine:
    """Координирует генератор трафика, узлы веб-серверов, прогнозатор и контроллер."""

    ZONES = ("eu-west-1a", "eu-west-1b", "eu-west-1c")

    def __init__(self, config: ScalingConfig | None = None, seed: int = 42) -> None:
        self.config = config or ScalingConfig.load()
        self._rng = random.Random(seed)
        self.workload = WorkloadGenerator(seed=seed)
        self.forecaster = LoadForecaster(self.config)
        self.autoscaler = AutoScalerController(self.config)
        self.logger = EventLogger(max_events=250)

        self.tick_count: int = 0
        self._sim_clock = datetime(2026, 12, 8, 12, 0, 0)
        self.active_replicas: int = self.config.initial_replicas
        self.nodes: List[ServerNode] = []
        self.history: List[TelemetryPoint] = []
        self.last_forecast: ForecastResult | None = None
        self.last_decision: ScalingDecision | None = None
        self.sla_violations: int = 0
        self.total_ticks: int = 0
        self._degraded_node_idx: int | None = None

        self._rebuild_nodes(self.active_replicas)
        self.logger.log(
            "INFO",
            "ClusterEngine",
            f"Кластер {self.config.cluster_name} инициализирован ({self.active_replicas} реплик)",
            ts=self._sim_clock.strftime("%H:%M:%S"),
        )
        # Прогрев истории (24 точки), чтобы графики и прогноз сразу имели контекст
        for _ in range(24):
            self.step()

    def _rebuild_nodes(self, target_count: int) -> None:
        """Синхронизирует список экземпляров ServerNode с количеством активных реплик."""
        current = len(self.nodes)
        if target_count > current:
            for idx in range(current + 1, target_count + 1):
                zone = self.ZONES[(idx - 1) % len(self.ZONES)]
                self.nodes.append(
                    ServerNode(
                        node_id=f"web-srv-{idx:02d}",
                        zone=zone,
                        status="ACTIVE",
                        cpu_percent=45.0,
                        ram_percent=52.0,
                        rps=200.0,
                        latency_ms=48.0,
                        error_rate=0.1,
                        uptime_minutes=1,
                    )
                )
        elif target_count < current:
            self.nodes = self.nodes[:target_count]
            if self._degraded_node_idx is not None and self._degraded_node_idx >= target_count:
                self._degraded_node_idx = None

    def inject_node_fault(self) -> str:
        """Имитирует отказ/деградацию одного узла веб-сервера (Возмущение 4 из П4)."""
        if not self.nodes:
            return "Нет активных узлов"
        self._degraded_node_idx = len(self.nodes) - 1
        target_node = self.nodes[self._degraded_node_idx]
        target_node.status = "DEGRADED"
        msg = f"Обнаружена деградация узла {target_node.node_id} ({target_node.zone})"
        self.logger.log("ALERT", "HealthMonitor", msg, ts=self._sim_clock.strftime("%H:%M:%S"))
        return msg

    def heal_cluster(self) -> None:
        """Восстанавливает деградировавшие узлы и сбрасывает аварийный профиль."""
        self._degraded_node_idx = None
        for node in self.nodes:
            node.status = "ACTIVE"
        self.workload.set_profile("normal")
        self.logger.log(
            "INFO",
            "SelfHealing",
            "Все узлы кластера переведены в штатный режим ACTIVE",
            ts=self._sim_clock.strftime("%H:%M:%S"),
        )

    def manual_scale(self, target_replicas: int) -> ScalingDecision:
        """Ручное переопределение числа реплик администратором SRE."""
        clamped = max(self.config.min_replicas, min(self.config.max_replicas, target_replicas))
        prev = self.active_replicas
        self.active_replicas = clamped
        self._rebuild_nodes(clamped)
        decision = ScalingDecision(
            action="SCALE_OUT" if clamped >= prev else "SCALE_IN",
            current_replicas=prev,
            target_replicas=clamped,
            reason=f"Ручное управление оператора SRE: {prev} → {clamped} реплик",
            recommended_by_forecast=False,
            estimated_hourly_cost_usd=round(
                clamped * AutoScalerController.COST_PER_REPLICA_HOUR_USD, 2
            ),
        )
        self.last_decision = decision
        self.logger.log(
            "SCALE",
            "ManualOverride",
            decision.reason,
            ts=self._sim_clock.strftime("%H:%M:%S"),
        )
        return decision

    def retrain_forecaster(self) -> ForecastResult:
        """Калибрует фильтр прогнозирования по текущему окну истории."""
        rps_series = [pt.total_rps for pt in self.history]
        self.forecaster.reset()
        result: ForecastResult | None = None
        for i in range(1, len(rps_series) + 1):
            result = self.forecaster.update_and_forecast(
                rps_series[:i],
                active_replicas=self.active_replicas,
            )
        assert result is not None
        self.last_forecast = result
        self.logger.log(
            "INFO",
            "LoadForecaster",
            f"Модель перекалибрована (MAPE={result.mape_pct:.2f}%, RMSE={result.rmse_rps:.1f} RPS)",
            ts=self._sim_clock.strftime("%H:%M:%S"),
        )
        return result

    def step(self) -> TelemetryPoint:
        """Выполняет один дискретный шаг симуляции S(t) -> S(t+1)."""
        self.tick_count += 1
        self.total_ticks += 1
        self._sim_clock += timedelta(minutes=1)
        ts_str = self._sim_clock.strftime("%H:%M:%S")

        wl = self.workload.next_workload(self.tick_count)
        incoming_rps = wl["incoming_rps"]

        # Эффективная ёмкость с учётом возможной деградации одного узла
        healthy_factor = 1.0
        if self._degraded_node_idx is not None and self._degraded_node_idx < len(self.nodes):
            healthy_factor = max(0.5, (len(self.nodes) - 0.65) / max(1, len(self.nodes)))

        effective_capacity = (
            max(1, self.active_replicas) * self.config.node_capacity_rps * healthy_factor
        )
        load_ratio = incoming_rps / max(1.0, effective_capacity)

        # Вычисление агрегированных метрик состояния кластера
        cpu_avg = min(99.4, max(10.0, load_ratio * 76.0 + self._rng.uniform(-2.2, 2.2)))
        ram_avg = min(
            98.0,
            max(
                28.0,
                44.0 + load_ratio * 24.0 + wl["memory_pressure"] + self._rng.uniform(-1.5, 1.5),
            ),
        )

        # Нелинейный рост задержки P95 при приближении утилизации к насыщению (модель M/M/c)
        if load_ratio <= 0.82:
            latency_p95 = 38.0 + 62.0 * load_ratio + self._rng.uniform(-3.0, 4.0)
        else:
            overload = load_ratio - 0.82
            latency_p95 = 89.0 + 460.0 * (overload ** 1.45) + self._rng.uniform(0.0, 12.0)

        error_rate = max(
            0.05,
            (0.12 + max(0.0, load_ratio - 0.92) * 18.0 + wl["anomaly_error_boost"])
            + self._rng.uniform(-0.04, 0.08),
        )
        error_rate = min(35.0, error_rate)

        if latency_p95 > self.config.sla_latency_p95_ms:
            self.sla_violations += 1

        # Распределение нагрузки по экземплярам веб-серверов (Weighted Round-Robin)
        per_node_rps = incoming_rps / max(1, len(self.nodes))
        for idx, node in enumerate(self.nodes):
            is_degraded = idx == self._degraded_node_idx
            jitter = self._rng.uniform(0.93, 1.07)
            node.rps = round(per_node_rps * (0.45 if is_degraded else jitter), 1)
            node.cpu_percent = round(
                min(99.9, cpu_avg * (1.28 if is_degraded else jitter)), 1
            )
            node.ram_percent = round(
                min(99.5, ram_avg * (1.22 if is_degraded else self._rng.uniform(0.95, 1.05))),
                1,
            )
            node.latency_ms = round(latency_p95 * (1.65 if is_degraded else jitter), 1)
            node.error_rate = round(error_rate * (2.4 if is_degraded else 1.0), 2)
            node.uptime_minutes += 1
            node.status = "DEGRADED" if is_degraded else "ACTIVE"

        # Прогнозирование на следующем горизонте
        rps_series = [pt.total_rps for pt in self.history] + [incoming_rps]
        forecast = self.forecaster.update_and_forecast(
            rps_series[-self.config.history_window_points :],
            active_replicas=self.active_replicas,
        )
        self.last_forecast = forecast

        if forecast.anomaly_detected:
            self.logger.log(
                "WARN",
                "AnomalyDetector",
                f"Аномальный скачок трафика: RPS={incoming_rps:.0f}, Z={forecast.z_score:+.2f}",
                ts=ts_str,
            )

        # Принятие управляющего решения контроллером автомасштабирования
        decision = self.autoscaler.decide(
            current_replicas=self.active_replicas,
            current_cpu=cpu_avg,
            current_rps=incoming_rps,
            error_rate_pct=error_rate,
            forecast=forecast,
        )
        self.last_decision = decision

        if decision.target_replicas != self.active_replicas:
            self.active_replicas = decision.target_replicas
            self._rebuild_nodes(self.active_replicas)
            lvl = "ALERT" if decision.action == "CIRCUIT_BREAKER" else "SCALE"
            self.logger.log(lvl, "AutoScaler", decision.reason, ts=ts_str)
        elif decision.action == "CIRCUIT_BREAKER":
            self.logger.log("ALERT", "CircuitBreaker", decision.reason, ts=ts_str)

        regime = "NORMAL"
        if decision.action == "CIRCUIT_BREAKER" or error_rate >= 4.0:
            regime = "CRITICAL"
        elif forecast.anomaly_detected or cpu_avg >= self.config.scale_out_threshold_cpu:
            regime = "ELEVATED"

        point = TelemetryPoint(
            tick=self.tick_count,
            timestamp=ts_str,
            total_rps=round(incoming_rps, 1),
            cpu_avg=round(cpu_avg, 1),
            ram_avg=round(ram_avg, 1),
            latency_p95_ms=round(latency_p95, 1),
            error_rate_pct=round(error_rate, 2),
            active_replicas=self.active_replicas,
            forecast_rps=forecast.predicted_rps,
            forecast_cpu=forecast.predicted_cpu,
            forecast_lower_rps=forecast.lower_bound_rps,
            forecast_upper_rps=forecast.upper_bound_rps,
            regime=regime,
        )
        self.history.append(point)
        if len(self.history) > self.config.history_window_points:
            self.history = self.history[-self.config.history_window_points :]

        return point

    def summary_metrics(self) -> dict[str, float | int | str]:
        """Агрегированные KPI качества работы системы для экрана аналитики."""
        if not self.history:
            return {}
        sla_compliance = max(
            0.0, 100.0 * (1.0 - self.sla_violations / max(1, self.total_ticks))
        )
        avg_cpu = sum(p.cpu_avg for p in self.history) / len(self.history)
        avg_latency = sum(p.latency_p95_ms for p in self.history) / len(self.history)
        forecast = self.last_forecast
        return {
            "sla_compliance_pct": round(sla_compliance, 2),
            "avg_cpu_pct": round(avg_cpu, 1),
            "avg_latency_ms": round(avg_latency, 1),
            "mape_pct": forecast.mape_pct if forecast else 6.2,
            "rmse_rps": forecast.rmse_rps if forecast else 38.5,
            "confidence_pct": round((forecast.confidence if forecast else 0.93) * 100.0, 1),
            "scale_events": self.autoscaler.scale_events_count,
            "active_replicas": self.active_replicas,
            "hourly_cost_usd": round(
                self.active_replicas * AutoScalerController.COST_PER_REPLICA_HOUR_USD, 2
            ),
        }
