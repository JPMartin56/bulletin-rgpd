"""Dialogue unifié combinant progression en direct (orange -> vert) et rapport HTML."""

# Imports standards et PyQt6 pour le suivi et le bilan visuel RGPD
import html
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
    QProgressBar,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION, AppSettings
from core.pdf_anonymizer import AuditReport, process_bulletins_pdf
from core.roster import StudentRecord
from ui.audit_viewer import AuditViewerDialog
from ui.icon import build_app_icon
from ui.tooltips import fmt_tip
from core.privacy import display_name, display_path, hide_detail, hide_names
from ui.theme import repolish

STEP_TITLES = {
    1: "Étape 1 : Détection et suppression des pages en double",
    2: "Étape 2 : Suppression des doublons d'un même élève (2e, 3e+)",
    3: "Étape 3 : Caviardage des noms des élèves et des collègues",
    4: "Étape 4 : Suppression physique de toutes les images",
    5: "Étape 5 : Caviardage téléphones, emails, établissement et zones aperçu",
}

def _make_stat_tile(icon: str, label: str, kind: str) -> tuple[QFrame, QLabel]:
    """Crée une tuile statistique (kind : Neutral, Warning, Info ou Success) et retourne (cadre, label_valeur)."""
    tile = QFrame()
    tile.setObjectName(f"Tile{kind}")
    lay = QVBoxLayout(tile)
    lay.setContentsMargins(10, 8, 10, 8)
    lay.setSpacing(2)

    val_lbl = QLabel(f"{icon}  —")
    val_lbl.setObjectName(f"TileVal{kind}")
    val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    val_lbl.setStyleSheet("font-size: 17px; font-weight: 800; background: transparent; border: none;")

    sub_lbl = QLabel(label)
    sub_lbl.setObjectName("TileSub")
    sub_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    sub_lbl.setStyleSheet("font-size: 12px; font-weight: 600; background: transparent; border: none;")

    lay.addWidget(val_lbl)
    lay.addWidget(sub_lbl)
    return tile, val_lbl


def _sty(widget: QWidget, name: str, css: str) -> None:
    """Applique un nom d'objet (couleurs issues du thème) et une mise en forme sans couleur."""
    widget.setObjectName(name)
    widget.setStyleSheet(css)
    repolish(widget)


def _generic_block(detections: list[str]) -> str:
    """Bloc HTML résumant la détection générique par catégorie, avec au plus 5 lignes de détail."""
    counts: dict[str, int] = {}
    for d in detections:
        head = d.split(" : ", 1)[0]
        cat = head.split(" · ", 1)[1] if " · " in head else head
        counts[cat] = counts.get(cat, 0) + 1
    summary = " · ".join(f"{n} {html.escape(c)}" for c, n in counts.items())
    shown = [html.escape(hide_detail(g)) for g in detections[:5]]
    if len(detections) > 5:
        shown.append(f"… et {len(detections) - 5} autre(s)")
    lis = "".join(f"<li>{g}</li>" for g in shown)
    return (
        "<div style='color:#0f172a; background:#fff7ed; border-left:4px solid #e05a2b; padding:8px 12px; border-radius:6px; margin-bottom:10px;'>"
        f"<b style='color:#c2410c;'>🧪 Détection générique : {len(detections)} élément(s) masqué(s) hors listes</b>"
        f"<br>{summary}"
        "<br><i>Vérifiez qu'aucun mot légitime n'a été masqué. Le détail complet (copier le bilan) contient des données "
        "personnelles : ne le collez pas dans une IA.</i>"
        f"<ul style='margin:4px 0 0 18px; color:#7c2d12;'>{lis}</ul></div>"
    )


class ExecutionAuditDialog(QDialog):
    """Fenêtre unifiée : progression orange en cours -> verte à la fin + rapport HTML."""

    def __init__(self, parent: QWidget | None = None, embedded: bool = False) -> None:
        super().__init__(parent)
        self.embedded = embedded
        self.setObjectName("AuditDialog")
        self.report: AuditReport | None = None
        self.roster_count: int = 0
        self.setWindowTitle(f"Exécution & Rapport d'audit RGPD ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        if embedded:
            self.setWindowFlags(Qt.WindowType.Widget)
            self.setStyleSheet("QDialog#AuditDialog { background-color: transparent; }")
        else:
            self.setFixedSize(900, 720)

        self._step_labels: dict[int, tuple[QLabel, QLabel]] = {}
        self._build_ui()
        if embedded:
            self.btn_close.hide()
            self.btn_copy.hide()
            self.btn_verify.hide()
            self.header_title.setText("Pipeline d'anonymisation RGPD prêt")
            self.header_sub.setText("Cliquez sur « Lancer l'anonymisation RGPD complète » ci-dessous pour démarrer.")

    def _set_progress_theme(self, completed: bool) -> None:
        """Passe la barre de progression (et la pastille d'en-tête) en couleur d'accent (en cours) ou en vert (terminé)."""
        self.progress_bar.setProperty("done", "yes" if completed else "no")
        repolish(self.progress_bar)
        if hasattr(self, "header_badge"):
            self.header_badge.setObjectName("BadgeSuccess" if completed else "BadgeAccent")
            repolish(self.header_badge)

    def _set_title_state(self, state: str) -> None:
        """Titre d'en-tête : orange (en cours) ou vert (terminé), couleurs issues du thème."""
        _sty(self.header_title, "AuditTitleDone" if state == "done" else "AuditTitleRun", "font-size: 18px; font-weight: 800;")

    # Construction du panneau de suivi des 5 passes RGPD et du bilan d'audit
    # Affiche la progression en direct puis le rapport de complétude par élève
    def _build_ui(self) -> None:
        """Construit la vue unifiée (Progression + Tuiles + Rapport HTML + Vérification)."""
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0) if self.embedded else root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(12)
        self.header_badge = QLabel("🛡️")
        self.header_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.header_badge.setFixedSize(44, 44)
        self.header_badge.setObjectName("BadgeAccent")
        self.header_badge.setStyleSheet("font-size: 22px; border-radius: 11px;")
        header.addWidget(self.header_badge)

        col = QVBoxLayout()
        col.setSpacing(2)
        self.header_title = QLabel("Exécution du pipeline d'anonymisation RGPD...")
        self._set_title_state("run")
        self.header_sub = QLabel("Traitement en cours, veuillez patienter...")
        self.header_sub.setObjectName("AuditSub")
        self.header_sub.setStyleSheet("font-size: 12px;")
        col.addWidget(self.header_title)
        col.addWidget(self.header_sub)
        header.addLayout(col)
        root.addLayout(header)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setObjectName("AuditBar")
        self.progress_bar.setMinimumHeight(24)
        self._set_progress_theme(completed=False)
        root.addWidget(self.progress_bar)

        self.btn_inline_run = QPushButton("⚡ Lancer l'anonymisation RGPD complète")
        self.btn_inline_run.setObjectName("PrimaryAction")
        self.btn_inline_run.setMinimumHeight(44)
        self.btn_inline_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_inline_run.setStyleSheet("font-size: 14px; font-weight: 800;")
        self.btn_inline_run.setVisible(self.embedded)
        self.btn_inline_run.setToolTip(fmt_tip("⚡ Lancer l'anonymisation RGPD", "Exécute les 5 étapes de nettoyage irréversible et génère le PDF anonymisé."))
        root.addWidget(self.btn_inline_run)

        steps_card = QFrame()
        steps_card.setObjectName("AuditCard")
        steps_lay = QVBoxLayout(steps_card)
        steps_lay.setContentsMargins(16, 12, 16, 12)
        steps_lay.setSpacing(7)

        for idx, label_txt in STEP_TITLES.items():
            row = QHBoxLayout()
            lbl_step = QLabel(f"⏳  {label_txt}")
            lbl_step.setFixedHeight(26)
            _sty(lbl_step, "StepWait", "font-size: 13px;")
            lbl_detail = QLabel("En attente")
            lbl_detail.setFixedHeight(26)
            _sty(lbl_detail, "StepDetailWait", "font-size: 12px;")
            row.addWidget(lbl_step)
            row.addStretch()
            row.addWidget(lbl_detail)
            steps_lay.addLayout(row)
            self._step_labels[idx] = (lbl_step, lbl_detail)

        root.addWidget(steps_card)

        tiles_row = QHBoxLayout()
        tiles_row.setSpacing(10)
        t_pages, self.val_pages = _make_stat_tile("📄", "Pages conservées", "Neutral")
        t_dups, self.val_dups = _make_stat_tile("♻️", "Doublons retirés", "Warning")
        t_imgs, self.val_imgs = _make_stat_tile("🖼️", "Images purgées", "Info")
        t_reds, self.val_reds = _make_stat_tile("⬛", "Zones caviardées", "Success")
        tiles_row.addWidget(t_pages)
        tiles_row.addWidget(t_dups)
        tiles_row.addWidget(t_imgs)
        tiles_row.addWidget(t_reds)
        root.addLayout(tiles_row)

        report_card = QFrame()
        report_card.setObjectName("AuditCard")
        rep_lay = QVBoxLayout(report_card)
        rep_lay.setContentsMargins(14, 10, 14, 12)
        rep_hdr = QHBoxLayout()
        lbl_rep_t = QLabel("📋 Bilan détaillé de l'audit RGPD")
        lbl_rep_t.setStyleSheet("font-weight: 800; font-size: 13px; border: none;")
        rep_hdr.addWidget(lbl_rep_t)
        rep_hdr.addStretch()
        self.btn_copy_top = QPushButton("📋 Copier le bilan")
        self.btn_copy_top.setEnabled(False)
        self.btn_copy_top.setToolTip(fmt_tip("📋 Copier le bilan d'audit", "Copie la synthèse complète (élèves trouvés, doublons retirés, zones purgées) dans le presse-papiers."))
        self.btn_copy_top.clicked.connect(self._copy_report)
        if self.embedded:
            rep_hdr.addWidget(self.btn_copy_top)
        rep_lay.addLayout(rep_hdr)
        self.details_view = QTextBrowser()
        self.details_view.setOpenExternalLinks(False)
        self.details_view.setObjectName("AuditView")
        self.details_view.setHtml(
            "<div style='padding:12px;'>Le bilan s'affichera ici après le traitement.</div>"
        )
        rep_lay.addWidget(self.details_view)
        root.addWidget(report_card, stretch=1)

        footer = QHBoxLayout()
        self.btn_copy = QPushButton("📋 Copier le bilan")
        self.btn_copy.setEnabled(False)
        self.btn_copy.clicked.connect(self._copy_report)

        self.btn_verify = QPushButton("👁️ Vérifier le PDF anonymisé")
        self.btn_verify.setEnabled(False)
        self.btn_verify.setObjectName("InfoBtn")
        self.btn_verify.clicked.connect(self._open_viewer)

        self.btn_close = QPushButton("✓ Fermer")
        self.btn_close.setEnabled(False)
        self.btn_close.setObjectName("PrimaryAction")
        self.btn_close.clicked.connect(self.accept)

        footer.addWidget(self.btn_copy)
        footer.addWidget(self.btn_verify)
        footer.addStretch()
        footer.addWidget(self.btn_close)
        root.addLayout(footer)

    # Mise à jour de l'état visuel de chaque passe du moteur PyMuPDF
    def _on_progress(self, step: int, status: str, pct: int, detail: str) -> None:
        """Met à jour la barre de progression orange et chaque étape en direct."""
        self.progress_bar.setValue(pct)
        if step in self._step_labels:
            lbl_step, lbl_detail = self._step_labels[step]
            base_title = STEP_TITLES[step]
            if status == "running":
                lbl_step.setText(f"🔄  {base_title}")
                _sty(lbl_step, "StepRun", "font-size: 13px;")
                lbl_detail.setText(detail)
                _sty(lbl_detail, "StepDetailRun", "font-size: 12px;")
            else:
                lbl_step.setText(f"✅  {base_title}")
                _sty(lbl_step, "StepDone", "font-size: 13px;")
                lbl_detail.setText(detail)
                _sty(lbl_detail, "StepDetailDone", "font-size: 12px;")
        QApplication.processEvents()

    def execute_inline(
        self,
        input_pdf: Path,
        output_pdf: Path,
        roster: list[StudentRecord],
        settings: AppSettings,
        teachers: list[StudentRecord],
        pdf_password: str | None = None,
    ) -> AuditReport:
        """Exécute le pipeline directement dans le panneau intégré de l'Étape 3."""
        self.roster_count = len(roster)
        self._set_progress_theme(completed=False)
        self.header_title.setText("⚡ Exécution du pipeline d'anonymisation RGPD...")
        self._set_title_state("run")
        self.header_sub.setText("Traitement en cours, veuillez patienter...")
        QApplication.processEvents()
        report = process_bulletins_pdf(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            roster=roster,
            settings=settings,
            teachers=teachers,
            apply_custom_zones=True,
            progress_cb=self._on_progress,
            pdf_password=pdf_password,
        )
        self.report = report
        self._populate_final_report(report)
        return report

    def execute_and_display(
        self,
        input_pdf: Path,
        output_pdf: Path,
        roster: list[StudentRecord],
        settings: AppSettings,
        teachers: list[StudentRecord],
        pdf_password: str | None = None,
    ) -> AuditReport:
        """Exécute les 5 étapes en orange puis affiche le bilan vert et le rapport HTML."""
        self.roster_count = len(roster)
        self._set_progress_theme(completed=False)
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
            pdf_password=pdf_password,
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
            _sty(lbl_step, "StepDone", "font-size: 13px;")
            lbl_detail.setText("Validé")
            _sty(lbl_detail, "StepDetailDone", "font-size: 12px;")
        self._populate_final_report(report)
        self.exec()

    def _populate_final_report(self, report: AuditReport) -> None:
        """Bascule au vert et affiche un bilan HTML structuré avec badges et puces."""
        self._set_progress_theme(completed=True)
        self.header_badge.setText("✅")
        self.header_badge.setStyleSheet("font-size: 22px; border-radius: 11px;")
        self.header_title.setText("Traitement RGPD terminé avec succès")
        self._set_title_state("done")
        self.header_sub.setText(f"📄 Fichier généré : {display_name(report.output_file.name)}")
        self.header_sub.setToolTip(display_path(report.output_file))

        dup_total = len(report.exact_duplicates_removed) + len(report.student_duplicates_removed)
        self.val_pages.setText(f"📄  {report.total_pages_final}/{report.total_pages_initial}")
        self.val_dups.setText(f"♻️  {dup_total}")
        self.val_imgs.setText(f"🖼️  {report.images_removed_count}")
        self.val_reds.setText(f"⬛  {report.redactions_applied_count}")

        # Construction d'un rapport HTML clair, coloré et agréable à lire
        blocks: list[str] = ["<div style='font-family: sans-serif; line-height: 1.5;'>"]

        # Contrôle final du PDF produit (relecture automatique)
        if report.residual_findings or report.image_only_pages:
            items = [html.escape(f) for f in report.residual_findings[:20]]
            if len(report.residual_findings) > 20:
                items.append(f"… et {len(report.residual_findings) - 20} autre(s)")
            if report.image_only_pages:
                items.append(
                    f"Pages sans texte (scan) : {report.image_only_pages} — le caviardage textuel est impuissant, "
                    "vérifiez-les visuellement"
                )
            lis = "".join(f"<li>{i}</li>" for i in items)
            blocks.append(
                "<div style='color:#0f172a; background:#fef2f2; border-left:4px solid #dc2626; padding:8px 12px; border-radius:6px; margin-bottom:10px;'>"
                "<b style='color:#b91c1c;'>🔎 Contrôle final : points à vérifier avant tout partage</b>"
                f"<ul style='margin:4px 0 0 18px; color:#7f1d1d;'>{lis}</ul></div>"
            )
        else:
            blocks.append(
                "<div style='color:#0f172a; background:#f0fdf4; border-left:4px solid #16a34a; padding:8px 12px; border-radius:6px; margin-bottom:10px;'>"
                "<b style='color:#15803d;'>🔎 Contrôle final : aucun reste de nom, téléphone ou e-mail détecté</b></div>"
            )


        # Encadré contrôle de complétude de la classe
        if self.roster_count > 0:
            if report.missing_students:
                missing_items = "".join(
                    f"<li><b>{html.escape(m)}</b></li>" for m in hide_names(report.missing_students)
                )
                blocks.append(
                    f"<div style='color:#0f172a; background:#fef2f2; border-left:4px solid #dc2626; padding:8px 12px; border-radius:6px; margin-bottom:10px;'>"
                    f"<b style='color:#b91c1c;'>⚠️ Élèves manquants ({len(report.matched_students)}/{self.roster_count} trouvés) :</b>"
                    f"<ul style='margin:4px 0 0 18px; color:#7f1d1d;'>{missing_items}</ul></div>"
                )
            else:
                blocks.append(
                    f"<div style='color:#0f172a; background:#f0fdf4; border-left:4px solid #16a34a; padding:8px 12px; border-radius:6px; margin-bottom:10px;'>"
                    f"<b style='color:#15803d;'>🎉 Classe complète : {len(report.matched_students)} / {self.roster_count} élèves trouvés (0 manquant)</b></div>"
                )

        # Liste détaillée des doublons d'élèves retirés
        if report.student_duplicates_removed:
            dup_lis = "".join(
                f"<li>{html.escape(hide_detail(d))}</li>" for d in report.student_duplicates_removed
            )
            blocks.append(
                f"<div style='color:#0f172a; background:#fff7ed; border-left:4px solid #e05a2b; padding:8px 12px; border-radius:6px; margin-bottom:10px;'>"
                f"<b style='color:#c2410c;'>👥 Bulletins en double retirés ({len(report.student_duplicates_removed)}) :</b>"
                f"<ul style='margin:4px 0 0 18px; color:#7c2d12;'>{dup_lis}</ul></div>"
            )

        # Détail de la détection générique (option) : résumé par catégorie + 5 lignes max
        if report.generic_detections:
            blocks.append(_generic_block(report.generic_detections))

        # Synthèse technique des opérations
        blocks.append(
            f"<div style='color:#0f172a; background:#ffffff; border:1px solid #e2e8f0; padding:8px 12px; border-radius:6px;'>"
            f"<b>📊 Synthèse technique :</b>"
            f"<ul style='margin:4px 0 0 18px; color:#334155;'>"
            f"<li>Pages initiales : <b>{report.total_pages_initial}</b> → Pages finales : <b>{report.total_pages_final}</b></li>"
            f"<li>Pages strictement identiques supprimées : <b>{len(report.exact_duplicates_removed)}</b></li>"
            f"<li>Images purgées définitivement : <b>{report.images_removed_count}</b></li>"
            f"<li>Zones détruites dans le flux PDF : <b>{report.redactions_applied_count}</b></li>"
            f"</ul></div></div>"
        )

        self.details_view.setHtml("".join(blocks))
        self.btn_copy.setEnabled(True)
        self.btn_copy_top.setEnabled(True)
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
