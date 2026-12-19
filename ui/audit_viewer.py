"""Visionneuse de vérification RGPD du PDF généré (aperçu visuel + texte brut extrait + copie)."""

from pathlib import Path
import tempfile
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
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
from ui.exploitation_panel import copy_file_to_clipboard, export_single_page_pdf, extract_full_document_text
from ui.icon import build_app_icon
from core.privacy import display_name


class AuditViewerDialog(QDialog):
    """Permet de vérifier et copier page par page ou intégralement le PDF anonymisé."""

    def __init__(self, pdf_path: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.pdf_path = pdf_path
        self.doc = pymupdf.open(str(pdf_path))
        self.page_index = 0
        self.setWindowTitle(f"Vérification RGPD — {display_name(pdf_path.name)} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.resize(1120, 800)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._build_ui()
        self._render_page()

    # Construction de la visionneuse d'audit RGPD (aperçu + texte extrait)
    def _build_ui(self) -> None:
        """Construit la vue côte à côte et la barre de copie page / intégrale."""
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        top = QHBoxLayout()
        title = QLabel(f"👁 Contrôle visuel & flux texte réel : {display_name(self.pdf_path.name)}")
        title.setStyleSheet("font-weight: 800; color: #0f172a;")
        top.addWidget(title)
        top.addStretch()

        self.btn_prev = QPushButton("◀ Page préc.")
        self.btn_prev.clicked.connect(self._prev_page)
        self.lbl_page = QLabel("Page 1/1")
        self.lbl_page.setStyleSheet("font-weight: 700; padding: 0 8px;")
        self.btn_next = QPushButton("Page suiv. ▶")
        self.btn_next.clicked.connect(self._next_page)
        for w in (self.btn_prev, self.lbl_page, self.btn_next):
            top.addWidget(w)
        root.addLayout(top)

        # Barre rapide d'exploitation : copie page courante et document intégral
        copy_bar = QHBoxLayout()
        copy_bar.setSpacing(8)
        self.lbl_copy_status = QLabel("Exploitation rapide :")
        self.lbl_copy_status.setStyleSheet("font-weight: 700; color: #475569;")
        copy_bar.addWidget(self.lbl_copy_status)
        copy_bar.addStretch()

        for label, slot in (
            ("📋 Copier texte page", self._copy_page_text),
            ("📑 Copier page PDF", self._copy_page_pdf),
            ("📋 Copier texte intégral", self._copy_full_text),
            ("📎 Copier PDF intégral", self._copy_full_pdf),
        ):
            btn = QPushButton(label)
            btn.clicked.connect(slot)
            copy_bar.addWidget(btn)
        root.addLayout(copy_bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        scroll = QScrollArea()
        scroll.setWidgetResizable(False)
        scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll.setStyleSheet("QScrollArea { background-color: #cbd5e1; border: 1px solid #94a3b8; border-radius: 10px; }")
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

        btn_close = QPushButton("✓ Fermer")
        btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 20px; font-weight: 700; }"
        )
        btn_close.clicked.connect(self.accept)
        root.addWidget(btn_close, alignment=Qt.AlignmentFlag.AlignRight)

    # Rendu haute définition de la page anonymisée courante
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
        self.raw_text_view.setPlainText(page.get_text("text").strip() or "[Aucun texte extractible sur cette page]")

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

    def _copy_page_text(self) -> None:
        """Copie le texte brut de la page affichée."""
        txt = self.doc[self.page_index].get_text("text").strip()
        QApplication.clipboard().setText(txt)
        self.lbl_copy_status.setStyleSheet("font-weight: 700; color: #15803d;")
        self.lbl_copy_status.setText(f"✅ Texte page {self.page_index + 1} copié !")

    def _copy_page_pdf(self) -> None:
        """Copie le fichier PDF d'une page dans le presse-papier."""
        out_dir = Path(tempfile.gettempdir()) / "bulletin_rgpd_pages"
        out_dir.mkdir(parents=True, exist_ok=True)
        p_out = out_dir / f"{self.pdf_path.stem}_page_{self.page_index + 1}.pdf"
        export_single_page_pdf(self.doc, self.page_index, p_out)
        copy_file_to_clipboard(p_out)
        self.lbl_copy_status.setStyleSheet("font-weight: 700; color: #15803d;")
        self.lbl_copy_status.setText(f"✅ PDF page {self.page_index + 1} copié (Ctrl+V) !")

    def _copy_full_text(self) -> None:
        """Copie tout le texte brut du document intégral."""
        txt = extract_full_document_text(self.doc)
        QApplication.clipboard().setText(txt)
        self.lbl_copy_status.setStyleSheet("font-weight: 700; color: #15803d;")
        self.lbl_copy_status.setText(f"✅ Texte intégral ({len(self.doc)} pages) copié !")

    def _copy_full_pdf(self) -> None:
        """Copie le fichier PDF intégral dans le presse-papier."""
        copy_file_to_clipboard(self.pdf_path)
        self.lbl_copy_status.setStyleSheet("font-weight: 700; color: #15803d;")
        self.lbl_copy_status.setText(f"✅ PDF intégral ({display_name(self.pdf_path.name)}) copié (Ctrl+V) !")

    def closeEvent(self, event) -> None:  # type: ignore[override]
        """Ferme proprement le document PyMuPDF."""
        self.doc.close()
        super().closeEvent(event)
