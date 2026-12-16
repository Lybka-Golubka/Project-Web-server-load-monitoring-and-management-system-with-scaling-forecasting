"""Главное окно прототипа ScaleGuard AI на базовых виджетах PyQt6."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from core.cluster_simulator import ClusterEngine
from gui.analytics_screen import AnalyticsScreen
from gui.dashboard_screen import DashboardScreen
from gui.policy_screen import ScalingPolicyScreen
from gui.styles import APP_STYLESHEET


class MainWindow(QMainWindow):
    """Главное окно приложения с панелью навигации и тремя экранами."""

    def __init__(self, engine: ClusterEngine | None = None, auto_start_stream: bool = True) -> None:
        super().__init__()
        self.engine = engine or ClusterEngine()
        self.setWindowTitle("ScaleGuard AI - Прототип")
        self.setGeometry(100, 100, 1150, 720)
        self.setStyleSheet(APP_STYLESHEET)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # Навигационная панель слева (точно в стиле учебного прототипа)
        self.nav_widget = QWidget()
        self.nav_widget.setFixedWidth(210)
        self.nav_layout = QVBoxLayout(self.nav_widget)
        self._create_navigation()
        main_layout.addWidget(self.nav_widget)

        # Центральная область со стеком экранов
        self.stack = QStackedWidget()
        self.dashboard_screen = DashboardScreen(self.engine, self.sync_all_screens)
        self.policy_screen = ScalingPolicyScreen(self.engine, self.sync_all_screens)
        self.analytics_screen = AnalyticsScreen(self.engine, self.sync_all_screens)

        self.stack.addWidget(self.dashboard_screen)
        self.stack.addWidget(self.policy_screen)
        self.stack.addWidget(self.analytics_screen)
        main_layout.addWidget(self.stack, stretch=4)

        self._create_menu()
        self._create_statusbar()

        # Таймер автообновления потока метрик
        self.stream_timer = QTimer(self)
        self.stream_timer.timeout.connect(self._on_stream_tick)
        self.stream_running = False
        if auto_start_stream:
            self.toggle_stream(True)

        self.switch_screen(0)

    def _create_navigation(self) -> None:
        nav_label = QLabel("Навигация")
        nav_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav_label.setStyleSheet("font-weight: bold; font-size: 13pt; margin: 8px;")
        self.nav_layout.addWidget(nav_label)

        self.btn_dashboard = QPushButton("Мониторинг")
        self.btn_policy = QPushButton("Настройки масштаба")
        self.btn_analytics = QPushButton("Админ-панель")

        self.nav_buttons = [self.btn_dashboard, self.btn_policy, self.btn_analytics]
        for idx, btn in enumerate(self.nav_buttons):
            btn.setFixedHeight(38)
            btn.clicked.connect(lambda _checked, i=idx: self.switch_screen(i))
            self.nav_layout.addWidget(btn)

        self.nav_layout.addSpacing(12)
        self.stream_btn = QPushButton("Пауза автообновления")
        self.stream_btn.setFixedHeight(34)
        self.stream_btn.clicked.connect(lambda: self.toggle_stream(not self.stream_running))
        self.nav_layout.addWidget(self.stream_btn)

        self.nav_layout.addStretch()

    def _style_nav_buttons(self, active_index: int) -> None:
        for i, btn in enumerate(self.nav_buttons):
            if i == active_index:
                btn.setStyleSheet(
                    "QPushButton { text-align: left; padding: 8px 10px; "
                    "border: 1px solid #2196F3; background-color: #e3f2fd; "
                    "border-radius: 5px; font-weight: bold; }"
                )
            else:
                btn.setStyleSheet(
                    "QPushButton { text-align: left; padding: 8px 10px; "
                    "border: none; background-color: #f0f0f0; border-radius: 5px; } "
                    "QPushButton:hover { background-color: #e0e0e0; }"
                )

    def _create_menu(self) -> None:
        menubar = self.menuBar()

        file_menu = menubar.addMenu("Файл")
        step_action = QAction("Следующий шаг", self)
        step_action.setShortcut("Space")
        step_action.triggered.connect(self._on_stream_tick)
        file_menu.addAction(step_action)

        exit_action = QAction("Выход", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        view_menu = menubar.addMenu("Вид")
        for idx, name in enumerate(("Мониторинг", "Настройки масштаба", "Админ-панель")):
            act = QAction(name, self)
            act.triggered.connect(lambda _c, i=idx: self.switch_screen(i))
            view_menu.addAction(act)

    def _create_statusbar(self) -> None:
        statusbar = QStatusBar()
        statusbar.showMessage("Готов к работе | ScaleGuard AI Prototype")
        self.setStatusBar(statusbar)

    def toggle_stream(self, enabled: bool) -> None:
        self.stream_running = enabled
        if enabled:
            self.stream_timer.start(self.engine.config.tick_interval_ms)
            self.stream_btn.setText("Пауза автообновления")
        else:
            self.stream_timer.stop()
            self.stream_btn.setText("Включить автообновление")
        self._update_status_text()

    def _on_stream_tick(self) -> None:
        self.engine.step()
        self.sync_all_screens()

    def switch_screen(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self._style_nav_buttons(index)
        if index == 1:
            self.policy_screen.sync_from_config()
        self.sync_all_screens()

    def sync_all_screens(self) -> None:
        self.dashboard_screen.refresh_view()
        self.analytics_screen.refresh_view()
        self._update_status_text()

    def _update_status_text(self) -> None:
        names = ("Мониторинг серверов", "Настройки масштабирования", "Административная панель")
        cur_name = names[self.stack.currentIndex()]
        pt = self.engine.history[-1] if self.engine.history else None
        extra = (
            f" | RPS: {pt.total_rps:.0f} (прогноз {pt.forecast_rps:.0f}) | "
            f"Серверов: {pt.active_replicas}"
            if pt
            else ""
        )
        self.statusBar().showMessage(f"{cur_name}{extra} | ScaleGuard AI Prototype")
