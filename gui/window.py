from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (QApplication, QComboBox, QFormLayout, QHBoxLayout,
                             QLabel, QMainWindow, QPushButton, QSpinBox,
                             QStackedWidget, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)
from core.monitor import Monitor


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.model = Monitor()
        self.setWindowTitle('Нагрузка веб-серверов — учебный прототип')
        self.resize(950, 650)
        self.setStyleSheet('QWidget { font-size: 14px; } QPushButton { padding: 9px; } QLabel#title { font-size: 22px; font-weight: bold; }')
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        title = QLabel('Мониторинг и прогнозирование нагрузки')
        title.setObjectName('title')
        layout.addWidget(title)
        layout.addWidget(QLabel('Демонстрация: данные и масштабирование моделируются, реальные серверы не изменяются.'))
        nav = QHBoxLayout()
        self.pages = QStackedWidget()
        for i, name in enumerate(('Мониторинг', 'Прогноз', 'Настройки')):
            button = QPushButton(name)
            button.clicked.connect(lambda checked, index=i: self.pages.setCurrentIndex(index))
            nav.addWidget(button)
        layout.addLayout(nav)
        layout.addWidget(self.pages)
        self.build_dashboard()
        self.build_forecast()
        self.build_settings()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.timer.start(2000)
        for _ in range(5):
            self.model.step()
        self.refresh()

    def build_dashboard(self):
        page = QWidget(); box = QVBoxLayout(page)
        self.current = QLabel(); box.addWidget(self.current)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(['Шаг', 'Запросы/мин', 'CPU, %', 'Задержка, мс', 'Реплики'])
        self.table.horizontalHeader().setStretchLastSection(True)
        box.addWidget(self.table)
        controls = QHBoxLayout()
        for text, action in [('Следующий шаг', self.advance), ('Пауза / продолжить', self.toggle)]:
            button = QPushButton(text); button.clicked.connect(action); controls.addWidget(button)
        box.addLayout(controls); self.pages.addWidget(page)

    def build_forecast(self):
        page = QWidget(); box = QVBoxLayout(page)
        self.prediction = QLabel(); self.prediction.setWordWrap(True); box.addWidget(self.prediction)
        button = QPushButton('Применить рекомендацию в модели')
        button.clicked.connect(self.apply); box.addWidget(button)
        box.addWidget(QLabel('Метод: линейный тренд последних пяти измерений, горизонт — три шага.\nОценка не является гарантией и не управляет инфраструктурой.'))
        box.addStretch(); self.pages.addWidget(page)

    def build_settings(self):
        page = QWidget(); box = QFormLayout(page)
        self.threshold = QSpinBox(); self.threshold.setRange(20, 95); self.threshold.setValue(70); self.threshold.setSuffix(' %')
        self.threshold.valueChanged.connect(self.change_threshold)
        self.load = QComboBox(); self.load.addItems(['Обычная', 'Высокая', 'Низкая'])
        self.replicas = QSpinBox(); self.replicas.setRange(1, 10); self.replicas.setValue(2)
        self.replicas.valueChanged.connect(self.change_replicas)
        box.addRow('Целевой CPU', self.threshold); box.addRow('Профиль нагрузки', self.load); box.addRow('Реплики в модели', self.replicas)
        box.addRow(QLabel('Настройки действуют только в текущем сеансе.'))
        self.pages.addWidget(page)

    def change_threshold(self, value):
        self.model.threshold = value; self.refresh()

    def change_replicas(self, value):
        self.model.replicas = value; self.refresh()

    def advance(self):
        profile = self.load.currentIndex()
        self.model.step(None if profile == 0 else (350 if profile == 1 else 60))
        self.refresh()

    def toggle(self):
        if self.timer.isActive(): self.timer.stop()
        else: self.timer.start(2000)

    def apply(self):
        self.replicas.setValue(self.model.apply_recommendation()); self.refresh()

    def refresh(self):
        if not self.model.samples: return
        s = self.model.samples[-1]
        self.current.setText(f'Последний замер: {s.requests} запросов/мин  |  CPU {s.cpu}%  |  {s.latency} мс  |  реплик {s.replicas}')
        rows = self.model.samples[-20:][::-1]; self.table.setRowCount(len(rows))
        for i, sample in enumerate(rows):
            for j, value in enumerate((sample.minute, sample.requests, sample.cpu, sample.latency, sample.replicas)):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))
        pred, desired = self.model.forecast()
        self.prediction.setText(f'Ожидаемая нагрузка через 3 шага: {pred} запросов/мин\nРекомендуемое число реплик: {desired}\nТекущее число реплик в модели: {self.model.replicas}\nЦелевой CPU: {self.model.threshold}%')
