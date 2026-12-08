"""Экран 2: Управление политиками автомасштабирования и параметрами прогнозирования."""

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
    """Экран настройки управляющих воздействий U_admin(t) и параметров ML-модели."""

    def __init__(self, engine: ClusterEngine, on_state_changed: Callable[[], None]) -> None:
        super().__init__()
        self.engine = engine
        self.on_state_changed = on_state_changed
        self._init_ui()
        self.sync_from_config()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)

        header = QLabel("⚙ Политики автомасштабирования и параметры прогнозирования")
        header.setObjectName("ScreenHeader")
        layout.addWidget(header)

        columns = QHBoxLayout()
        columns.setSpacing(14)

        # Левая колонка: пороги гистерезиса и ограничения пула реплик
        left_col = QVBoxLayout()
        thresholds_box = QGroupBox("◈ Пороги масштабирования и границы кластера")
        form = QFormLayout(thresholds_box)
        form.setSpacing(12)

        self.target_cpu_spin = QDoubleSpinBox()
        self.target_cpu_spin.setRange(35.0, 90.0)
        self.target_cpu_spin.setSuffix(" %")
        form.addRow("Целевая утилизация CPU кластера:", self.target_cpu_spin)

        self.scale_out_spin = QDoubleSpinBox()
        self.scale_out_spin.setRange(50.0, 95.0)
        self.scale_out_spin.setSuffix(" %")
        form.addRow("Порог расширения Scale-Out (верхний):", self.scale_out_spin)

        self.scale_in_spin = QDoubleSpinBox()
        self.scale_in_spin.setRange(15.0, 65.0)
        self.scale_in_spin.setSuffix(" %")
        form.addRow("Порог сжатия Scale-In (нижний):", self.scale_in_spin)

        self.min_rep_spin = QSpinBox()
        self.min_rep_spin.setRange(1, 10)
        form.addRow("Минимум активных реплик (N_min):", self.min_rep_spin)

        self.max_rep_spin = QSpinBox()
        self.max_rep_spin.setRange(4, 32)
        form.addRow("Максимум активных реплик (N_max):", self.max_rep_spin)

        self.cooldown_spin = QSpinBox()
        self.cooldown_spin.setRange(0, 12)
        self.cooldown_spin.setSuffix(" тактов")
        form.addRow("Период охлаждения (Cooldown):", self.cooldown_spin)

        self.sla_spin = QDoubleSpinBox()
        self.sla_spin.setRange(80.0, 600.0)
        self.sla_spin.setSuffix(" мс")
        form.addRow("Целевой порог задержки SLA P95:", self.sla_spin)

        left_col.addWidget(thresholds_box)

        # Ручное переопределение реплик (Manual Override)
        manual_box = QGroupBox("▸ Ручное оперативное управление пулом (SRE Override)")
        manual_layout = QHBoxLayout(manual_box)
        manual_layout.addWidget(QLabel("Задать число реплик вручную:"))
        self.manual_rep_spin = QSpinBox()
        self.manual_rep_spin.setRange(1, 32)
        manual_layout.addWidget(self.manual_rep_spin)
        apply_manual_btn = QPushButton("⚡ Применить масштаб немедленно")
        apply_manual_btn.setObjectName("WarnBtn")
        apply_manual_btn.clicked.connect(self._on_manual_scale)
        manual_layout.addWidget(apply_manual_btn)
        manual_layout.addStretch()
        left_col.addWidget(manual_box)
        left_col.addStretch()

        # Правая колонка: параметры гибридного прогнозирования и пояснение системного анализа
        right_col = QVBoxLayout()
        ml_box = QGroupBox("◈ Контур проактивного прогнозирования (Holt + Seasonality + Z-Score)")
        ml_layout = QVBoxLayout(ml_box)
        ml_layout.setSpacing(12)

        self.proactive_chk = QCheckBox(
            "Включить упреждающее масштабирование по прогнозу нагрузки"
        )
        self.proactive_chk.setChecked(True)
        ml_layout.addWidget(self.proactive_chk)

        weight_row = QHBoxLayout()
        weight_row.addWidget(QLabel("Вес прогноза в законе управления (w_forecast):"))
        self.weight_lbl = QLabel("65%")
        self.weight_lbl.setStyleSheet("color: #c084fc; font-weight: bold;")
        weight_row.addStretch()
        weight_row.addWidget(self.weight_lbl)
        ml_layout.addLayout(weight_row)

        self.weight_slider = QSlider(Qt.Orientation.Horizontal)
        self.weight_slider.setRange(0, 100)
        self.weight_slider.valueChanged.connect(
            lambda v: self.weight_lbl.setText(f"{v}%")
        )
        ml_layout.addWidget(self.weight_slider)

        ml_form = QFormLayout()
        ml_form.setSpacing(10)
        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.05, 0.95)
        self.alpha_spin.setSingleStep(0.05)
        ml_form.addRow("Коэффициент сглаживания уровня α:", self.alpha_spin)

        self.beta_spin = QDoubleSpinBox()
        self.beta_spin.setRange(0.05, 0.80)
        self.beta_spin.setSingleStep(0.05)
        ml_form.addRow("Коэффициент сглаживания тренда β:", self.beta_spin)

        self.z_spin = QDoubleSpinBox()
        self.z_spin.setRange(1.5, 4.5)
        self.z_spin.setSingleStep(0.1)
        ml_form.addRow("Порог детекции аномалий (Z-score):", self.z_spin)
        ml_layout.addLayout(ml_form)
        right_col.addWidget(ml_box)

        info_box = QGroupBox("ℹ Справка по системной устойчивости (Практики 2 и 4)")
        info_layout = QVBoxLayout(info_box)
        info_txt = QLabel(
            "• Гистерезис (Scale-Out > Scale-In) и Cooldown предотвращают автоколебания "
            "(flapping) числа серверов при стохастическом шуме трафика.\n"
            "• Проактивный вес w_forecast > 0 компенсирует задержку холодного старта "
            "контейнеров и удерживает P95 задержку в рамках SLA ≤ 200 мс.\n"
            "• При Z-score ≥ порога включается робастное демпфирование выбросов, "
            "защищающее модель прогноза от ложного переобучения на спайках."
        )
        info_txt.setWordWrap(True)
        info_txt.setStyleSheet("color: #cbd5e1; line-height: 1.4;")
        info_layout.addWidget(info_txt)
        right_col.addWidget(info_box)
        right_col.addStretch()

        columns.addLayout(left_col, stretch=3)
        columns.addLayout(right_col, stretch=3)
        layout.addLayout(columns)

        # Нижняя панель кнопок сохранения / сброса
        btn_row = QHBoxLayout()
        save_btn = QPushButton("✓ Сохранить и применить политику")
        save_btn.setObjectName("SuccessBtn")
        save_btn.clicked.connect(self._on_save_policy)

        reset_btn = QPushButton("↺ Восстановить эталонные значения")
        reset_btn.setObjectName("PrimaryBtn")
        reset_btn.clicked.connect(self._on_reset_defaults)

        btn_row.addWidget(save_btn)
        btn_row.addWidget(reset_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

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
        self.alpha_spin.setValue(cfg.ewma_alpha)
        self.beta_spin.setValue(cfg.ewma_beta)
        self.z_spin.setValue(cfg.anomaly_z_threshold)

    def _on_save_policy(self) -> None:
        if self.scale_in_spin.value() >= self.scale_out_spin.value() - 5.0:
            QMessageBox.warning(
                self,
                "Некорректный коридор гистерезиса",
                "Порог сжатия Scale-In должен быть минимум на 5% ниже порога Scale-Out.",
            )
            return
        if self.min_rep_spin.value() > self.max_rep_spin.value():
            QMessageBox.warning(
                self,
                "Ошибка границ пула",
                "Минимальное число реплик N_min не может превышать N_max.",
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
        cfg.ewma_alpha = self.alpha_spin.value()
        cfg.ewma_beta = self.beta_spin.value()
        cfg.anomaly_z_threshold = self.z_spin.value()
        self.engine.autoscaler.proactive_enabled = self.proactive_chk.isChecked()
        cfg.save()

        self.engine.logger.log(
            "INFO",
            "PolicyManager",
            (
                f"Обновлена политика: ScaleOut={cfg.scale_out_threshold_cpu:.0f}%, "
                f"ScaleIn={cfg.scale_in_threshold_cpu:.0f}%, w_fc={cfg.proactive_weight:.2f}"
            ),
        )
        self.on_state_changed()

    def _on_reset_defaults(self) -> None:
        from utils.config import ScalingConfig

        defaults = ScalingConfig()
        self.engine.config.__dict__.update(defaults.__dict__)
        self.engine.autoscaler.proactive_enabled = True
        self.sync_from_config()
        self.engine.logger.log("INFO", "PolicyManager", "Восстановлены параметры по умолчанию")
        self.on_state_changed()

    def _on_manual_scale(self) -> None:
        self.engine.manual_scale(self.manual_rep_spin.value())
        self.on_state_changed()
