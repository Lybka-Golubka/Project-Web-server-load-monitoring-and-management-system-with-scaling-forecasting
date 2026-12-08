"""Экран 1: Главный дашборд мониторинга кластера и прогнозирования нагрузки."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.cluster_simulator import ClusterEngine
from data.telemetry_generator import TRAFFIC_PROFILES
from gui.widgets import ForecastChartWidget, MetricCard, ServerNodeCard


class DashboardScreen(QWidget):
    """Оперативный экран наблюдения за состоянием веб-серверов Y(t) и прогнозом."""

    def __init__(self, engine: ClusterEngine, on_state_changed: Callable[[], None]) -> None:
        super().__init__()
        self.engine = engine
        self.on_state_changed = on_state_changed
        self._init_ui()
        self.refresh_view()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        # Заголовок экрана и панель управления профилем нагрузки
        top_bar = QHBoxLayout()
        header = QLabel("◈ Оперативный мониторинг веб-кластера и прогноз нагрузки")
        header.setObjectName("ScreenHeader")
        top_bar.addWidget(header, stretch=1)
        layout.addLayout(top_bar)

        ctrl_frame = QFrame()
        ctrl_frame.setObjectName("Card")
        ctrl_layout = QHBoxLayout(ctrl_frame)
        ctrl_layout.setContentsMargins(12, 8, 12, 8)
        ctrl_layout.setSpacing(10)

        ctrl_layout.addWidget(QLabel("Профиль трафика X(t):"))
        self.profile_combo = QComboBox()
        for key, label in TRAFFIC_PROFILES.items():
            self.profile_combo.addItem(label, userData=key)
        self.profile_combo.currentIndexChanged.connect(self._on_profile_selected)
        ctrl_layout.addWidget(self.profile_combo)

        step_btn = QPushButton("▶ Такт +1 мин")
        step_btn.setObjectName("PrimaryBtn")
        step_btn.clicked.connect(self._on_manual_step)
        ctrl_layout.addWidget(step_btn)

        spike_btn = QPushButton("⚡ Имитировать всплеск (Flash-crowd)")
        spike_btn.setObjectName("WarnBtn")
        spike_btn.clicked.connect(self._on_trigger_spike)
        ctrl_layout.addWidget(spike_btn)

        fault_btn = QPushButton("▲ Деградация узла")
        fault_btn.setObjectName("DangerBtn")
        fault_btn.clicked.connect(self._on_inject_fault)
        ctrl_layout.addWidget(fault_btn)

        heal_btn = QPushButton("✓ Восстановить кластер")
        heal_btn.setObjectName("SuccessBtn")
        heal_btn.clicked.connect(self._on_heal)
        ctrl_layout.addWidget(heal_btn)

        ctrl_layout.addStretch()
        layout.addWidget(ctrl_frame)

        # 5 KPI-карточек верхнего уровня
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)
        self.rps_card = MetricCard("Входящий поток (RPS)", "0", "#38bdf8")
        self.forecast_card = MetricCard("Прогноз ML (+15 мин)", "0 RPS", "#c084fc")
        self.cpu_card = MetricCard("Средняя загрузка CPU", "0%", "#3b82f6")
        self.latency_card = MetricCard("Задержка P95 (SLA ≤ 200 мс)", "0 мс", "#10b981")
        self.replicas_card = MetricCard("Активные реплики N(t)", "4", "#f59e0b")

        for card in (
            self.rps_card,
            self.forecast_card,
            self.cpu_card,
            self.latency_card,
            self.replicas_card,
        ):
            kpi_row.addWidget(card)
        layout.addLayout(kpi_row)

        # Информационная строка текущего управляющего решения контроллера
        self.decision_banner = QLabel()
        self.decision_banner.setStyleSheet(
            "background-color: #13233f; border: 1px solid #2563eb; "
            "border-radius: 8px; padding: 8px 12px; color: #dbeafe; font-weight: 600;"
        )
        layout.addWidget(self.decision_banner)

        # График временного ряда и прогноза
        self.chart = ForecastChartWidget()
        layout.addWidget(self.chart, stretch=3)

        # Сетка экземпляров веб-серверов в области прокрутки
        nodes_title = QLabel("▣ Состояние экземпляров веб-серверов (балансировщик Weighted Round-Robin):")
        nodes_title.setStyleSheet("font-weight: bold; color: #93c5fd; font-size: 10.5pt;")
        layout.addWidget(nodes_title)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.nodes_container = QWidget()
        self.nodes_grid = QGridLayout(self.nodes_container)
        self.nodes_grid.setContentsMargins(2, 2, 2, 2)
        self.nodes_grid.setSpacing(8)
        self.scroll.setWidget(self.nodes_container)
        layout.addWidget(self.scroll, stretch=2)

    def _on_profile_selected(self) -> None:
        key = self.profile_combo.currentData()
        if key:
            self.engine.workload.set_profile(key)
            self.engine.logger.log(
                "INFO",
                "WorkloadProfile",
                f"Активирован профиль нагрузки: {TRAFFIC_PROFILES[key]}",
            )
            self.on_state_changed()

    def _on_manual_step(self) -> None:
        self.engine.step()
        self.on_state_changed()

    def _on_trigger_spike(self) -> None:
        self.engine.workload.trigger_flash_spike(duration_ticks=10)
        idx = self.profile_combo.findData("spike")
        if idx >= 0:
            self.profile_combo.blockSignals(True)
            self.profile_combo.setCurrentIndex(idx)
            self.profile_combo.blockSignals(False)
        self.engine.step()
        self.on_state_changed()

    def _on_inject_fault(self) -> None:
        self.engine.inject_node_fault()
        self.engine.step()
        self.on_state_changed()

    def _on_heal(self) -> None:
        self.engine.heal_cluster()
        idx = self.profile_combo.findData("normal")
        if idx >= 0:
            self.profile_combo.blockSignals(True)
            self.profile_combo.setCurrentIndex(idx)
            self.profile_combo.blockSignals(False)
        self.engine.step()
        self.on_state_changed()

    def refresh_view(self) -> None:
        """Синхронизирует карточки, график и список серверов с состоянием ядра."""
        if not self.engine.history:
            return
        pt = self.engine.history[-1]
        fc = self.engine.last_forecast
        dec = self.engine.last_decision

        capacity = self.engine.active_replicas * self.engine.config.node_capacity_rps
        self.rps_card.update_metric(
            f"{pt.total_rps:.0f} RPS",
            f"Ёмкость: {capacity} RPS ({pt.regime})",
            "#38bdf8",
        )
        if fc:
            anom_txt = f"⚠ Z={fc.z_score:+.1f}" if fc.anomaly_detected else f"MAPE {fc.mape_pct:.1f}%"
            self.forecast_card.update_metric(
                f"{fc.predicted_rps:.0f} RPS",
                f"Прогноз CPU: {fc.predicted_cpu:.1f}% | {anom_txt}",
                "#e879f9" if fc.anomaly_detected else "#c084fc",
            )

        cpu_color = "#ef4444" if pt.cpu_avg >= 80 else (
            "#f59e0b" if pt.cpu_avg >= 68 else "#3b82f6"
        )
        self.cpu_card.update_metric(
            f"{pt.cpu_avg:.1f}%",
            f"Средн. RAM: {pt.ram_avg:.1f}%",
            cpu_color,
        )

        lat_ok = pt.latency_p95_ms <= self.engine.config.sla_latency_p95_ms
        self.latency_card.update_metric(
            f"{pt.latency_p95_ms:.0f} мс",
            f"Ошибки 5xx: {pt.error_rate_pct:.2f}%",
            "#10b981" if lat_ok else "#ef4444",
        )
        self.replicas_card.update_metric(
            f"{pt.active_replicas} / {self.engine.config.max_replicas}",
            f"Стоимость: ${pt.active_replicas * 0.14:.2f}/ч",
            "#f59e0b",
        )

        if dec:
            mode_str = (
                "Проактивный ML-контур ВКЛ"
                if self.engine.autoscaler.proactive_enabled
                else "Только реактивный контур"
            )
            self.decision_banner.setText(
                f"◈ Контур управления U(t) [{dec.action}]: {dec.reason}   |   {mode_str}"
            )

        horizon = fc.horizon_points if fc else []
        self.chart.set_series(self.engine.history, horizon, float(capacity))

        # Перестраиваем карточки реплик веб-серверов (по 3 в ряд)
        while self.nodes_grid.count():
            item = self.nodes_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for i, node in enumerate(self.engine.nodes):
            row, col = divmod(i, 3)
            self.nodes_grid.addWidget(ServerNodeCard(node), row, col)
