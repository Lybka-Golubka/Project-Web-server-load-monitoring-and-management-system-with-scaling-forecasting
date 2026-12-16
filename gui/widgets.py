"""Базовые виджеты карточки веб-сервера на стандартных компонентах PyQt6."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
)

from data.models import ServerNode


class ServerNodeCard(QFrame):
    """Простая карточка состояния одного веб-сервера (QFrame + QLabel + QProgressBar)."""

    def __init__(self, node: ServerNode) -> None:
        super().__init__()
        self.setMinimumHeight(92)
        self.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Plain)
        self.setStyleSheet(
            """
            ServerNodeCard {
                background-color: white;
                border: 1px solid #dcdcdc;
                border-radius: 6px;
                margin: 2px;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(5)

        # Верхняя строка: имя узла, зона и статус
        top_row = QHBoxLayout()
        title_lbl = QLabel(f"Сервер: {node.node_id} ({node.zone})")
        title_lbl.setStyleSheet("font-size: 11pt; font-weight: bold;")

        status_text = "Работает" if node.status == "ACTIVE" else "Перегружен / Сбой"
        status_color = "#2e7d32" if node.status == "ACTIVE" else "#c62828"
        status_lbl = QLabel(f"Статус: {status_text}")
        status_lbl.setStyleSheet(f"color: {status_color}; font-weight: bold;")

        top_row.addWidget(title_lbl)
        top_row.addStretch()
        top_row.addWidget(status_lbl)
        layout.addLayout(top_row)

        # Полоса загрузки CPU
        cpu_row = QHBoxLayout()
        cpu_row.addWidget(QLabel("Загрузка CPU:"))
        cpu_bar = QProgressBar()
        cpu_bar.setRange(0, 100)
        cpu_bar.setValue(int(round(node.cpu_percent)))
        cpu_bar.setFormat(f"{node.cpu_percent:.1f}%")
        cpu_row.addWidget(cpu_bar)
        layout.addLayout(cpu_row)

        # Нижняя строка показателей
        info_lbl = QLabel(
            f"Память RAM: {node.ram_percent:.1f}%   |   "
            f"Запросов: {node.rps:.0f} RPS   |   "
            f"Отклик: {node.latency_ms:.0f} мс   |   "
            f"Ошибки: {node.error_rate:.2f}%"
        )
        info_lbl.setStyleSheet("color: #555555; font-size: 9.5pt;")
        layout.addWidget(info_lbl)
