"""Éditeur visuel sur page type pour sélectionner à la souris les zones à caviarder."""

# Imports standards et PyQt6/PyMuPDF pour le rendu et le dessin de zones
from pathlib import Path
from PyQt6.QtCore import QPoint, QRect, Qt
from PyQt6.QtGui import QColor, QImage, QMouseEvent, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
import pymupdf

from config import APP_VERSION
from ui.icon import build_app_icon

class PageCanvas(QLabel):
    """Zone d'affichage d'une page PDF permettant de tracer des rectangles de caviardage."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Liste des zones normalisées [x0, y0, x1, y1] entre 0.0 et 1.0
        self.zones: list[list[float]] = []
        self._base_pixmap: QPixmap | None = None
        self._drag_start: QPoint | None = None
        self._drag_current: QPoint | None = None
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

    def set_page_pixmap(self, pixmap: QPixmap) -> None:
        """Charge l'image rendue de la page courante et redessine les zones."""
        self._base_pixmap = pixmap
        self.setFixedSize(pixmap.size())
        self.update()

    def mousePressEvent(self, event: QMouseEvent | None) -> None:
        """Démarre le tracé d'un rectangle au clic gauche."""
        if event is not None and event.button() == Qt.MouseButton.LeftButton and self._base_pixmap is not None:
            self._drag_start = event.position().toPoint()
            self._drag_current = self._drag_start
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent | None) -> None:
        """Met à jour l'aperçu du rectangle en cours de tracé."""
        if event is not None and self._drag_start is not None:
            self._drag_current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent | None) -> None:
        """Enregistre la zone normalisée lorsque le bouton gauche est relâché."""
        if (
            event is not None
            and event.button() == Qt.MouseButton.LeftButton
            and self._drag_start is not None
            and self._drag_current is not None
            and self._base_pixmap is not None
        ):
            rect = QRect(self._drag_start, self._drag_current).normalized()
            self._drag_start = None
            self._drag_current = None
            w = max(1, self._base_pixmap.width())
            h = max(1, self._base_pixmap.height())
            # Ignorer les micro-clics accidentels (< 8 px)
            if rect.width() >= 8 and rect.height() >= 8:
                x0 = max(0.0, min(1.0, rect.left() / w))
                y0 = max(0.0, min(1.0, rect.top() / h))
                x1 = max(0.0, min(1.0, rect.right() / w))
                y1 = max(0.0, min(1.0, rect.bottom() / h))
                self.zones.append([round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4)])
            self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        """Dessine la page PDF puis superpose les zones de caviardage en rouge."""
        super().paintEvent(event)
        if self._base_pixmap is None:
            return
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._base_pixmap)

        w = self._base_pixmap.width()
        h = self._base_pixmap.height()

        # Dessin des zones enregistrées (fond rouge semi-transparent + numéro)
        painter.setPen(QPen(QColor("#dc2626"), 2))
        painter.setBrush(QColor(220, 38, 38, 65))
        for idx, z in enumerate(self.zones, start=1):
            r = QRect(
                int(z[0] * w),
                int(z[1] * h),
                int((z[2] - z[0]) * w),
                int((z[3] - z[1]) * h),
            )
            painter.drawRect(r)
            painter.drawText(r.topLeft() + QPoint(5, 16), f"#{idx}")

        # Dessin du rectangle en cours de glissement
        if self._drag_start is not None and self._drag_current is not None:
            painter.setPen(QPen(QColor("#e05a2b"), 2, Qt.PenStyle.DashLine))
            painter.setBrush(QColor(224, 90, 43, 50))
            painter.drawRect(QRect(self._drag_start, self._drag_current).normalized())

        painter.end()

class TemplateEditorDialog(QDialog):
    """Fenêtre interactive pour sélectionner les zones à caviarder sur une page type."""

    def __init__(
        self,
        pdf_path: Path,
        initial_zones: list[list[float]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.pdf_path = pdf_path
        self.doc = pymupdf.open(str(pdf_path))
        self.page_index = 0
        self.setWindowTitle(f"Gabarit visuel RGPD — {pdf_path.name} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.resize(960, 820)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._build_ui()
        self.canvas.zones = [list(z) for z in initial_zones]
        self._render_current_page()

    def _build_ui(self) -> None:
        """Construit la barre d'outils, la zone de défilement et les boutons de validation."""
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # Barre supérieure : consignes + navigation page
        top = QHBoxLayout()
        lbl = QLabel(
            "🎯 Tracez à la souris des rectangles rouges sur les blocs à supprimer sur TOUTES les pages :"
        )
        lbl.setStyleSheet("font-weight: 700; color: #0f172a;")
        top.addWidget(lbl)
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

        # Zone défilable contenant la page rendue
        scroll = QScrollArea()
        scroll.setWidgetResizable(False)
        scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll.setStyleSheet(
            "QScrollArea { background-color: #cbd5e1; border: 1px solid #94a3b8; border-radius: 10px; }"
        )
        self.canvas = PageCanvas()
        scroll.setWidget(self.canvas)
        root.addWidget(scroll, stretch=1)

        # Barre inférieure : Annuler dernière zone, Tout effacer, Valider
        footer = QHBoxLayout()
        btn_undo = QPushButton("↩️ Retirer la dernière zone")
        btn_undo.clicked.connect(self._undo_last)
        btn_clear = QPushButton("🗑️ Tout effacer")
        btn_clear.clicked.connect(self._clear_all)

        btn_cancel = QPushButton("✕ Annuler")
        btn_cancel.clicked.connect(self.reject)

        btn_ok = QPushButton("✓ Appliquer ces zones à tout le PDF")
        btn_ok.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 18px; font-weight: 700; }"
            "QPushButton:hover { background-color: #c2410c; }"
        )
        btn_ok.clicked.connect(self.accept)

        footer.addWidget(btn_undo)
        footer.addWidget(btn_clear)
        footer.addStretch()
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_ok)
        root.addLayout(footer)

    def _render_current_page(self) -> None:
        """Rend la page PDF courante en QPixmap haute netteté."""
        total = len(self.doc)
        self.lbl_page.setText(f"Page {self.page_index + 1} / {total}")
        self.btn_prev.setEnabled(self.page_index > 0)
        self.btn_next.setEnabled(self.page_index < total - 1)

        page = self.doc[self.page_index]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(1.45, 1.45), alpha=False)
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
        self.canvas.set_page_pixmap(QPixmap.fromImage(img.copy()))

    def _prev_page(self) -> None:
        """Affiche la page précédente du PDF."""
        if self.page_index > 0:
            self.page_index -= 1
            self._render_current_page()

    def _next_page(self) -> None:
        """Affiche la page suivante du PDF."""
        if self.page_index < len(self.doc) - 1:
            self.page_index += 1
            self._render_current_page()

    def _undo_last(self) -> None:
        """Supprime le dernier rectangle tracé."""
        if self.canvas.zones:
            self.canvas.zones.pop()
            self.canvas.update()

    def _clear_all(self) -> None:
        """Supprime tous les rectangles tracés."""
        self.canvas.zones.clear()
        self.canvas.update()

    def get_zones(self) -> list[list[float]]:
        """Retourne la liste des zones normalisées validées."""
        return self.canvas.zones

    def closeEvent(self, event) -> None:  # type: ignore[override]
        """Ferme proprement le document PyMuPDF à la fermeture du dialogue."""
        self.doc.close()
        super().closeEvent(event)
