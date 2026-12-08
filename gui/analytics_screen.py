"""Экран 3: Аналитика качества прогнозирования (MAPE/RMSE), соблюдения SLA и журнал событий."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.cluster_simulator import ClusterEngine
from gui.widgets import MetricCard


class AnalyticsScreen(QWidget):
    """Административно-аналитическая панель наблюдения метрик качества и аудита событий."""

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

        header = QLabel("◈ Аналитика точности прогноза, SLA и журнал масштабирования")
        header.setObjectName("ScreenHeader")
        layout.addWidget(header)

        # Быстрые административные действия
        action_row = QHBoxLayout()
        retrain_btn = QPushButton("↻ Перекалибровать модель прогноза")
        retrain_btn.setObjectName("WarnBtn")
        retrain_btn.clicked.connect(self._on_retrain)

        batch_btn = QPushButton("▶▶ Прогнать серию (10 тактов)")
        batch_btn.setObjectName("PrimaryBtn")
        batch_btn.clicked.connect(self._on_run_batch)

        clear_log_btn = QPushButton("✕ Очистить журнал событий")
        clear_log_btn.setObjectName("DangerBtn")
        clear_log_btn.clicked.connect(self._on_clear_logs)

        action_row.addWidget(retrain_btn)
        action_row.addWidget(batch_btn)
        action_row.addWidget(clear_log_btn)
        action_row.addStretch()
        layout.addLayout(action_row)

        # Карточки метрик качества системного анализа (П1, П2, П5)
        cards_row = QHBoxLayout()
        cards_row.setSpacing(10)
        self.sla_card = MetricCard("Соблюдение SLA (P95 ≤ порога)", "99.5%", "#10b981")
        self.mape_card = MetricCard("Ошибка прогноза MAPE", "6.2%", "#c084fc")
        self.rmse_card = MetricCard("СКО прогноза RMSE", "38.5 RPS", "#38bdf8")
        self.conf_card = MetricCard("Доверие модели (Confidence)", "93.8%", "#3b82f6")
        self.scale_cnt_card = MetricCard("Операции масштабирования", "0", "#f59e0b")

        for c in (
            self.sla_card,
            self.mape_card,
            self.rmse_card,
            self.conf_card,
            self.scale_cnt_card,
        ):
            cards_row.addWidget(c)
        layout.addLayout(cards_row)

        # Таблица журнала событий контура обратной связи
        events_box = QGroupBox("▣ Журнал решений контроллера, детектора аномалий и операторов SRE")
        ev_layout = QVBoxLayout(events_box)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["Время", "Уровень", "Модуль-источник", "Описание события и реакции системы"]
        )
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)

        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)

        ev_layout.addWidget(self.table)
        layout.addWidget(events_box, stretch=1)

    def _on_retrain(self) -> None:
        self.engine.retrain_forecaster()
        self.on_state_changed()

    def _on_run_batch(self) -> None:
        for _ in range(10):
            self.engine.step()
        self.on_state_changed()

    def _on_clear_logs(self) -> None:
        self.engine.logger.clear()
        self.engine.logger.log("INFO", "AnalyticsScreen", "Журнал событий очищен оператором")
        self.refresh_view()

    def refresh_view(self) -> None:
        m = self.engine.summary_metrics()
        if m:
            sla = float(m["sla_compliance_pct"])
            self.sla_card.update_metric(
                f"{sla:.1f}%",
                f"Средн. P95: {m['avg_latency_ms']} мс",
                "#10b981" if sla >= 95.0 else "#ef4444",
            )
            self.mape_card.update_metric(
                f"{m['mape_pct']:.2f}%",
                "Целевой норматив НФ ≤ 10%",
                "#c084fc",
            )
            self.rmse_card.update_metric(
                f"{m['rmse_rps']:.1f} RPS",
                f"Средн. CPU: {m['avg_cpu_pct']}%",
                "#38bdf8",
            )
            self.conf_card.update_metric(
                f"{m['confidence_pct']:.1f}%",
                "Горизонт H = 15 мин",
                "#3b82f6",
            )
            self.scale_cnt_card.update_metric(
                str(m["scale_events"]),
                f"Текущие затраты: ${m['hourly_cost_usd']:.2f}/ч",
                "#f59e0b",
            )

        events = list(reversed(self.engine.logger.events))
        self.table.setRowCount(len(events))
        level_colors = {
            "INFO": "#93c5fd",
            "SCALE": "#34d399",
            "WARN": "#fbbf24",
            "ALERT": "#f87171",
        }
        for row_idx, ev in enumerate(events):
            items = [
                QTableWidgetItem(ev.timestamp),
                QTableWidgetItem(ev.level),
                QTableWidgetItem(ev.source),
                QTableWidgetItem(ev.message),
            ]
            color = QColor(level_colors.get(ev.level, "#e2e8f0"))
            items[1].setForeground(color)
            for col_idx, item in enumerate(items):
                self.table.setItem(row_idx, col_idx, item)
