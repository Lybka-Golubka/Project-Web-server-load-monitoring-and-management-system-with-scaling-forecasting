"""Тёмная профессиональная тема оформления SRE-панели ScaleGuard AI."""

APP_STYLESHEET = """
QMainWindow, QWidget#CentralRoot {
    background-color: #0b1120;
    color: #e2e8f0;
    font-family: 'DejaVu Sans', 'Segoe UI', sans-serif;
    font-size: 10pt;
}

QMenuBar {
    background-color: #0f172a;
    color: #cbd5e1;
    border-bottom: 1px solid #1e293b;
    padding: 3px 8px;
}
QMenuBar::item:selected {
    background-color: #1e293b;
    border-radius: 4px;
}
QMenu {
    background-color: #0f172a;
    color: #e2e8f0;
    border: 1px solid #334155;
}
QMenu::item:selected {
    background-color: #2563eb;
}

QStatusBar {
    background-color: #0f172a;
    color: #94a3b8;
    border-top: 1px solid #1e293b;
}

QFrame#Sidebar {
    background-color: #0f172a;
    border-right: 1px solid #1e293b;
}

QLabel#BrandBadge {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                      stop:0 #2563eb, stop:1 #7c3aed);
    color: #ffffff;
    font-size: 13pt;
    font-weight: bold;
    border-radius: 10px;
    padding: 12px 10px;
}

QPushButton#NavButton {
    text-align: left;
    padding: 11px 14px;
    border-radius: 8px;
    border: 1px solid transparent;
    background-color: #162033;
    color: #cbd5e1;
    font-size: 10.5pt;
    font-weight: 600;
}
QPushButton#NavButton:hover {
    background-color: #1e293b;
    border-color: #334155;
}
QPushButton#NavButton[active="true"] {
    background-color: #1d4ed8;
    border-color: #3b82f6;
    color: #ffffff;
}

QFrame#Card, QFrame#NodeCard {
    background-color: #111c2f;
    border: 1px solid #1e293b;
    border-radius: 10px;
}

QLabel {
    color: #e2e8f0;
    background-color: transparent;
}

QLabel#ScreenHeader {
    background-color: #132038;
    border: 1px solid #233554;
    border-left: 5px solid #3b82f6;
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 15pt;
    font-weight: bold;
    color: #f8fafc;
}

QPushButton#PrimaryBtn {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: bold;
}
QPushButton#PrimaryBtn:hover {
    background-color: #1d4ed8;
}

QPushButton#SuccessBtn {
    background-color: #059669;
    color: #ffffff;
    border: none;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: bold;
}
QPushButton#SuccessBtn:hover {
    background-color: #047857;
}

QPushButton#WarnBtn {
    background-color: #d97706;
    color: #ffffff;
    border: none;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: bold;
}
QPushButton#WarnBtn:hover {
    background-color: #b45309;
}

QPushButton#DangerBtn {
    background-color: #dc2626;
    color: #ffffff;
    border: none;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: bold;
}
QPushButton#DangerBtn:hover {
    background-color: #b91c1c;
}

QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #0f172a;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 5px 10px;
}

QTableWidget {
    background-color: #0f172a;
    alternate-background-color: #131f35;
    color: #e2e8f0;
    gridline-color: #1e293b;
    border: 1px solid #1e293b;
    border-radius: 8px;
}
QHeaderView::section {
    background-color: #17253d;
    color: #93c5fd;
    padding: 6px 8px;
    border: none;
    border-bottom: 1px solid #263a5c;
    font-weight: bold;
}

QProgressBar {
    background-color: #0b1324;
    border: 1px solid #243656;
    border-radius: 5px;
    text-align: center;
    color: #f8fafc;
    font-size: 8.5pt;
    font-weight: bold;
    height: 16px;
}
QProgressBar::chunk {
    border-radius: 4px;
    background-color: #3b82f6;
}

QGroupBox {
    background-color: #111c2f;
    border: 1px solid #1e293b;
    border-radius: 10px;
    margin-top: 12px;
    padding: 14px 12px 12px 12px;
    font-weight: bold;
    color: #93c5fd;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}

QCheckBox {
    color: #e2e8f0;
    spacing: 8px;
}

QScrollArea {
    border: none;
    background-color: transparent;
}
"""
