"""Dialogue pédagogique animé avec schéma de flux lorsque source/sortie manquent."""

# Imports PyQt6 pour le rendu vectoriel animé et l'action rapide
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION
from ui.icon import build_app_icon

class FlowSchemaWidget(QWidget):
    """Schéma animé : PDF Source -> Moteur RGPD -> PDF Anonymisé."""

    def __init__(self, missing_src: bool, missing_dst: bool, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.missing_src = missing_src
        self.missing_dst = missing_dst
        self._phase = 0
        self.setFixedHeight(135)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._advance)
        self._timer.start(70)

    def _advance(self) -> None:
        """Fait avancer les impulsions visuelles le long des flèches."""
        self._phase = (self._phase + 1) % 30
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        """Dessine les 3 étapes du pipeline et anime les flux."""
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        box_w = 175
        box_h = 78
        y = (h - box_h) // 2

        x1 = 18
        x2 = (w - box_w) // 2
        x3 = w - box_w - 18

        # Dessin des flèches de liaison avec impulsion mobile
        for start_x, end_x, blocked in ((x1 + box_w, x2, self.missing_src), (x2 + box_w, x3, self.missing_dst)):
            mid_y = y + box_h // 2
            line_color = QColor("#fca5a5") if blocked else QColor("#94a3b8")
            p.setPen(QPen(line_color, 3, Qt.PenStyle.DashLine if blocked else Qt.PenStyle.SolidLine))
            p.drawLine(start_x + 6, mid_y, end_x - 8, mid_y)

            # Point animé qui traverse la liaison
            t = self._phase / 30.0
            dot_x = int(start_x + 6 + t * max(1, (end_x - start_x - 14)))
            p.setBrush(QColor("#e05a2b") if blocked else QColor("#16a34a"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(dot_x - 5, mid_y - 5, 10, 10)

        # Halo pulsant sur les boîtes manquantes
        pulse_alpha = 90 + int(110 * abs(15 - self._phase) / 15.0)

        nodes = [
            (x1, "📄 1. PDF Source", "Manquant !" if self.missing_src else "Prêt", self.missing_src),
            (x2, "🛡️ 2. Caviardage", "Moteur RGPD", False),
            (x3, "🔒 3. PDF Sortie", "Manquant !" if self.missing_dst else "Prêt", self.missing_dst),
        ]

        for nx, title, status, is_missing in nodes:
            if is_missing:
                p.setPen(QPen(QColor(224, 90, 43, pulse_alpha), 3))
                p.setBrush(QColor("#fff7ed"))
            else:
                p.setPen(QPen(QColor("#cbd5e1"), 2))
                p.setBrush(QColor("#ffffff"))
            p.drawRoundedRect(nx, y, box_w, box_h, 10, 10)

            p.setPen(QColor("#0f172a"))
            p.setFont(QFont("Sans", 10, QFont.Weight.Bold))
            p.drawText(nx + 8, y + 12, box_w - 16, 24, Qt.AlignmentFlag.AlignCenter, title)

            badge_color = QColor("#c2410c") if is_missing else QColor("#15803d")
            p.setPen(badge_color)
            p.setFont(QFont("Sans", 9, QFont.Weight.Bold))
            p.drawText(nx + 8, y + 40, box_w - 16, 24, Qt.AlignmentFlag.AlignCenter, status)

        p.end()

class MissingFilesDialog(QDialog):
    """Dialogue explicatif animé lorsque le PDF source ou de sortie est manquant."""

    def __init__(self, missing_src: bool, missing_dst: bool, parent: QWidget | None = None, need_anonymization: bool = False) -> None:
        super().__init__(parent)
        self.missing_src = missing_src
        self.missing_dst = missing_dst
        self.need_anonymization = need_anonymization
        self.want_pick_file = False
        self.want_run_step3 = False
        self.setWindowTitle(f"Configuration des fichiers requise ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumWidth(650)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._build_ui()

    def _build_ui(self) -> None:
        """Construit le schéma animé, les consignes claires et les boutons d'action."""
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        title = QLabel("⚠️ Action requise avant de lancer l'anonymisation")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        root.addWidget(title)

        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
        )
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(16, 14, 16, 14)
        card_lay.setSpacing(10)

        schema = FlowSchemaWidget(self.missing_src, self.missing_dst)
        card_lay.addWidget(schema)

        tips: list[str] = []
        if self.missing_src:
            tips.append("• <b>PDF Source manquant :</b> glissez-déposez votre fichier <code>.pdf</code> dans la carte 1 ou cliquez ci-dessous.")
        if self.need_anonymization:
            tips.append("• <b>Fichier RGPD inexistant :</b> le PDF anonymisé attendu à l'Étape 4 n'a pas encore été produit.")
            tips.append("• <b>Action requise :</b> lancez le traitement RGPD à l'Étape 3 pour générer <code>*_RGPD.pdf</code> et débloquer l'Exploitation.")
        elif self.missing_dst:
            tips.append("• <b>PDF de Sortie manquant :</b> il est généré automatiquement (<code>*_RGPD.pdf</code>) dès le choix de la source.")

        lbl_info = QLabel("<br>".join(tips))
        lbl_info.setWordWrap(True)
        lbl_info.setStyleSheet("font-size: 13px; color: #1e293b; background: transparent; border: none;")
        card_lay.addWidget(lbl_info)
        root.addWidget(card)

        footer = QHBoxLayout()
        if self.missing_src:
            btn_pick = QPushButton("📂 Choisir le PDF source maintenant...")
            btn_pick.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_pick.setStyleSheet(
                "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
                "border-radius: 8px; padding: 8px 16px; font-weight: 700; }"
                "QPushButton:hover { background-color: #c2410c; }"
            )
            btn_pick.clicked.connect(self._pick_and_close)
            footer.addWidget(btn_pick)

        if self.need_anonymization:
            btn_s3 = QPushButton("⚡ Aller à l'Étape 3 · Traitement...")
            btn_s3.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_s3.setStyleSheet(
                "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
                "border-radius: 8px; padding: 8px 16px; font-weight: 700; }"
                "QPushButton:hover { background-color: #c2410c; }"
            )
            btn_s3.clicked.connect(self._go_step3_and_close)
            footer.addWidget(btn_s3)
        footer.addStretch()
        btn_close = QPushButton("✓ Compris")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px 18px; font-weight: 600; }"
        )
        btn_close.clicked.connect(self.accept)
        footer.addWidget(btn_close)
        root.addLayout(footer)

    def _pick_and_close(self) -> None:
        """Indique à la fenêtre principale d'ouvrir immédiatement le sélecteur PDF."""
        self.want_pick_file = True
        self.accept()

    def _go_step3_and_close(self) -> None:
        """Indique à la fenêtre principale de basculer vers l'Étape 3."""
        self.want_run_step3 = True
        self.accept()
