"""Главное окно PyQt6 приложения ScaleGuard AI с потоковым таймером и навигацией."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QFrame,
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
    """Главное окно системы мониторинга и проактивного управления нагрузкой веб-серверов."""

    def __init__(self, engine: ClusterEngine | None = None, auto_start_stream: bool = True) -> None:
        super().__init__()
        self.engine = engine or ClusterEngine()
        self.setWindowTitle(
            "ScaleGuard AI — Система мониторинга и управления нагрузкой веб-серверов"
        )
        self.resize(1320, 820)
        self.setStyleSheet(APP_STYLESHEET)

        central = QWidget()
        central.setObjectName("CentralRoot")
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Левая навигационная панель
        self.sidebar = self._build_sidebar()
        root_layout.addWidget(self.sidebar)

        # Стек экранов (3 режима работы системы)
        self.stack = QStackedWidget()
        self.dashboard_screen = DashboardScreen(self.engine, self.sync_all_screens)
        self.policy_screen = ScalingPolicyScreen(self.engine, self.sync_all_screens)
        self.analytics_screen = AnalyticsScreen(self.engine, self.sync_all_screens)

        self.stack.addWidget(self.dashboard_screen)
        self.stack.addWidget(self.policy_screen)
        self.stack.addWidget(self.analytics_screen)
        root_layout.addWidget(self.stack, stretch=1)

        self._build_menubar()
        self._build_statusbar()

        # Потоковый таймер обновления телеметрии
        self.stream_timer = QTimer(self)
        self.stream_timer.timeout.connect(self._on_stream_tick)
        self.stream_running = False
        if auto_start_stream:
            self.toggle_stream(True)

        self.switch_screen(0)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(272)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 18, 14, 16)
        layout.setSpacing(10)

        brand = QLabel("⚡ SCALEGUARD AI")
        brand.setObjectName("BrandBadge")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(brand)

        sub = QLabel(f"Кластер: {self.engine.config.cluster_name}\nПроактивное масштабирование")
        sub.setStyleSheet("color: #94a3b8; font-size: 8.5pt; padding: 2px 4px 8px 4px;")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)

        self.btn_dashboard = QPushButton("◈  Мониторинг и прогноз")
        self.btn_policy = QPushButton("⚙  Политики и масштаб")
        self.btn_analytics = QPushButton("▣  Аналитика и журнал")

        self.nav_buttons = [self.btn_dashboard, self.btn_policy, self.btn_analytics]
        for idx, btn in enumerate(self.nav_buttons):
            btn.setObjectName("NavButton")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked, i=idx: self.switch_screen(i))
            layout.addWidget(btn)

        layout.addSpacing(12)
        self.stream_btn = QPushButton("❚❚ Пауза потока")
        self.stream_btn.setObjectName("SuccessBtn")
        self.stream_btn.clicked.connect(lambda: self.toggle_stream(not self.stream_running))
        layout.addWidget(self.stream_btn)

        layout.addStretch()

        self.sidebar_summary = QLabel()
        self.sidebar_summary.setStyleSheet(
            "background-color: #132038; border: 1px solid #1e293b; border-radius: 8px; "
            "padding: 10px; color: #cbd5e1; font-size: 8.5pt;"
        )
        layout.addWidget(self.sidebar_summary)
        return sidebar

    def _build_menubar(self) -> None:
        menubar = self.menuBar()
        file_menu = menubar.addMenu("Файл")

        step_act = QAction("Выполнить такт симуляции", self)
        step_act.setShortcut("Space")
        step_act.triggered.connect(self._on_stream_tick)
        file_menu.addAction(step_act)

        exit_act = QAction("Выход", self)
        exit_act.setShortcut("Ctrl+Q")
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

        view_menu = menubar.addMenu("Экран")
        for idx, title in enumerate(
            ("Мониторинг и прогноз", "Политики масштабирования", "Аналитика и журнал")
        ):
            act = QAction(title, self)
            act.triggered.connect(lambda _c, i=idx: self.switch_screen(i))
            view_menu.addAction(act)

    def _build_statusbar(self) -> None:
        bar = QStatusBar()
        self.setStatusBar(bar)

    def toggle_stream(self, enabled: bool) -> None:
        self.stream_running = enabled
        if enabled:
            self.stream_timer.start(self.engine.config.tick_interval_ms)
            self.stream_btn.setText("❚❚ Пауза потока телеметрии")
        else:
            self.stream_timer.stop()
            self.stream_btn.setText("▶ Запустить поток телеметрии")
        self._update_status_text()

    def _on_stream_tick(self) -> None:
        self.engine.step()
        self.sync_all_screens()

    def switch_screen(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if index == 1:
            self.policy_screen.sync_from_config()
        self.sync_all_screens()

    def sync_all_screens(self) -> None:
        self.dashboard_screen.refresh_view()
        self.analytics_screen.refresh_view()
        self._update_sidebar_summary()
        self._update_status_text()

    def _update_sidebar_summary(self) -> None:
        if not self.engine.history:
            return
        pt = self.engine.history[-1]
        m = self.engine.summary_metrics()
        self.sidebar_summary.setText(
            f"<b>Состояние S(t)</b><br>"
            f"Такт: {pt.tick} ({pt.timestamp})<br>"
            f"Реплик: <b>{pt.active_replicas}</b> | Режим: <b>{pt.regime}</b><br>"
            f"SLA: <b>{m.get('sla_compliance_pct', 100):.1f}%</b> | "
            f"MAPE: <b>{m.get('mape_pct', 6.2):.1f}%</b>"
        )

    def _update_status_text(self) -> None:
        stream_state = "LIVE-поток активен" if self.stream_running else "Поток на паузе"
        pt = self.engine.history[-1] if self.engine.history else None
        extra = (
            f" | RPS: {pt.total_rps:.0f} → Прогноз: {pt.forecast_rps:.0f} | "
            f"CPU: {pt.cpu_avg:.1f}% | Реплик: {pt.active_replicas}"
            if pt
            else ""
        )
        self.statusBar().showMessage(f"ScaleGuard AI • {stream_state}{extra}")
