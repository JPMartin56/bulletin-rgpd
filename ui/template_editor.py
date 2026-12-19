"""Éditeur visuel multi-formes (Rectangle, Cercle, Polygone, Gomme, Suppression)."""

# Imports standards et PyQt6/PyMuPDF pour le dessin interactif de formes RGPD
import math
from pathlib import Path
from PyQt6.QtCore import QPoint, QRect, Qt
from PyQt6.QtGui import (
    QColor,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
    QPolygon,
)
from PyQt6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)
import pymupdf

from config import APP_VERSION
from ui.icon import build_app_icon
from core.privacy import display_name

class PageCanvas(QLabel):
    """Canevas interactif supportant Rectangle, Cercle, Polygone, Gomme et Suppression."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.shapes: list[dict] = []
        self.tool: str = "rect"
        self.eraser_px: int = 18
        self._base_pixmap: QPixmap | None = None
        self._drag_start: QPoint | None = None
        self._drag_current: QPoint | None = None
        self._poly_points: list[QPoint] = []
        self._eraser_points: list[QPoint] = []
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

    def set_tool(self, tool_name: str) -> None:
        """Change l'outil actif et réinitialise tout tracé en cours."""
        self.tool = tool_name
        self._drag_start = None
        self._drag_current = None
        self._poly_points.clear()
        self._eraser_points.clear()
        self.setCursor(
            Qt.CursorShape.PointingHandCursor
            if tool_name == "delete"
            else Qt.CursorShape.CrossCursor
        )
        self.update()

    def set_page_pixmap(self, pixmap: QPixmap) -> None:
        """Charge l'image rendue de la page courante."""
        self._base_pixmap = pixmap
        self.setFixedSize(pixmap.size())
        self.update()

    def _to_norm(self, pt: QPoint) -> list[float]:
        """Convertit un QPoint pixel en coordonnées normalisées [0.0..1.0]."""
        w = max(1, self._base_pixmap.width() if self._base_pixmap else 1)
        h = max(1, self._base_pixmap.height() if self._base_pixmap else 1)
        return [
            round(max(0.0, min(1.0, pt.x() / w)), 4),
            round(max(0.0, min(1.0, pt.y() / h)), 4),
        ]

    def _shape_contains(self, item: dict, pt: QPoint) -> bool:
        """Vérifie si le point cliqué touche une forme enregistrée (pour suppression)."""
        if self._base_pixmap is None:
            return False
        w = self._base_pixmap.width()
        h = self._base_pixmap.height()
        kind = item.get("type", "rect")
        coords = item.get("coords", [])
        if kind in {"rect", "ellipse"} and len(coords) == 4:
            r = QRect(
                int(coords[0] * w),
                int(coords[1] * h),
                int((coords[2] - coords[0]) * w),
                int((coords[3] - coords[1]) * h),
            ).adjusted(-6, -6, 6, 6)
            return r.contains(pt)
        if kind == "polygon" and len(coords) >= 3:
            poly = QPolygon([QPoint(int(c[0] * w), int(c[1] * h)) for c in coords])
            return poly.containsPoint(pt, Qt.FillRule.OddEvenFill)
        if kind == "eraser" and coords:
            rad = max(8, int(float(item.get("radius", 0.015)) * w) + 6)
            for c in coords:
                cx, cy = int(c[0] * w), int(c[1] * h)
                if math.hypot(pt.x() - cx, pt.y() - cy) <= rad:
                    return True
        return False

    def _finish_polygon(self) -> None:
        """Valide et enregistre le polygone si au moins 3 sommets ont été posés."""
        if len(self._poly_points) >= 3:
            norm_pts = [self._to_norm(p) for p in self._poly_points]
            self.shapes.append({"type": "polygon", "coords": norm_pts})
        self._poly_points.clear()
        self.update()

    def keyPressEvent(self, event: QKeyEvent | None) -> None:
        """Valide un polygone avec Entrée ou annule le tracé avec Échap."""
        if event is not None:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.tool == "polygon":
                self._finish_polygon()
                return
            if event.key() == Qt.Key.Key_Escape:
                self._poly_points.clear()
                self._drag_start = None
                self._eraser_points.clear()
                self.update()
                return
        super().keyPressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent | None) -> None:
        """Ferme automatiquement un polygone au double-clic."""
        if self.tool == "polygon" and len(self._poly_points) >= 3:
            self._finish_polygon()
            return
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event: QMouseEvent | None) -> None:
        """Gère le clic selon l'outil actif (Rectangle, Cercle, Polygone, Gomme, Supprimer)."""
        if event is None or self._base_pixmap is None:
            return
        pos = event.position().toPoint()

        if self.tool == "delete" and event.button() == Qt.MouseButton.LeftButton:
            for idx in range(len(self.shapes) - 1, -1, -1):
                if self._shape_contains(self.shapes[idx], pos):
                    self.shapes.pop(idx)
                    self.update()
                    return
            return

        if self.tool == "polygon":
            if event.button() == Qt.MouseButton.LeftButton:
                self._poly_points.append(pos)
                self.update()
            elif event.button() == Qt.MouseButton.RightButton:
                self._finish_polygon()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            if self.tool == "eraser":
                self._eraser_points = [pos]
            else:
                self._drag_start = pos
                self._drag_current = pos
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent | None) -> None:
        """Met à jour l'aperçu en cours de tracé."""
        if event is None or self._base_pixmap is None:
            return
        pos = event.position().toPoint()
        if self.tool == "eraser" and self._eraser_points:
            if math.hypot(pos.x() - self._eraser_points[-1].x(), pos.y() - self._eraser_points[-1].y()) >= 4:
                self._eraser_points.append(pos)
                self.update()
        elif self._drag_start is not None:
            self._drag_current = pos
            self.update()
        elif self.tool == "polygon" and self._poly_points:
            self._drag_current = pos
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent | None) -> None:
        """Finalise la forme géométrique au relâchement du bouton gauche."""
        if event is None or event.button() != Qt.MouseButton.LeftButton or self._base_pixmap is None:
            return
        w = max(1, self._base_pixmap.width())
        h = max(1, self._base_pixmap.height())

        if self.tool == "eraser" and self._eraser_points:
            norm_pts = [self._to_norm(p) for p in self._eraser_points]
            r_norm = round(self.eraser_px / w, 4)
            self.shapes.append({"type": "eraser", "coords": norm_pts, "radius": r_norm})
            self._eraser_points.clear()
            self.update()
            return

        if self._drag_start is not None and self._drag_current is not None and self.tool in {"rect", "ellipse"}:
            rect = QRect(self._drag_start, self._drag_current).normalized()
            self._drag_start = None
            self._drag_current = None
            if rect.width() >= 8 and rect.height() >= 8:
                coords = [
                    round(max(0.0, min(1.0, rect.left() / w)), 4),
                    round(max(0.0, min(1.0, rect.top() / h)), 4),
                    round(max(0.0, min(1.0, rect.right() / w)), 4),
                    round(max(0.0, min(1.0, rect.bottom() / h)), 4),
                ]
                self.shapes.append({"type": self.tool, "coords": coords})
            self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        """Dessine la page PDF puis superpose toutes les formes géométriques."""
        super().paintEvent(event)
        if self._base_pixmap is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.drawPixmap(0, 0, self._base_pixmap)

        w = self._base_pixmap.width()
        h = self._base_pixmap.height()

        painter.setPen(QPen(QColor("#dc2626"), 2))
        painter.setBrush(QColor(220, 38, 38, 65))

        for idx, item in enumerate(self.shapes, start=1):
            kind = item.get("type", "rect")
            coords = item.get("coords", [])
            if kind == "rect" and len(coords) == 4:
                r = QRect(
                    int(coords[0] * w),
                    int(coords[1] * h),
                    int((coords[2] - coords[0]) * w),
                    int((coords[3] - coords[1]) * h),
                )
                painter.drawRect(r)
                painter.drawText(r.topLeft() + QPoint(5, 16), f"#{idx}")
            elif kind == "ellipse" and len(coords) == 4:
                r = QRect(
                    int(coords[0] * w),
                    int(coords[1] * h),
                    int((coords[2] - coords[0]) * w),
                    int((coords[3] - coords[1]) * h),
                )
                painter.drawEllipse(r)
                painter.drawText(r.center() + QPoint(-8, 5), f"#{idx}")
            elif kind == "polygon" and len(coords) >= 3:
                poly = QPolygon([QPoint(int(c[0] * w), int(c[1] * h)) for c in coords])
                painter.drawPolygon(poly)
                painter.drawText(poly.boundingRect().center(), f"#{idx}")
            elif kind == "eraser" and coords:
                rad = max(4, int(float(item.get("radius", 0.015)) * w))
                painter.setPen(Qt.PenStyle.NoPen)
                for c in coords:
                    painter.drawEllipse(QPoint(int(c[0] * w), int(c[1] * h)), rad, rad)
                painter.setPen(QPen(QColor("#dc2626"), 2))

        # Tracé en cours (Rectangle, Cercle, Polygone, Gomme)
        painter.setPen(QPen(QColor("#e05a2b"), 2, Qt.PenStyle.DashLine))
        painter.setBrush(QColor(224, 90, 43, 55))
        if self._drag_start is not None and self._drag_current is not None:
            r_live = QRect(self._drag_start, self._drag_current).normalized()
            if self.tool == "rect":
                painter.drawRect(r_live)
            elif self.tool == "ellipse":
                painter.drawEllipse(r_live)
        if self.tool == "polygon" and self._poly_points:
            pts = list(self._poly_points)
            if self._drag_current is not None:
                pts.append(self._drag_current)
            painter.drawPolyline(QPolygon(pts))
            for pt in self._poly_points:
                painter.drawEllipse(pt, 4, 4)
        if self.tool == "eraser" and self._eraser_points:
            painter.setPen(Qt.PenStyle.NoPen)
            for pt in self._eraser_points:
                painter.drawEllipse(pt, self.eraser_px, self.eraser_px)

        painter.end()

class TemplateEditorDialog(QDialog):
    """Fenêtre interactive multi-outils pour sélectionner les zones à caviarder."""

    def __init__(
        self,
        pdf_path: Path,
        initial_shapes: list[dict],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.pdf_path = pdf_path
        self.doc = pymupdf.open(str(pdf_path))
        self.page_index = 0
        self.setWindowTitle(f"Gabarit visuel RGPD — {display_name(pdf_path.name)} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.resize(1040, 860)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._build_ui()
        self.canvas.shapes = [dict(s) for s in initial_shapes]
        self._render_current_page()

    def _build_ui(self) -> None:
        """Construit la palette d'outils, la page défilable et les boutons."""
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(10)

        # Barre d'outils de dessin + navigation de page
        tools_row = QHBoxLayout()
        tools_row.setSpacing(6)
        self.tool_group = QButtonGroup(self)
        self.tool_group.setExclusive(True)

        tool_specs = [
            ("rect", "▭ Rectangle", "Tracer un cadre rectangulaire"),
            ("ellipse", "◯ Cercle", "Tracer un cercle ou une ellipse"),
            ("polygon", "⬠ Polygone", "Cliquer chaque sommet (double-clic ou clic droit pour fermer)"),
            ("eraser", "🧽 Gomme", "Maintenir le clic gauche pour effacer librement"),
            ("delete", "🖱️ Supprimer forme", "Cliquer sur une forme existante pour la supprimer"),
        ]
        for tid, label, tip in tool_specs:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setToolTip(tip)
            if tid == "rect":
                btn.setChecked(True)
            btn.setStyleSheet(
                "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
                "border-radius: 7px; padding: 6px 11px; font-weight: 600; }"
                "QPushButton:checked { background-color: #fff7ed; color: #c2410c; border: 2px solid #e05a2b; }"
            )
            btn.clicked.connect(lambda _chk, t=tid: self.canvas.set_tool(t))
            self.tool_group.addButton(btn)
            tools_row.addWidget(btn)

        tools_row.addWidget(QLabel("Taille gomme :"))
        self.spin_eraser = QSpinBox()
        self.spin_eraser.setRange(6, 60)
        self.spin_eraser.setValue(18)
        self.spin_eraser.setSuffix(" px")
        self.spin_eraser.valueChanged.connect(lambda val: setattr(self.canvas, "eraser_px", int(val)))
        tools_row.addWidget(self.spin_eraser)
        tools_row.addStretch()

        self.btn_prev = QPushButton("◀")
        self.btn_prev.clicked.connect(self._prev_page)
        self.lbl_page = QLabel("1/1")
        self.lbl_page.setStyleSheet("font-weight: 700; padding: 0 6px;")
        self.btn_next = QPushButton("▶")
        self.btn_next.clicked.connect(self._next_page)

        tools_row.addWidget(self.btn_prev)
        tools_row.addWidget(self.lbl_page)
        tools_row.addWidget(self.btn_next)
        root.addLayout(tools_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(False)
        scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll.setStyleSheet(
            "QScrollArea { background-color: #cbd5e1; border: 1px solid #94a3b8; border-radius: 10px; }"
        )
        self.canvas = PageCanvas()
        scroll.setWidget(self.canvas)
        root.addWidget(scroll, stretch=1)

        footer = QHBoxLayout()
        btn_undo = QPushButton("↩️ Annuler dernière")
        btn_undo.clicked.connect(self._undo_last)
        btn_clear = QPushButton("🗑️ Tout effacer")
        btn_clear.clicked.connect(self._clear_all)
        btn_cancel = QPushButton("✕ Annuler")
        btn_cancel.clicked.connect(self.reject)

        btn_ok = QPushButton("✓ Appliquer ces formes à tout le PDF")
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

    # Rendu de la page PDF prétraitée pour le tracé des masques visuels
    def _render_current_page(self) -> None:
        """Rend la page PDF courante en QPixmap haute netteté."""
        total = len(self.doc)
        self.lbl_page.setText(f"{self.page_index + 1}/{total}")
        self.btn_prev.setEnabled(self.page_index > 0)
        self.btn_next.setEnabled(self.page_index < total - 1)

        page = self.doc[self.page_index]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(1.45, 1.45), alpha=False)
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
        self.canvas.set_page_pixmap(QPixmap.fromImage(img.copy()))

    # Navigation vers la page précédente du PDF prétraité
    def _prev_page(self) -> None:
        if self.page_index > 0:
            self.page_index -= 1
            self._render_current_page()

    # Navigation vers la page suivante du PDF prétraité
    def _next_page(self) -> None:
        if self.page_index < len(self.doc) - 1:
            self.page_index += 1
            self._render_current_page()

    # Annulation du dernier masque visuel tracé à la souris
    def _undo_last(self) -> None:
        if self.canvas.shapes:
            self.canvas.shapes.pop()
            self.canvas.update()

    # Effacement complet des zones visuelles personnalisées
    def _clear_all(self) -> None:
        self.canvas.shapes.clear()
        self.canvas.update()

    def get_shapes(self) -> list[dict]:
        """Retourne la liste des formes géométriques validées."""
        return self.canvas.shapes

    def close_doc(self) -> None:
        """Libère immédiatement le descripteur PyMuPDF (indispensable sous Windows)."""
        doc = getattr(self, "doc", None)
        if doc is not None and not getattr(doc, "is_closed", False):
            doc.close()
        self.doc = None

    def done(self, result: int) -> None:  # type: ignore[override]
        self.close_doc()
        super().done(result)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self.close_doc()
        super().closeEvent(event)
