"""Dialogue moderne de rapport d'audit RGPD et contrôle qualité."""

# Imports PyQt6 pour le dialogue de bilan visuel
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

from config import APP_VERSION
from core.pdf_anonymizer import AuditReport
from ui.audit_viewer import AuditViewerDialog
from ui.icon import build_app_icon
from core.privacy import display_name, display_path, hide_detail, hide_names

def _make_stat_tile(icon: str, value: str, label: str, bg: str, border: str, fg: str) -> QFrame:
    """Crée une petite tuile statistique pastel (fidèle au studio)."""
    tile = QFrame()
    tile.setStyleSheet(
        f"QFrame {{ background-color: {bg}; border: 1px solid {border}; border-radius: 10px; }}"
    )
    lay = QVBoxLayout(tile)
    lay.setContentsMargins(12, 10, 12, 10)
    lay.setSpacing(2)

    top = QLabel(f"{icon}  {value}")
    top.setAlignment(Qt.AlignmentFlag.AlignCenter)
    top.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {fg}; background: transparent; border: none;")

    sub = QLabel(label)
    sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
    sub.setStyleSheet("font-size: 12px; font-weight: 600; color: #475569; background: transparent; border: none;")

    lay.addWidget(top)
    lay.addWidget(sub)
    return tile

class AuditReportDialog(QDialog):
    """Dialogue de synthèse moderne affiché après l'anonymisation RGPD."""

    def __init__(
        self,
        report: AuditReport,
        roster_count: int,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.report = report
        self.roster_count = roster_count
        self.setWindowTitle(f"Rapport d'audit RGPD — {display_name(report.output_file.name)} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(760, 520)
        self.setStyleSheet("QDialog { background-color: #f1f5f9; color: #0f172a; }")
        self._build_ui()

    def _build_ui(self) -> None:
        """Construit les tuiles de synthèse, le détail classe et les boutons d'action."""
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        # En-tête
        header = QHBoxLayout()
        header.setSpacing(12)
        badge = QLabel()
        badge.setPixmap(build_app_icon().pixmap(44, 44))
        badge.setFixedSize(44, 44)
        header.addWidget(badge)

        col = QVBoxLayout()
        col.setSpacing(2)
        title = QLabel("✅ Traitement RGPD terminé avec succès")
        title.setStyleSheet("font-size: 19px; font-weight: 800; color: #0f172a;")
        sub = QLabel(f"📄 Fichier généré : {display_path(self.report.output_file)}")
        sub.setStyleSheet("font-size: 13px; color: #475569;")
        col.addWidget(title)
        col.addWidget(sub)
        header.addLayout(col)
        root.addLayout(header)

        # Rangée de 4 tuiles statistiques
        tiles_row = QHBoxLayout()
        tiles_row.setSpacing(10)

        dup_total = len(self.report.exact_duplicates_removed) + len(self.report.student_duplicates_removed)
        tiles_row.addWidget(
            _make_stat_tile(
                "📄",
                f"{self.report.total_pages_final}/{self.report.total_pages_initial}",
                "Pages conservées",
                "#ffffff",
                "#cbd5e1",
                "#0f172a",
            )
        )
        tiles_row.addWidget(
            _make_stat_tile(
                "♻️",
                str(dup_total),
                "Doublons retirés",
                "#fff7ed",
                "#fdba74",
                "#c2410c",
            )
        )
        tiles_row.addWidget(
            _make_stat_tile(
                "🖼️",
                str(self.report.images_removed_count),
                "Images purgées",
                "#eff6ff",
                "#bfdbfe",
                "#1d4ed8",
            )
        )
        tiles_row.addWidget(
            _make_stat_tile(
                "⬛",
                str(self.report.redactions_applied_count),
                "Zones caviardées",
                "#f0fdf4",
                "#bbf7d0",
                "#15803d",
            )
        )
        root.addLayout(tiles_row)

        # Carte centrale : bilan détaillé et contrôle d'effectif de classe
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(10)

        self.summary_text = self._build_summary_text()
        details = QPlainTextEdit()
        details.setReadOnly(True)
        details.setPlainText(self.summary_text)
        details.setStyleSheet(
            "QPlainTextEdit { background-color: #f8fafc; color: #0f172a; border: 1px solid #e2e8f0;"
            "border-radius: 8px; padding: 10px; font-size: 14px; }"
        )
        card_layout.addWidget(details)
        root.addWidget(card, stretch=1)

        # Barre inférieure : Copier le rapport, Vérifier le PDF anonymisé, Fermer
        footer = QHBoxLayout()
        btn_copy = QPushButton("📋 Copier le bilan")
        btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px 14px; font-weight: 600; }"
            "QPushButton:hover { background-color: #f8fafc; }"
        )
        btn_copy.clicked.connect(self._copy_report)

        btn_verify = QPushButton("👁️ Vérifier le PDF anonymisé")
        btn_verify.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_verify.setStyleSheet(
            "QPushButton { background-color: #eff6ff; color: #1d4ed8; border: 1px solid #93c5fd;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 700; }"
            "QPushButton:hover { background-color: #dbeafe; }"
        )
        btn_verify.clicked.connect(self._open_viewer)

        btn_close = QPushButton("✓ Fermer")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 20px; font-weight: 700; }"
            "QPushButton:hover { background-color: #c2410c; }"
        )
        btn_close.clicked.connect(self.accept)

        footer.addWidget(btn_copy)
        footer.addWidget(btn_verify)
        footer.addStretch()
        footer.addWidget(btn_close)
        root.addLayout(footer)

    def _build_summary_text(self) -> str:
        """Génère le texte structuré du bilan d'audit."""
        lines = [
            f"• Pages initiales : {self.report.total_pages_initial}  →  Pages finales : {self.report.total_pages_final}",
            f"• Doublons exacts supprimés : {len(self.report.exact_duplicates_removed)} ({self.report.exact_duplicates_removed or 'aucun'})",
            f"• Doublons d'un même élève (2e, 3e+) : {len(self.report.student_duplicates_removed)} ({', '.join(hide_detail(d) for d in self.report.student_duplicates_removed) or 'aucun'})",
            f"• Images supprimées définitivement : {self.report.images_removed_count}",
            f"• Zones caviardées (glyphs + aperçu) : {self.report.redactions_applied_count}",
            "",
        ]
        if self.roster_count > 0:
            lines.append(
                f"📋 Contrôle liste officielle : {len(self.report.matched_students)} / {self.roster_count} élèves trouvés"
            )
            if self.report.missing_students:
                lines.append("⚠️ ÉLÈVES MANQUANTS DANS LE PDF :")
                for missing in hide_names(self.report.missing_students):
                    lines.append(f"   - {missing}")
            else:
                lines.append("🎉 Aucun élève manquant : la classe est complète.")
            if self.report.unmatched_pages:
                lines.append(f"ℹ️ Pages sans correspondance dans la liste : {self.report.unmatched_pages}")
        else:
            lines.append("ℹ️ Aucune liste d'élèves fournie (contrôle des manquants ignoré).")
        lines.append("")
        if self.report.generic_detections:
            lines.append(f"🧪 DÉTECTION GÉNÉRIQUE : {len(self.report.generic_detections)} élément(s) masqué(s) hors listes (à vérifier, données personnelles : ne pas coller dans une IA)")
            for item in self.report.generic_detections:
                lines.append(f"   - {hide_detail(item)}")
            lines.append("")
        if self.report.residual_findings or self.report.image_only_pages:
            lines.append("🔎 CONTRÔLE FINAL : points à vérifier avant tout partage")
            for finding in self.report.residual_findings:
                lines.append(f"   - {finding}")
            if self.report.image_only_pages:
                lines.append(f"   - Pages sans texte (scan) : {self.report.image_only_pages} (à vérifier visuellement)")
        else:
            lines.append("🔎 Contrôle final : aucun reste de nom, téléphone ou e-mail détecté.")
        return "\n".join(lines)

    def _copy_report(self) -> None:
        """Copie le rapport d'audit dans le presse-papiers."""
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self.summary_text)
        QMessageBox.information(self, "Copié", "Bilan d'audit copié dans le presse-papiers.")

    def _open_viewer(self) -> None:
        """Ouvre la visionneuse côte à côte sur le PDF anonymisé."""
        AuditViewerDialog(self.report.output_file, self).exec()
