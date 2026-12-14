"""Dialogue Paramètres généraux à onglets (Apparence & RGPD) pour bulletin-rgpd."""

# Imports PyQt6 pour le dialogue de configuration
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config import APP_VERSION, AppSettings
from ui.icon import build_app_icon

class SettingsDialog(QDialog):
    """Dialogue Paramètres généraux inspiré de Git & Backup Manager."""

    def __init__(self, settings: AppSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Stockage de la référence vers les paramètres persistants
        self.settings = settings
        self.setWindowTitle(f"Paramètres généraux ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(640, 440)
        self.setStyleSheet(
            "QDialog { background-color: #f1f5f9; color: #0f172a; font-size: 14px; }"
            "QTabWidget::pane { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; }"
            "QTabBar::tab { background-color: #f8fafc; color: #475569; padding: 8px 16px;"
            "border: 1px solid #e2e8f0; border-bottom: none; border-top-left-radius: 8px;"
            "border-top-right-radius: 8px; margin-right: 4px; font-weight: 600; }"
            "QTabBar::tab:selected { background-color: #ffffff; color: #e05a2b;"
            "border-bottom: 2px solid #e05a2b; }"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        """Construit les onglets Apparence & Polices et Caviardage RGPD."""
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        # Titre principal du dialogue
        title = QLabel("⚙️ Paramètres généraux")
        title.setStyleSheet("font-size: 19px; font-weight: 800; color: #0f172a;")
        root.addWidget(title)

        # Onglets de configuration
        tabs = QTabWidget()

        # Onglet 1 : Apparence & Taille de police (identique à image 2)
        tab_ui = QWidget()
        form_ui = QFormLayout(tab_ui)
        form_ui.setContentsMargins(22, 20, 22, 20)
        form_ui.setSpacing(16)

        self.combo_lang = QComboBox()
        self.combo_lang.addItem("🇫🇷 Français")
        self.combo_lang.setMinimumWidth(200)

        self.combo_theme = QComboBox()
        self.combo_theme.addItems(["Pure Daylight (Clair)", "Système natif KDE"])
        self.combo_theme.setMinimumWidth(200)

        # Réglage de la taille globale de la police en pixels (défaut 15 px)
        self.spin_font = QSpinBox()
        self.spin_font.setRange(11, 22)
        self.spin_font.setSuffix(" px")
        self.spin_font.setValue(self.settings.ui_font_size)
        self.spin_font.setMinimumWidth(110)

        self.lbl_accent = QLabel("Terracotta Studio (#E05A2B)")
        self.lbl_accent.setStyleSheet(
            "background-color: #fff7ed; color: #c2410c; border: 1px solid #fdba74;"
            "border-radius: 6px; padding: 4px 10px; font-weight: 600;"
        )

        form_ui.addRow("🌐 Langue de l'interface :", self.combo_lang)
        form_ui.addRow("🌗 Thème visuel :", self.combo_theme)
        form_ui.addRow("🔠 Taille de la police :", self.spin_font)
        form_ui.addRow("🎨 Couleur d'accentuation :", self.lbl_accent)
        tabs.addTab(tab_ui, "🎨 Apparence & Polices")

        # Onglet 2 : Caviardage RGPD par défaut
        tab_rgpd = QWidget()
        form_rgpd = QFormLayout(tab_rgpd)
        form_rgpd.setContentsMargins(22, 20, 22, 20)
        form_rgpd.setSpacing(14)

        self.edit_label = QLineEdit(self.settings.redaction_label)
        self.chk_def_first = QCheckBox("Conserver le prénom par défaut")
        self.chk_def_first.setChecked(self.settings.keep_first_name)
        self.chk_def_imgs = QCheckBox("Supprimer toutes les images par défaut")
        self.chk_def_imgs.setChecked(self.settings.remove_all_images)
        self.chk_def_dedup = QCheckBox("Supprimer les bulletins en double par défaut")
        self.chk_def_dedup.setChecked(self.settings.deduplicate_pages)

        form_rgpd.addRow("⬛ Libellé de caviardage :", self.edit_label)
        form_rgpd.addRow("", self.chk_def_first)
        form_rgpd.addRow("", self.chk_def_imgs)
        form_rgpd.addRow("", self.chk_def_dedup)
        tabs.addTab(tab_rgpd, "🔒 Règles RGPD")

        # Onglet 3 : Mots-clés établissement / adresse
        tab_kw = QWidget()
        kw_layout = QVBoxLayout(tab_kw)
        kw_layout.setContentsMargins(18, 16, 18, 16)
        kw_layout.setSpacing(8)
        kw_layout.addWidget(QLabel("Mots-clés déclenchant le caviardage de ligne (1 par ligne) :"))
        self.edit_keywords = QPlainTextEdit()
        self.edit_keywords.setPlainText("\n".join(self.settings.school_keywords))
        kw_layout.addWidget(self.edit_keywords)
        tabs.addTab(tab_kw, "🔑 Mots-clés")

        root.addWidget(tabs, stretch=1)

        # Barre inférieure : Annuler & Appliquer
        footer = QHBoxLayout()
        footer.addStretch()

        btn_cancel = QPushButton("✕ Annuler")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 600; }"
            "QPushButton:hover { background-color: #f8fafc; }"
        )
        btn_cancel.clicked.connect(self.reject)

        btn_apply = QPushButton("💾 Appliquer")
        btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_apply.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 18px; font-weight: 700; }"
            "QPushButton:hover { background-color: #c2410c; }"
        )
        btn_apply.clicked.connect(self._apply_and_accept)

        footer.addWidget(btn_cancel)
        footer.addWidget(btn_apply)
        root.addLayout(footer)

    def _apply_and_accept(self) -> None:
        """Enregistre les nouveaux paramètres et ferme le dialogue."""
        # Mise à jour des valeurs dans l'instance AppSettings puis sauvegarde disque
        self.settings.ui_font_size = int(self.spin_font.value())
        self.settings.redaction_label = self.edit_label.text().strip() or "[ANONYMISÉ RGPD]"
        self.settings.keep_first_name = self.chk_def_first.isChecked()
        self.settings.remove_all_images = self.chk_def_imgs.isChecked()
        self.settings.deduplicate_pages = self.chk_def_dedup.isChecked()
        self.settings.school_keywords = [
            ln.strip() for ln in self.edit_keywords.toPlainText().splitlines() if ln.strip()
        ]
        self.settings.save()
        self.accept()
