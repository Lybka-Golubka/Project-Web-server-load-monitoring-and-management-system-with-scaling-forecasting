"""Контроллер упреждающего автомасштабирования и защиты веб-кластера.

Реализует закон управления U(t) на основе взвешенной оценки текущей и прогнозируемой
утилизации CPU с гистерезисом, периодом охлаждения (cooldown) и Circuit Breaker.
"""

from __future__ import annotations

import math

from data.models import ForecastResult, ScalingDecision
from utils.config import ScalingConfig


class AutoScalerController:
    """Вычисляет целевое число реплик веб-серверов N_target(t)."""

    COST_PER_REPLICA_HOUR_USD: float = 0.14

    def __init__(self, config: ScalingConfig) -> None:
        self.config = config
        self._cooldown_remaining: int = 0
        self.proactive_enabled: bool = True
        self.scale_events_count: int = 0

    def reset_cooldown(self) -> None:
        self._cooldown_remaining = 0

    def decide(
        self,
        current_replicas: int,
        current_cpu: float,
        current_rps: float,
        error_rate_pct: float,
        forecast: ForecastResult,
    ) -> ScalingDecision:
        """Формирует управляющее решение (HOLD / SCALE_OUT / SCALE_IN / CIRCUIT_BREAKER)."""
        if self._cooldown_remaining > 0:
            self._cooldown_remaining -= 1

        # 1. Защита при критическом росте ошибок (Circuit Breaker + экстренное расширение)
        if error_rate_pct >= self.config.circuit_breaker_error_rate:
            emergency_target = min(self.config.max_replicas, current_replicas + 2)
            if emergency_target > current_replicas:
                self._cooldown_remaining = self.config.cooldown_ticks
                self.scale_events_count += 1
            return ScalingDecision(
                action="CIRCUIT_BREAKER",
                current_replicas=current_replicas,
                target_replicas=emergency_target,
                reason=(
                    f"Аварийный режим: ошибки {error_rate_pct:.1f}% ≥ "
                    f"{self.config.circuit_breaker_error_rate:.1f}% (Rate Limiting + резерв)"
                ),
                recommended_by_forecast=forecast.anomaly_detected,
                estimated_hourly_cost_usd=round(
                    emergency_target * self.COST_PER_REPLICA_HOUR_USD, 2
                ),
            )

        # 2. Эффективная нагрузка: для расширения берём максимум из текущей метрики
        # и взвешенной проактивной оценки (защита как от будущих трендов, так и от мгновенных пиков)
        w = self.config.proactive_weight if self.proactive_enabled else 0.0
        blended_cpu = (1.0 - w) * current_cpu + w * forecast.predicted_cpu
        blended_rps = (1.0 - w) * current_rps + w * forecast.predicted_rps
        effective_cpu_out = max(current_cpu, blended_cpu)
        effective_rps_out = max(current_rps, blended_rps)
        effective_cpu_in = max(current_cpu, blended_cpu)

        # Расчёт требуемого числа узлов для удержания целевого уровня CPU
        desired_rps_per_node = (
            self.config.node_capacity_rps * (self.config.target_cpu_percent / 78.0)
        )
        raw_needed_out = math.ceil(effective_rps_out / max(50.0, desired_rps_per_node))
        clamped_target_out = max(
            self.config.min_replicas,
            min(self.config.max_replicas, raw_needed_out),
        )
        raw_needed_in = math.ceil(blended_rps / max(50.0, desired_rps_per_node))
        clamped_target_in = max(
            self.config.min_replicas,
            min(self.config.max_replicas, raw_needed_in),
        )

        # 3. Проверка порогов гистерезиса и периода охлаждения (защита от осцилляций)
        if (
            effective_cpu_out >= self.config.scale_out_threshold_cpu
            and clamped_target_out > current_replicas
        ):
            if self._cooldown_remaining == 0:
                step_target = min(current_replicas + 3, clamped_target_out)
                self._cooldown_remaining = self.config.cooldown_ticks
                self.scale_events_count += 1
                proactive_flag = (
                    self.proactive_enabled
                    and forecast.predicted_cpu >= self.config.scale_out_threshold_cpu
                    and current_cpu < self.config.scale_out_threshold_cpu
                )
                mode_tag = "Упреждающее" if proactive_flag else "Оперативное"
                return ScalingDecision(
                    action="SCALE_OUT",
                    current_replicas=current_replicas,
                    target_replicas=step_target,
                    reason=(
                        f"{mode_tag} расширение: расч. CPU {effective_cpu_out:.1f}% "
                        f"≥ {self.config.scale_out_threshold_cpu:.0f}% "
                        f"({current_replicas} → {step_target} узлов)"
                    ),
                    recommended_by_forecast=proactive_flag,
                    estimated_hourly_cost_usd=round(
                        step_target * self.COST_PER_REPLICA_HOUR_USD, 2
                    ),
                )

        if (
            effective_cpu_in <= self.config.scale_in_threshold_cpu
            and clamped_target_in < current_replicas
        ):
            if self._cooldown_remaining == 0:
                # Плавное сжатие по 1 реплике для сохранения запаса устойчивости
                step_target = max(current_replicas - 1, clamped_target_in)
                self._cooldown_remaining = self.config.cooldown_ticks
                self.scale_events_count += 1
                return ScalingDecision(
                    action="SCALE_IN",
                    current_replicas=current_replicas,
                    target_replicas=step_target,
                    reason=(
                        f"Консолидация ресурсов: расч. CPU {effective_cpu_in:.1f}% "
                        f"≤ {self.config.scale_in_threshold_cpu:.0f}% "
                        f"({current_replicas} → {step_target} узлов)"
                    ),
                    recommended_by_forecast=self.proactive_enabled,
                    estimated_hourly_cost_usd=round(
                        step_target * self.COST_PER_REPLICA_HOUR_USD, 2
                    ),
                )

        return ScalingDecision(
            action="HOLD",
            current_replicas=current_replicas,
            target_replicas=current_replicas,
            reason=f"Штатный баланс: расч. CPU {blended_cpu:.1f}% в коридоре гистерезиса",
            recommended_by_forecast=False,
            estimated_hourly_cost_usd=round(
                current_replicas * self.COST_PER_REPLICA_HOUR_USD, 2
            ),
        )
