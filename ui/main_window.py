"""Fenêtre principale PyQt6 native de bulletin-rgpd."""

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
from ui.dialogs import AboutDialog, HelpDialog
from ui.settings_dialog import SettingsDialog
from ui.settings_dialog import SettingsDialog
from ui.icon import build_app_icon


class MainWindow(QMainWindow):
    """Interface principale pour configurer et exécuter l'anonymisation RGPD."""

    # Méthode d'interface : __init__
    def __init__(self) -> None:
        super().__init__()
        self.settings = AppSettings.load()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(build_app_icon())
        # Activation du glisser-déposer de fichiers PDF et CSV sur toute la fenêtre
        self.setAcceptDrops(True)
        self.resize(1040, 740)
        self._build_ui()
        self._load_settings_into_ui()
        self._apply_font_size()
        self._apply_font_size()

    # Méthode d'interface : _create_section
    def _create_section(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        """Crée un panneau structuré natif avec titre en gras."""
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)
        lbl = QLabel(title)
        lbl.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(lbl)
        return frame, layout

    # Méthode d'interface : _build_ui
    def _build_ui(self) -> None:
        """Construit les widgets avec le thème système natif."""
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # Bandeau d'en-tête harmonisé avec Git & Backup Manager
        top_bar = QHBoxLayout()
        top_bar.setSpacing(12)

        # Icône applicative carrée accentuée
        app_badge = QLabel()
        app_badge.setPixmap(build_app_icon().pixmap(42, 42))
        app_badge.setFixedSize(42, 42)
        top_bar.addWidget(app_badge)

        # Titre principal de l'application
        lbl_app = QLabel(APP_NAME)
        lbl_app.setStyleSheet("font-size: 18px; font-weight: 800;")
        top_bar.addWidget(lbl_app)
        top_bar.addStretch()

        # Capsule version + date de release
        ver_card = QFrame()
        ver_card.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; }"
        )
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
        btn_style = (
            "QPushButton { background-color: #ffffff; border: 1px solid #cbd5e1;"
            "border-radius: 9px; font-size: 16px; padding: 6px 12px; }"
            "QPushButton:hover { background-color: #f1f5f9; border-color: #94a3b8; }"
        )
        btn_cfg = QPushButton("⚙️")
        btn_cfg.setToolTip("Sauvegarder immédiatement les paramètres")
        btn_cfg.setStyleSheet(btn_style + "color: #64748b;")
        btn_cfg.clicked.connect(self._save_settings_with_feedback)

        btn_help = QPushButton("❓")
        btn_help.setToolTip("Guide d'utilisation rapide")
        btn_help.setStyleSheet(btn_style + "color: #dc2626; font-weight: bold;")
        btn_help.clicked.connect(self._open_help_dialog)

        btn_about = QPushButton("ℹ️")
        btn_about.setToolTip("À propos de bulletin-rgpd")
        btn_about.setStyleSheet(btn_style + "color: #0284c7;")
        btn_about.clicked.connect(self._open_about_dialog)

        top_bar.addWidget(btn_cfg)
        top_bar.addWidget(btn_help)
        top_bar.addWidget(btn_about)
        root.addLayout(top_bar)

        # Sous-titre descriptif sous le bandeau d'en-tête
        sub_lbl = QLabel(
            "Outil visuel pour caviarder définitivement les bulletins scolaires PDF et vérifier la complétude des classes."
        )
        sub_lbl.setStyleSheet("color: #475569; font-size: 12px; margin-bottom: 2px;")
        root.addWidget(sub_lbl)

        file_box, file_layout = self._create_section("1. Fichiers PDF source et destination")
        in_row = QHBoxLayout()
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("Sélectionnez ou glissez-déposez le PDF multi-pages des bulletins...")
        btn_in = QPushButton("Parcourir PDF...")
        btn_in.clicked.connect(self._choose_input_pdf)
        in_row.addWidget(QLabel("Source :"))
        in_row.addWidget(self.input_edit)
        in_row.addWidget(btn_in)

        out_row = QHBoxLayout()
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("Chemin du PDF anonymisé de sortie...")
        btn_out = QPushButton("Enregistrer sous...")
        btn_out.clicked.connect(self._choose_output_pdf)
        out_row.addWidget(QLabel("Sortie :"))
        out_row.addWidget(self.output_edit)
        out_row.addWidget(btn_out)

        file_layout.addLayout(in_row)
        file_layout.addLayout(out_row)
        root.addWidget(file_box)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        opt_box, opt_layout = self._create_section("2. Règles d'anonymisation & Qualité")
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_keep_first = QCheckBox("Conserver le prénom de l'élève (masquer uniquement le nom)")
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_student_addr = QCheckBox("Caviarder l'adresse postale de l'élève")
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_school_info = QCheckBox("Caviarder le nom et l'adresse de l'établissement")
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_remove_images = QCheckBox("Supprimer définitivement toutes les images (photo, logo)")
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_deduplicate = QCheckBox("Détecter et supprimer les bulletins en double")

        opt_layout.addWidget(self.chk_keep_first)
        opt_layout.addWidget(self.chk_student_addr)
        opt_layout.addWidget(self.chk_school_info)
        opt_layout.addWidget(self.chk_remove_images)
        opt_layout.addWidget(self.chk_deduplicate)
        opt_layout.addWidget(QLabel("Mots-clés établissement / adresse (1 par ligne) :"))
        self.keywords_edit = QPlainTextEdit()
        self.keywords_edit.setAcceptDrops(False)
        opt_layout.addWidget(self.keywords_edit)
        splitter.addWidget(opt_box)

        roster_box, roster_layout = self._create_section("3. Liste officielle de la classe")
        roster_top = QHBoxLayout()
        roster_top.addWidget(QLabel("Collez la liste (NOM Prénom) ou importez un CSV :"))
        btn_csv = QPushButton("Importer CSV...")
        btn_csv.clicked.connect(self._import_csv_roster)
        roster_top.addWidget(btn_csv)
        roster_layout.addLayout(roster_top)

        self.roster_edit = QPlainTextEdit()
        self.roster_edit.setAcceptDrops(False)
        self.roster_edit.setPlaceholderText("DUPONT Camille\nMARTIN Léo\nBERNARD Inès")
        roster_layout.addWidget(self.roster_edit)
        splitter.addWidget(roster_box)
        root.addWidget(splitter, stretch=1)

        self.btn_run = QPushButton("Anonymiser le PDF et contrôler la classe")
        self.btn_run.setMinimumHeight(38)
        self.btn_run.setStyleSheet("font-weight: bold;")
        self.btn_run.clicked.connect(self._run_anonymization)
        root.addWidget(self.btn_run)

        rep_box, rep_layout = self._create_section("4. Rapport d'audit RGPD & Contrôle qualité")
        self.report_view = QPlainTextEdit()
        self.report_view.setAcceptDrops(False)
        self.report_view.setReadOnly(True)
        rep_layout.addWidget(self.report_view)
        root.addWidget(rep_box, stretch=1)

    # Méthode d'interface : _load_settings_into_ui
    def _load_settings_into_ui(self) -> None:
        """Synchronise l'interface avec les paramètres sauvegardés."""
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_keep_first.setChecked(self.settings.keep_first_name)
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_student_addr.setChecked(self.settings.redact_student_address)
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_school_info.setChecked(self.settings.redact_school_info)
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_remove_images.setChecked(self.settings.remove_all_images)
        # Case à cocher d'option RGPD / contrôle qualité
        self.chk_deduplicate.setChecked(self.settings.deduplicate_pages)
        self.keywords_edit.setPlainText("\n".join(self.settings.school_keywords))

    # Méthode d'interface : _save_ui_into_settings
    def _save_ui_into_settings(self) -> None:
        """Enregistre les options choisies par l'utilisateur."""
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

    # Méthode d'interface : _choose_input_pdf
    def _choose_input_pdf(self) -> None:
        """Ouvre une boîte de dialogue pour sélectionner le PDF source."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Choisir le PDF des bulletins", "", "Fichiers PDF (*.pdf)"
        )
        if file_path:
            in_path = Path(file_path)
            self.input_edit.setText(str(in_path))
            if not self.output_edit.text().strip():
                suggested = in_path.with_name(f"{in_path.stem}_RGPD.pdf")
                self.output_edit.setText(str(suggested))

    # Méthode d'interface : _choose_output_pdf
    def _choose_output_pdf(self) -> None:
        """Ouvre une boîte de dialogue pour définir le PDF de sortie."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer le PDF anonymisé", "", "Fichiers PDF (*.pdf)"
        )
        if file_path:
            self.output_edit.setText(file_path)

    # Méthode d'interface : _import_csv_roster
    def _import_csv_roster(self) -> None:
        """Charge une liste d'élèves depuis un fichier CSV."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Importer la liste de classe (CSV)", "", "Fichiers CSV (*.csv *.txt)"
        )
        if not file_path:
            return
        try:
            students = load_roster_csv(Path(file_path))
            formatted = "\n".join(s.full_name for s in students)
            self.roster_edit.setPlainText(formatted)
        except ValueError as err:
            # Notification modale à l'utilisateur
            QMessageBox.warning(self, "Erreur d'import CSV", str(err))

    # Méthode d'interface : _run_anonymization
    def _run_anonymization(self) -> None:
        """Lance le traitement complet et affiche le rapport d'audit."""
        in_str = self.input_edit.text().strip()
        out_str = self.output_edit.text().strip()
        if not in_str or not out_str:
            # Notification modale à l'utilisateur
            QMessageBox.warning(
                self, "Fichiers requis", "Veuillez renseigner le PDF source et le PDF de sortie."
            )
            return

        input_pdf = Path(in_str)
        output_pdf = Path(out_str)
        if not input_pdf.exists():
            # Notification modale à l'utilisateur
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
            # Notification modale à l'utilisateur
            QMessageBox.information(
                self,
                "Traitement terminé",
                f"PDF anonymisé généré avec succès :\n{output_pdf}",
            )
        except Exception as exc:
            # Notification modale à l'utilisateur
            QMessageBox.critical(self, "Erreur de traitement", str(exc))

    # Méthode d'interface : _display_report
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
                lines.append(
                    f"ℹ️ Pages sans correspondance dans la liste : {report.unmatched_pages}"
                )
        else:
            lines.append("ℹ️ Aucune liste de classe fournie (contrôle des manquants ignoré).")

        self.report_view.setPlainText("\n".join(lines))

    # Méthode d'interface : _save_settings_with_feedback
    def _apply_font_size(self) -> None:
        """Applique la taille de police configurée sur toute la fenêtre."""
        # Mise à jour dynamique de la taille de police en pixels
        size = self.settings.ui_font_size
        self.setStyleSheet(f"QWidget {{ font-size: {size}px; }}")

    def _save_settings_with_feedback(self) -> None:
        """Ouvre le dialogue Paramètres généraux et applique les changements."""
        # Synchronisation préalable des cases à cocher courantes
        self._save_ui_into_settings()
        dlg = SettingsDialog(self.settings, self)
        if dlg.exec():
            self._load_settings_into_ui()
            self._apply_font_size()

    # Méthode d'interface : _open_help_dialog
    def _open_help_dialog(self) -> None:
        """Ouvre la fenêtre d'aide rapide."""
        # Affichage modal du guide d'utilisation
        HelpDialog(self).exec()

    # Méthode d'interface : _open_about_dialog
    def _open_about_dialog(self) -> None:
        """Ouvre la boîte de dialogue À propos harmonisée."""
        # Affichage modal des informations de version et auteurs
        AboutDialog(self).exec()

    # Méthode d'interface : dragEnterEvent
    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        """Accepte le survol si au moins un fichier PDF, CSV ou TXT est glissé."""
        # Vérification des URLs locales transportées par l'événement
        if event is not None and event.mimeData() is not None and event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                suffix = Path(url.toLocalFile()).suffix.lower()
                if suffix in {".pdf", ".csv", ".txt"}:
                    event.acceptProposedAction()
                    return
        if event is not None:
            event.ignore()

    # Méthode d'interface : dropEvent
    def dropEvent(self, event: QDropEvent | None) -> None:
        """Charge automatiquement le PDF source ou la liste CSV déposée."""
        # Extraction des fichiers locaux déposés sur la fenêtre
        if event is None or event.mimeData() is None or not event.mimeData().hasUrls():
            return
        for url in event.mimeData().urls():
            dropped_path = Path(url.toLocalFile())
            if not dropped_path.is_file():
                continue
            suffix = dropped_path.suffix.lower()
            # Cas 1 : dépôt d'un fichier PDF de bulletins
            if suffix == ".pdf":
                self.input_edit.setText(str(dropped_path))
                suggested = dropped_path.with_name(f"{dropped_path.stem}_RGPD.pdf")
                self.output_edit.setText(str(suggested))
            # Cas 2 : dépôt d'une liste officielle de classe (CSV ou TXT)
            elif suffix in {".csv", ".txt"}:
                try:
                    students = load_roster_csv(dropped_path)
                    self.roster_edit.setPlainText("\n".join(s.full_name for s in students))
                except ValueError as err:
                    # Notification modale à l'utilisateur
                    QMessageBox.warning(self, "Erreur d'import CSV", str(err))
        event.acceptProposedAction()
        btn_csv = QPushButton("📄 Importer CSV...")
        btn_csv.setToolTip(
            _fmt_tip(
                "📋 Import liste de classe",
                "Accepte les fichiers CSV (; , tabulation) ou texte libre.<br>"
                "Permet de détecter tout élève manquant dans le PDF.",
            )
        )
        btn_csv.clicked.connect(self._import_csv_roster)
        roster_top.addWidget(btn_csv)
        roster_layout.addLayout(roster_top)

        self.roster_edit = QPlainTextEdit()
        self.roster_edit.setAcceptDrops(False)
        self.roster_edit.setPlaceholderText("DUPONT Camille\nMARTIN Léo\nBERNARD Inès")
        roster_layout.addWidget(self.roster_edit)
        splitter.addWidget(roster_box)
        root.addWidget(splitter, stretch=1)

        # Bouton principal Terracotta
        self.btn_run = QPushButton("⚡ Anonymiser le PDF et contrôler la classe")
        self.btn_run.setObjectName("PrimaryAction")
        self.btn_run.setMinimumHeight(42)
        self.btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run.setToolTip(
            _fmt_tip(
                "⚡ Lancer le caviardage RGPD",
                "Exécute la déduplication, la suppression d'images,<br>"
                "la destruction irréversible des glyphes et l'audit de classe.",
            )
        )
        self.btn_run.clicked.connect(self._run_anonymization)
        root.addWidget(self.btn_run)

        # Carte 4 : Rapport d'audit
        rep_box, rep_layout = self._create_section("4. Rapport d'audit RGPD & Contrôle qualité")
        self.report_view = QPlainTextEdit()
        self.report_view.setAcceptDrops(False)
        self.report_view.setReadOnly(True)
        rep_layout.addWidget(self.report_view)
        root.addWidget(rep_box, stretch=1)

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
        rep_layout.addWidget(self.report_view)
        root.addWidget(rep_box, stretch=1)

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
