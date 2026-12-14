"""Dialogue Journal système avec numéros de ligne (fidèle à Git & Backup Manager)."""

# Imports PyQt6 pour le dialogue de journal système
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION, get_log_file_path
from core.sys_logger import clear_system_log, read_system_log
from ui.icon import build_app_icon

class SystemLogDialog(QDialog):
    """Visionneuse claire du journal système avec indicateur vert/rouge."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Configuration de la fenêtre modale
        self.log_path = get_log_file_path()
        self.setWindowTitle(f"Journal système — {self.log_path.name} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(780, 480)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._build_ui()
        self.refresh_log()

    def _build_ui(self) -> None:
        """Construit l'interface du journal fidèle aux captures."""
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        # En-tête : icône applicative + titre + ligne d'état
        header = QHBoxLayout()
        header.setSpacing(12)

        badge = QLabel()
        badge.setPixmap(build_app_icon().pixmap(42, 42))
        badge.setFixedSize(42, 42)
        header.addWidget(badge)

        col = QVBoxLayout()
        col.setSpacing(2)
        title = QLabel(f"📋 Journal système — {self.log_path.name}")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        self.status_lbl = QLabel()
        self.status_lbl.setStyleSheet("font-size: 13px; font-weight: 600;")
        col.addWidget(title)
        col.addWidget(self.status_lbl)
        header.addLayout(col)
        root.addLayout(header)

        # Carte blanche contenant la vue numérotée du journal
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)

        self.text_view = QPlainTextEdit()
        self.text_view.setReadOnly(True)
        card_layout.addWidget(self.text_view)
        root.addWidget(card, stretch=1)

        # Pied de dialogue : Effacer le journal, Copier, Fermer
        footer = QHBoxLayout()
        btn_clear = QPushButton("🧹 Effacer le journal")
        btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_clear.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 600; font-size: 14px; }"
            "QPushButton:hover { background-color: #fff7ed; border-color: #fdba74; }"
        )
        btn_clear.clicked.connect(self._on_clear)

        btn_copy = QPushButton("📋 Copier")
        btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 600; font-size: 14px; }"
            "QPushButton:hover { background-color: #f8fafc; }"
        )
        btn_copy.clicked.connect(self._on_copy)

        btn_close = QPushButton("Fermer")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 22px; font-weight: 700; font-size: 14px; }"
            "QPushButton:hover { background-color: #c2410c; }"
        )
        btn_close.clicked.connect(self.accept)

        footer.addWidget(btn_clear)
        footer.addWidget(btn_copy)
        footer.addStretch()
        footer.addWidget(btn_close)
        root.addLayout(footer)

    def refresh_log(self) -> None:
        """Recharge le journal et met à jour l'état visuel et les numéros de ligne."""
        content, has_error = read_system_log()
        color = "#b91c1c" if has_error else "#16a34a"
        if has_error:
            self.status_lbl.setText(
                f"<span style='color:#dc2626;'>🔴 Erreurs enregistrées</span> • "
                f"<span style='color:#64748b;'>📁 {self.log_path}</span>"
            )
        else:
            self.status_lbl.setText(
                f"<span style='color:#16a34a;'>✅ Aucune erreur</span> • "
                f"<span style='color:#64748b;'>📁 {self.log_path}</span>"
            )
        self.text_view.setStyleSheet(
            f"QPlainTextEdit {{ background-color: #ffffff; color: {color}; border: none; "
            f"font-family: 'JetBrains Mono', monospace; font-size: 13px; }}"
        )
        # Formatage avec numéros de ligne alignés à gauche
        lines = content.splitlines()
        numbered = "\n".join(f"{idx:>3} │ {line}" for idx, line in enumerate(lines, start=1))
        self.text_view.setPlainText(numbered)

    def _on_clear(self) -> None:
        """Vide le journal système et actualise l'affichage."""
        clear_system_log()
        self.refresh_log()

    def _on_copy(self) -> None:
        """Copie le contenu brut du journal dans le presse-papiers."""
        content, _ = read_system_log()
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(content)
        QMessageBox.information(self, "Copié", "Contenu du journal copié dans le presse-papiers.")
