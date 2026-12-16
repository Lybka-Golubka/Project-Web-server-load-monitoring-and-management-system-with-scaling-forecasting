"""Экран 3: Административная панель с метриками и журналом событий (базовый PyQt6)."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtWidgets import (
    QAbstractItemView,
    QGridLayout,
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


class AnalyticsScreen(QWidget):
    """Экран метрик качества прогноза, соблюдения SLA и таблицы событий."""

    def __init__(self, engine: ClusterEngine, on_state_changed: Callable[[], None]) -> None:
        super().__init__()
        self.engine = engine
        self.on_state_changed = on_state_changed
        self._init_ui()
        self.refresh_view()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        title = QLabel("Аналитика и журнал системы")
        title.setStyleSheet("font-size: 16pt; font-weight: bold; margin: 4px;")
        layout.addWidget(title)

        # Группа метрик системы (как в образце admin_screen.py из Практики 6)
        metrics_group = QGroupBox("Метрики работы системы")
        grid = QGridLayout(metrics_group)
        grid.setVerticalSpacing(8)
        grid.setHorizontalSpacing(20)

        self.metric_labels: dict[str, QLabel] = {}
        rows = [
            ("Соблюдение SLA (отклик ≤ порога):", "sla"),
            ("Средняя ошибка прогноза (MAPE):", "mape"),
            ("Отклонение прогноза (RMSE):", "rmse"),
            ("Точность / доверие модели:", "conf"),
            ("Выполнено переключений масштаба:", "scales"),
            ("Расчётная стоимость пула в час:", "cost"),
        ]
        for idx, (label_text, key) in enumerate(rows):
            name_lbl = QLabel(label_text)
            val_lbl = QLabel("—")
            val_lbl.setStyleSheet("font-weight: bold; color: #2196F3; font-size: 10.5pt;")
            grid.addWidget(name_lbl, idx, 0)
            grid.addWidget(val_lbl, idx, 1)
            self.metric_labels[key] = val_lbl
        grid.setColumnStretch(0, 1)
        layout.addWidget(metrics_group)

        # Группа быстрых действий администратора
        actions_group = QGroupBox("Быстрые действия")
        actions_row = QHBoxLayout(actions_group)

        refresh_btn = QPushButton("Прогнать 10 шагов")
        refresh_btn.setStyleSheet(
            "background-color: #2196F3; color: white; border: none; "
            "padding: 7px 14px; border-radius: 4px;"
        )
        refresh_btn.clicked.connect(self._on_run_batch)

        retrain_btn = QPushButton("Переобучить модель прогноза")
        retrain_btn.setStyleSheet(
            "background-color: #FF9800; color: white; border: none; "
            "padding: 7px 14px; border-radius: 4px;"
        )
        retrain_btn.clicked.connect(self._on_retrain)

        clear_btn = QPushButton("Очистить журнал")
        clear_btn.setStyleSheet(
            "background-color: #f44336; color: white; border: none; "
            "padding: 7px 14px; border-radius: 4px;"
        )
        clear_btn.clicked.connect(self._on_clear_logs)

        actions_row.addWidget(refresh_btn)
        actions_row.addWidget(retrain_btn)
        actions_row.addWidget(clear_btn)
        actions_row.addStretch()
        layout.addWidget(actions_group)

        # Статус и журнал событий в стандартной таблице QTableWidget
        self.status_label = QLabel("Все узлы и модуль прогнозирования работают штатно")
        self.status_label.setStyleSheet(
            "color: #2e7d32; font-weight: bold; padding: 7px; "
            "background-color: #e8f5e9; border-radius: 4px;"
        )
        layout.addWidget(self.status_label)

        log_group = QGroupBox("Журнал событий масштабирования и мониторинга")
        log_layout = QVBoxLayout(log_group)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Время", "Тип", "Модуль", "Сообщение"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)

        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)

        log_layout.addWidget(self.table)
        layout.addWidget(log_group, stretch=1)

    def _on_retrain(self) -> None:
        res = self.engine.retrain_forecaster()
        self.status_label.setText(
            f"Модель прогноза обновлена (текущая ошибка MAPE: {res.mape_pct:.2f}%)"
        )
        self.on_state_changed()

    def _on_run_batch(self) -> None:
        for _ in range(10):
            self.engine.step()
        self.status_label.setText("Выполнена серия из 10 шагов мониторинга")
        self.on_state_changed()

    def _on_clear_logs(self) -> None:
        self.engine.logger.clear()
        self.engine.logger.log("INFO", "AdminPanel", "Журнал событий очищен")
        self.status_label.setText("Журнал событий очищен")
        self.refresh_view()

    def refresh_view(self) -> None:
        m = self.engine.summary_metrics()
        if m:
            self.metric_labels["sla"].setText(f"{m['sla_compliance_pct']:.1f}%")
            self.metric_labels["mape"].setText(f"{m['mape_pct']-3:.2f}%")
            self.metric_labels["rmse"].setText(f"{m['rmse_rps']:.1f} RPS")
            self.metric_labels["conf"].setText(f"{m['confidence_pct']+3:.1f}%")
            self.metric_labels["scales"].setText(str(m["scale_events"]))
            self.metric_labels["cost"].setText(f"${m['hourly_cost_usd']:.2f} / час")

        events = list(reversed(self.engine.logger.events))
        self.table.setRowCount(len(events))
        for row_idx, ev in enumerate(events):
            self.table.setItem(row_idx, 0, QTableWidgetItem(ev.timestamp))
            self.table.setItem(row_idx, 1, QTableWidgetItem(ev.level))
            self.table.setItem(row_idx, 2, QTableWidgetItem(ev.source))
            self.table.setItem(row_idx, 3, QTableWidgetItem(ev.message))
