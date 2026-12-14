"""Visionneuse de vérification RGPD du PDF généré (aperçu visuel + texte brut extrait)."""

# Imports standards et PyQt6/PyMuPDF pour le contrôle visuel et textuel
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
import pymupdf

from config import APP_VERSION
from ui.icon import build_app_icon

class AuditViewerDialog(QDialog):
    """Permet de vérifier visuellement et textuellement le PDF anonymisé généré."""

    def __init__(self, pdf_path: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Ouverture du PDF final généré
        self.pdf_path = pdf_path
        self.doc = pymupdf.open(str(pdf_path))
        self.page_index = 0
        self.setWindowTitle(f"Vérification RGPD — {pdf_path.name} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.resize(1120, 800)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._build_ui()
        self._render_page()

    def _build_ui(self) -> None:
        """Construit la vue côte à côte : rendu visuel à gauche, texte extrait à droite."""
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # Barre supérieure de navigation
        top = QHBoxLayout()
        title = QLabel(f"👁️ Contrôle visuel & flux texte réel : {self.pdf_path.name}")
        title.setStyleSheet("font-weight: 800; color: #0f172a;")
        top.addWidget(title)
        top.addStretch()

        self.btn_prev = QPushButton("◀ Page préc.")
        self.btn_prev.clicked.connect(self._prev_page)
        self.lbl_page = QLabel("Page 1/1")
        self.lbl_page.setStyleSheet("font-weight: 700; padding: 0 8px;")
        self.btn_next = QPushButton("Page suiv. ▶")
        self.btn_next.clicked.connect(self._next_page)

        top.addWidget(self.btn_prev)
        top.addWidget(self.lbl_page)
        top.addWidget(self.btn_next)
        root.addLayout(top)

        # Panneau double : Rendu image à gauche / Texte brut extractible à droite
        splitter = QSplitter(Qt.Orientation.Horizontal)

        scroll = QScrollArea()
        scroll.setWidgetResizable(False)
        scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll.setStyleSheet(
            "QScrollArea { background-color: #cbd5e1; border: 1px solid #94a3b8; border-radius: 10px; }"
        )
        self.img_label = QLabel()
        scroll.setWidget(self.img_label)
        splitter.addWidget(scroll)

        right_box = QWidget()
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(6, 0, 0, 0)
        lbl_txt = QLabel("🔍 Texte brut réellement présent dans le flux PDF (preuve RGPD) :")
        lbl_txt.setStyleSheet("font-weight: 700; color: #15803d;")
        self.raw_text_view = QPlainTextEdit()
        self.raw_text_view.setReadOnly(True)
        self.raw_text_view.setStyleSheet(
            "QPlainTextEdit { background-color: #ffffff; color: #0f172a; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px; font-family: monospace; font-size: 13px; }"
        )
        right_layout.addWidget(lbl_txt)
        right_layout.addWidget(self.raw_text_view)
        splitter.addWidget(right_box)
        splitter.setSizes([640, 440])
        root.addWidget(splitter, stretch=1)

        # Bouton Fermer
        btn_close = QPushButton("✓ Fermer")
        btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 20px; font-weight: 700; }"
        )
        btn_close.clicked.connect(self.accept)
        root.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignRight)

    def _render_page(self) -> None:
        """Affiche l'image rendue et le texte brut de la page courante."""
        total = len(self.doc)
        if total == 0:
            self.lbl_page.setText("Document vide (0 page)")
            return
        self.lbl_page.setText(f"Page {self.page_index + 1} / {total}")
        self.btn_prev.setEnabled(self.page_index > 0)
        self.btn_next.setEnabled(self.page_index < total - 1)

        page = self.doc[self.page_index]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(1.3, 1.3), alpha=False)
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
        pm = QPixmap.fromImage(img.copy())
        self.img_label.setFixedSize(pm.size())
        self.img_label.setPixmap(pm)

        extracted = page.get_text("text").strip()
        self.raw_text_view.setPlainText(extracted or "[Aucun texte extractible sur cette page]")

    def _prev_page(self) -> None:
        """Passe à la page précédente."""
        if self.page_index > 0:
            self.page_index -= 1
            self._render_page()

    def _next_page(self) -> None:
        """Passe à la page suivante."""
        if self.page_index < len(self.doc) - 1:
            self.page_index += 1
            self._render_page()

    def closeEvent(self, event) -> None:  # type: ignore[override]
        """Ferme proprement le document PyMuPDF."""
        self.doc.close()
        super().closeEvent(event)
