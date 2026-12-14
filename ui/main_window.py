"""Fenêtre principale PyQt6 moderne de bulletin-rgpd."""

from pathlib import Path

from PyQt6.QtCore import Qt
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

from config import APP_TITLE, APP_VERSION, AppSettings
from core.pdf_anonymizer import AuditReport, process_bulletins_pdf
from core.roster import load_roster_csv, parse_roster_text
from ui.theme import MODERN_STYLESHEET


class MainWindow(QMainWindow):
    """Interface principale moderne pour l'anonymisation RGPD de bulletins."""

    def __init__(self) -> None:
        super().__init__()
        self.settings = AppSettings.load()
        self.setWindowTitle(APP_TITLE)
        self.resize(1060, 760)
        self.setStyleSheet(MODERN_STYLESHEET)
        self._build_ui()
        self._load_settings_into_ui()

    def _create_card(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        """Crée un conteneur carte moderne avec titre accentué."""
        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        lbl = QLabel(title)
        lbl.setObjectName("SectionTitle")
        layout.addWidget(lbl)
        return card, layout

    def _build_ui(self) -> None:
        """Construit l'interface moderne basée sur des cartes QSS."""
        central = QWidget()
        central.setObjectName("CentralWidget")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        header_title = QLabel(f"🛡️ bulletin-rgpd • {APP_VERSION}")
        header_title.setObjectName("HeaderTitle")
        header_sub = QLabel(
            "Caviardage irréversible PyMuPDF, purge des images et contrôle d'effectif de classe"
        )
        header_sub.setObjectName("HeaderSubtitle")
        root.addWidget(header_title)
        root.addWidget(header_sub)

        file_card, file_layout = self._create_card("1. Fichiers PDF source et destination")
        in_row = QHBoxLayout()
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("Sélectionnez le PDF multi-pages des bulletins...")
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
        root.addWidget(file_card)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        opt_card, opt_layout = self._create_card("2. Règles d'anonymisation & Qualité")
        self.chk_keep_first = QCheckBox("Conserver le prénom de l'élève (masquer uniquement le nom)")
        self.chk_student_addr = QCheckBox("Caviarder l'adresse postale de l'élève")
        self.chk_school_info = QCheckBox("Caviarder le nom et l'adresse de l'établissement")
        self.chk_remove_images = QCheckBox("Supprimer définitivement toutes les images (photo, logo)")
        self.chk_deduplicate = QCheckBox("Détecter et supprimer les bulletins en double")

        opt_layout.addWidget(self.chk_keep_first)
        opt_layout.addWidget(self.chk_student_addr)
        opt_layout.addWidget(self.chk_school_info)
        opt_layout.addWidget(self.chk_remove_images)
        opt_layout.addWidget(self.chk_deduplicate)
        opt_layout.addWidget(QLabel("Mots-clés établissement / adresse (1 par ligne) :"))
        self.keywords_edit = QPlainTextEdit()
        opt_layout.addWidget(self.keywords_edit)
        splitter.addWidget(opt_card)

        roster_card, roster_layout = self._create_card("3. Liste officielle de la classe")
        roster_top = QHBoxLayout()
        roster_top.addWidget(QLabel("Collez la liste (NOM Prénom) ou importez un CSV :"))
        btn_csv = QPushButton("Importer CSV...")
        btn_csv.clicked.connect(self._import_csv_roster)
        roster_top.addWidget(btn_csv)
        roster_layout.addLayout(roster_top)

        self.roster_edit = QPlainTextEdit()
        self.roster_edit.setPlaceholderText("DUPONT Camille\nMARTIN Léo\nBERNARD Inès")
        roster_layout.addWidget(self.roster_edit)
        splitter.addWidget(roster_card)
        root.addWidget(splitter, stretch=1)

        self.btn_run = QPushButton("⚡ Anonymiser le PDF et contrôler la classe")
        self.btn_run.setObjectName("PrimaryButton")
        self.btn_run.clicked.connect(self._run_anonymization)
        root.addWidget(self.btn_run)

        rep_card, rep_layout = self._create_card("4. Rapport d'audit RGPD & Contrôle qualité")
        self.report_view = QPlainTextEdit()
        self.report_view.setReadOnly(True)
        rep_layout.addWidget(self.report_view)
        root.addWidget(rep_card, stretch=1)

    def _load_settings_into_ui(self) -> None:
        """Synchronise l'interface avec les paramètres sauvegardés."""
        self.chk_keep_first.setChecked(self.settings.keep_first_name)
        self.chk_student_addr.setChecked(self.settings.redact_student_address)
        self.chk_school_info.setChecked(self.settings.redact_school_info)
        self.chk_remove_images.setChecked(self.settings.remove_all_images)
        self.chk_deduplicate.setChecked(self.settings.deduplicate_pages)
        self.keywords_edit.setPlainText("\n".join(self.settings.school_keywords))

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
        if not file_path:
            return
        try:
            students = load_roster_csv(Path(file_path))
            formatted = "\n".join(s.full_name for s in students)
            self.roster_edit.setPlainText(formatted)
        except ValueError as err:
            QMessageBox.warning(self, "Erreur d'import CSV", str(err))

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
                self,
                "Traitement terminé",
                f"PDF anonymisé généré avec succès :\n{output_pdf}",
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
                lines.append(
                    f"ℹ️ Pages sans correspondance dans la liste : {report.unmatched_pages}"
                )
        else:
            lines.append("ℹ️ Aucune liste de classe fournie (contrôle des manquants ignoré).")

        self.report_view.setPlainText("\n".join(lines))
