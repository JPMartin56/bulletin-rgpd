"""Fenêtre principale PyQt6 Pure Daylight de bulletin-rgpd (workflow multi-étapes)."""

# Imports standards et PyQt6 pour l'interface principale
from pathlib import Path
import tempfile

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PyQt6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from config import APP_NAME, APP_RELEASE_DATE, APP_TITLE, APP_VERSION, AppSettings
from core.pdf_anonymizer import AuditReport, process_bulletins_pdf
from core.roster import load_roster_csv, parse_roster_text
from core.sys_logger import log_error, read_system_log
from ui.audit_viewer import AuditViewerDialog
from ui.dialogs import AboutDialog, HelpDialog
from ui.drop_zone import CsvDropZone, PdfDropZone
from ui.icon import build_app_icon
from ui.log_dialog import SystemLogDialog
from ui.settings_dialog import SettingsDialog
from ui.template_editor import TemplateEditorDialog

def _fmt_tip(title: str, body: str, hint: str = "") -> str:
    """Formate une infobulle HTML homogène avec le dialogue À propos."""
    extra = f"<br><span style='color:#0284c7;'>{hint}</span>" if hint else ""
    return f"<div style='padding:4px;'><b>{title}</b><br><br>{body}{extra}</div>"

class MainWindow(QMainWindow):
    """Interface principale Pure Daylight structurée en 6 étapes claires."""

    def __init__(self) -> None:
        super().__init__()
        self.settings = AppSettings.load()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(build_app_icon())
        self.setAcceptDrops(True)
        self.resize(1140, 860)
        self._build_ui()
        self._load_settings_into_ui()
        self._apply_font_size()
        self._refresh_log_badge()

    def _create_section(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        """Crée une carte blanche Pure Daylight avec titre accentué."""
        frame = QFrame()
        frame.setObjectName("WhiteCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        lbl = QLabel(title)
        lbl.setStyleSheet("font-weight: 800; color: #0f172a; background: transparent; border: none;")
        layout.addWidget(lbl)
        return frame, layout

    def _build_ui(self) -> None:
        """Construit l'interface complète ordonnée par étapes métier."""
        outer = QWidget()
        outer.setObjectName("CentralRoot")
        self.setCentralWidget(outer)
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(18, 14, 18, 12)
        outer_layout.setSpacing(10)

        # Bandeau supérieur fixe
        top_bar = QHBoxLayout()
        top_bar.setSpacing(12)
        app_badge = QLabel()
        app_badge.setPixmap(build_app_icon().pixmap(42, 42))
        app_badge.setFixedSize(42, 42)
        top_bar.addWidget(app_badge)

        lbl_app = QLabel(APP_NAME)
        lbl_app.setStyleSheet("font-size: 19px; font-weight: 800; color: #0f172a;")
        top_bar.addWidget(lbl_app)
        top_bar.addStretch()

        ver_card = QFrame()
        ver_card.setObjectName("VerCapsule")
        ver_layout = QVBoxLayout(ver_card)
        ver_layout.setContentsMargins(14, 4, 14, 4)
        ver_layout.setSpacing(0)
        lbl_v = QLabel(APP_VERSION)
        lbl_v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_v.setStyleSheet("font-weight: 800; font-size: 12px; color: #0f172a; border: none;")
        lbl_d = QLabel(APP_RELEASE_DATE)
        lbl_d.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_d.setStyleSheet("font-size: 11px; color: #64748b; border: none;")
        ver_layout.addWidget(lbl_v)
        ver_layout.addWidget(lbl_d)
        top_bar.addWidget(ver_card)

        btn_cfg = QPushButton("⚙️")
        btn_cfg.setObjectName("IconBtn")
        btn_cfg.setToolTip(_fmt_tip("⚙️ Paramètres généraux", "Taille de police et options RGPD par défaut."))
        btn_cfg.clicked.connect(self._save_settings_with_feedback)

        btn_help = QPushButton("❓")
        btn_help.setObjectName("IconBtn")
        btn_help.setToolTip(_fmt_tip("❓ Guide rapide", "Étapes de prétraitement, aperçu et vérification."))
        btn_help.clicked.connect(self._open_help_dialog)

        btn_about = QPushButton("ℹ️")
        btn_about.setObjectName("IconBtn")
        btn_about.setToolTip(_fmt_tip("ℹ️ À propos", "Versions Python, PyQt6, PyMuPDF et auteurs."))
        btn_about.clicked.connect(self._open_about_dialog)

        top_bar.addWidget(btn_cfg)
        top_bar.addWidget(btn_help)
        top_bar.addWidget(btn_about)
        outer_layout.addLayout(top_bar)

        # Zone centrale défilable pour accueillir les 6 cartes confortablement
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; }")
        body = QWidget()
        body.setStyleSheet("background: transparent;")
        root = QVBoxLayout(body)
        root.setContentsMargins(0, 0, 6, 0)
        root.setSpacing(12)

        # 1. Fichiers PDF source et destination
        file_box, file_layout = self._create_section("1. Fichiers PDF source et destination")
        self.drop_zone = PdfDropZone()
        self.drop_zone.file_dropped.connect(self._handle_dropped_file)
        file_layout.addWidget(self.drop_zone)

        in_row = QHBoxLayout()
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("Chemin du PDF multi-pages des bulletins...")
        btn_in = QPushButton("📂 Parcourir PDF...")
        btn_in.clicked.connect(self._choose_input_pdf)
        in_row.addWidget(QLabel("Source :"))
        in_row.addWidget(self.input_edit)
        in_row.addWidget(btn_in)

        out_row = QHBoxLayout()
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("Chemin du PDF anonymisé de sortie (*_RGPD.pdf)...")
        btn_out = QPushButton("💾 Enregistrer sous...")
        btn_out.clicked.connect(self._choose_output_pdf)
        out_row.addWidget(QLabel("Sortie :"))
        out_row.addWidget(self.output_edit)
        out_row.addWidget(btn_out)

        file_layout.addLayout(in_row)
        file_layout.addLayout(out_row)
        root.addWidget(file_box)

        # Ligne 2 : Carte 2 (Élèves) & Carte 3 (Collègues) côte à côte
        people_row = QHBoxLayout()
        people_row.setSpacing(12)

        roster_box, roster_layout = self._create_section("2. Liste officielle des élèves de la classe")
        self.csv_drop_zone = CsvDropZone()
        self.csv_drop_zone.csv_dropped.connect(self._handle_dropped_file)
        roster_layout.addWidget(self.csv_drop_zone)

        r_top = QHBoxLayout()
        r_top.addWidget(QLabel("NOM Prénom (1 par ligne) :"))
        btn_csv = QPushButton("📄 Importer CSV...")
        btn_csv.clicked.connect(self._import_csv_roster)
        r_top.addWidget(btn_csv)
        roster_layout.addLayout(r_top)

        self.roster_edit = QPlainTextEdit()
        self.roster_edit.setAcceptDrops(False)
        self.roster_edit.setMinimumHeight(110)
        self.roster_edit.setPlaceholderText("DUPONT Camille\nMARTIN Léo\nBERNARD Inès")
        roster_layout.addWidget(self.roster_edit)
        people_row.addWidget(roster_box, stretch=1)

        prof_box, prof_layout = self._create_section("3. Liste des collègues (enseignants)")
        self.teachers_drop_zone = CsvDropZone(
            idle_text="Glissez-déposez la liste des collègues (.csv / .txt) ici",
            loaded_noun="collègue(s)",
        )
        self.teachers_drop_zone.csv_dropped.connect(self._handle_dropped_teachers_file)
        self.teachers_drop_zone.setToolTip(
            _fmt_tip(
                "📥 Dépôt direct liste des collègues",
                "Glissez-déposez un fichier <b>.csv</b> ou <b>.txt</b> contenant les enseignants.<br>"
                "Formats reconnus : <code>MOREAU;Sophie</code>, <code>MOREAU,Sophie</code> ou <code>MOREAU Sophie</code>.",
            )
        )
        prof_layout.addWidget(self.teachers_drop_zone)
        p_top = QHBoxLayout()
        p_top.addWidget(QLabel("Noms des enseignants à caviarder :"))
        btn_prof_csv = QPushButton("📄 Importer CSV...")
        btn_prof_csv.clicked.connect(self._import_teachers_csv)
        p_top.addWidget(btn_prof_csv)
        prof_layout.addLayout(p_top)

        self.teachers_edit = QPlainTextEdit()
        self.teachers_edit.setAcceptDrops(False)
        self.teachers_edit.setMinimumHeight(110)
        self.teachers_edit.setPlaceholderText("MOREAU Sophie\nLEFEBVRE Marc\nDURAND Claire")
        prof_layout.addWidget(self.teachers_edit)
        people_row.addWidget(prof_box, stretch=1)

        root.addLayout(people_row)

        # Ligne 3 : Carte 4 (Données établissement) & Carte 5 (Règles d'anonymisation & Aperçu)
        rules_row = QHBoxLayout()
        rules_row.setSpacing(12)

        school_box, school_layout = self._create_section("4. Données établissement")
        school_layout.addWidget(QLabel("Lignes exactes de l'établissement (nom, adresse, tél., email) :"))
        self.school_lines_edit = QPlainTextEdit()
        self.school_lines_edit.setAcceptDrops(False)
        self.school_lines_edit.setMinimumHeight(90)
        self.school_lines_edit.setPlaceholderText("Collège Jean Moulin\n12 rue de la République\n56700 HENNEBONT\n02 97 36 00 00")
        school_layout.addWidget(self.school_lines_edit)

        school_layout.addWidget(QLabel("Mots-clés génériques déclenchant le caviardage de ligne :"))
        self.keywords_edit = QPlainTextEdit()
        self.keywords_edit.setAcceptDrops(False)
        self.keywords_edit.setMinimumHeight(90)
        school_layout.addWidget(self.keywords_edit)
        rules_row.addWidget(school_box, stretch=1)

        opt_box, opt_layout = self._create_section("5. Règles d'anonymisation (Prétraitement & Aperçu)")
        self.chk_deduplicate = QCheckBox("Étape 1 : Supprimer les pages strictement en double")
        self.chk_dedup_student = QCheckBox("Étape 2 : Supprimer les doublons d'un même élève (2e, 3e+)")
        self.chk_keep_first = QCheckBox("Étape 3a : Conserver le prénom des élèves (masquer le nom)")
        self.chk_keep_prof_first = QCheckBox("Étape 3b : Conserver le prénom des collègues (masquer le nom)")
        self.chk_remove_images = QCheckBox("Étape 4 : Supprimer toutes les images (photo élève, logos)")
        self.chk_contacts = QCheckBox("Étape 5a : Caviarder téléphones, emails et adresse établissement")
        self.chk_student_addr = QCheckBox("Étape 5b : Caviarder l'adresse postale des élèves")

        opt_layout.addWidget(self.chk_deduplicate)
        opt_layout.addWidget(self.chk_dedup_student)
        opt_layout.addWidget(self.chk_keep_first)
        opt_layout.addWidget(self.chk_keep_prof_first)
        opt_layout.addWidget(self.chk_remove_images)
        opt_layout.addWidget(self.chk_contacts)
        opt_layout.addWidget(self.chk_student_addr)

        zone_bar = QHBoxLayout()
        self.btn_zones = QPushButton("🎯 Prétraiter & Définir les zones sur aperçu...")
        self.btn_zones.clicked.connect(self._open_template_editor)
        self.lbl_zones_count = QLabel("0 zone(s)")
        self.lbl_zones_count.setStyleSheet(
            "background-color: #fff7ed; color: #c2410c; border: 1px solid #fdba74;"
            "border-radius: 7px; padding: 4px 10px; font-weight: 700; font-size: 12px;"
        )
        zone_bar.addWidget(self.btn_zones)
        zone_bar.addWidget(self.lbl_zones_count)
        opt_layout.addLayout(zone_bar)
        rules_row.addWidget(opt_box, stretch=1)
        root.addLayout(rules_row)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(12)
        self.btn_run = QPushButton("⚡ Lancer l'anonymisation RGPD complète")
        self.btn_run.setObjectName("PrimaryAction")
        self.btn_run.setMinimumHeight(42)
        self.btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run.clicked.connect(self._run_anonymization)

        self.btn_verify_pdf = QPushButton("👁️ Vérifier le PDF anonymisé")
        self.btn_verify_pdf.setMinimumHeight(42)
        self.btn_verify_pdf.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_verify_pdf.clicked.connect(self._open_audit_viewer)

        actions_row.addWidget(self.btn_run, stretch=2)
        actions_row.addWidget(self.btn_verify_pdf, stretch=1)
        root.addLayout(actions_row)

        rep_box, rep_layout = self._create_section("6. Rapport d'audit RGPD & Contrôle qualité")
        self.report_view = QPlainTextEdit()
        self.report_view.setAcceptDrops(False)
        self.report_view.setReadOnly(True)
        self.report_view.setMinimumHeight(130)
        rep_layout.addWidget(self.report_view)
        root.addWidget(rep_box)

        scroll.setWidget(body)
        outer_layout.addWidget(scroll, stretch=1)

        status_bar = QHBoxLayout()
        status_bar.addStretch()
        self.btn_log_status = QPushButton("Journal : OK  🟢")
        self.btn_log_status.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_log_status.clicked.connect(self._open_log_dialog)
        status_bar.addWidget(self.btn_log_status)
        outer_layout.addLayout(status_bar)

    def _apply_font_size(self) -> None:
        """Applique le thème Pure Daylight et la taille de police configurée."""
        sz = self.settings.ui_font_size
        self.setStyleSheet(
            f"QMainWindow, QWidget#CentralRoot {{ background-color: #f1f5f9; color: #0f172a; font-size: {sz}px; }}"
            f"QWidget {{ font-size: {sz}px; }}"
            "QFrame#WhiteCard { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
            "QFrame#VerCapsule { background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; }"
            "QLineEdit, QPlainTextEdit { background-color: #f8fafc; color: #0f172a; "
            "border: 1px solid #cbd5e1; border-radius: 7px; padding: 6px 8px; }"
            "QLineEdit:focus, QPlainTextEdit:focus { background-color: #ffffff; border: 1px solid #e05a2b; }"
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1; "
            "border-radius: 8px; padding: 6px 13px; font-weight: 600; }"
            "QPushButton:hover { background-color: #fff7ed; border-color: #fdba74; color: #0f172a; }"
            "QPushButton#IconBtn { font-size: 16px; padding: 6px 12px; border-radius: 9px; }"
            "QPushButton#PrimaryAction { background-color: #e05a2b; color: #ffffff; border: none; "
            "border-radius: 9px; font-weight: 800; padding: 9px 18px; }"
            "QPushButton#PrimaryAction:hover { background-color: #c2410c; }"
            "QToolTip { background-color: #ffffff; color: #0f172a; border: 2px solid #e05a2b; "
            "border-radius: 8px; padding: 6px; font-size: 13px; }"
        )

    def _load_settings_into_ui(self) -> None:
        """Synchronise l'interface avec les paramètres sauvegardés."""
        self.chk_deduplicate.setChecked(self.settings.deduplicate_pages)
        self.chk_dedup_student.setChecked(self.settings.deduplicate_by_student)
        self.chk_keep_first.setChecked(self.settings.keep_first_name)
        self.chk_keep_prof_first.setChecked(self.settings.keep_teacher_first_name)
        self.chk_remove_images.setChecked(self.settings.remove_all_images)
        self.chk_contacts.setChecked(self.settings.redact_contacts)
        self.chk_student_addr.setChecked(self.settings.redact_student_address)
        self.school_lines_edit.setPlainText("\n".join(self.settings.school_lines))
        self.keywords_edit.setPlainText("\n".join(self.settings.school_keywords))
        self._refresh_zones_badge()

    def _save_ui_into_settings(self) -> None:
        """Enregistre les options choisies par l'utilisateur."""
        self.settings.deduplicate_pages = self.chk_deduplicate.isChecked()
        self.settings.deduplicate_by_student = self.chk_dedup_student.isChecked()
        self.settings.keep_first_name = self.chk_keep_first.isChecked()
        self.settings.keep_teacher_first_name = self.chk_keep_prof_first.isChecked()
        self.settings.remove_all_images = self.chk_remove_images.isChecked()
        self.settings.redact_contacts = self.chk_contacts.isChecked()
        self.settings.redact_student_address = self.chk_student_addr.isChecked()
        self.settings.school_lines = [
            line.strip() for line in self.school_lines_edit.toPlainText().splitlines() if line.strip()
        ]
        self.settings.school_keywords = [
            line.strip() for line in self.keywords_edit.toPlainText().splitlines() if line.strip()
        ]
        self.settings.save()

    def _apply_pdf_path(self, in_path: Path) -> None:
        """Met à jour les champs source/sortie et l'état visuel de la drop zone."""
        self.input_edit.setText(str(in_path))
        self.output_edit.setText(str(in_path.with_name(f"{in_path.stem}_RGPD.pdf")))
        self.drop_zone.set_loaded_pdf(in_path)

    def _handle_dropped_file(self, dropped_path: Path) -> None:
        """Traite un fichier PDF, CSV ou TXT déposé sur la zone ou la fenêtre."""
        suffix = dropped_path.suffix.lower()
        if suffix == ".pdf":
            self._apply_pdf_path(dropped_path)
        elif suffix in {".csv", ".txt"}:
            try:
                students = load_roster_csv(dropped_path)
                self.roster_edit.setPlainText("\n".join(s.full_name for s in students))
                self.csv_drop_zone.set_loaded_csv(dropped_path, len(students))
            except ValueError as err:
                QMessageBox.warning(self, "Erreur d'import CSV", str(err))

    def _choose_input_pdf(self) -> None:
        """Sélectionne le PDF source via boîte de dialogue."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Choisir le PDF des bulletins", "", "Fichiers PDF (*.pdf)")
        if file_path:
            self._apply_pdf_path(Path(file_path))

    def _choose_output_pdf(self) -> None:
        """Définit le chemin du PDF de sortie."""
        file_path, _ = QFileDialog.getSaveFileName(self, "Enregistrer le PDF anonymisé", "", "Fichiers PDF (*.pdf)")
        if file_path:
            self.output_edit.setText(file_path)

    def _import_csv_roster(self) -> None:
        """Importe la liste officielle des élèves depuis un CSV."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Importer la liste des élèves", "", "Fichiers CSV (*.csv *.txt)")
        if file_path:
            self._handle_dropped_file(Path(file_path))

    def _handle_dropped_teachers_file(self, dropped_path: Path) -> None:
        """Charge la liste des collègues depuis un fichier CSV ou TXT."""
        try:
            teachers = load_roster_csv(dropped_path)
            self.teachers_edit.setPlainText("\n".join(t.full_name for t in teachers))
            self.teachers_drop_zone.set_loaded_csv(dropped_path, len(teachers))
        except ValueError as err:
            QMessageBox.warning(self, "Erreur d'import CSV", str(err))

    def _import_teachers_csv(self) -> None:
        """Importe la liste des collègues depuis un CSV."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Importer la liste des collègues", "", "Fichiers CSV (*.csv *.txt)")
        if file_path:
            self._handle_dropped_teachers_file(Path(file_path))

    def _open_template_editor(self) -> None:
        """Exécute le prétraitement automatique puis ouvre l'aperçu pour tracer les zones finales."""
        in_str = self.input_edit.text().strip()
        if not in_str or not Path(in_str).exists():
            QMessageBox.warning(self, "PDF requis", "Veuillez d'abord charger un fichier PDF source.")
            return

        self._save_ui_into_settings()
        roster = parse_roster_text(self.roster_edit.toPlainText())
        teachers = parse_roster_text(self.teachers_edit.toPlainText())

        with tempfile.TemporaryDirectory() as tmp_dir:
            preview_pdf = Path(tmp_dir) / "pretraitement_apercu.pdf"
            try:
                process_bulletins_pdf(
                    input_pdf=Path(in_str),
                    output_pdf=preview_pdf,
                    roster=roster,
                    settings=self.settings,
                    teachers=teachers,
                    apply_custom_zones=False,
                )
            except Exception as exc:
                log_error("Échec du prétraitement avant aperçu", str(exc))
                self._refresh_log_badge()
                QMessageBox.critical(self, "Erreur de prétraitement", str(exc))
                return

            dlg = TemplateEditorDialog(preview_pdf, self.settings.custom_zones, self)
            if dlg.exec():
                self.settings.custom_zones = dlg.get_zones()
                self.settings.save()
                self._refresh_zones_badge()

    def _run_anonymization(self) -> None:
        """Lance le pipeline complet (prétraitement + zones aperçu) et affiche le rapport."""
        in_str = self.input_edit.text().strip()
        out_str = self.output_edit.text().strip()
        if not in_str or not out_str:
            QMessageBox.warning(self, "Fichiers requis", "Veuillez renseigner le PDF source et le PDF de sortie.")
            return

        input_pdf = Path(in_str)
        output_pdf = Path(out_str)
        if not input_pdf.exists():
            QMessageBox.critical(self, "Fichier introuvable", f"Introuvable : {input_pdf}")
            return

        self._save_ui_into_settings()
        roster = parse_roster_text(self.roster_edit.toPlainText())
        teachers = parse_roster_text(self.teachers_edit.toPlainText())

        try:
            report = process_bulletins_pdf(
                input_pdf=input_pdf,
                output_pdf=output_pdf,
                roster=roster,
                settings=self.settings,
                teachers=teachers,
                apply_custom_zones=True,
            )
            self._display_report(report, len(roster))
            QMessageBox.information(self, "Traitement terminé", f"PDF anonymisé généré avec succès :\n{output_pdf}")
        except Exception as exc:
            log_error("Échec du traitement PDF", str(exc))
            self._refresh_log_badge()
            QMessageBox.critical(self, "Erreur de traitement", str(exc))

    def _open_audit_viewer(self) -> None:
        """Ouvre la visionneuse de preuve visuelle et textuelle sur le PDF généré."""
        out_str = self.output_edit.text().strip()
        if not out_str or not Path(out_str).exists():
            QMessageBox.warning(self, "PDF introuvable", "Générez d'abord le PDF anonymisé avant de le vérifier.")
            return
        AuditViewerDialog(Path(out_str), self).exec()

    def _display_report(self, report: AuditReport, roster_count: int) -> None:
        """Formate et affiche le bilan complet des 5 étapes et de la classe."""
        lines = [
            f"✅ Fichier généré : {report.output_file}",
            f"📄 Pages initiales : {report.total_pages_initial} -> Pages finales : {report.total_pages_final}",
            f"♻️ Étape 1 (pages identiques supprimées) : {len(report.exact_duplicates_removed)} ({report.exact_duplicates_removed or 'aucune'})",
            f"👥 Étape 2 (doublons d'un même élève 2e/3e+) : {len(report.student_duplicates_removed)} ({', '.join(report.student_duplicates_removed) or 'aucun'})",
            f"🖼️ Étape 4 (images purgées) : {report.images_removed_count}",
            f"⬛ Étapes 3, 5 & Aperçu (zones caviardées) : {report.redactions_applied_count}",
            "",
        ]
        if roster_count > 0:
            lines.append(f"📋 Contrôle classe : {len(report.matched_students)}/{roster_count} élèves trouvés")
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
        self.report_view.setPlainText("\n".join(lines))

    def _refresh_zones_badge(self) -> None:
        """Met à jour le compteur visuel de zones géométriques définies."""
        self.lbl_zones_count.setText(f"{len(self.settings.custom_zones)} zone(s)")

    def _save_settings_with_feedback(self) -> None:
        """Ouvre le dialogue Paramètres généraux et applique les changements."""
        self._save_ui_into_settings()
        dlg = SettingsDialog(self.settings, self)
        if dlg.exec():
            self._load_settings_into_ui()
            self._apply_font_size()

    def _open_help_dialog(self) -> None:
        """Ouvre la fenêtre d'aide rapide."""
        HelpDialog(self).exec()

    def _open_about_dialog(self) -> None:
        """Ouvre la boîte de dialogue À propos harmonisée."""
        AboutDialog(self).exec()

    def _refresh_log_badge(self) -> None:
        """Met à jour le badge vert/rouge du journal système en bas à droite."""
        _, has_error = read_system_log()
        if has_error:
            self.btn_log_status.setText("Erreur détectée  🔴")
            self.btn_log_status.setStyleSheet(
                "QPushButton { background-color: #fef2f2; color: #b91c1c; border: 1px solid #fca5a5;"
                "border-radius: 8px; padding: 4px 12px; font-weight: 700; font-size: 12px; }"
            )
        else:
            self.btn_log_status.setText("Journal : OK  🟢")
            self.btn_log_status.setStyleSheet(
                "QPushButton { background-color: #f0fdf4; color: #15803d; border: 1px solid #bbf7d0;"
                "border-radius: 8px; padding: 4px 12px; font-weight: 700; font-size: 12px; }"
            )

    def _open_log_dialog(self) -> None:
        """Ouvre le dialogue Journal système et actualise le badge."""
        SystemLogDialog(self).exec()
        self._refresh_log_badge()

    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        """Délègue le survol de fichiers à la zone de dépôt."""
        self.drop_zone.dragEnterEvent(event)

    def dragLeaveEvent(self, event: QDragLeaveEvent | None) -> None:
        """Délègue la sortie de survol à la zone de dépôt."""
        self.drop_zone.dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent | None) -> None:
        """Délègue le dépôt de fichiers à la zone de dépôt."""
        self.drop_zone.dropEvent(event)
