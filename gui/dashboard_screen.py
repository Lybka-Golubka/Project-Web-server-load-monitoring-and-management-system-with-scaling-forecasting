"""Экран 1: Мониторинг серверов и прогноз нагрузки (базовые виджеты PyQt6)."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.cluster_simulator import ClusterEngine
from data.telemetry_generator import TRAFFIC_PROFILES
from gui.widgets import ServerNodeCard


class DashboardScreen(QWidget):
    """Главный экран наблюдения за состоянием серверов и прогнозом масштабирования."""

    def __init__(self, engine: ClusterEngine, on_state_changed: Callable[[], None]) -> None:
        super().__init__()
        self.engine = engine
        self.on_state_changed = on_state_changed
        self._init_ui()
        self.refresh_view()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Заголовок экрана
        title = QLabel("Мониторинг веб-серверов и прогноз нагрузки")
        title.setStyleSheet("font-size: 16pt; font-weight: bold; margin: 4px;")
        layout.addWidget(title)

        # Информационная плашка прогноза и текущего решения (как в базовом примере П6)
        self.forecast_banner = QLabel()
        self.forecast_banner.setWordWrap(True)
        self.forecast_banner.setStyleSheet(
            "background-color: #e3f2fd; padding: 8px; border-radius: 4px; "
            "border: 1px solid #2196F3; font-size: 10pt;"
        )
        layout.addWidget(self.forecast_banner)

        # Панель управления симуляцией нагрузки
        ctrl_row = QHBoxLayout()
        ctrl_row.addWidget(QLabel("Режим трафика:"))

        self.profile_combo = QComboBox()
        for key, label in TRAFFIC_PROFILES.items():
            self.profile_combo.addItem(label, userData=key)
        self.profile_combo.currentIndexChanged.connect(self._on_profile_selected)
        ctrl_row.addWidget(self.profile_combo)

        step_btn = QPushButton("Обновить шаг (+1 мин)")
        step_btn.setStyleSheet(
            "background-color: #2196F3; color: white; border: none; "
            "border-radius: 4px; padding: 6px 12px;"
        )
        step_btn.clicked.connect(self._on_manual_step)
        ctrl_row.addWidget(step_btn)

        spike_btn = QPushButton("Симулировать скачок нагрузки")
        spike_btn.setStyleSheet(
            "background-color: #FF9800; color: white; border: none; "
            "border-radius: 4px; padding: 6px 12px;"
        )
        spike_btn.clicked.connect(self._on_trigger_spike)
        ctrl_row.addWidget(spike_btn)

        fault_btn = QPushButton("Сбой узла")
        fault_btn.setStyleSheet(
            "background-color: #f44336; color: white; border: none; "
            "border-radius: 4px; padding: 6px 12px;"
        )
        fault_btn.clicked.connect(self._on_inject_fault)
        ctrl_row.addWidget(fault_btn)

        heal_btn = QPushButton("Восстановить узлы")
        heal_btn.setStyleSheet(
            "background-color: #4CAF50; color: white; border: none; "
            "border-radius: 4px; padding: 6px 12px;"
        )
        heal_btn.clicked.connect(self._on_heal)
        ctrl_row.addWidget(heal_btn)

        ctrl_row.addStretch()
        layout.addLayout(ctrl_row)

        # Сводка основных показателей кластера (простой QGroupBox + QGridLayout)
        summary_group = QGroupBox("Текущие показатели кластера")
        grid = QGridLayout(summary_group)
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(6)

        self.lbl_rps = QLabel("0 RPS")
        self.lbl_pred_rps = QLabel("0 RPS")
        self.lbl_cpu = QLabel("0%")
        self.lbl_latency = QLabel("0 мс")
        self.lbl_replicas = QLabel("4")
        self.lbl_decision = QLabel("Штатный режим")

        bold_blue = "font-weight: bold; color: #1976D2; font-size: 10.5pt;"
        for w in (
            self.lbl_rps,
            self.lbl_pred_rps,
            self.lbl_cpu,
            self.lbl_latency,
            self.lbl_replicas,
            self.lbl_decision,
        ):
            w.setStyleSheet(bold_blue)

        grid.addWidget(QLabel("Текущий поток запросов:"), 0, 0)
        grid.addWidget(self.lbl_rps, 0, 1)
        grid.addWidget(QLabel("Прогноз через 15 мин:"), 0, 2)
        grid.addWidget(self.lbl_pred_rps, 0, 3)

        grid.addWidget(QLabel("Средняя загрузка CPU:"), 1, 0)
        grid.addWidget(self.lbl_cpu, 1, 1)
        grid.addWidget(QLabel("Время ответа (P95):"), 1, 2)
        grid.addWidget(self.lbl_latency, 1, 3)

        grid.addWidget(QLabel("Активных веб-серверов:"), 2, 0)
        grid.addWidget(self.lbl_replicas, 2, 1)
        grid.addWidget(QLabel("Решение автоскейлера:"), 2, 2)
        grid.addWidget(self.lbl_decision, 2, 3)

        layout.addWidget(summary_group)

        # Прокручиваемый список карточек серверов (QScrollArea, как в учебном шаблоне П6)
        list_label = QLabel("Список активных веб-серверов в пуле:")
        list_label.setStyleSheet("font-weight: bold; margin-top: 4px;")
        layout.addWidget(list_label)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_widget = QWidget()
        self.nodes_layout = QVBoxLayout(self.scroll_widget)
        self.nodes_layout.setSpacing(6)
        self.scroll_area.setWidget(self.scroll_widget)
        layout.addWidget(self.scroll_area, stretch=1)

    def _on_profile_selected(self) -> None:
        key = self.profile_combo.currentData()
        if key:
            self.engine.workload.set_profile(key)
            self.engine.logger.log(
                "INFO",
                "Workload",
                f"Выбран режим трафика: {TRAFFIC_PROFILES[key]}",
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
        """Обновляет текстовые метки и карточки веб-серверов."""
        if not self.engine.history:
            return
        pt = self.engine.history[-1]
        fc = self.engine.last_forecast
        dec = self.engine.last_decision

        self.lbl_rps.setText(f"{pt.total_rps:.0f} RPS")
        if fc:
            self.lbl_pred_rps.setText(
                f"{fc.predicted_rps:.0f} RPS (ожид. CPU {fc.predicted_cpu:.1f}%)"
            )
        self.lbl_cpu.setText(f"{pt.cpu_avg:.1f}% (RAM {pt.ram_avg:.0f}%)")
        self.lbl_latency.setText(
            f"{pt.latency_p95_ms:.0f} мс (ошибки {pt.error_rate_pct:.2f}%)"
        )
        self.lbl_replicas.setText(
            f"{pt.active_replicas} из {self.engine.config.max_replicas}"
        )
        if dec:
            self.lbl_decision.setText(dec.action)
            horizon_str = (
                " → ".join(f"{v:.0f}" for v in fc.horizon_points[:4])
                if (fc and fc.horizon_points)
                else ""
            )
            self.forecast_banner.setText(
                f"Прогноз потока по шагам: [{horizon_str} RPS]   |   "
                f"Статус управления: {dec.reason}"
            )

        # Перестраиваем список карточек серверов
        while self.nodes_layout.count():
            item = self.nodes_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        for node in self.engine.nodes:
            self.nodes_layout.addWidget(ServerNodeCard(node))
        self.nodes_layout.addStretch()
