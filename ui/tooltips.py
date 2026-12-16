"""Formateur unifié d'infobulles blanches épurées (style Git & Backup Manager)."""

import html
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication, QToolTip

def fmt_tip(title: str, body: str, hint: str = "") -> str:
    """Construit une infobulle HTML claire sans min-width (0 bordure noire sous KDE/X11)."""
    safe_title = html.escape(title)
    extra = f"<br><br><i style='color:#64748b;'>{hint}</i>" if hint else ""
    return f"<div style='max-width:350px;'><b>{safe_title}</b><br><br>{body}{extra}</div>"

def apply_global_tooltip_theme(accent: str = "#e05a2b", font_size: int = 14) -> None:
    """Force la palette et la feuille de style blanche des infobulles sur toute l'application."""
    pal = QToolTip.palette()
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffff"))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor("#0f172a"))
    QToolTip.setPalette(pal)
    qapp = QApplication.instance()
    if isinstance(qapp, QApplication):
        qapp.setStyleSheet(
            f"QToolTip {{ background-color: #ffffff; color: #0f172a; border: 2px solid {accent}; "
            f"border-radius: 10px; padding: 10px 14px; font-size: {font_size}px; }}"
        )
