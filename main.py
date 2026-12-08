"""Точка входа приложения ScaleGuard AI.

Система мониторинга и управления нагрузкой веб-серверов с прогнозированием масштабирования.
Запуск: python main.py
"""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from core.cluster_simulator import ClusterEngine
from gui.main_window import MainWindow
from utils.config import ScalingConfig


def main() -> int:
    """Инициализирует конфигурацию, ядро симуляции кластера и главное окно PyQt6."""
    app = QApplication(sys.argv)
    app.setApplicationName("ScaleGuard AI")
    config = ScalingConfig.load()
    engine = ClusterEngine(config=config)
    window = MainWindow(engine=engine, auto_start_stream=True)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
