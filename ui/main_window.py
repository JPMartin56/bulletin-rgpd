import time
import webbrowser
"""Fenêtre principale PyQt6 Pure Daylight compacte de bulletin-rgpd."""

# Imports standards et PyQt6 pour l'interface principale
from pathlib import Path
import tempfile

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import (
    QStyleOptionTab,
    QStylePainter,
    QTabBar,
    QTabWidget,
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
from core.update_checker import UpdateCheckWorker
from ui.execution_audit_dialog import ExecutionAuditDialog
from ui.audit_viewer import AuditViewerDialog
from ui.exploitation_panel import ExploitationPanel
from ui.dialogs import AboutDialog, HelpDialog
from ui.drop_zone import CsvDropZone, PdfDropZone
from ui.icon import build_app_icon, ensure_check_mark_png
from ui.log_dialog import SystemLogDialog
from ui.missing_files_dialog import MissingFilesDialog
from ui.settings_dialog import SettingsDialog
from ui.coffee_easter_egg import BugReportDialog, ChristmasCoffeeDialog
from ui.template_editor import TemplateEditorDialog
from ui.tooltips import apply_global_tooltip_theme, fmt_tip
from core.privacy import display_name, set_discreet

# Méthode _fmt_tip
def _fmt_tip(title: str, body: str, hint: str = "") -> str:
    return fmt_tip(title, body, hint)

def _legacy_fmt_tip(title: str, body: str, hint: str = "") -> str:
    """Formate une infobulle HTML homogène avec le dialogue À propos."""
    extra = f"<br><span style='color:#0284c7;'>{hint}</span>" if hint else ""
    return f"<div style='padding:4px;'><b>{title}</b><br><br>{body}{extra}</div>"

# Classe MainWindow
class StepTabBar(QTabBar):
    """Barre de volets d'étapes connectés au panneau principal avec liaison visuelle."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.valid_steps: dict[int, bool] = {}
        self.accent_color: str = "#e05a2b"

    def paintEvent(self, event) -> None:  # type: ignore[override]
        from PyQt6.QtGui import QColor, QFont, QPainterPath, QPen
        painter = QStylePainter(self)
        opt = QStyleOptionTab()
        ac_c = QColor(self.accent_color)
        if not ac_c.isValid():
            ac_c = QColor("#e05a2b")
        count = self.count()
        for idx in range(count):
            self.initStyleOption(opt, idx)
            full_r = self.tabRect(idx)
            is_sel = idx == self.currentIndex()
            is_ok = self.valid_steps.get(idx, False)
            # Dessiner la flèche de liaison entre les volets
            if idx < count - 1:
                arrow_r = full_r.adjusted(full_r.width() - 22, 0, 0, 0)
                painter.save()
                painter.setPen(QColor("#94a3b8"))
                f_ar = QFont(self.font())
                f_ar.setBold(True)
                painter.setFont(f_ar)
                painter.drawText(arrow_r, Qt.AlignmentFlag.AlignCenter, "➔")
                painter.restore()
            rect = full_r.adjusted(0, 7 if not is_sel else 0, -24 if idx < count - 1 else -2, 2 if is_sel else -2)
            if is_sel:
                bg = QColor("#16a34a") if is_ok else ac_c
                bd = QColor("#15803d") if is_ok else ac_c.darker(115)
                fg = QColor("#ffffff")
            elif is_ok:
                bg, bd, fg = QColor("#dcfce7"), QColor("#86efac"), QColor("#15803d")
            else:
                bg, bd, fg = QColor("#e2e8f0"), QColor("#cbd5e1"), QColor("#475569")
            painter.save()
            painter.setRenderHint(painter.RenderHint.Antialiasing)
            path = QPainterPath()
            r = 11.0
            x, y, w, h = float(rect.x()), float(rect.y()), float(rect.width()), float(rect.height())
            path.moveTo(x, y + h)
            path.lineTo(x, y + r)
            path.quadTo(x, y, x + r, y)
            path.lineTo(x + w - r, y)
            path.quadTo(x + w, y, x + w, y + r)
            path.lineTo(x + w, y + h)
            path.closeSubpath()
            painter.setBrush(bg)
            painter.setPen(QPen(bd, 1.5 if is_sel else 1.0))
            painter.drawPath(path)
            f_txt = QFont(self.font())
            f_txt.setBold(is_sel or is_ok)
            painter.setFont(f_txt)
            painter.setPen(fg)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, opt.text)
            painter.restore()

class MainWindow(QMainWindow):
    """Interface principale compacte Pure Daylight pour l'anonymisation RGPD."""

    # Méthode __init__
    def __init__(self) -> None:
        super().__init__()
        self.settings = AppSettings.load()
        self._last_report: AuditReport | None = None
        set_discreet(self.settings.discreet_mode)
        self._last_roster_count: int = 0
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(build_app_icon())
        self.resize(1120, 740)
        self._build_ui()
        for _chk in (self.chk_deduplicate, self.chk_dedup_student, self.chk_keep_first, self.chk_keep_prof_first, self.chk_remove_images, self.chk_contacts, self.chk_student_addr, self.chk_generic):
            _chk.toggled.connect(self._refresh_workflow_states)
        for _ed in (self.roster_edit, self.teachers_edit, self.school_lines_edit):
            _ed.textChanged.connect(self._refresh_workflow_states)
        self.redaction_label_edit.textChanged.connect(self._refresh_workflow_states)
        self.zone_redaction_label_edit.textChanged.connect(self._refresh_workflow_states)
        self._load_settings_into_ui()
        self._install_rich_tooltips()
        self._apply_font_size()
        self._refresh_log_badge()
        self._apply_discreet_ui()
        from PyQt6.QtGui import QKeySequence, QShortcut

        QShortcut(QKeySequence("Ctrl+Shift+D"), self, activated=self._toggle_discreet)
        self._start_update_check()

    # Méthode _create_section
    def eventFilter(self, watched, event) -> bool:  # type: ignore[override]
        ver_widgets = (getattr(self, "ver_card", None), getattr(self, "lbl_ver_num", None), getattr(self, "lbl_ver_date", None))
        if watched in ver_widgets and event.type() in (QEvent.Type.Enter, QEvent.Type.HoverEnter):
            self._start_update_check(from_hover=True)
        return super().eventFilter(watched, event)

    def _start_update_check(self, from_hover: bool = False) -> None:
        """Lance la vérification asynchrone des mises à jour GitHub (démarrage ou survol)."""
        if not self.settings.check_updates:
            self.ver_card.setToolTip(_fmt_tip(f"Version {APP_VERSION}", "Vérification des mises à jour désactivée (Paramètres › Apparence). Aucune connexion réseau."))
            return
        now = time.monotonic()
        if now - getattr(self, "_last_upd_check", 0.0) < 15.0:
            return
        if getattr(self, "_upd_worker", None) is not None and self._upd_worker.isRunning():
            return
        self._last_upd_check = now
        if from_hover and not getattr(self, "_update_found", False):
            self.ver_card.setToolTip(_fmt_tip(f"🔍 Version {APP_VERSION}", "Vérification des mises à jour sur GitHub en cours..."))
        worker = UpdateCheckWorker(self)
        self._upd_worker = worker
        self._bg_workers.append(worker)
        worker.update_available.connect(self._on_update_available)
        worker.finished.connect(self._on_update_check_finished)
        worker.finished.connect(lambda w=worker: self._cleanup_worker(w))
        worker.start()

    def _cleanup_worker(self, worker: UpdateCheckWorker) -> None:
        if worker in self._bg_workers:
            self._bg_workers.remove(worker)
        worker.deleteLater()

    def _on_update_check_finished(self) -> None:
        if not getattr(self, "_update_found", False):
            self.ver_card.setToolTip(_fmt_tip(f"✅ Version {APP_VERSION}", "Votre application est à jour (aucune version plus récente sur GitHub)."))

    def _on_update_available(self, latest_tag: str, release_url: str) -> None:
        """Colore la capsule de version en vert émeraude cliquable lorsqu'une mise à jour existe."""
        self._update_found = True
        self.ver_card.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ver_card.setObjectName("VerCapsuleUpdate")
        self.ver_card.setStyleSheet(
            "QFrame#VerCapsuleUpdate { background-color: #f3e8ff; border: 2px solid #7c3aed; border-radius: 10px; }"
            "QFrame#VerCapsuleUpdate:hover { background-color: #e9d5ff; }"
        )
        self.lbl_ver_num.setText(f"⬆ {latest_tag} dispo !")
        self.lbl_ver_num.setStyleSheet("font-weight: 800; font-size: 12px; color: #6d28d9; border: none; background: transparent;")
        self.lbl_ver_date.setText("Cliquer pour mettre à jour")
        self.lbl_ver_date.setStyleSheet("font-size: 11px; font-weight: 700; color: #5b21b6; border: none; background: transparent;")
        self.ver_card.setToolTip(
            _fmt_tip(
                f"🚀 Nouvelle version {latest_tag} disponible !",
                f"Vous utilisez actuellement <b>{APP_VERSION}</b>.<br>Cliquez sur cette capsule pour télécharger la mise à jour.",
            )
        )
        self.ver_card.mousePressEvent = lambda _ev, u=release_url: webbrowser.open(u)  # type: ignore[method-assign]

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

    # Méthode _build_ui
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

        btn_donate = QPushButton("☕ Faire un don")
        btn_donate.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_donate.setStyleSheet(
            "QPushButton { background-color: #ef4444; color: #ffffff; border: 1px solid #dc2626;"
            "border-radius: 15px; padding: 7px 15px; font-weight: 700; font-size: 13px; }"
            "QPushButton:hover { background-color: #dc2626; color: #ffffff; }"
        )
        btn_donate.setToolTip(_fmt_tip("☕ Offrir un café aux collègues", "Un petit clin d'œil de Noël caché vous attend à l'intérieur !"))
        btn_donate.clicked.connect(lambda: ChristmasCoffeeDialog(self).exec())

        btn_bug = QPushButton("🐞 Signaler un bug")
        btn_bug.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_bug.setStyleSheet(
            "QPushButton { background-color: #334155; color: #f8fafc; border: 1px solid #475569;"
            "border-radius: 15px; padding: 7px 15px; font-weight: 700; font-size: 13px; }"
            "QPushButton:hover { background-color: #1e293b; color: #ffffff; }"
        )
        btn_bug.setToolTip(_fmt_tip("🐞 Signaler un bug ou une idée", "Copie le diagnostic technique sans donnée personnelle et ouvre GitHub Issues."))
        btn_bug.clicked.connect(lambda: BugReportDialog(self).exec())

        top_bar.addWidget(btn_donate)
        top_bar.addWidget(btn_bug)

        self._last_upd_check = 0.0
        self._update_found = False
        self._bg_workers: list[UpdateCheckWorker] = []
        self.ver_card = QFrame()
        self.ver_card.setObjectName("VerCapsule")
        self.ver_card.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.ver_card.installEventFilter(self)
        self.ver_card.setToolTip(_fmt_tip(f"🏷 Version {APP_VERSION}", "Votre application est à jour."))
        ver_layout = QVBoxLayout(self.ver_card)
        ver_layout.setContentsMargins(14, 3, 14, 3)
        ver_layout.setSpacing(0)
        self.lbl_ver_num = QLabel(APP_VERSION)
        self.lbl_ver_num.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_ver_num.setStyleSheet("font-weight: 800; font-size: 12px; color: #0f172a; border: none;")
        self.lbl_ver_date = QLabel(APP_RELEASE_DATE)
        self.lbl_ver_date.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_ver_date.setStyleSheet("font-size: 11px; color: #64748b; border: none;")
        self.lbl_ver_num.installEventFilter(self)
        self.lbl_ver_date.installEventFilter(self)
        ver_layout.addWidget(self.lbl_ver_num)
        ver_layout.addWidget(self.lbl_ver_date)
        top_bar.addWidget(self.ver_card)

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

        self.steps_tabs = QTabWidget()
        self.steps_tabs.setTabBar(StepTabBar(self.steps_tabs))
        self.steps_tabs.setTabToolTip(3, fmt_tip("🚀 Étape 4 · Exploitation", "Copiez le texte brut ou les fichiers PDF (page par page ou intégral)."))
        self.steps_tabs.setTabToolTip(2, fmt_tip("🛡️ Étape 3 · Traitement", "Lancez le caviardage irréversible et vérifiez le rapport d'audit complet."))
        self.steps_tabs.setTabToolTip(1, fmt_tip("⚙️ Étape 2 · Réglages", "Choisissez vos règles RGPD et tracez vos masques visuels sur l'aperçu PDF."))
        self.steps_tabs.setTabToolTip(0, fmt_tip("📂 Étape 1 · Données", "Rassemblez le PDF source, la liste des élèves, des collègues et de l'établissement."))
        self._guarding_tab = False
        self.steps_tabs.currentChanged.connect(self._on_step_tab_changed)
        self.steps_tabs.setDocumentMode(False)
        self.steps_tabs.setStyleSheet(
            "QTabWidget::pane { border: 2px solid #cbd5e1; border-radius: 12px; background: #f8fafc; top: -1px; }"
            "QTabBar { background: transparent; }"
            "QTabBar::tab { font-weight: 700; font-size: 13px; padding: 14px 34px 10px 18px; background: transparent; border: none; }"
        )

        self.steps_tabs.addTab(self._build_step1_tab(), "📂 Étape 1 · Données")
        self.steps_tabs.addTab(self._build_step2_tab(), "⚙️ Étape 2 · Réglages")
        self.steps_tabs.addTab(self._build_step3_tab(), "🛡️ Étape 3 · Traitement")
        self.exploitation_panel = ExploitationPanel(self)
        self.steps_tabs.addTab(self.exploitation_panel, "🚀 Étape 4 · Exploitation")
        root.addWidget(self.steps_tabs, stretch=1)

        status_bar = QHBoxLayout()
        status_bar.addStretch()
        self.btn_log_status = QPushButton("Journal : OK  🟢")
        self.btn_log_status.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_log_status.setToolTip(fmt_tip("🩺 Journal système & diagnostics", "Cliquez pour consulter le journal d'exécution détaillé ou effacer les alertes."))
        self.btn_log_status.clicked.connect(self._open_log_dialog)
        status_bar.addWidget(self.btn_log_status)
        root.addLayout(status_bar)

    def _make_step_header(self, icon_txt: str, title_txt: str, sub_txt: str) -> QHBoxLayout:
        """Construit l'en-tête visuel uniforme (badge 44x44 + titre gras + sous-titre) de chaque étape."""
        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        badge = QLabel(icon_txt)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedSize(44, 44)
        badge.setStyleSheet(
            "font-size: 22px; background-color: #fff7ed; border: 1px solid #fdba74;"
            "border-radius: 11px;"
        )
        hdr.addWidget(badge)
        col = QVBoxLayout()
        col.setSpacing(2)
        t_lbl = QLabel(title_txt)
        t_lbl.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a; background: transparent;")
        s_lbl = QLabel(sub_txt)
        s_lbl.setStyleSheet("font-size: 12px; color: #475569; background: transparent;")
        col.addWidget(t_lbl)
        col.addWidget(s_lbl)
        hdr.addLayout(col, stretch=1)
        return hdr

    def _build_step1_tab(self) -> QWidget:
        """Construit l'onglet Étape 1 · Données."""
        tab_step1 = QWidget()
        step1_lay = QVBoxLayout(tab_step1)
        step1_lay.setContentsMargins(12, 10, 12, 12)
        step1_lay.setSpacing(10)
        step1_lay.addLayout(self._make_step_header("📂", "Rassemblage des données & listes nominatives", "Importez le PDF source, la liste des élèves, des collègues et les coordonnées de l'établissement."))
        # 1. Fichiers PDF source et destination
        file_box, file_layout = self._create_section("1. Fichiers PDF source et destination")
        self.drop_zone = PdfDropZone()
        self.drop_zone.file_dropped.connect(self._handle_dropped_file)
        self.drop_zone.cleared.connect(self._clear_pdf_selection)
        file_layout.addWidget(self.drop_zone)

        paths_grid = QHBoxLayout()
        paths_grid.setSpacing(10)
        self.input_edit = QLineEdit()
        self.input_edit.textChanged.connect(self._sync_zones_btn_state)
        self.input_edit.setPlaceholderText("PDF source des bulletins...")
        btn_in = QPushButton("📂 Source...")
        btn_in.clicked.connect(self._choose_input_pdf)

        self.output_edit = QLineEdit()
        self.output_edit.textChanged.connect(self._refresh_workflow_states)
        self.output_edit.setPlaceholderText("PDF anonymisé (*_RGPD.pdf)...")
        btn_out = QPushButton("💾 Sortie...")
        btn_out.clicked.connect(self._choose_output_pdf)

        paths_grid.addWidget(self.input_edit, stretch=1)
        paths_grid.addWidget(btn_in)
        paths_grid.addWidget(self.output_edit, stretch=1)
        paths_grid.addWidget(btn_out)
        file_layout.addLayout(paths_grid)
        step1_lay.addWidget(file_box)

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
        step1_lay.addLayout(people_row)

        school_box, school_layout = self._create_section("4. Données établissement")
        self.school_drop_zone = CsvDropZone(
            idle_text="Glissez-déposez les données établissement (.txt / .csv) ici",
            loaded_noun="ligne(s)",
        )
        self.school_drop_zone.csv_dropped.connect(self._handle_dropped_school_file)
        self.school_drop_zone.cleared.connect(self._clear_school_lines)
        school_layout.addWidget(self.school_drop_zone)
        s_top = QHBoxLayout()
        s_top.addWidget(QLabel("Lignes exactes (nom, adresse, tél.) :"))
        btn_kw = QPushButton("🔑 Mots-clés...")
        btn_kw.setToolTip(_fmt_tip("🔑 Mots-clés génériques", "Modifier les mots-clés déclenchant le caviardage."))
        btn_kw.clicked.connect(lambda: self._save_settings_with_feedback(1))
        s_top.addWidget(btn_kw)
        school_layout.addLayout(s_top)

        self.school_lines_edit = QPlainTextEdit()
        self.school_lines_edit.setAcceptDrops(False)
        self.school_lines_edit.setMaximumHeight(115)
        self.school_lines_edit.setPlaceholderText("Collège Jean Moulin\n12 rue de la République\n75000 PARIS")
        school_layout.addWidget(self.school_lines_edit)
        step1_lay.addWidget(school_box)

        btn_to_step2 = QPushButton("⚙️ Passer à l'Étape 2 · Réglages →")
        btn_to_step2.setObjectName("PrimaryAction")
        btn_to_step2.setFixedHeight(40)
        btn_to_step2.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_to_step2.setToolTip(fmt_tip("⚙️ Étape 2 · Réglages", "Passez à la configuration des règles RGPD et au masquage visuel sur aperçu."))
        btn_to_step2.clicked.connect(lambda: self.steps_tabs.setCurrentIndex(1))
        step1_lay.addWidget(btn_to_step2, alignment=Qt.AlignmentFlag.AlignRight)
        return tab_step1

    def _build_step2_tab(self) -> QWidget:
        """Construit l'onglet Étape 2 · Réglages."""
        tab_step2 = QWidget()
        step2_lay = QVBoxLayout(tab_step2)
        step2_lay.setContentsMargins(12, 10, 12, 12)
        step2_lay.setSpacing(10)
        step2_lay.addLayout(self._make_step_header("⚙️", "Paramétrage des règles & zones de masquage", "Configurez les options de caviardage irréversible et tracez vos masques visuels sur l'aperçu."))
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
        self.chk_generic = QCheckBox("Détection générique (noms, INE, naissance) · expérimental")
        self.chk_generic.setToolTip(
            _fmt_tip(
                "🧪 Détection générique (expérimental)",
                "Masque aussi les noms absents de vos listes (<code>M. Dupont</code>, <code>NOM Prénom</code>), "
                "les numéros INE, les dates de naissance et les variantes d'écriture (tirets, accents).<br>"
                "Peut masquer à tort certains mots : le bilan détaille chaque élément masqué.",
            )
        )

        grid_opts.addWidget(self.chk_deduplicate, 0, 0)
        grid_opts.addWidget(self.chk_dedup_student, 0, 1)
        grid_opts.addWidget(self.chk_keep_first, 1, 0)
        grid_opts.addWidget(self.chk_keep_prof_first, 1, 1)
        grid_opts.addWidget(self.chk_remove_images, 2, 0)
        grid_opts.addWidget(self.chk_contacts, 2, 1)
        grid_opts.addWidget(self.chk_student_addr, 3, 0)
        grid_opts.addWidget(self.chk_generic, 3, 1)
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

        step2_lay.addWidget(opt_box)

        # 6. Aperçu & Masquage visuel avec explication pédagogique aérée
        preview_box, preview_lay = self._create_section("6. Aperçu & Masquage visuel sur le PDF")
        preview_lay.setContentsMargins(16, 14, 16, 14)
        preview_lay.setSpacing(14)
        info_row = QHBoxLayout()
        info_row.setSpacing(16)
        lbl_art = QLabel("🎯\n🖼️")
        lbl_art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_art.setFixedSize(76, 76)
        lbl_art.setStyleSheet(
            "font-size: 24px; background-color: #fff7ed; border: 1px solid #fdba74;"
            "border-radius: 14px; padding: 6px;"
        )
        info_row.addWidget(lbl_art)

        lbl_explain = QLabel(
            "• Tracez des <b>rectangles, cercles ou polygones</b> sur les en-têtes, signatures, tampons ou QR codes.<br>"
            "• Utilisez la <b>gomme précise</b> sur un mot, une note ou un numéro isolé.<br>"
            "• Appliquez automatiquement vos formes à <b>toutes les pages du document</b> en un clic."
        )
        lbl_explain.setWordWrap(True)
        lbl_explain.setStyleSheet("color: #334155; font-size: 14px; line-height: 1.45; background: transparent;")
        info_row.addWidget(lbl_explain, stretch=1)
        preview_lay.addLayout(info_row)

        zone_bar = QHBoxLayout()
        self.btn_zones = QPushButton("🎯 Prétraiter && Définir les zones sur aperçu...")
        self.btn_zones.setMinimumHeight(44)
        self.btn_zones.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_zones.setStyleSheet("font-size: 14px; font-weight: 800; padding: 8px 20px;")
        self.btn_zones.clicked.connect(self._open_template_editor)
        self.lbl_zones_count = QLabel("0 zone(s)")
        self.lbl_zones_count.setStyleSheet(
            "background-color: #fff7ed; color: #c2410c; border: 1px solid #fdba74;"
            "border-radius: 7px; padding: 4px 10px; font-weight: 700; font-size: 12px;"
        )
        zone_bar.addWidget(self.btn_zones, stretch=3)
        self.btn_clear_shapes = QPushButton("🗑")
        self.btn_clear_shapes.setFixedSize(44, 44)
        self.btn_clear_shapes.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_shapes.setToolTip("Réinitialiser toutes les formes tracées.")
        self.btn_clear_shapes.clicked.connect(self._clear_all_shapes)
        zone_bar.addWidget(self.lbl_zones_count)
        zone_bar.addWidget(self.btn_clear_shapes)
        preview_lay.addLayout(zone_bar)

        zone_motif_row = QHBoxLayout()
        lbl_z_motif = QLabel("↳ Motif des zones visuelles :")
        lbl_z_motif.setStyleSheet("color: #475569; font-weight: 600; background: transparent;")
        zone_motif_row.addWidget(lbl_z_motif)
        self.zone_redaction_label_edit = QLineEdit()
        self.zone_redaction_label_edit.setPlaceholderText("[ZONE MASQUÉE] (vide = utiliser le motif général)")
        self.zone_redaction_label_edit.setToolTip(
            _fmt_tip(
                "🎯 Texte affiché sur les zones tracées",
                "Remplace le contenu détruit sous vos formes visuelles (ex. <code>[ZONE MASQUÉE]</code>).<br>"
                "Si laissé vide, utilise automatiquement le motif général du Cadre 5.",
            )
        )
        zone_motif_row.addWidget(self.zone_redaction_label_edit, stretch=1)
        preview_lay.addLayout(zone_motif_row)
        step2_lay.addWidget(preview_box)

        # 7. Récapitulatif en direct avant traitement avec vignette illustrée
        recap_box, recap_lay = self._create_section("7. Récapitulatif en direct avant traitement")
        recap_lay.setContentsMargins(16, 14, 16, 14)
        recap_row = QHBoxLayout()
        recap_row.setSpacing(16)
        lbl_recap_ico = QLabel("📋\n🛡️")
        lbl_recap_ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_recap_ico.setFixedSize(76, 76)
        lbl_recap_ico.setStyleSheet(
            "font-size: 24px; background-color: #eff6ff; border: 1px solid #bfdbfe;"
            "border-radius: 14px; padding: 6px;"
        )
        recap_row.addWidget(lbl_recap_ico)
        self.lbl_step2_recap = QLabel("• Chargement des données en cours...")
        self.lbl_step2_recap.setWordWrap(True)
        self.lbl_step2_recap.setStyleSheet("color: #334155; font-size: 14px; line-height: 1.5; background: transparent;")
        recap_row.addWidget(self.lbl_step2_recap, stretch=1)
        recap_lay.addLayout(recap_row)
        recap_lay.addStretch(1)
        step2_lay.addWidget(recap_box, stretch=1)

        btn_to_step3 = QPushButton("🛡️ Passer à l'Étape 3 · Traitement →")
        btn_to_step3.setObjectName("PrimaryAction")
        btn_to_step3.setFixedHeight(40)
        btn_to_step3.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_to_step3.setToolTip(fmt_tip("🛡️ Étape 3 · Traitement", "Passez à l'écran d'anonymisation irréversible et de contrôle de complétude."))
        btn_to_step3.clicked.connect(lambda: self.steps_tabs.setCurrentIndex(2))
        step2_lay.addWidget(btn_to_step3, alignment=Qt.AlignmentFlag.AlignRight)
        return tab_step2

    def _build_step3_tab(self) -> QWidget:
        """Construit l'onglet Étape 3 · Traitement."""
        tab_step3 = QWidget()
        step3_lay = QVBoxLayout(tab_step3)
        step3_lay.setContentsMargins(12, 10, 12, 12)
        step3_lay.setSpacing(10)

        self.exec_panel = ExecutionAuditDialog(self, embedded=True)
        self.btn_run = self.exec_panel.btn_inline_run
        self.btn_run.clicked.connect(self._run_anonymization)
        step3_lay.addWidget(self.exec_panel, stretch=1)

        btn_to_step4 = QPushButton("🚀 Passer à l'Étape 4 · Exploitation →")
        btn_to_step4.setObjectName("PrimaryAction")
        btn_to_step4.setFixedHeight(40)
        btn_to_step4.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_to_step4.setToolTip(fmt_tip("🚀 Étape 4 · Exploitation", "Accédez aux outils de copie page par page et intégrale prêts pour l'IA."))
        btn_to_step4.clicked.connect(self._go_to_exploitation_step)
        step3_lay.addWidget(btn_to_step4, alignment=Qt.AlignmentFlag.AlignRight)
        return tab_step3

    # Méthode _apply_font_size
    def _install_rich_tooltips(self) -> None:
        """Pose une infobulle blanche illustrée (icône + titre) sur chaque contrôle de l'interface."""
        mapping = [
            (self.drop_zone, "📄 Zone de dépôt PDF", "Glissez-déposez ici le fichier PDF multi-pages regroupant les bulletins de la classe."),
            (self.input_edit, "📂 Chemin du PDF source", "Chemin complet du document PDF original contenant les bulletins à anonymiser."),
            (self.output_edit, "💾 Fichier PDF de destination", "Chemin du fichier anonymisé (*_RGPD.pdf) qui sera généré à l'Étape 3."),
            (self.csv_drop_zone, "👨‍🎓 Import liste des élèves", "Glissez-déposez un fichier CSV ou TXT (NOM Prénom) pour caviarder tous les élèves et contrôler l'effectif."),
            (self.roster_edit, "📝 Liste nominative des élèves", "Un élève par ligne (NOM Prénom). Permet aussi de détecter les bulletins en double et les élèves manquants."),
            (self.teachers_drop_zone, "👩‍🏫 Import liste des collègues", "Glissez-déposez un fichier CSV ou TXT contenant les noms des enseignants à anonymiser."),
            (self.teachers_edit, "📝 Liste des collègues (enseignants)", "Un enseignant par ligne. Leurs noms de famille (et prénoms si coché) seront masqués partout."),
            (self.school_drop_zone, "🏫 Import données établissement", "Glissez-déposez un fichier texte contenant le nom du lycée/collège, l'adresse, le téléphone et l'email."),
            (self.school_lines_edit, "🏢 Coordonnées de l'établissement", "Une ligne par information exacte (nom, rue, code postal, téléphone, courriel) à supprimer du PDF."),
            (self.chk_deduplicate, "♻ Pages identiques en double", "Supprime automatiquement les pages strictement identiques (empreinte SHA-256) avant traitement."),
            (self.chk_dedup_student, "👥 Doublons d'un même élève", "Si un élève apparaît plusieurs fois dans le PDF, ne conserve que son premier bulletin."),
            (self.chk_keep_first, "🙂 Conserver le prénom des élèves", "Masque uniquement le nom de famille de l'élève tout en gardant son prénom lisible pour l'IA."),
            (self.chk_keep_prof_first, "🙂 Conserver le prénom des collègues", "Masque le nom de famille des enseignants tout en conservant leur prénom."),
            (self.chk_remove_images, "🖼 Supprimer toutes les images", "Purge physiquement toutes les photos d'identité, logos d'établissement et signatures numérisées."),
            (self.chk_contacts, "📞 Masquer téléphones, emails & établissement", "Détecte et détruit les numéros de téléphone, adresses e-mail et lignes de l'établissement."),
            (self.chk_student_addr, "🏠 Masquer les adresses des élèves", "Détecte et caviarde les adresses postales personnelles (numéro, rue, code postal, ville)."),
            (self.redaction_label_edit, "⬛ Motif général de caviardage", "Texte de remplacement affiché sur les données personnelles supprimées (ex. [ANONYMISÉ RGPD])."),
            (self.zone_redaction_label_edit, "🎯 Motif des zones visuelles", "Texte de remplacement spécifique pour les masques tracés manuellement sur l'aperçu (ex. [ZONE MASQUÉE])."),
            (self.btn_clear_shapes, "🗑 Effacer les formes tracées", "Supprime toutes les zones visuelles enregistrées pour repartir d'un aperçu vierge."),
            (self.btn_log_status, "🩺 Journal système & diagnostics", "Ouvre le journal d'exécution détaillé pour consulter ou effacer les événements."),
        ]
        for widget, title, body in mapping:
            if widget is not None:
                widget.setToolTip(fmt_tip(title, body))

        # Infobulles sur tous les boutons d'action par libellé
        btn_tips = {
            "Source...": ("📂 Choisir le PDF source", "Ouvre l'explorateur de fichiers pour sélectionner le PDF des bulletins de la classe."),
            "Sortie...": ("💾 Choisir le fichier de sortie", "Définit l'emplacement et le nom du PDF anonymisé (*_RGPD.pdf) à produire."),
            "Importer CSV...": ("📥 Importer un fichier CSV / TXT", "Charge une liste de noms depuis un fichier tableur ou texte (UTF-8 ou Latin-1)."),
            "Mots-clés...": ("🔑 Gérer les mots-clés RGPD", "Ouvre directement l'onglet Mots-clés des Préférences pour ajuster les termes déclencheurs."),
            "Passer à l'Étape 2": ("⚙️ Étape 2 · Réglages", "Passe à la configuration des règles RGPD et au masquage visuel sur l'aperçu PDF."),
            "Passer à l'Étape 3": ("🛡️ Étape 3 · Traitement", "Passe à l'écran d'anonymisation irréversible et de contrôle de complétude."),
            "Passer à l'Étape 4": ("🚀 Étape 4 · Exploitation", "Accède aux outils de copie page par page et intégrale prêts pour l'IA."),
        }
        for btn in self.findChildren(QPushButton):
            txt = btn.text()
            for key, (t_b, b_b) in btn_tips.items():
                if key in txt:
                    btn.setToolTip(fmt_tip(t_b, b_b))
                    break

    def _apply_font_size(self) -> None:
        """Applique Pure Daylight avec ascenseurs, cases à cocher et bouton principal blindés."""
        sz = self.settings.ui_font_size
        th = getattr(self.settings, "ui_theme", "Pure Daylight (Clair)")
        acc = getattr(self.settings, "accent_color", "#e05a2b")
        palettes = {
            "Pure Daylight (Clair)": ("#f1f5f9", "#ffffff", "#0f172a", "#e2e8f0", "#f8fafc"),
            "Ardoise Douce (Soft Slate)": ("#e2e8f0", "#f8fafc", "#0f172a", "#cbd5e1", "#ffffff"),
            "Contraste Élevé": ("#ffffff", "#ffffff", "#000000", "#64748b", "#f8fafc"),
            "Mode Sombre (Dark)": ("#0f172a", "#1e293b", "#f8fafc", "#334155", "#0f172a"),
        }
        bg_root, bg_card, fg_txt, bd_col, bg_inp = palettes.get(th, palettes["Pure Daylight (Clair)"])
        if hasattr(self, "steps_tabs") and hasattr(self.steps_tabs.tabBar(), "accent_color"):
            self.steps_tabs.tabBar().accent_color = acc
            self.steps_tabs.tabBar().update()
        check_png = ensure_check_mark_png(get_config_file_path().parent / 'check_white.png')
        check_url = check_png.as_posix()
        apply_global_tooltip_theme(acc, sz)
        self.setStyleSheet(
            f"QMainWindow, QWidget#CentralRoot {{ background-color: {bg_root}; color: {fg_txt}; font-size: {sz}px; }}"
            f"QLabel, QCheckBox, QLineEdit, QPlainTextEdit {{ font-size: {sz}px; color: {fg_txt}; }}"
            f"QFrame#WhiteCard, QFrame#SectionCard {{ background-color: {bg_card}; border: 1px solid {bd_col}; border-radius: 12px; }}"
            "QFrame#VerCapsule { background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; }"
            "QFrame#VerCapsuleUpdate { background-color: #f3e8ff; border: 2px solid #7c3aed; border-radius: 10px; }"
            "QFrame#VerCapsuleUpdate:hover { background-color: #e9d5ff; }"
            "QLineEdit, QPlainTextEdit { background-color: #f8fafc; color: #0f172a; "
            "border: 1px solid #cbd5e1; border-radius: 7px; padding: 5px 8px; }"
            "QLineEdit:focus, QPlainTextEdit:focus { background-color: " + bg_card + "; border: 1px solid " + acc + "; }"
            "QCheckBox { spacing: 8px; background: transparent; }"
            "QCheckBox::indicator { width: 17px; height: 17px; border-radius: 4px; "
            "border: 2px solid #94a3b8; background-color: #ffffff; }"
            "QCheckBox::indicator:hover { border-color: " + acc + "; }"
            "QCheckBox::indicator:checked { background-color: " + acc + "; border-color: " + acc + "; image: url(" + check_url + "); }"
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
            "QPushButton#PrimaryAction { background-color: " + acc + "; color: #ffffff; border: none; "
            "border-radius: 9px; font-weight: 800; font-size: 15px; padding: 9px 18px; }"
            "QPushButton#PrimaryAction:hover { background-color: #c2410c; color: #ffffff; }"
        )

    # Méthode _load_settings_into_ui
    def _load_settings_into_ui(self) -> None:
        """Synchronise l'interface avec les paramètres sauvegardés."""
        self.chk_deduplicate.setChecked(self.settings.deduplicate_pages)
        self.chk_dedup_student.setChecked(self.settings.deduplicate_by_student)
        self.chk_keep_first.setChecked(self.settings.keep_first_name)
        self.chk_keep_prof_first.setChecked(self.settings.keep_teacher_first_name)
        self.chk_remove_images.setChecked(self.settings.remove_all_images)
        self.chk_contacts.setChecked(self.settings.redact_contacts)
        self.chk_student_addr.setChecked(self.settings.redact_student_address)
        self.chk_generic.setChecked(self.settings.detect_generic_names)
        self.school_lines_edit.setPlainText("\n".join(self.settings.school_lines))
        self.roster_edit.setPlainText("\n".join(getattr(self.settings, "roster_lines", [])))
        self.teachers_edit.setPlainText("\n".join(self.settings.teachers_lines))
        self.redaction_label_edit.setText(self.settings.redaction_label)
        self.zone_redaction_label_edit.setText(self.settings.zone_redaction_label)
        self._refresh_zones_badge()
        self._sync_zones_btn_state()

    # Méthode _save_ui_into_settings
    def _save_ui_into_settings(self) -> None:
        """Enregistre les options choisies par l'utilisateur."""
        self.settings.deduplicate_pages = self.chk_deduplicate.isChecked()
        self.settings.deduplicate_by_student = self.chk_dedup_student.isChecked()
        self.settings.keep_first_name = self.chk_keep_first.isChecked()
        self.settings.keep_teacher_first_name = self.chk_keep_prof_first.isChecked()
        self.settings.remove_all_images = self.chk_remove_images.isChecked()
        self.settings.redact_contacts = self.chk_contacts.isChecked()
        self.settings.redact_student_address = self.chk_student_addr.isChecked()
        self.settings.detect_generic_names = self.chk_generic.isChecked()
        self.settings.school_lines = [
            line.strip() for line in self.school_lines_edit.toPlainText().splitlines() if line.strip()
        ]
        self.settings.roster_lines = [
            line.strip() for line in self.roster_edit.toPlainText().splitlines() if line.strip()
        ]
        self.settings.teachers_lines = [
            line.strip() for line in self.teachers_edit.toPlainText().splitlines() if line.strip()
        ]
        self.settings.redaction_label = self.redaction_label_edit.text().strip() or "[ANONYMISÉ RGPD]"
        self.settings.zone_redaction_label = self.zone_redaction_label_edit.text().strip()
        self.settings.save()

    # Méthode _apply_pdf_path
    def _apply_pdf_path(self, in_path: Path) -> None:
        """Met à jour les champs source/sortie et l'état visuel de la drop zone."""
        self.input_edit.setText(str(in_path))
        self.output_edit.setText(str(in_path.with_name(f"{in_path.stem}_RGPD.pdf")))
        self.drop_zone.set_loaded_pdf(in_path)

    # Méthode _handle_dropped_file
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

    # Méthode _choose_input_pdf
    def _choose_input_pdf(self) -> None:
        """Sélectionne le PDF source via boîte de dialogue."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Choisir le PDF des bulletins", "", "Fichiers PDF (*.pdf)")
        if file_path:
            self._apply_pdf_path(Path(file_path))

    # Méthode _choose_output_pdf
    def _choose_output_pdf(self) -> None:
        """Définit le chemin du PDF de sortie."""
        file_path, _ = QFileDialog.getSaveFileName(self, "Enregistrer le PDF anonymisé", "", "Fichiers PDF (*.pdf)")
        if file_path:
            self.output_edit.setText(file_path)

    # Méthode _import_csv_roster
    def _import_csv_roster(self) -> None:
        """Importe la liste officielle des élèves depuis un CSV."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Importer la liste des élèves", "", "Fichiers CSV (*.csv *.txt)")
        if file_path:
            self._handle_dropped_file(Path(file_path))

    # Méthode _handle_dropped_teachers_file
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

    # Méthode _import_teachers_csv
    def _import_teachers_csv(self) -> None:
        """Importe la liste des collègues depuis un CSV."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Importer la liste des collègues", "", "Fichiers CSV (*.csv *.txt)")
        if file_path:
            self._handle_dropped_teachers_file(Path(file_path))

    # Méthode _open_template_editor
    def _open_template_editor(self) -> None:
        """Exécute le prétraitement automatique puis ouvre l'aperçu pour tracer les zones finales."""
        in_str = self.input_edit.text().strip()
        if not in_str or not Path(in_str).exists():
            QMessageBox.warning(self, "PDF requis", "Veuillez d'abord charger un fichier PDF source.")
            return

        self._save_ui_into_settings()
        roster = parse_roster_text(self.roster_edit.toPlainText())
        teachers = parse_roster_text(self.teachers_edit.toPlainText())

        ok, pdf_password = self._resolve_pdf_password(Path(in_str))
        if not ok:
            return

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_dir:
            preview_pdf = Path(tmp_dir) / "pretraitement_apercu.pdf"
            try:
                process_bulletins_pdf(
                    input_pdf=Path(in_str),
                    output_pdf=preview_pdf,
                    roster=roster,
                    settings=self.settings,
                    teachers=teachers,
                    apply_custom_zones=False,
                    pdf_password=pdf_password,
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

    # Méthode _run_anonymization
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

        ok, pdf_password = self._resolve_pdf_password(input_pdf)
        if not ok:
            return

        try:
            report = self.exec_panel.execute_inline(
                input_pdf=input_pdf,
                output_pdf=output_pdf,
                roster=roster,
                settings=self.settings,
                teachers=teachers,
                pdf_password=pdf_password,
            )
            self._last_report = report
            self._last_roster_count = len(roster)
            if output_pdf.exists():
                self.exploitation_panel.load_pdf(output_pdf)
            self._refresh_workflow_states()
        except Exception as exc:
            log_error("Échec du traitement PDF", str(exc))
            self._refresh_log_badge()
            QMessageBox.critical(self, "Erreur de traitement", str(exc))

    def _resolve_pdf_password(self, pdf: Path) -> tuple[bool, str | None]:
        """Demande le mot de passe d'ouverture si le PDF en exige un (3 essais, jamais enregistré).

        Retourne (continuer, mot_de_passe). Le mot de passe reste en mémoire pour ce seul fichier.
        """
        import pymupdf
        from PyQt6.QtWidgets import QInputDialog

        try:
            doc = pymupdf.open(str(pdf))
        except Exception:
            return True, None  # le moteur signalera l'erreur de lecture
        try:
            if not doc.needs_pass:
                return True, None
            cached = getattr(self, "_pdf_password_cache", None)
            if cached and cached[0] == str(pdf) and doc.authenticate(cached[1]):
                return True, cached[1]
            for _ in range(3):
                pwd, accepted = QInputDialog.getText(
                    self, "PDF protégé",
                    f"Ce PDF est protégé ({display_name(pdf.name)}).\nMot de passe d'ouverture :",
                    QLineEdit.EchoMode.Password,
                )
                if not accepted:
                    return False, None
                if doc.authenticate(pwd):
                    self._pdf_password_cache = (str(pdf), pwd)
                    return True, pwd
                QMessageBox.warning(self, "Mot de passe incorrect", "Ce mot de passe n'ouvre pas le PDF. Réessayez.")
            return False, None
        finally:
            doc.close()

    # Méthode _reopen_last_report
    def _go_to_exploitation_step(self) -> None:
        """Charge le PDF généré dans l'Étape 4 et bascule sur l'onglet Exploitation."""
        out_str = self.output_edit.text().strip()
        if out_str and Path(out_str).exists():
            self.exploitation_panel.load_pdf(Path(out_str))
        self._refresh_workflow_states()
        self.steps_tabs.setCurrentIndex(3)

    def _reopen_last_report(self) -> None:
        """Réouvre le dernier rapport d'audit généré."""
        if self._last_report is None:
            QMessageBox.information(self, "Rapport d'audit", "Aucun traitement n'a encore été exécuté.")
            return
        ExecutionAuditDialog(self).show_existing_report(self._last_report, self._last_roster_count)

    # Méthode _open_audit_viewer
    def _open_audit_viewer(self) -> None:
        """Ouvre la visionneuse de preuve visuelle et textuelle sur le PDF généré."""
        out_str = self.output_edit.text().strip()
        if not out_str or not Path(out_str).exists():
            QMessageBox.warning(self, "PDF introuvable", "Générez d'abord le PDF anonymisé avant de le vérifier.")
            return
        AuditViewerDialog(Path(out_str), self).exec()

    # Méthode _refresh_zones_badge
    def _sync_zones_btn_state(self) -> None:
        """Active Prétraiter si un PDF existe, met à jour le récapitulatif et colore les volets validés en vert."""
        p_txt = self.input_edit.text().strip()
        has_pdf = bool(p_txt) and Path(p_txt).is_file()
        self.btn_zones.setEnabled(has_pdf)
        self.btn_zones.setToolTip(
            _fmt_tip("🎯 Éditeur visuel prêt", "Ouvrez l'aperçu pour tracer vos masques sur le PDF.")
            if has_pdf else
            _fmt_tip("🎯 PDF source requis", "Chargez d'abord un PDF source à l'Étape 1 · Données<br>avant de définir des zones sur aperçu.")
        )
        self._refresh_workflow_states()

    def _on_step_tab_changed(self, idx: int) -> None:
        """Verrouille l'accès au-delà de l'Étape 1 sans PDF source, et l'Étape 4 sans *_RGPD.pdf."""
        if getattr(self, "_guarding_tab", False):
            return
        src_str = self.input_edit.text().strip()
        src_ok = bool(src_str) and Path(src_str).is_file()
        out_str = self.output_edit.text().strip()
        dst_exists = bool(out_str) and Path(out_str).is_file()

        if idx > 0 and not src_ok:
            self._guarding_tab = True
            self.steps_tabs.setCurrentIndex(0)
            self._guarding_tab = False
            self._sync_pane_frame_style()
            dlg = MissingFilesDialog(missing_src=True, missing_dst=not dst_exists, parent=self)
            dlg.exec()
            if dlg.want_pick_file:
                self._browse_input()
            return

        if idx == 3:
            if not dst_exists:
                self._guarding_tab = True
                self.steps_tabs.setCurrentIndex(2)
                self._guarding_tab = False
                self._sync_pane_frame_style()
                dlg = MissingFilesDialog(missing_src=False, missing_dst=True, parent=self, need_anonymization=True)
                dlg.exec()
                return
            if self.exploitation_panel.pdf_path != Path(out_str):
                self.exploitation_panel.load_pdf(Path(out_str))

        self._sync_pane_frame_style()

    def _sync_pane_frame_style(self) -> None:
        """Prolonge la couleur du volet actif sur la bordure et la teinte douce du cadre."""
        if not hasattr(self, "steps_tabs"):
            return
        idx = self.steps_tabs.currentIndex()
        tb = self.steps_tabs.tabBar()
        is_ok = tb.valid_steps.get(idx, False) if isinstance(tb, StepTabBar) else False
        acc = getattr(self.settings, "accent_color", "#e05a2b") if hasattr(self, "settings") else "#e05a2b"
        if not acc.startswith("#"):
            acc = "#e05a2b"
        border_col = "#16a34a" if is_ok else acc
        pane_bg = "#f2fbf5" if is_ok else "#fff9f5"
        self.steps_tabs.setStyleSheet(
            f"QTabWidget::pane {{ border: 3px solid {border_col}; border-top-right-radius: 13px; border-bottom-left-radius: 13px; border-bottom-right-radius: 13px; background: {pane_bg}; top: -2px; }}"
            "QTabWidget::tab-bar { left: 0px; }"
            "QTabBar { background: transparent; }"
            "QTabBar::tab { font-weight: 700; font-size: 13px; padding: 10px 34px 10px 18px; background: transparent; border: none; }"
            f"QFrame#WhiteCard, QFrame#SectionCard {{ background-color: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 12px; }}"
        )

    def _refresh_workflow_states(self) -> None:
        """Passe chaque onglet en vert dès que son étape est validée et actualise le récapitulatif."""
        if not hasattr(self, "steps_tabs"):
            return
        in_p = Path(self.input_edit.text().strip()) if self.input_edit.text().strip() else None
        out_p = Path(self.output_edit.text().strip()) if self.output_edit.text().strip() else None
        s1_ok = bool(in_p and in_p.is_file())
        s2_ok = s1_ok
        s3_ok = bool(self._last_report is not None or (out_p and out_p.is_file()))
        s4_ok = bool(hasattr(self, "exploitation_panel") and self.exploitation_panel.doc is not None)

        labels = [
            ("📂", "Étape 1 · Données", s1_ok),
            ("⚙️", "Étape 2 · Réglages", s2_ok),
            ("🛡️", "Étape 3 · Traitement", s3_ok),
            ("🚀", "Étape 4 · Exploitation", s4_ok),
        ]
        tb = self.steps_tabs.tabBar()
        for idx, (ico, title, ok) in enumerate(labels):
            self.steps_tabs.setTabText(idx, f"{'✅' if ok else ico} {title}")
            if isinstance(tb, StepTabBar):
                tb.valid_steps[idx] = ok
        tb.update()
        self._sync_pane_frame_style()

        if hasattr(self, "school_drop_zone"):
            n_sch_now = len([l for l in self.school_lines_edit.toPlainText().splitlines() if l.strip()])
            if n_sch_now > 0 and getattr(self.school_drop_zone, "_loaded_info", None) is None:
                self.school_drop_zone.set_loaded_csv(Path("Données établissement actives"), n_sch_now)
        if hasattr(self, "teachers_drop_zone"):
            n_tch_now = len(parse_roster_text(self.teachers_edit.toPlainText()))
            if n_tch_now > 0 and getattr(self.teachers_drop_zone, "_loaded_info", None) is None:
                self.teachers_drop_zone.set_loaded_csv(Path("Liste collègues enregistrée"), n_tch_now)
        if hasattr(self, "csv_drop_zone"):
            n_stu_now = len(parse_roster_text(self.roster_edit.toPlainText()))
            if n_stu_now > 0 and getattr(self.csv_drop_zone, "_loaded_info", None) is None:
                self.csv_drop_zone.set_loaded_csv(Path("Liste élèves enregistrée"), n_stu_now)

        if hasattr(self, "lbl_step2_recap"):
            n_stu = len(parse_roster_text(self.roster_edit.toPlainText()))
            n_tch = len(parse_roster_text(self.teachers_edit.toPlainText()))
            n_sch = len([l for l in self.school_lines_edit.toPlainText().splitlines() if l.strip()])
            n_zon = len(self.settings.custom_shapes) + len(self.settings.custom_zones)
            pdf_lbl = f"<b>{display_name(in_p.name)}</b>" if s1_ok and in_p else "<span style='color:#dc2626;'>Aucun PDF sélectionné</span>"
            active_rules = []
            if self.chk_deduplicate.isChecked(): active_rules.append("Doublons exacts")
            if self.chk_dedup_student.isChecked(): active_rules.append("Doublons élève")
            if self.chk_remove_images.isChecked(): active_rules.append("Images purgées")
            if self.chk_contacts.isChecked(): active_rules.append("Contacts & étab.")
            if self.chk_student_addr.isChecked(): active_rules.append("Adresses élèves")
            if self.chk_generic.isChecked():
                active_rules.append("Détection générique (expérimental)")
            active_rules.append("Prénoms élèves gardés" if self.chk_keep_first.isChecked() else "Prénoms élèves masqués")
            active_rules.append("Prénoms collègues gardés" if self.chk_keep_prof_first.isChecked() else "Prénoms collègues masqués")
            m_txt = self.redaction_label_edit.text().strip() or "[ANONYMISÉ RGPD]"
            m_zon = self.zone_redaction_label_edit.text().strip() or m_txt
            ready_lbl = (
                "<span style='color:#15803d; font-weight:700;'>✅ Prêt à lancer le traitement à l'Étape 3</span>"
                if s1_ok else
                "<span style='color:#c2410c; font-weight:700;'>⚠️ Sélectionnez d'abord un PDF source à l'Étape 1 · Données</span>"
            )
            self.lbl_step2_recap.setText(
                f"• <b>Document source :</b> {pdf_lbl}  →  <b>Sortie :</b> {display_name(out_p.name) if out_p else 'Non définie'}<br>"
                f"• <b>Listes chargées :</b> {n_stu} élève(s) · {n_tch} collègue(s) · {n_sch} ligne(s) établissement<br>"
                f"• <b>Règles actives :</b> {', '.join(active_rules)}<br>"
                f"• <b>Masquage visuel :</b> {n_zon} forme(s) · <b>Motifs :</b> <code>{m_txt}</code> / <code>{m_zon}</code><br>"
                f"• <b>Statut :</b> {ready_lbl}"
            )

    def _apply_discreet_ui(self) -> None:
        """Masque (ou affiche) les chemins et les listes nominatives selon le mode discret."""
        on = self.settings.discreet_mode
        mode = QLineEdit.EchoMode.Password if on else QLineEdit.EchoMode.Normal
        for ed in (self.input_edit, self.output_edit):
            ed.setEchoMode(mode)
        for ed in (self.roster_edit, self.teachers_edit, self.school_lines_edit):
            if not hasattr(ed, "_orig_style"):
                ed._orig_style = ed.styleSheet()  # type: ignore[attr-defined]
            orig = ed._orig_style  # type: ignore[attr-defined]
            if not on:
                ed.setStyleSheet(orig)
            elif "{" in orig:
                ed.setStyleSheet(orig + " QPlainTextEdit { color: transparent; }")
            else:
                ed.setStyleSheet(orig + ";color: transparent;")

    def _toggle_discreet(self) -> None:
        """Bascule le mode discret (raccourci Ctrl+Maj+D) et l'enregistre."""
        from PyQt6.QtGui import QCursor
        from PyQt6.QtWidgets import QToolTip

        self.settings.discreet_mode = not self.settings.discreet_mode
        set_discreet(self.settings.discreet_mode)
        self._save_ui_into_settings()
        self._apply_discreet_ui()
        self._refresh_workflow_states()
        state = "activé" if self.settings.discreet_mode else "désactivé"
        QToolTip.showText(QCursor.pos(), f"🕶️ Mode discret {state}", self)

    def _refresh_zones_badge(self) -> None:
        """Met à jour le compteur visuel de formes géométriques et l'état du bouton 🗑️."""
        total = len(self.settings.custom_shapes) + len(self.settings.custom_zones)
        self.lbl_zones_count.setText(f"{total} forme(s)")
        if hasattr(self, "btn_clear_shapes"):
            self.btn_clear_shapes.setEnabled(total > 0)

    # Méthode _clear_all_shapes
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
    # Méthode _save_settings_with_feedback
    def _save_settings_with_feedback(self, initial_tab: int = 0) -> None:
        """Ouvre le dialogue Paramètres généraux sur l'onglet demandé et applique les changements."""
        self._save_ui_into_settings()
        dlg = SettingsDialog(self.settings, self, initial_tab=initial_tab)
        if dlg.exec():
            self._load_settings_into_ui()
            set_discreet(self.settings.discreet_mode)
            self._apply_discreet_ui()
            self._refresh_workflow_states()
            self._apply_font_size()

    # Méthode _open_help_dialog
    def _open_help_dialog(self) -> None:
        """Ouvre la fenêtre d'aide rapide."""
        HelpDialog(self).exec()

    # Méthode _open_about_dialog
    def _open_about_dialog(self) -> None:
        """Ouvre la boîte de dialogue À propos harmonisée."""
        AboutDialog(self).exec()

    # Méthode _refresh_log_badge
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

    # Méthode _open_log_dialog
    def _open_log_dialog(self) -> None:
        """Ouvre le dialogue Journal système et actualise le badge."""
        SystemLogDialog(self).exec()
        self._refresh_log_badge()


    # Méthode _clear_pdf_selection
    def _clear_pdf_selection(self) -> None:
        """Efface les chemins PDF source et sortie."""
        self.input_edit.clear()
        self.output_edit.clear()

    # Méthode _clear_students_roster
    def _clear_students_roster(self) -> None:
        """Efface la liste des élèves."""
        self.roster_edit.clear()

    # Méthode _clear_teachers_roster
    def _handle_dropped_school_file(self, dropped_path: Path) -> None:
        """Charge un fichier texte ou CSV dans les données établissement."""
        lines = [ln.strip() for ln in dropped_path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        self.school_lines_edit.setPlainText("\n".join(lines))
        self.school_drop_zone.set_loaded_csv(dropped_path, len(lines))

    def _clear_school_lines(self) -> None:
        """Vide la zone des données établissement."""
        self.school_lines_edit.clear()

    def _clear_teachers_roster(self) -> None:
        """Efface la liste des collègues et met à jour la sauvegarde locale."""
        self.teachers_edit.clear()
        self.settings.teachers_lines = []
        self.settings.save()

    # Méthode closeEvent
    def closeEvent(self, event) -> None:  # type: ignore[override]
        self.exploitation_panel.cleanup()
        """Sauvegarde les réglages, données établissement et collègues à la fermeture."""
        self._save_ui_into_settings()
        super().closeEvent(event)
