"""Feuille de style QSS moderne (inspirée de KDE Breeze / Fluent) pour PyQt6."""

MODERN_STYLESHEET = """
QMainWindow, QWidget#CentralWidget {
    background-color: #1e2028;
    color: #e6e9ef;
    font-family: "Noto Sans", "Segoe UI", sans-serif;
    font-size: 13px;
}

QLabel#HeaderTitle {
    font-size: 18px;
    font-weight: bold;
    color: #ffffff;
}

QLabel#HeaderSubtitle {
    font-size: 12px;
    color: #9aa5ce;
}

QLabel#SectionTitle {
    font-size: 13px;
    font-weight: bold;
    color: #7aa2f7;
    padding-bottom: 4px;
}

QFrame#Card {
    background-color: #262936;
    border: 1px solid #34384b;
    border-radius: 10px;
}

QLineEdit, QPlainTextEdit {
    background-color: #191b22;
    color: #e6e9ef;
    border: 1px solid #3b4059;
    border-radius: 6px;
    padding: 6px 8px;
    selection-background-color: #3d59a1;
}

QLineEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #7aa2f7;
}

QPushButton {
    background-color: #32374a;
    color: #e6e9ef;
    border: 1px solid #454b66;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #3e445b;
    border-color: #7aa2f7;
}

QPushButton#PrimaryButton {
    background-color: #3d59a1;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    font-size: 14px;
    font-weight: bold;
    padding: 10px 18px;
}

QPushButton#PrimaryButton:hover {
    background-color: #4c6ec7;
}

QPushButton#PrimaryButton:pressed {
    background-color: #2e447d;
}

QCheckBox {
    spacing: 8px;
    padding: 3px 0px;
}

QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 4px;
    border: 1px solid #565f89;
    background-color: #191b22;
}

QCheckBox::indicator:checked {
    background-color: #7aa2f7;
    border-color: #7aa2f7;
}

QSplitter::handle {
    background-color: #2e3242;
    width: 4px;
    margin: 4px 2px;
    border-radius: 2px;
}
"""
