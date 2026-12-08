"""Кастомные графические виджеты PyQt6: график нагрузки с прогнозом и карточки метрик."""

from __future__ import annotations

from typing import Sequence

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget

from data.models import ServerNode, TelemetryPoint


class MetricCard(QFrame):
    """Компактная KPI-карточка для верхней панели дашборда и аналитики."""

    def __init__(self, title: str, initial_value: str, accent_hex: str = "#3b82f6") -> None:
        super().__init__()
        self.setObjectName("Card")
        self._accent = accent_hex
        self.setMinimumHeight(86)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("color: #94a3b8; font-size: 9pt; font-weight: 600;")

        self.value_lbl = QLabel(initial_value)
        self.value_lbl.setStyleSheet(
            f"color: {accent_hex}; font-size: 16pt; font-weight: bold;"
        )

        self.sub_lbl = QLabel("")
        self.sub_lbl.setStyleSheet("color: #64748b; font-size: 8.5pt;")

        layout.addWidget(self.title_lbl)
        layout.addWidget(self.value_lbl)
        layout.addWidget(self.sub_lbl)

    def update_metric(self, value: str, subtitle: str = "", accent_hex: str | None = None) -> None:
        self.value_lbl.setText(value)
        self.sub_lbl.setText(subtitle)
        if accent_hex:
            self.value_lbl.setStyleSheet(
                f"color: {accent_hex}; font-size: 16pt; font-weight: bold;"
            )


class ServerNodeCard(QFrame):
    """Карточка состояния отдельного экземпляра (реплики) веб-сервера."""

    def __init__(self, node: ServerNode) -> None:
        super().__init__()
        self.setObjectName("NodeCard")
        self.setFixedHeight(104)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 8)
        root.setSpacing(5)

        top = QHBoxLayout()
        name_lbl = QLabel(f"● {node.node_id}")
        name_lbl.setStyleSheet("font-weight: bold; color: #f8fafc; font-size: 10pt;")
        zone_lbl = QLabel(node.zone)
        zone_lbl.setStyleSheet("color: #94a3b8; font-size: 8.5pt;")

        status_color = "#10b981" if node.status == "ACTIVE" else "#ef4444"
        badge = QLabel(node.status)
        badge.setStyleSheet(
            f"background-color: {status_color}; color: #ffffff; font-size: 8pt; "
            "font-weight: bold; padding: 2px 7px; border-radius: 4px;"
        )
        top.addWidget(name_lbl)
        top.addWidget(zone_lbl)
        top.addStretch()
        top.addWidget(badge)
        root.addLayout(top)

        cpu_bar = QProgressBar()
        cpu_bar.setRange(0, 100)
        cpu_bar.setValue(int(round(node.cpu_percent)))
        cpu_bar.setFormat(f"CPU: {node.cpu_percent:.1f}%  |  RAM: {node.ram_percent:.0f}%")
        chunk_color = "#ef4444" if node.cpu_percent >= 80 else (
            "#f59e0b" if node.cpu_percent >= 68 else "#3b82f6"
        )
        cpu_bar.setStyleSheet(f"QProgressBar::chunk {{ background-color: {chunk_color}; }}")
        root.addWidget(cpu_bar)

        meta = QLabel(
            f"⚡ {node.rps:.0f} RPS   •   P95: {node.latency_ms:.0f} мс   •   "
            f"▲ Err: {node.error_rate:.2f}%"
        )
        meta.setStyleSheet("color: #cbd5e1; font-size: 8.5pt;")
        root.addWidget(meta)


class ForecastChartWidget(QWidget):
    """Отрисовка временного ряда RPS, доверительного коридора и горизонта прогноза."""

    def __init__(self, title: str = "Динамика входящего трафика RPS и упреждающий прогноз") -> None:
        super().__init__()
        self.title = title
        self.setMinimumHeight(255)
        self._history: list[TelemetryPoint] = []
        self._horizon_rps: list[float] = []
        self._capacity_rps: float = 1400.0

    def set_series(
        self,
        history: Sequence[TelemetryPoint],
        horizon_rps: Sequence[float],
        capacity_rps: float,
    ) -> None:
        self._history = list(history[-40:])
        self._horizon_rps = list(horizon_rps)
        self._capacity_rps = capacity_rps
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()
        painter.fillRect(rect, QColor("#0f172a"))
        border_pen = QPen(QColor("#1e293b"), 1)
        painter.setPen(border_pen)
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 10, 10)

        # Заголовок и легенда
        painter.setPen(QColor("#f1f5f9"))
        title_font = QFont("DejaVu Sans", 10, QFont.Weight.Bold)
        painter.setFont(title_font)
        painter.drawText(16, 24, self.title)

        legend_font = QFont("DejaVu Sans", 8)
        painter.setFont(legend_font)
        legend_x = max(16, rect.width() - 455)
        painter.setPen(QColor("#38bdf8"))
        painter.drawText(legend_x, 24, "━ Факт RPS")
        painter.setPen(QColor("#a855f7"))
        painter.drawText(legend_x + 105, 24, "┅ Прогноз ML (H)")
        painter.setPen(QColor("#22c55e"))
        painter.drawText(legend_x + 245, 24, "┄ Ёмкость кластера")

        plot = QRectF(56, 38, max(80, rect.width() - 74), max(80, rect.height() - 64))
        painter.fillRect(plot, QColor("#0b1324"))

        if len(self._history) < 2:
            painter.setPen(QColor("#64748b"))
            painter.drawText(plot, Qt.AlignmentFlag.AlignCenter, "Ожидание телеметрии...")
            return

        actual_vals = [p.total_rps for p in self._history]
        fc_vals = [p.forecast_rps for p in self._history]
        all_vals = actual_vals + fc_vals + self._horizon_rps + [self._capacity_rps]
        y_min = max(0.0, min(all_vals) * 0.82)
        y_max = max(all_vals) * 1.14
        if y_max - y_min < 50.0:
            y_max = y_min + 100.0

        total_slots = len(self._history) + len(self._horizon_rps) - 1

        def map_pt(idx: int, val: float) -> QPointF:
            x = plot.left() + (idx / max(1, total_slots)) * plot.width()
            norm = (val - y_min) / (y_max - y_min)
            y = plot.bottom() - max(0.0, min(1.0, norm)) * plot.height()
            return QPointF(x, y)

        # Горизонтальная сетка
        grid_pen = QPen(QColor("#1e293b"), 1, Qt.PenStyle.DotLine)
        label_font = QFont("DejaVu Sans", 8)
        painter.setFont(label_font)
        for step_i in range(5):
            val = y_min + (y_max - y_min) * step_i / 4.0
            y = map_pt(0, val).y()
            painter.setPen(grid_pen)
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            painter.setPen(QColor("#94a3b8"))
            painter.drawText(QRectF(4, y - 8, 48, 16), Qt.AlignmentFlag.AlignRight, f"{val:.0f}")

        # Зона горизонта упреждающего прогноза справа
        split_x = map_pt(len(self._history) - 1, y_min).x()
        horizon_rect = QRectF(split_x, plot.top(), plot.right() - split_x, plot.height())
        painter.fillRect(horizon_rect, QColor(168, 85, 247, 22))
        painter.setPen(QPen(QColor("#64748b"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(split_x, plot.top()), QPointF(split_x, plot.bottom()))

        # Доверительный коридор 90% для исторических прогнозных точек
        upper_pts = [map_pt(i, p.forecast_upper_rps) for i, p in enumerate(self._history)]
        lower_pts = [map_pt(i, p.forecast_lower_rps) for i, p in enumerate(self._history)]
        band_poly = QPolygonF(upper_pts + list(reversed(lower_pts)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(168, 85, 247, 38)))
        painter.drawPolygon(band_poly)

        # Линия текущей ёмкости кластера
        cap_y = map_pt(0, self._capacity_rps).y()
        cap_pen = QPen(QColor("#22c55e"), 1.6, Qt.PenStyle.DashLine)
        painter.setPen(cap_pen)
        painter.drawLine(QPointF(plot.left(), cap_y), QPointF(plot.right(), cap_y))

        # Заливка и линия фактического трафика RPS
        actual_path = QPainterPath()
        first_pt = map_pt(0, actual_vals[0])
        actual_path.moveTo(first_pt)
        for i, val in enumerate(actual_vals[1:], start=1):
            actual_path.lineTo(map_pt(i, val))

        fill_path = QPainterPath(actual_path)
        fill_path.lineTo(QPointF(split_x, plot.bottom()))
        fill_path.lineTo(QPointF(plot.left(), plot.bottom()))
        fill_path.closeSubpath()

        grad = QLinearGradient(0, plot.top(), 0, plot.bottom())
        grad.setColorAt(0.0, QColor(56, 189, 248, 80))
        grad.setColorAt(1.0, QColor(56, 189, 248, 5))
        painter.fillPath(fill_path, QBrush(grad))

        painter.setPen(QPen(QColor("#38bdf8"), 2.3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(actual_path)

        # Линия прогноза в будущее (горизонт H)
        if self._horizon_rps:
            fc_path = QPainterPath()
            fc_path.moveTo(map_pt(len(self._history) - 1, actual_vals[-1]))
            base_idx = len(self._history) - 1
            for h_idx, h_val in enumerate(self._horizon_rps, start=1):
                fc_path.lineTo(map_pt(base_idx + h_idx, h_val))
            painter.setPen(QPen(QColor("#c084fc"), 2.4, Qt.PenStyle.DashLine))
            painter.drawPath(fc_path)

            # Точки на горизонте прогноза
            painter.setBrush(QBrush(QColor("#e879f9")))
            painter.setPen(Qt.PenStyle.NoPen)
            for h_idx, h_val in enumerate(self._horizon_rps, start=1):
                pt = map_pt(base_idx + h_idx, h_val)
                painter.drawEllipse(pt, 3.2, 3.2)

        # Временные метки по оси X
        painter.setPen(QColor("#94a3b8"))
        n_hist = len(self._history)
        for idx in (0, n_hist // 2, n_hist - 1):
            pt_x = map_pt(idx, y_min).x()
            painter.drawText(
                QRectF(pt_x - 28, plot.bottom() + 4, 56, 16),
                Qt.AlignmentFlag.AlignCenter,
                self._history[idx].timestamp,
            )
        painter.setPen(QColor("#c084fc"))
        painter.drawText(
            QRectF(plot.right() - 62, plot.bottom() + 4, 60, 16),
            Qt.AlignmentFlag.AlignRight,
            "+15 мин",
        )
