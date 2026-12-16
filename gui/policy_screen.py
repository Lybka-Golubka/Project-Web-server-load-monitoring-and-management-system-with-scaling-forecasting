"""Экран 2: Настройки масштабирования и прогнозирования (базовые виджеты PyQt6)."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.cluster_simulator import ClusterEngine


class ScalingPolicyScreen(QWidget):
    """Простой экран настройки порогов масштабирования и параметров модели."""

    def __init__(self, engine: ClusterEngine, on_state_changed: Callable[[], None]) -> None:
        super().__init__()
        self.engine = engine
        self.on_state_changed = on_state_changed
        self._init_ui()
        self.sync_from_config()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        title = QLabel("Настройки масштабирования")
        title.setStyleSheet("font-size: 16pt; font-weight: bold; margin: 4px;")
        layout.addWidget(title)

        desc = QLabel(
            "Задайте пороговые значения загрузки CPU, лимиты серверов и вес прогноза:"
        )
        desc.setStyleSheet("color: #555555; margin-left: 4px;")
        layout.addWidget(desc)

        # Группа 1: Пороги и количество серверов
        limits_group = QGroupBox("Пороги нагрузки и границы пула серверов")
        form = QFormLayout(limits_group)
        form.setSpacing(10)

        self.target_cpu_spin = QDoubleSpinBox()
        self.target_cpu_spin.setRange(35.0, 90.0)
        self.target_cpu_spin.setSuffix(" %")
        form.addRow("Целевая загрузка CPU:", self.target_cpu_spin)

        self.scale_out_spin = QDoubleSpinBox()
        self.scale_out_spin.setRange(50.0, 95.0)
        self.scale_out_spin.setSuffix(" %")
        form.addRow("Порог добавления серверов (Scale-Out):", self.scale_out_spin)

        self.scale_in_spin = QDoubleSpinBox()
        self.scale_in_spin.setRange(15.0, 65.0)
        self.scale_in_spin.setSuffix(" %")
        form.addRow("Порог отключения серверов (Scale-In):", self.scale_in_spin)

        self.min_rep_spin = QSpinBox()
        self.min_rep_spin.setRange(1, 10)
        form.addRow("Минимум серверов:", self.min_rep_spin)

        self.max_rep_spin = QSpinBox()
        self.max_rep_spin.setRange(4, 32)
        form.addRow("Максимум серверов:", self.max_rep_spin)

        self.cooldown_spin = QSpinBox()
        self.cooldown_spin.setRange(0, 12)
        self.cooldown_spin.setSuffix(" шагов")
        form.addRow("Пауза между переключениями (Cooldown):", self.cooldown_spin)

        self.sla_spin = QDoubleSpinBox()
        self.sla_spin.setRange(80.0, 600.0)
        self.sla_spin.setSuffix(" мс")
        form.addRow("Допустимое время отклика SLA (P95):", self.sla_spin)

        layout.addWidget(limits_group)

        # Группа 2: Параметры прогнозирования (чекбокс + слайдер, как в шаблоне П6)
        ml_group = QGroupBox("Параметры упреждающего прогнозирования")
        ml_layout = QVBoxLayout(ml_group)
        ml_layout.setSpacing(8)

        self.proactive_chk = QCheckBox(
            "Использовать прогноз нагрузки для заранее запускаемых серверов"
        )
        self.proactive_chk.setChecked(True)
        ml_layout.addWidget(self.proactive_chk)

        slider_row = QHBoxLayout()
        slider_row.addWidget(QLabel("Влияние прогноза:"))
        self.weight_slider = QSlider(Qt.Orientation.Horizontal)
        self.weight_slider.setRange(0, 100)
        slider_row.addWidget(self.weight_slider)
        self.weight_lbl = QLabel("65%")
        self.weight_lbl.setFixedWidth(45)
        slider_row.addWidget(self.weight_lbl)
        self.weight_slider.valueChanged.connect(
            lambda v: self.weight_lbl.setText(f"{v}%")
        )
        self.proactive_chk.toggled.connect(self.weight_slider.setEnabled)
        ml_layout.addLayout(slider_row)

        layout.addWidget(ml_group)

        # Группа 3: Ручное изменение количества серверов
        manual_group = QGroupBox("Ручное управление пулом")
        manual_row = QHBoxLayout(manual_group)
        manual_row.addWidget(QLabel("Установить число активных серверов:"))
        self.manual_rep_spin = QSpinBox()
        self.manual_rep_spin.setRange(1, 32)
        manual_row.addWidget(self.manual_rep_spin)

        manual_btn = QPushButton("Применить вручную")
        manual_btn.setStyleSheet(
            "background-color: #FF9800; color: white; border: none; "
            "border-radius: 4px; padding: 6px 12px;"
        )
        manual_btn.clicked.connect(self._on_manual_scale)
        manual_row.addWidget(manual_btn)
        manual_row.addStretch()
        layout.addWidget(manual_group)

        # Кнопки сохранения
        btn_row = QHBoxLayout()
        save_btn = QPushButton("Сохранить настройки")
        save_btn.setStyleSheet(
            "background-color: #4CAF50; color: white; border: none; "
            "border-radius: 5px; padding: 10px 18px; font-size: 11pt;"
        )
        save_btn.clicked.connect(self._on_save_policy)

        reset_btn = QPushButton("Сбросить по умолчанию")
        reset_btn.setStyleSheet(
            "background-color: #e0e0e0; border: 1px solid #bdbdbd; "
            "border-radius: 5px; padding: 10px 14px;"
        )
        reset_btn.clicked.connect(self._on_reset_defaults)

        btn_row.addWidget(save_btn)
        btn_row.addWidget(reset_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)
        layout.addStretch()

    def sync_from_config(self) -> None:
        cfg = self.engine.config
        self.target_cpu_spin.setValue(cfg.target_cpu_percent)
        self.scale_out_spin.setValue(cfg.scale_out_threshold_cpu)
        self.scale_in_spin.setValue(cfg.scale_in_threshold_cpu)
        self.min_rep_spin.setValue(cfg.min_replicas)
        self.max_rep_spin.setValue(cfg.max_replicas)
        self.cooldown_spin.setValue(cfg.cooldown_ticks)
        self.sla_spin.setValue(cfg.sla_latency_p95_ms)
        self.manual_rep_spin.setValue(self.engine.active_replicas)
        self.proactive_chk.setChecked(self.engine.autoscaler.proactive_enabled)
        self.weight_slider.setValue(int(round(cfg.proactive_weight * 100)))

    def _on_save_policy(self) -> None:
        if self.scale_in_spin.value() >= self.scale_out_spin.value() - 5.0:
            QMessageBox.warning(
                self,
                "Проверка настроек",
                "Порог отключения серверов должен быть минимум на 5% ниже порога добавления.",
            )
            return
        if self.min_rep_spin.value() > self.max_rep_spin.value():
            QMessageBox.warning(
                self,
                "Проверка настроек",
                "Минимальное число серверов не может быть больше максимального.",
            )
            return

        cfg = self.engine.config
        cfg.target_cpu_percent = self.target_cpu_spin.value()
        cfg.scale_out_threshold_cpu = self.scale_out_spin.value()
        cfg.scale_in_threshold_cpu = self.scale_in_spin.value()
        cfg.min_replicas = self.min_rep_spin.value()
        cfg.max_replicas = self.max_rep_spin.value()
        cfg.cooldown_ticks = self.cooldown_spin.value()
        cfg.sla_latency_p95_ms = self.sla_spin.value()
        cfg.proactive_weight = self.weight_slider.value() / 100.0
        self.engine.autoscaler.proactive_enabled = self.proactive_chk.isChecked()
        cfg.save()

        self.engine.logger.log(
            "INFO",
            "Settings",
            (
                f"Сохранены пороги: Scale-Out={cfg.scale_out_threshold_cpu:.0f}%, "
                f"Scale-In={cfg.scale_in_threshold_cpu:.0f}%, вес прогноза={cfg.proactive_weight:.2f}"
            ),
        )
        self.on_state_changed()

    def _on_reset_defaults(self) -> None:
        from utils.config import ScalingConfig

        defaults = ScalingConfig()
        self.engine.config.__dict__.update(defaults.__dict__)
        self.engine.autoscaler.proactive_enabled = True
        self.sync_from_config()
        self.engine.logger.log("INFO", "Settings", "Восстановлены настройки по умолчанию")
        self.on_state_changed()

    def _on_manual_scale(self) -> None:
        self.engine.manual_scale(self.manual_rep_spin.value())
        self.on_state_changed()
