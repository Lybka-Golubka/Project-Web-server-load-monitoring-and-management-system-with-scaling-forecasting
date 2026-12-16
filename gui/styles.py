"""Базовые стили стандартного светлого интерфейса PyQt6 без лишних украшений."""

APP_STYLESHEET = """
QGroupBox {
    font-weight: bold;
    margin-top: 8px;
    padding-top: 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}
"""
