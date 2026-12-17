"""Dialogue de progression en temps réel avec validation étape par étape."""

# Imports standards et PyQt6 pour le suivi en direct du pipeline RGPD
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION, AppSettings
from core.pdf_anonymizer import AuditReport, process_bulletins_pdf
from core.roster import StudentRecord
from ui.icon import build_app_icon

STEP_TITLES = {
    1: "Étape 1 : Détection et suppression des pages en double",
    2: "Étape 2 : Suppression des doublons d'un même élève (2e, 3e+)",
    3: "Étape 3 : Caviardage des noms des élèves et des collègues",
    4: "Étape 4 : Suppression physique de toutes les images",
    5: "Étape 5 : Caviardage téléphones, emails, établissement et zones aperçu",
}

class ProgressExecutionDialog(QDialog):
    """Affiche une barre de progression et valide chaque étape en direct."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Anonymisation RGPD en cours ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumWidth(680)
        self.setModal(True)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._step_labels: dict[int, tuple[QLabel, QLabel]] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        """Construit la barre de progression et la checklist des 5 étapes."""
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        title = QLabel("⚡ Exécution du pipeline d'anonymisation RGPD")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        root.addWidget(title)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setMinimumHeight(24)
        self.progress_bar.setStyleSheet(
            "QProgressBar { background-color: #ffffff; border: 1px solid #cbd5e1; "
            "border-radius: 8px; text-align: center; font-weight: 700; color: #0f172a; }"
            "QProgressBar::chunk { background-color: #e05a2b; border-radius: 7px; }"
        )
        root.addWidget(self.progress_bar)

        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
        )
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(16, 14, 16, 14)
        card_lay.setSpacing(10)

        for idx, label_txt in STEP_TITLES.items():
            row = QHBoxLayout()
            lbl_step = QLabel(f"⏳  {label_txt}")
            lbl_step.setStyleSheet("font-weight: 600; color: #475569; border: none;")
            lbl_detail = QLabel("En attente")
            lbl_detail.setStyleSheet("font-size: 12px; color: #94a3b8; border: none;")
            row.addWidget(lbl_step, stretch=1)
            row.addWidget(lbl_detail)
            card_lay.addLayout(row)
            self._step_labels[idx] = (lbl_step, lbl_detail)

        root.addWidget(card)

    # Mise à jour visuelle de l'étape en cours dans la barre de progression
    def _on_progress(self, step: int, status: str, pct: int, detail: str) -> None:
        """Met à jour visuellement l'étape courante et rafraîchit l'interface."""
        self.progress_bar.setValue(pct)
        if step in self._step_labels:
            lbl_step, lbl_detail = self._step_labels[step]
            base_title = STEP_TITLES[step]
            if status == "running":
                lbl_step.setText(f"🔄  {base_title}")
                lbl_step.setStyleSheet("font-weight: 700; color: #c2410c; border: none;")
                lbl_detail.setText(detail)
                lbl_detail.setStyleSheet("font-size: 12px; color: #c2410c; border: none;")
            else:
                lbl_step.setText(f"✅  {base_title}")
                lbl_step.setStyleSheet("font-weight: 700; color: #15803d; border: none;")
                lbl_detail.setText(detail)
                lbl_detail.setStyleSheet("font-size: 12px; font-weight: 600; color: #15803d; border: none;")
        QApplication.processEvents()

    def run_pipeline(
        self,
        input_pdf: Path,
        output_pdf: Path,
        roster: list[StudentRecord],
        settings: AppSettings,
        teachers: list[StudentRecord],
    ) -> AuditReport:
        """Lance le moteur PDF en affichant la progression en direct."""
        self.show()
        QApplication.processEvents()
        report = process_bulletins_pdf(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            roster=roster,
            settings=settings,
            teachers=teachers,
            apply_custom_zones=True,
            progress_cb=self._on_progress,
        )
        self.accept()
        return report
