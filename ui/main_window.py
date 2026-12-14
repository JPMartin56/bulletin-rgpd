"""Fenêtre principale PyQt6 Pure Daylight de bulletin-rgpd."""

# Imports standards et PyQt6 pour l'interface principale
from pathlib import Path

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
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from config import APP_NAME, APP_RELEASE_DATE, APP_TITLE, APP_VERSION, AppSettings
from core.pdf_anonymizer import AuditReport, process_bulletins_pdf
from core.roster import load_roster_csv, parse_roster_text
from core.sys_logger import log_error, read_system_log
from ui.dialogs import AboutDialog, HelpDialog
from ui.log_dialog import SystemLogDialog
from ui.drop_zone import CsvDropZone, PdfDropZone
from ui.icon import build_app_icon
from ui.settings_dialog import SettingsDialog
from ui.template_editor import TemplateEditorDialog
from ui.template_editor import TemplateEditorDialog

def _fmt_tip(title: str, body: str, hint: str = "") -> str:
    """Formate une infobulle HTML homogène avec le dialogue À propos."""
    # Construction du bloc HTML stylisé pour QToolTip
    extra = f"<br><span style='color:#0284c7;'>{hint}</span>" if hint else ""
    return f"<div style='padding:4px;'><b>{title}</b><br><br>{body}{extra}</div>"

class MainWindow(QMainWindow):
    """Interface principale Pure Daylight pour l'anonymisation RGPD."""

    def __init__(self) -> None:
        super().__init__()
        # Chargement des préférences et configuration de la fenêtre principale
        self.settings = AppSettings.load()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(build_app_icon())
        self.setAcceptDrops(True)
        self.resize(1100, 800)
        self._build_ui()
        self._load_settings_into_ui()
        self._apply_font_size()
        self._refresh_log_badge()

    def _create_section(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        """Crée une carte blanche Pure Daylight avec titre accentué."""
        # Conteneur carte blanche avec bordure gris perle (#e2e8f0)
        frame = QFrame()
        frame.setObjectName("WhiteCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        lbl = QLabel(title)
        lbl.setStyleSheet("font-weight: 800; color: #0f172a; background: transparent; border: none;")
        layout.addWidget(lbl)
        return frame, layout

    def _build_ui(self) -> None:
        """Construit les widgets avec le thème clair harmonisé."""
        central = QWidget()
        central.setObjectName("CentralRoot")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        # Bandeau d'en-tête harmonisé avec Git & Backup Manager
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

        # Capsule version + date de release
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

        # Boutons icônes rapides : Paramètres, Aide, À propos
        btn_cfg = QPushButton("⚙️")
        btn_cfg.setObjectName("IconBtn")
        btn_cfg.setToolTip(_fmt_tip("⚙️ Paramètres généraux", "Taille de police et options RGPD par défaut."))
        btn_cfg.clicked.connect(self._save_settings_with_feedback)

        btn_help = QPushButton("❓")
        btn_help.setObjectName("IconBtn")
        btn_help.setToolTip(_fmt_tip("❓ Guide rapide", "Étapes de caviardage irréversible et d'audit."))
        btn_help.clicked.connect(self._open_help_dialog)

        btn_about = QPushButton("ℹ️")
        btn_about.setObjectName("IconBtn")
        btn_about.setToolTip(_fmt_tip("ℹ️ À propos", "Versions Python, PyQt6, PyMuPDF et auteurs."))
        btn_about.clicked.connect(self._open_about_dialog)

        top_bar.addWidget(btn_cfg)
        top_bar.addWidget(btn_help)
        top_bar.addWidget(btn_about)
        root.addLayout(top_bar)

        sub_lbl = QLabel(
            "Outil visuel pour caviarder définitivement les bulletins scolaires PDF et vérifier la complétude des classes."
        )
        sub_lbl.setStyleSheet("color: #475569; font-size: 13px; margin-bottom: 2px;")
        root.addWidget(sub_lbl)

        # Carte 1 : Zone de glisser-déposer + chemins source/sortie
        file_box, file_layout = self._create_section("1. Fichiers PDF source et destination")
        self.drop_zone = PdfDropZone()
        self.drop_zone.file_dropped.connect(self._handle_dropped_file)
        self.drop_zone.setToolTip(
            _fmt_tip("📥 Zone de dépôt rapide", "Déposez ici un fichier <b>.pdf</b> ou une liste <b>.csv / .txt</b>.")
        )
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

        # Zone centrale : Règles RGPD & Liste de classe
        splitter = QSplitter(Qt.Orientation.Horizontal)

        opt_box, opt_layout = self._create_section("2. Règles d'anonymisation RGPD & Qualité")
        zone_bar = QHBoxLayout()
        self.btn_zones = QPushButton("🎯 Définir les zones sur un aperçu...")
        self.btn_zones.setToolTip(
            _fmt_tip(
                "🎯 Caviardage visuel sur page type",
                "Ouvre l'aperçu du PDF pour tracer à la souris les cadres exacts<br>"
                "(en-tête établissement, adresse, photo...) à supprimer sur toutes les pages.",
            )
        )
        self.btn_zones.clicked.connect(self._open_template_editor)
        self.lbl_zones_count = QLabel("0 zone(s)")
        self.lbl_zones_count.setStyleSheet(
            "background-color: #fff7ed; color: #c2410c; border: 1px solid #fdba74;"
            "border-radius: 7px; padding: 4px 10px; font-weight: 700; font-size: 12px;"
        )
        zone_bar.addWidget(self.btn_zones)
        zone_bar.addWidget(self.lbl_zones_count)
        opt_layout.addLayout(zone_bar)
        zone_bar = QHBoxLayout()
        self.btn_zones = QPushButton("🎯 Définir les zones sur un aperçu...")
        self.btn_zones.setToolTip(
            _fmt_tip(
                "🎯 Caviardage visuel sur page type",
                "Ouvre l'aperçu du PDF pour tracer à la souris les cadres exacts<br>"
                "(en-tête établissement, adresse, photo...) à supprimer sur toutes les pages.",
            )
        )
        self.btn_zones.clicked.connect(self._open_template_editor)
        self.lbl_zones_count = QLabel("0 zone(s)")
        self.lbl_zones_count.setStyleSheet(
            "background-color: #fff7ed; color: #c2410c; border: 1px solid #fdba74;"
            "border-radius: 7px; padding: 4px 10px; font-weight: 700; font-size: 12px;"
        )
        zone_bar.addWidget(self.btn_zones)
        zone_bar.addWidget(self.lbl_zones_count)
        opt_layout.addLayout(zone_bar)
        self.chk_keep_first = QCheckBox("Conserver le prénom de l'élève (masquer uniquement le nom)")
        self.chk_keep_first.setToolTip(_fmt_tip("👤 Prénom conservé", "Masque le nom de famille mais laisse le prénom visible."))
        self.chk_student_addr = QCheckBox("Caviarder l'adresse postale de l'élève")
        self.chk_student_addr.setToolTip(_fmt_tip("🏠 Adresse élève", "Détruit les lignes d'adresse postale et codes postaux."))
        self.chk_school_info = QCheckBox("Caviarder le nom et l'adresse de l'établissement")
        self.chk_school_info.setToolTip(_fmt_tip("🏫 Établissement", "Supprime les lignes contenant les mots-clés ci-dessous."))
        self.chk_remove_images = QCheckBox("Supprimer définitivement toutes les images (photo, logo)")
        self.chk_remove_images.setToolTip(_fmt_tip("🖼️ Purge des images", "Retire physiquement photo d'identité et logo."))
        self.chk_deduplicate = QCheckBox("Détecter et supprimer les bulletins en double")
        self.chk_deduplicate.setToolTip(_fmt_tip("♻️ Déduplication", "Élimine les pages identiques via empreinte SHA-256."))

        opt_layout.addWidget(self.chk_keep_first)
        opt_layout.addWidget(self.chk_student_addr)
        opt_layout.addWidget(self.chk_school_info)
        opt_layout.addWidget(self.chk_remove_images)
        opt_layout.addWidget(self.chk_deduplicate)
        opt_layout.addWidget(QLabel("Mots-clés établissement / adresse (1 par ligne) :"))
        self.keywords_edit = QPlainTextEdit()
        self.keywords_edit.setAcceptDrops(False)
        self.keywords_edit.setToolTip(
            _fmt_tip(
                "🏫 Mots-clés d'établissement et d'adresse",
                "Toute ligne du bulletin contenant un de ces mots-clés<br>"
                "(insensible à la casse) sera intégralement caviardée.<br>"
                "Ajoutez par exemple le nom exact de votre collège ou lycée.",
            )
        )
        opt_layout.addWidget(self.keywords_edit)
        splitter.addWidget(opt_box)

        roster_box, roster_layout = self._create_section("3. Liste officielle de la classe")
        self.csv_drop_zone = CsvDropZone()
        self.csv_drop_zone.csv_dropped.connect(self._handle_dropped_file)
        self.csv_drop_zone.setToolTip(
            _fmt_tip(
                "📥 Dépôt direct de liste de classe",
                "Glissez-déposez un fichier <b>.csv</b> ou <b>.txt</b> ici.<br>"
                "Formats reconnus : <code>DUPONT;Camille</code>, <code>DUPONT,Camille</code> ou <code>DUPONT Camille</code>.",
            )
        )
        roster_layout.addWidget(self.csv_drop_zone)
        roster_top = QHBoxLayout()
        roster_top.addWidget(QLabel("Collez la liste (NOM Prénom) ou importez un CSV :"))
        btn_csv = QPushButton("📄 Importer CSV...")
        btn_csv.setToolTip(
            _fmt_tip(
                "📋 Formats CSV et texte acceptés",
                "• <b>Colonnes séparées</b> par <code>;</code>, <code>,</code> ou tabulation :<br>"
                "&nbsp;&nbsp;<code>DUPONT;Camille</code> ou <code>MARTIN,Léo</code><br>"
                "• <b>Texte libre</b> (1 élève par ligne) : <code>BERNARD Inès</code><br>"
                "• <b>En-têtes ignorés</b> automatiquement (Nom, Prénom, Élève)<br>"
                "• <b>Encodages</b> : UTF-8 (avec ou sans BOM Excel) et Latin-1",
                "Astuce : vous pouvez aussi glisser-déposer le .csv ici",
            )
        )
        btn_csv.clicked.connect(self._import_csv_roster)
        roster_top.addWidget(btn_csv)
        roster_layout.addLayout(roster_top)

        self.roster_edit = QPlainTextEdit()
        self.roster_edit.setAcceptDrops(False)
        self.roster_edit.setToolTip(
            _fmt_tip(
                "📝 Saisie ou collage de la classe",
                "Collez directement votre liste depuis Pronote, ÉcoleDirecte ou Calc :<br>"
                "• <code>DUPONT Camille</code><br>"
                "• <code>MARTIN;Léo</code><br>"
                "La comparaison ignore les majuscules, les tirets et les accents.",
            )
        )
        self.roster_edit.setPlaceholderText("DUPONT Camille\nMARTIN Léo\nBERNARD Inès")
        roster_layout.addWidget(self.roster_edit)
        splitter.addWidget(roster_box)
        root.addWidget(splitter, stretch=1)

        self.btn_run = QPushButton("⚡ Anonymiser le PDF et contrôler la classe")
        self.btn_run.setObjectName("PrimaryAction")
        self.btn_run.setMinimumHeight(42)
        self.btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run.setToolTip(_fmt_tip("⚡ Lancer le traitement", "Exécute le caviardage irréversible et l'audit de classe."))
        self.btn_run.clicked.connect(self._run_anonymization)
        root.addWidget(self.btn_run)

        rep_box, rep_layout = self._create_section("4. Rapport d'audit RGPD & Contrôle qualité")
        self.report_view = QPlainTextEdit()
        self.report_view.setAcceptDrops(False)
        self.report_view.setReadOnly(True)
        rep_layout.addWidget(self.report_view)
        root.addWidget(rep_box, stretch=1)

        # Barre inférieure discrète avec indicateur cliquable de journal système
        status_bar = QHBoxLayout()
        status_bar.addStretch()
        self.btn_log_status = QPushButton("Journal : OK  🟢")
        self.btn_log_status.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_log_status.setToolTip(
            _fmt_tip("📋 Journal système", "Cliquer pour ouvrir le journal des erreurs et crashs.")
        )
        self.btn_log_status.clicked.connect(self._open_log_dialog)
        status_bar.addWidget(self.btn_log_status)
        root.addLayout(status_bar)

    def _apply_font_size(self) -> None:
        """Applique le thème Pure Daylight et la taille de police configurée."""
        # Feuille de style unifiée Pure Daylight + QToolTip bordure orange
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
        # Chargement des préférences booléennes et mots-clés
        self.chk_keep_first.setChecked(self.settings.keep_first_name)
        self.chk_student_addr.setChecked(self.settings.redact_student_address)
        self.chk_school_info.setChecked(self.settings.redact_school_info)
        self.chk_remove_images.setChecked(self.settings.remove_all_images)
        self.chk_deduplicate.setChecked(self.settings.deduplicate_pages)
        self.keywords_edit.setPlainText("\n".join(self.settings.school_keywords))
        self._refresh_zones_badge()
        self._refresh_zones_badge()

    def _save_ui_into_settings(self) -> None:
        """Enregistre les options choisies par l'utilisateur."""
        # Persistance des réglages dans config_user.json
        self.settings.keep_first_name = self.chk_keep_first.isChecked()
        self.settings.redact_student_address = self.chk_student_addr.isChecked()
        self.settings.redact_school_info = self.chk_school_info.isChecked()
        self.settings.remove_all_images = self.chk_remove_images.isChecked()
        self.settings.deduplicate_pages = self.chk_deduplicate.isChecked()
        self.settings.school_keywords = [
            line.strip()
            for line in self.keywords_edit.toPlainText().splitlines()
            if line.strip()
        ]
        self.settings.save()

    def _apply_pdf_path(self, in_path: Path) -> None:
        """Met à jour les champs source/sortie et l'état visuel de la drop zone."""
        # Mise à jour de la source et suggestion automatique du fichier *_RGPD.pdf
        self.input_edit.setText(str(in_path))
        suggested = in_path.with_name(f"{in_path.stem}_RGPD.pdf")
        self.output_edit.setText(str(suggested))
        self.drop_zone.set_loaded_pdf(in_path)

    def _handle_dropped_file(self, dropped_path: Path) -> None:
        """Traite un fichier PDF, CSV ou TXT déposé sur la zone ou la fenêtre."""
        # Aiguillage selon l'extension du fichier déposé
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
        """Ouvre une boîte de dialogue pour sélectionner le PDF source."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Choisir le PDF des bulletins", "", "Fichiers PDF (*.pdf)"
        )
        if file_path:
            self._apply_pdf_path(Path(file_path))

    def _choose_output_pdf(self) -> None:
        """Ouvre une boîte de dialogue pour définir le PDF de sortie."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer le PDF anonymisé", "", "Fichiers PDF (*.pdf)"
        )
        if file_path:
            self.output_edit.setText(file_path)

    def _import_csv_roster(self) -> None:
        """Charge une liste d'élèves depuis un fichier CSV."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Importer la liste de classe (CSV)", "", "Fichiers CSV (*.csv *.txt)"
        )
        if file_path:
            self._handle_dropped_file(Path(file_path))

    def _run_anonymization(self) -> None:
        """Lance le traitement complet et affiche le rapport d'audit."""
        in_str = self.input_edit.text().strip()
        out_str = self.output_edit.text().strip()
        if not in_str or not out_str:
            QMessageBox.warning(
                self, "Fichiers requis", "Veuillez renseigner le PDF source et le PDF de sortie."
            )
            return

        input_pdf = Path(in_str)
        output_pdf = Path(out_str)
        if not input_pdf.exists():
            QMessageBox.critical(self, "Fichier introuvable", f"Introuvable : {input_pdf}")
            return

        self._save_ui_into_settings()
        roster = parse_roster_text(self.roster_edit.toPlainText())

        try:
            report = process_bulletins_pdf(
                input_pdf=input_pdf,
                output_pdf=output_pdf,
                roster=roster,
                settings=self.settings,
            )
            self._display_report(report, len(roster))
            QMessageBox.information(
                self, "Traitement terminé", f"PDF anonymisé généré avec succès :\n{output_pdf}"
            )
        except Exception as exc:
            log_error("Échec du traitement PDF", str(exc))
            self._refresh_log_badge()
            QMessageBox.critical(self, "Erreur de traitement", str(exc))

    def _display_report(self, report: AuditReport, roster_count: int) -> None:
        """Formate et affiche le bilan de caviardage et de contrôle qualité."""
        lines = [
            f"✅ Fichier généré : {report.output_file}",
            f"📄 Pages initiales : {report.total_pages_initial} -> Pages finales : {report.total_pages_final}",
            f"♻️ Doublons supprimés : {len(report.duplicate_pages_removed)} (pages {report.duplicate_pages_removed or 'aucune'})",
            f"🖼️ Images supprimées définitivement : {report.images_removed_count}",
            f"⬛ Zones caviardées (suppression glyphes) : {report.redactions_applied_count}",
            "",
        ]
        if roster_count > 0:
            lines.append(
                f"📋 Contrôle liste de classe : {len(report.matched_students)}/{roster_count} élèves trouvés"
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
            lines.append("ℹ️ Aucune liste de classe fournie (contrôle des manquants ignoré).")

        self.report_view.setPlainText("\n".join(lines))

    def _save_settings_with_feedback(self) -> None:
        """Ouvre le dialogue Paramètres généraux et applique les changements."""
        self._save_ui_into_settings()
        dlg = SettingsDialog(self.settings, self)
        if dlg.exec():
            self._load_settings_into_ui()
            self._apply_font_size()
        self._refresh_log_badge()

    def _open_help_dialog(self) -> None:
        """Ouvre la fenêtre d'aide rapide."""
        HelpDialog(self).exec()

    def _open_about_dialog(self) -> None:
        """Ouvre la boîte de dialogue À propos harmonisée."""
        AboutDialog(self).exec()

    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        """Délègue le survol de fichiers à la zone de dépôt."""
        self.drop_zone.dragEnterEvent(event)

    def dragLeaveEvent(self, event: QDragLeaveEvent | None) -> None:
        """Délègue la sortie de survol à la zone de dépôt."""
        self.drop_zone.dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent | None) -> None:
        """Délègue le dépôt de fichiers à la zone de dépôt."""
        self.drop_zone.dropEvent(event)

    def _refresh_log_badge(self) -> None:
        """Met à jour le badge vert/rouge du journal système en bas à droite."""
        # Lecture de l'état courant du journal système
        _, has_error = read_system_log()
        if has_error:
            self.btn_log_status.setText("Erreur détectée  🔴")
            self.btn_log_status.setStyleSheet(
                "QPushButton { background-color: #fef2f2; color: #b91c1c; border: 1px solid #fca5a5;"
                "border-radius: 8px; padding: 4px 12px; font-weight: 700; font-size: 12px; }"
                "QPushButton:hover { background-color: #fee2e2; }"
            )
        else:
            self.btn_log_status.setText("Journal : OK  🟢")
            self.btn_log_status.setStyleSheet(
                "QPushButton { background-color: #f0fdf4; color: #15803d; border: 1px solid #bbf7d0;"
                "border-radius: 8px; padding: 4px 12px; font-weight: 700; font-size: 12px; }"
                "QPushButton:hover { background-color: #dcfce7; }"
            )

    def _open_log_dialog(self) -> None:
        """Ouvre le dialogue Journal système et actualise le badge."""
        SystemLogDialog(self).exec()
        self._refresh_log_badge()

    def _refresh_zones_badge(self) -> None:
        """Met à jour le compteur visuel de zones géométriques définies."""
        count = len(self.settings.custom_zones)
        self.lbl_zones_count.setText(f"{count} zone(s)")

    def _open_template_editor(self) -> None:
        """Ouvre l'éditeur visuel sur le PDF sélectionné pour tracer les zones RGPD."""
        in_str = self.input_edit.text().strip()
        if not in_str or not Path(in_str).exists():
            QMessageBox.warning(
                self,
                "PDF requis",
                "Veuillez d'abord sélectionner ou glisser-déposer un fichier PDF source.",
            )
            return
        dlg = TemplateEditorDialog(Path(in_str), self.settings.custom_zones, self)
        if dlg.exec():
            self.settings.custom_zones = dlg.get_zones()
            self.settings.save()
            self._refresh_zones_badge()

    def _refresh_zones_badge(self) -> None:
        """Met à jour le compteur visuel de zones géométriques définies."""
        count = len(self.settings.custom_zones)
        self.lbl_zones_count.setText(f"{count} zone(s)")

    def _open_template_editor(self) -> None:
        """Ouvre l'éditeur visuel sur le PDF sélectionné pour tracer les zones RGPD."""
        in_str = self.input_edit.text().strip()
        if not in_str or not Path(in_str).exists():
            QMessageBox.warning(
                self,
                "PDF requis",
                "Veuillez d'abord sélectionner ou glisser-déposer un fichier PDF source.",
            )
            return
        dlg = TemplateEditorDialog(Path(in_str), self.settings.custom_zones, self)
        if dlg.exec():
            self.settings.custom_zones = dlg.get_zones()
            self.settings.save()
            self._refresh_zones_badge()
