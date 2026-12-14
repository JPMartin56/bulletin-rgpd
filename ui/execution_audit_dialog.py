"""Dialogue unifié combinant progression en direct (5 étapes) et rapport d'audit RGPD."""

# Imports standards et PyQt6 pour le suivi et le bilan d'exécution
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION, AppSettings
from core.pdf_anonymizer import AuditReport, process_bulletins_pdf
from core.roster import StudentRecord
from ui.audit_viewer import AuditViewerDialog
from ui.icon import build_app_icon

STEP_TITLES = {
    1: "Étape 1 : Détection et suppression des pages en double",
    2: "Étape 2 : Suppression des doublons d'un même élève (2e, 3e+)",
    3: "Étape 3 : Caviardage des noms des élèves et des collègues",
    4: "Étape 4 : Suppression physique de toutes les images",
    5: "Étape 5 : Caviardage téléphones, emails, établissement et zones aperçu",
}

def _make_stat_tile(icon: str, label: str, bg: str, border: str, fg: str) -> tuple[QFrame, QLabel]:
    """Crée une tuile statistique pastel et retourne (cadre, label_valeur)."""
    tile = QFrame()
    tile.setStyleSheet(
        f"QFrame {{ background-color: {bg}; border: 1px solid {border}; border-radius: 10px; }}"
    )
    lay = QVBoxLayout(tile)
    lay.setContentsMargins(10, 8, 10, 8)
    lay.setSpacing(2)

    val_lbl = QLabel(f"{icon}  —")
    val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    val_lbl.setStyleSheet(f"font-size: 17px; font-weight: 800; color: {fg}; background: transparent; border: none;")

    sub_lbl = QLabel(label)
    sub_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    sub_lbl.setStyleSheet("font-size: 12px; font-weight: 600; color: #475569; background: transparent; border: none;")

    lay.addWidget(val_lbl)
    lay.addWidget(sub_lbl)
    return tile, val_lbl

class ExecutionAuditDialog(QDialog):
    """Fenêtre unifiée : progression des 5 étapes puis rapport d'audit complet."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.report: AuditReport | None = None
        self.roster_count: int = 0
        self.setWindowTitle(f"Exécution & Rapport d'audit RGPD ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(860, 680)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._step_labels: dict[int, tuple[QLabel, QLabel]] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        """Construit la vue unifiée (Progression + Tuiles + Bilan + Vérification)."""
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        # En-tête dynamique
        header = QHBoxLayout()
        header.setSpacing(12)
        badge = QLabel()
        badge.setPixmap(build_app_icon().pixmap(42, 42))
        badge.setFixedSize(42, 42)
        header.addWidget(badge)

        col = QVBoxLayout()
        col.setSpacing(2)
        self.header_title = QLabel("⚡ Exécution du pipeline d'anonymisation RGPD...")
        self.header_title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        self.header_sub = QLabel("Traitement en cours, veuillez patienter...")
        self.header_sub.setStyleSheet("font-size: 12px; color: #475569;")
        col.addWidget(self.header_title)
        col.addWidget(self.header_sub)
        header.addLayout(col)
        root.addLayout(header)

        # Barre de progression globale
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setMinimumHeight(22)
        self.progress_bar.setStyleSheet(
            "QProgressBar { background-color: #ffffff; border: 1px solid #cbd5e1; "
            "border-radius: 8px; text-align: center; font-weight: 700; color: #0f172a; }"
            "QProgressBar::chunk { background-color: #e05a2b; border-radius: 7px; }"
        )
        root.addWidget(self.progress_bar)

        # Carte 1 : Checklist des 5 étapes (largeur généreuse, aucune troncature)
        steps_card = QFrame()
        steps_card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
        )
        steps_lay = QVBoxLayout(steps_card)
        steps_lay.setContentsMargins(16, 12, 16, 12)
        steps_lay.setSpacing(8)

        for idx, label_txt in STEP_TITLES.items():
            row = QHBoxLayout()
            lbl_step = QLabel(f"⏳  {label_txt}")
            lbl_step.setStyleSheet("font-weight: 600; font-size: 13px; color: #475569; border: none;")
            lbl_detail = QLabel("En attente")
            lbl_detail.setStyleSheet("font-size: 12px; color: #94a3b8; border: none;")
            row.addWidget(lbl_step)
            row.addStretch()
            row.addWidget(lbl_detail)
            steps_lay.addLayout(row)
            self._step_labels[idx] = (lbl_step, lbl_detail)

        root.addWidget(steps_card)

        # Rangée des 4 tuiles statistiques (remplie dès la fin du pipeline)
        tiles_row = QHBoxLayout()
        tiles_row.setSpacing(10)
        t_pages, self.val_pages = _make_stat_tile("📄", "Pages conservées", "#ffffff", "#cbd5e1", "#0f172a")
        t_dups, self.val_dups = _make_stat_tile("♻️", "Doublons retirés", "#fff7ed", "#fdba74", "#c2410c")
        t_imgs, self.val_imgs = _make_stat_tile("🖼️", "Images purgées", "#eff6ff", "#bfdbfe", "#1d4ed8")
        t_reds, self.val_reds = _make_stat_tile("⬛", "Zones caviardées", "#f0fdf4", "#bbf7d0", "#15803d")
        tiles_row.addWidget(t_pages)
        tiles_row.addWidget(t_dups)
        tiles_row.addWidget(t_imgs)
        tiles_row.addWidget(t_reds)
        root.addLayout(tiles_row)

        # Carte 2 : Rapport d'audit détaillé et contrôle de la classe
        report_card = QFrame()
        report_card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
        )
        rep_lay = QVBoxLayout(report_card)
        rep_lay.setContentsMargins(14, 12, 14, 12)
        self.details_view = QPlainTextEdit()
        self.details_view.setReadOnly(True)
        self.details_view.setPlaceholderText("Le bilan détaillé et le contrôle d'effectif s'afficheront ici...")
        self.details_view.setStyleSheet(
            "QPlainTextEdit { background-color: #f8fafc; color: #0f172a; border: 1px solid #e2e8f0;"
            "border-radius: 8px; padding: 8px; font-size: 13px; }"
        )
        rep_lay.addWidget(self.details_view)
        root.addWidget(report_card, stretch=1)

        # Barre inférieure d'actions (activée à la fin du traitement)
        footer = QHBoxLayout()
        self.btn_copy = QPushButton("📋 Copier le bilan")
        self.btn_copy.setEnabled(False)
        self.btn_copy.clicked.connect(self._copy_report)

        self.btn_verify = QPushButton("👁️ Vérifier le PDF anonymisé")
        self.btn_verify.setEnabled(False)
        self.btn_verify.setStyleSheet(
            "QPushButton { background-color: #eff6ff; color: #1d4ed8; border: 1px solid #93c5fd;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 700; }"
        )
        self.btn_verify.clicked.connect(self._open_viewer)

        self.btn_close = QPushButton("✓ Fermer")
        self.btn_close.setEnabled(False)
        self.btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 20px; font-weight: 700; }"
        )
        self.btn_close.clicked.connect(self.accept)

        footer.addWidget(self.btn_copy)
        footer.addWidget(self.btn_verify)
        footer.addStretch()
        footer.addWidget(self.btn_close)
        root.addLayout(footer)

    def _on_progress(self, step: int, status: str, pct: int, detail: str) -> None:
        """Met à jour la barre de progression et chaque étape en direct."""
        self.progress_bar.setValue(pct)
        if step in self._step_labels:
            lbl_step, lbl_detail = self._step_labels[step]
            base_title = STEP_TITLES[step]
            if status == "running":
                lbl_step.setText(f"🔄  {base_title}")
                lbl_step.setStyleSheet("font-weight: 700; font-size: 13px; color: #c2410c; border: none;")
                lbl_detail.setText(detail)
                lbl_detail.setStyleSheet("font-size: 12px; color: #c2410c; border: none;")
            else:
                lbl_step.setText(f"✅  {base_title}")
                lbl_step.setStyleSheet("font-weight: 700; font-size: 13px; color: #15803d; border: none;")
                lbl_detail.setText(detail)
                lbl_detail.setStyleSheet("font-size: 12px; font-weight: 600; color: #15803d; border: none;")
        QApplication.processEvents()

    def execute_and_display(
        self,
        input_pdf: Path,
        output_pdf: Path,
        roster: list[StudentRecord],
        settings: AppSettings,
        teachers: list[StudentRecord],
    ) -> AuditReport:
        """Exécute les 5 étapes en direct puis affiche le rapport final dans la même fenêtre."""
        self.roster_count = len(roster)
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
        self.report = report
        self._populate_final_report(report)
        self.exec()
        return report

    def show_existing_report(self, report: AuditReport, roster_count: int) -> None:
        """Affiche directement un rapport déjà calculé (bouton Dernier rapport)."""
        self.report = report
        self.roster_count = roster_count
        self.progress_bar.setValue(100)
        for idx, (lbl_step, lbl_detail) in self._step_labels.items():
            lbl_step.setText(f"✅  {STEP_TITLES[idx]}")
            lbl_step.setStyleSheet("font-weight: 700; font-size: 13px; color: #15803d; border: none;")
            lbl_detail.setText("Validé")
            lbl_detail.setStyleSheet("font-size: 12px; font-weight: 600; color: #15803d; border: none;")
        self._populate_final_report(report)
        self.exec()

    def _populate_final_report(self, report: AuditReport) -> None:
        """Remplit les tuiles, le bilan détaillé et déverrouille les boutons finaux."""
        self.header_title.setText("✅ Traitement RGPD terminé avec succès")
        self.header_sub.setText(f"📄 Fichier généré : {report.output_file}")

        dup_total = len(report.exact_duplicates_removed) + len(report.student_duplicates_removed)
        self.val_pages.setText(f"📄  {report.total_pages_final}/{report.total_pages_initial}")
        self.val_dups.setText(f"♻️  {dup_total}")
        self.val_imgs.setText(f"🖼️  {report.images_removed_count}")
        self.val_reds.setText(f"⬛  {report.redactions_applied_count}")

        lines = [
            f"• Pages initiales : {report.total_pages_initial}  →  Pages finales : {report.total_pages_final}",
            f"• Doublons exacts supprimés : {len(report.exact_duplicates_removed)} ({report.exact_duplicates_removed or 'aucun'})",
            f"• Doublons d'un même élève (2e, 3e+) : {len(report.student_duplicates_removed)} ({', '.join(report.student_duplicates_removed) or 'aucun'})",
            f"• Images supprimées définitivement : {report.images_removed_count}",
            f"• Zones caviardées (glyphs + aperçu) : {report.redactions_applied_count}",
            "",
        ]
        if self.roster_count > 0:
            lines.append(
                f"📋 Contrôle liste officielle : {len(report.matched_students)} / {self.roster_count} élèves trouvés"
            )
            if report.missing_students:
                lines.append("⚠️ ÉLÈVES MANQUANTS DANS LE PDF :")
                for missing in report.missing_students:
                    lines.append(f"   - {missing}")
            else:
                lines.append("🎉 Aucun élève manquant : la classe est complète.")
            if report.unmatched_pages:
                lines.append(f"ℹ️ Pages sans correspondance dans la liste : {report.unmatched_pages}")
        else:
            lines.append("ℹ️ Aucune liste d'élèves fournie (contrôle des manquants ignoré).")

        self.details_view.setPlainText("\n".join(lines))
        self.btn_copy.setEnabled(True)
        self.btn_verify.setEnabled(True)
        self.btn_close.setEnabled(True)

    def _copy_report(self) -> None:
        """Copie le rapport d'audit dans le presse-papiers."""
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self.details_view.toPlainText())
        QMessageBox.information(self, "Copié", "Bilan d'audit copié dans le presse-papiers.")

    def _open_viewer(self) -> None:
        """Ouvre la visionneuse côte à côte sur le PDF anonymisé."""
        if self.report is not None:
            AuditViewerDialog(self.report.output_file, self).exec()
