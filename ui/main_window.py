"""Fenêtre principale PyQt6 Pure Daylight compacte de bulletin-rgpd."""

# Imports standards et PyQt6 pour l'interface principale
from pathlib import Path
import tempfile

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import APP_NAME, APP_RELEASE_DATE, APP_TITLE, APP_VERSION, AppSettings, get_config_file_path
from core.pdf_anonymizer import AuditReport, process_bulletins_pdf
from core.roster import load_roster_csv, parse_roster_text
from core.sys_logger import log_error, read_system_log
from ui.execution_audit_dialog import ExecutionAuditDialog
from ui.audit_viewer import AuditViewerDialog
from ui.dialogs import AboutDialog, HelpDialog
from ui.drop_zone import CsvDropZone, PdfDropZone
from ui.icon import build_app_icon, ensure_check_mark_png
from ui.log_dialog import SystemLogDialog
from ui.missing_files_dialog import MissingFilesDialog
from ui.settings_dialog import SettingsDialog
from ui.template_editor import TemplateEditorDialog

def _fmt_tip(title: str, body: str, hint: str = "") -> str:
    """Formate une infobulle HTML homogène avec le dialogue À propos."""
    extra = f"<br><span style='color:#0284c7;'>{hint}</span>" if hint else ""
    return f"<div style='padding:4px;'><b>{title}</b><br><br>{body}{extra}</div>"

class MainWindow(QMainWindow):
    """Interface principale compacte Pure Daylight pour l'anonymisation RGPD."""

    def __init__(self) -> None:
        super().__init__()
        self.settings = AppSettings.load()
        self._last_report: AuditReport | None = None
        self._last_roster_count: int = 0
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(build_app_icon())
        self.resize(1120, 740)
        self._build_ui()
        self._load_settings_into_ui()
        self._apply_font_size()
        self._refresh_log_badge()

    def _create_section(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        """Crée une carte blanche Pure Daylight avec titre accentué."""
        frame = QFrame()
        frame.setObjectName("WhiteCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(8)
        lbl = QLabel(title)
        lbl.setStyleSheet("font-weight: 800; color: #0f172a; background: transparent; border: none;")
        layout.addWidget(lbl)
        return frame, layout

    def _build_ui(self) -> None:
        """Construit l'interface compacte (sans scroll inutile)."""
        central = QWidget()
        central.setObjectName("CentralRoot")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 12, 18, 12)
        root.setSpacing(10)

        # Bandeau supérieur fixe
        top_bar = QHBoxLayout()
        top_bar.setSpacing(12)
        app_badge = QLabel()
        app_badge.setPixmap(build_app_icon().pixmap(40, 40))
        app_badge.setFixedSize(40, 40)
        top_bar.addWidget(app_badge)

        lbl_app = QLabel(APP_NAME)
        lbl_app.setStyleSheet("font-size: 19px; font-weight: 800; color: #0f172a;")
        top_bar.addWidget(lbl_app)
        top_bar.addStretch()

        ver_card = QFrame()
        ver_card.setObjectName("VerCapsule")
        ver_layout = QVBoxLayout(ver_card)
        ver_layout.setContentsMargins(14, 3, 14, 3)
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
        btn_cfg.setToolTip(_fmt_tip("⚙️ Paramètres généraux", "Polices, mots-clés et options RGPD par défaut."))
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
        root.addLayout(top_bar)

        # 1. Fichiers PDF source et destination
        file_box, file_layout = self._create_section("1. Fichiers PDF source et destination")
        self.drop_zone = PdfDropZone()
        self.drop_zone.file_dropped.connect(self._handle_dropped_file)
        self.drop_zone.cleared.connect(self._clear_pdf_selection)
        file_layout.addWidget(self.drop_zone)

        paths_grid = QHBoxLayout()
        paths_grid.setSpacing(10)
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("PDF source des bulletins...")
        btn_in = QPushButton("📂 Source...")
        btn_in.clicked.connect(self._choose_input_pdf)

        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("PDF anonymisé (*_RGPD.pdf)...")
        btn_out = QPushButton("💾 Sortie...")
        btn_out.clicked.connect(self._choose_output_pdf)

        paths_grid.addWidget(self.input_edit, stretch=1)
        paths_grid.addWidget(btn_in)
        paths_grid.addWidget(self.output_edit, stretch=1)
        paths_grid.addWidget(btn_out)
        file_layout.addLayout(paths_grid)
        root.addWidget(file_box)

        # Ligne centrale : 2. Élèves & 3. Collègues côte à côte
        people_row = QHBoxLayout()
        people_row.setSpacing(12)

        roster_box, roster_layout = self._create_section("2. Liste officielle des élèves de la classe")
        self.csv_drop_zone = CsvDropZone()
        self.csv_drop_zone.csv_dropped.connect(self._handle_dropped_file)
        self.csv_drop_zone.cleared.connect(self._clear_students_roster)
        roster_layout.addWidget(self.csv_drop_zone)

        r_top = QHBoxLayout()
        r_top.addWidget(QLabel("NOM Prénom (1 par ligne) :"))
        btn_csv = QPushButton("📄 Importer CSV...")
        btn_csv.clicked.connect(self._import_csv_roster)
        r_top.addWidget(btn_csv)
        roster_layout.addLayout(r_top)

        self.roster_edit = QPlainTextEdit()
        self.roster_edit.setAcceptDrops(False)
        self.roster_edit.setMaximumHeight(95)
        self.roster_edit.setPlaceholderText("DUPONT Camille\nMARTIN Léo\nBERNARD Inès")
        roster_layout.addWidget(self.roster_edit)
        people_row.addWidget(roster_box, stretch=1)

        prof_box, prof_layout = self._create_section("3. Liste des collègues (enseignants)")
        self.teachers_drop_zone = CsvDropZone(
            idle_text="Glissez-déposez la liste des collègues (.csv / .txt) ici",
            loaded_noun="collègue(s)",
        )
        self.teachers_drop_zone.csv_dropped.connect(self._handle_dropped_teachers_file)
        self.teachers_drop_zone.cleared.connect(self._clear_teachers_roster)
        prof_layout.addWidget(self.teachers_drop_zone)

        p_top = QHBoxLayout()
        p_top.addWidget(QLabel("Enseignants à caviarder :"))
        btn_prof_csv = QPushButton("📄 Importer CSV...")
        btn_prof_csv.clicked.connect(self._import_teachers_csv)
        p_top.addWidget(btn_prof_csv)
        prof_layout.addLayout(p_top)

        self.teachers_edit = QPlainTextEdit()
        self.teachers_edit.setAcceptDrops(False)
        self.teachers_edit.setMaximumHeight(95)
        self.teachers_edit.setPlaceholderText("MOREAU Sophie\nLEFEBVRE Marc\nDURAND Claire")
        prof_layout.addWidget(self.teachers_edit)
        people_row.addWidget(prof_box, stretch=1)
        root.addLayout(people_row)

        # Ligne basse : 4. Données établissement & 5. Règles RGPD côte à côte
        bottom_cards = QHBoxLayout()
        bottom_cards.setSpacing(12)

        school_box, school_layout = self._create_section("4. Données établissement")
        s_top = QHBoxLayout()
        s_top.addWidget(QLabel("Lignes exactes (nom, adresse, tél.) :"))
        btn_kw = QPushButton("🔑 Mots-clés...")
        btn_kw.setToolTip(_fmt_tip("🔑 Mots-clés génériques", "Modifier les mots-clés déclenchant le caviardage."))
        btn_kw.clicked.connect(self._save_settings_with_feedback)
        s_top.addWidget(btn_kw)
        school_layout.addLayout(s_top)

        self.school_lines_edit = QPlainTextEdit()
        self.school_lines_edit.setAcceptDrops(False)
        self.school_lines_edit.setMaximumHeight(115)
        self.school_lines_edit.setPlaceholderText("Collège Jean Moulin\n12 rue de la République\n75000 PARIS")
        school_layout.addWidget(self.school_lines_edit)
        bottom_cards.addWidget(school_box, stretch=1)

        opt_box, opt_layout = self._create_section("5. Règles d'anonymisation & Aperçu")
        grid_opts = QGridLayout()
        grid_opts.setSpacing(6)
        self.chk_deduplicate = QCheckBox("Pages identiques en double")
        self.chk_dedup_student = QCheckBox("Doublons d'un même élève (2e+)")
        self.chk_keep_first = QCheckBox("Garder prénom des élèves")
        self.chk_keep_prof_first = QCheckBox("Garder prénom des collègues")
        self.chk_remove_images = QCheckBox("Supprimer images (photo, logo)")
        self.chk_contacts = QCheckBox("Caviarder tél., emails && étab.")
        self.chk_student_addr = QCheckBox("Caviarder adresse des élèves")

        grid_opts.addWidget(self.chk_deduplicate, 0, 0)
        grid_opts.addWidget(self.chk_dedup_student, 0, 1)
        grid_opts.addWidget(self.chk_keep_first, 1, 0)
        grid_opts.addWidget(self.chk_keep_prof_first, 1, 1)
        grid_opts.addWidget(self.chk_remove_images, 2, 0)
        grid_opts.addWidget(self.chk_contacts, 2, 1)
        grid_opts.addWidget(self.chk_student_addr, 3, 0)
        opt_layout.addLayout(grid_opts)

        label_row = QHBoxLayout()
        label_row.setContentsMargins(20, 0, 0, 0)
        lbl_motif = QLabel("↳ Motif de caviardage :")
        lbl_motif.setStyleSheet("color: #475569; font-weight: 600; background: transparent;")
        label_row.addWidget(lbl_motif)
        self.redaction_label_edit = QLineEdit()
        self.redaction_label_edit.setPlaceholderText("[ANONYMISÉ RGPD]")
        self.redaction_label_edit.setToolTip(
            _fmt_tip(
                "⬛ Texte affiché sur les zones caviardées",
                "Remplace les chaînes longues détruites dans le PDF (ex. <code>[ANONYMISÉ RGPD]</code>).",
            )
        )
        label_row.addWidget(self.redaction_label_edit, stretch=1)
        opt_layout.addLayout(label_row)

        zone_bar = QHBoxLayout()
        self.btn_zones = QPushButton("🎯 Prétraiter && Définir les zones sur aperçu...")
        self.btn_zones.clicked.connect(self._open_template_editor)
        self.lbl_zones_count = QLabel("0 zone(s)")
        self.lbl_zones_count.setStyleSheet(
            "background-color: #fff7ed; color: #c2410c; border: 1px solid #fdba74;"
            "border-radius: 7px; padding: 4px 10px; font-weight: 700; font-size: 12px;"
        )
        zone_bar.addWidget(self.btn_zones)
        self.btn_clear_shapes = QPushButton("🗑️")
        self.btn_clear_shapes.setFixedSize(32, 32)
        self.btn_clear_shapes.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_shapes.setToolTip(
            _fmt_tip(
                "🗑️ Réinitialiser les formes tracées",
                "Supprime toutes les formes géométriques (rectangles, cercles, polygones, gomme) enregistrées.",
            )
        )
        self.btn_clear_shapes.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #64748b; border: 1px solid #cbd5e1;"
            "border-radius: 7px; padding: 0px; font-size: 14px; }"
            "QPushButton:hover:enabled { background-color: #fef2f2; color: #dc2626; border-color: #fca5a5; }"
            "QPushButton:disabled { background-color: #f8fafc; color: #cbd5e1; border-color: #e2e8f0; }"
        )
        self.btn_clear_shapes.clicked.connect(self._clear_all_shapes)
        zone_bar.addWidget(self.lbl_zones_count)
        zone_bar.addWidget(self.btn_clear_shapes)
        opt_layout.addLayout(zone_bar)
        bottom_cards.addWidget(opt_box, stretch=1)
        root.addLayout(bottom_cards)

        # Barre d'actions principales
        actions_row = QHBoxLayout()
        actions_row.setSpacing(12)
        self.btn_run = QPushButton("⚡ Lancer l'anonymisation RGPD complète")
        self.btn_run.setObjectName("PrimaryAction")
        self.btn_run.setMinimumHeight(42)
        self.btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run.clicked.connect(self._run_anonymization)

        self.btn_last_report = QPushButton("📊 Dernier rapport")
        self.btn_last_report.setMinimumHeight(42)
        self.btn_last_report.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_last_report.clicked.connect(self._reopen_last_report)

        self.btn_verify_pdf = QPushButton("👁️ Vérifier le PDF anonymisé")
        self.btn_verify_pdf.setMinimumHeight(42)
        self.btn_verify_pdf.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_verify_pdf.clicked.connect(self._open_audit_viewer)

        actions_row.addWidget(self.btn_run, stretch=2)
        actions_row.addWidget(self.btn_last_report, stretch=1)
        actions_row.addWidget(self.btn_verify_pdf, stretch=1)
        root.addLayout(actions_row)

        # Barre inférieure avec badge Journal système
        status_bar = QHBoxLayout()
        status_bar.addStretch()
        self.btn_log_status = QPushButton("Journal : OK  🟢")
        self.btn_log_status.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_log_status.clicked.connect(self._open_log_dialog)
        status_bar.addWidget(self.btn_log_status)
        root.addLayout(status_bar)

    def _apply_font_size(self) -> None:
        """Applique Pure Daylight avec ascenseurs, cases à cocher et bouton principal blindés."""
        sz = self.settings.ui_font_size
        check_png = ensure_check_mark_png(get_config_file_path().parent / 'check_white.png')
        check_url = check_png.as_posix()
        self.setStyleSheet(
            f"QMainWindow, QWidget#CentralRoot {{ background-color: #f1f5f9; color: #0f172a; font-size: {sz}px; }}"
            f"QLabel, QCheckBox, QLineEdit, QPlainTextEdit {{ font-size: {sz}px; color: #0f172a; }}"
            "QFrame#WhiteCard { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
            "QFrame#VerCapsule { background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; }"
            "QLineEdit, QPlainTextEdit { background-color: #f8fafc; color: #0f172a; "
            "border: 1px solid #cbd5e1; border-radius: 7px; padding: 5px 8px; }"
            "QLineEdit:focus, QPlainTextEdit:focus { background-color: #ffffff; border: 1px solid #e05a2b; }"
            "QCheckBox { spacing: 8px; background: transparent; }"
            "QCheckBox::indicator { width: 17px; height: 17px; border-radius: 4px; "
            "border: 2px solid #94a3b8; background-color: #ffffff; }"
            "QCheckBox::indicator:hover { border-color: #e05a2b; }"
            "QCheckBox::indicator:checked { background-color: #e05a2b; border-color: #e05a2b; image: url(" + check_url + "); }"
            "QScrollBar:vertical { background: #f1f5f9; width: 10px; border-radius: 5px; margin: 2px; }"
            "QScrollBar::handle:vertical { background: #cbd5e1; min-height: 24px; border-radius: 5px; }"
            "QScrollBar::handle:vertical:hover { background: #94a3b8; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
            "QScrollBar:horizontal { background: #f1f5f9; height: 10px; border-radius: 5px; margin: 2px; }"
            "QScrollBar::handle:horizontal { background: #cbd5e1; min-width: 24px; border-radius: 5px; }"
            "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }"
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1; "
            "border-radius: 8px; padding: 6px 13px; font-weight: 600; }"
            "QPushButton:hover { background-color: #fff7ed; border-color: #fdba74; color: #0f172a; }"
            "QPushButton#IconBtn { font-size: 16px; padding: 6px 12px; border-radius: 9px; }"
            "QPushButton#PrimaryAction { background-color: #e05a2b; color: #ffffff; border: none; "
            "border-radius: 9px; font-weight: 800; font-size: 15px; padding: 9px 18px; }"
            "QPushButton#PrimaryAction:hover { background-color: #c2410c; color: #ffffff; }"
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
        self.teachers_edit.setPlainText("\n".join(self.settings.teachers_lines))
        self.redaction_label_edit.setText(self.settings.redaction_label)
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
        self.settings.teachers_lines = [
            line.strip() for line in self.teachers_edit.toPlainText().splitlines() if line.strip()
        ]
        self.settings.redaction_label = self.redaction_label_edit.text().strip() or "[ANONYMISÉ RGPD]"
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
            self.settings.teachers_lines = [t.full_name for t in teachers]
            self.settings.save()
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

            merged = [dict(s) for s in self.settings.custom_shapes]
            for z in self.settings.custom_zones:
                if len(z) == 4:
                    merged.append({"type": "rect", "coords": list(z)})

            dlg = TemplateEditorDialog(preview_pdf, merged, self)
            if dlg.exec():
                self.settings.custom_zones = []
                self.settings.custom_shapes = dlg.get_shapes()
                self.settings.save()
                self._refresh_zones_badge()

    def _run_anonymization(self) -> None:
        """Lance le pipeline complet et ouvre le dialogue moderne de rapport d'audit."""
        in_str = self.input_edit.text().strip()
        out_str = self.output_edit.text().strip()
        if not in_str or not out_str:
            dlg = MissingFilesDialog(not bool(in_str), not bool(out_str), self)
            dlg.exec()
            if dlg.want_pick_file:
                self._choose_input_pdf()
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
            exec_dlg = ExecutionAuditDialog(self)
            report = exec_dlg.execute_and_display(
                input_pdf=input_pdf,
                output_pdf=output_pdf,
                roster=roster,
                settings=self.settings,
                teachers=teachers,
            )
            self._last_report = report
            self._last_roster_count = len(roster)
        except Exception as exc:
            log_error("Échec du traitement PDF", str(exc))
            self._refresh_log_badge()
            QMessageBox.critical(self, "Erreur de traitement", str(exc))

    def _reopen_last_report(self) -> None:
        """Réouvre le dernier rapport d'audit généré."""
        if self._last_report is None:
            QMessageBox.information(self, "Rapport d'audit", "Aucun traitement n'a encore été exécuté.")
            return
        ExecutionAuditDialog(self).show_existing_report(self._last_report, self._last_roster_count)

    def _open_audit_viewer(self) -> None:
        """Ouvre la visionneuse de preuve visuelle et textuelle sur le PDF généré."""
        out_str = self.output_edit.text().strip()
        if not out_str or not Path(out_str).exists():
            QMessageBox.warning(self, "PDF introuvable", "Générez d'abord le PDF anonymisé avant de le vérifier.")
            return
        AuditViewerDialog(Path(out_str), self).exec()

    def _refresh_zones_badge(self) -> None:
        """Met à jour le compteur visuel de formes géométriques et l'état du bouton 🗑️."""
        total = len(self.settings.custom_shapes) + len(self.settings.custom_zones)
        self.lbl_zones_count.setText(f"{total} forme(s)")
        if hasattr(self, "btn_clear_shapes"):
            self.btn_clear_shapes.setEnabled(total > 0)

    def _clear_all_shapes(self) -> None:
        """Efface toutes les formes géométriques sauvegardées après confirmation."""
        total = len(self.settings.custom_shapes) + len(self.settings.custom_zones)
        if total == 0:
            return
        reply = QMessageBox.question(
            self,
            "Réinitialiser les formes",
            f"Voulez-vous supprimer les {total} forme(s) géométrique(s) enregistrée(s) ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.settings.custom_shapes = []
            self.settings.custom_zones = []
            self.settings.save()
            self._refresh_zones_badge()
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


    def _clear_pdf_selection(self) -> None:
        """Efface les chemins PDF source et sortie."""
        self.input_edit.clear()
        self.output_edit.clear()

    def _clear_students_roster(self) -> None:
        """Efface la liste des élèves."""
        self.roster_edit.clear()

    def _clear_teachers_roster(self) -> None:
        """Efface la liste des collègues et met à jour la sauvegarde locale."""
        self.teachers_edit.clear()
        self.settings.teachers_lines = []
        self.settings.save()

    def closeEvent(self, event) -> None:  # type: ignore[override]
        """Sauvegarde les réglages, données établissement et collègues à la fermeture."""
        self._save_ui_into_settings()
        super().closeEvent(event)
