"""Модульные и интеграционные тесты ядра и графического интерфейса ScaleGuard AI."""

from __future__ import annotations

import os
from pathlib import Path

from core.autoscaler import AutoScalerController
from core.cluster_simulator import ClusterEngine
from core.forecaster import LoadForecaster
from utils.config import ScalingConfig


def test_forecaster_accuracy_and_bounds() -> None:
    cfg = ScalingConfig()
    forecaster = LoadForecaster(cfg)
    series = [800 + i * 12 for i in range(25)]
    res = None
    for idx in range(1, len(series) + 1):
        res = forecaster.update_and_forecast(series[:idx], active_replicas=4)
    assert res is not None
    assert res.lower_bound_rps < res.predicted_rps < res.upper_bound_rps
    assert len(res.horizon_points) == 6
    assert 0.0 <= res.mape_pct < 25.0


def test_proactive_scale_out_on_flash_spike() -> None:
    cfg = ScalingConfig(cooldown_ticks=1, initial_replicas=4)
    engine = ClusterEngine(config=cfg, seed=10)
    initial_rep = engine.active_replicas
    engine.workload.trigger_flash_spike(duration_ticks=8)
    for _ in range(5):
        engine.step()
    assert engine.active_replicas > initial_rep
    assert engine.autoscaler.scale_events_count >= 1


def test_circuit_breaker_on_critical_errors() -> None:
    cfg = ScalingConfig(circuit_breaker_error_rate=5.0, max_replicas=12)
    ctrl = AutoScalerController(cfg)
    forecaster = LoadForecaster(cfg)
    fc = forecaster.update_and_forecast([900.0, 950.0, 1000.0], active_replicas=4)
    decision = ctrl.decide(
        current_replicas=4,
        current_cpu=85.0,
        current_rps=1400.0,
        error_rate_pct=6.5,
        forecast=fc,
    )
    assert decision.action == "CIRCUIT_BREAKER"
    assert decision.target_replicas > 4


def test_node_fault_and_self_healing() -> None:
    engine = ClusterEngine(seed=7)
    msg = engine.inject_node_fault()
    assert "web-srv-" in msg
    pt = engine.step()
    assert any(n.status == "DEGRADED" for n in engine.nodes)
    engine.heal_cluster()
    engine.step()
    assert all(n.status == "ACTIVE" for n in engine.nodes)
    assert pt.total_rps > 0


def test_config_roundtrip(tmp_path: Path) -> None:
    cfg_file = tmp_path / "settings.json"
    cfg = ScalingConfig(target_cpu_percent=64.5, max_replicas=20)
    cfg.save(cfg_file)
    loaded = ScalingConfig.load(cfg_file)
    assert loaded.target_cpu_percent == 64.5
    assert loaded.max_replicas == 20


def test_gui_screens_switch_headless() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    from gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    engine = ClusterEngine(seed=21)
    win = MainWindow(engine=engine, auto_start_stream=False)
    win.show()
    for idx in (0, 1, 2, 0):
        win.switch_screen(idx)
        app.processEvents()
        assert win.stack.currentIndex() == idx
    win.close()
