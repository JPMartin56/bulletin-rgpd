"""Dialogue Paramètres généraux moderne à onglets pour bulletin-rgpd."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QPlainTextEdit, QPushButton, QSpinBox,
    QTabWidget, QVBoxLayout, QWidget,
)

from config import APP_VERSION, AppSettings, get_config_file_path
from ui.icon import build_app_icon
from ui.tooltips import fmt_tip

THEMES_LIST = [
    "Pure Daylight (Clair)",
    "Ardoise Douce (Soft Slate)",
    "Contraste Élevé",
    "Mode Sombre (Dark)",
]

ACCENT_OPTIONS = [
    ("Terracotta (#e05a2b)", "#e05a2b"),
    ("Bleu Glacier (#3b82f6)", "#3b82f6"),
    ("Vert Émeraude (#10b981)", "#10b981"),
    ("Ambre Doré (#f59e0b)", "#f59e0b"),
    ("Violet Améthyste (#8b5cf6)", "#8b5cf6"),
]

class SettingsDialog(QDialog):
    """Dialogue Paramètres généraux avec en-tête illustré et accès direct par onglet."""

    def __init__(self, settings: AppSettings, parent: QWidget | None = None, initial_tab: int = 0) -> None:
        super().__init__(parent)
        self.settings = settings
        self.initial_tab = initial_tab
        self.setWindowTitle(f"Paramètres généraux ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(680, 480)
        accent = getattr(self.settings, "accent_color", "#e05a2b")
        self.setStyleSheet(
            f"QDialog {{ background-color: #f1f5f9; color: #0f172a; font-size: 14px; }}"
            f"QTabWidget::pane {{ background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; }}"
            f"QTabBar::tab {{ background-color: #f8fafc; color: #475569; padding: 10px 20px;"
            f"border: 1px solid #e2e8f0; border-bottom: none; border-top-left-radius: 8px;"
            f"border-top-right-radius: 8px; margin-right: 6px; font-size: 14px; font-weight: 700; }}"
            f"QTabBar::tab:selected {{ background-color: #ffffff; color: {accent};"
            f"border-bottom: 3px solid {accent}; }}"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        """Construit l'en-tête illustré (grande icône + sous-titre) et les onglets."""
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        # En-tête moderne : grande icône à gauche + titre gras + sous-titre chemin de sauvegarde
        hdr = QHBoxLayout()
        hdr.setSpacing(14)
        ico_lbl = QLabel("⚙️")
        ico_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ico_lbl.setFixedSize(48, 48)
        ico_lbl.setStyleSheet(
            "font-size: 25px; background-color: #fff7ed;"
            "border: 1.5px solid #fdba74; border-radius: 12px;"
        )
        hdr.addWidget(ico_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("Paramètres d'Apparence, Thèmes & Mots-clés RGPD")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        sub = QLabel(f"Paramètres enregistrés automatiquement dans {get_config_file_path()}")
        sub.setStyleSheet("font-size: 12px; color: #64748b;")
        title_col.addWidget(title)
        title_col.addWidget(sub)
        hdr.addLayout(title_col, stretch=1)
        root.addLayout(hdr)

        self.tabs = QTabWidget()

        # Onglet 1 : Apparence, Thèmes visuels, Police et Couleur d'accentuation
        # Permet d'adapter l'interface à la luminosité de la salle
        tab_ui = QWidget()
        form_ui = QFormLayout(tab_ui)
        form_ui.setContentsMargins(22, 20, 22, 20)
        form_ui.setSpacing(15)

        self.combo_lang = QComboBox()
        self.combo_lang.addItem("🇫🇷 Français")
        self.combo_lang.setMinimumWidth(240)

        self.combo_theme = QComboBox()
        self.combo_theme.addItems(THEMES_LIST)
        cur_th = getattr(self.settings, "ui_theme", THEMES_LIST[0])
        if cur_th in THEMES_LIST:
            self.combo_theme.setCurrentText(cur_th)
        self.combo_theme.setMinimumWidth(240)
        self.combo_theme.setToolTip(fmt_tip("🌗 Thème visuel", "Choisissez l'ambiance lumineuse de l'interface (Clair, Ardoise Douce, Contraste Élevé ou Sombre)."))

        self.spin_font = QSpinBox()
        self.spin_font.setRange(11, 22)
        self.spin_font.setSuffix(" px")
        self.spin_font.setValue(self.settings.ui_font_size)
        self.spin_font.setMinimumWidth(120)
        self.spin_font.setToolTip(fmt_tip("🔠 Taille de la police", "Ajuste la taille du texte dans toute l'application (de 11 px à 22 px)."))

        self.combo_accent = QComboBox()
        cur_acc = getattr(self.settings, "accent_color", "#e05a2b")
        for idx, (lbl, hex_c) in enumerate(ACCENT_OPTIONS):
            self.combo_accent.addItem(lbl, hex_c)
            if hex_c.lower() == cur_acc.lower():
                self.combo_accent.setCurrentIndex(idx)
        self.combo_accent.setMinimumWidth(240)
        self.combo_accent.setToolTip(fmt_tip("🎨 Couleur d'accentuation", "Personnalise la couleur des boutons principaux, cases cochées et onglets actifs."))

        self.edit_label = QLineEdit(self.settings.redaction_label)

        self.chk_updates = QCheckBox("Vérifier les nouvelles versions sur GitHub au démarrage")
        self.chk_updates.setChecked(self.settings.check_updates)
        self.chk_updates.setToolTip(fmt_tip("🌐 Mises à jour", "Seule connexion réseau de l'application (API publique GitHub, aucune donnée transmise). Décochez pour un fonctionnement 100 % hors ligne."))

        form_ui.addRow("🌐 Langue de l'interface :", self.combo_lang)
        form_ui.addRow("🌗 Thème visuel :", self.combo_theme)
        form_ui.addRow("🔠 Taille de la police :", self.spin_font)
        form_ui.addRow("🎨 Couleur d'accentuation :", self.combo_accent)
        form_ui.addRow("⬛ Libellé de caviardage :", self.edit_label)
        form_ui.addRow("🌐 Mises à jour :", self.chk_updates)
        self.chk_discreet = QCheckBox("Mode discret : masquer les noms de fichiers et d'élèves à l'écran")
        self.chk_discreet.setChecked(self.settings.discreet_mode)
        self.chk_discreet.setToolTip(fmt_tip("🕶️ Mode discret", "Masque les noms de PDF, de fichiers et de personnes dans l'interface et les bilans (captures d'écran, projection). Raccourci : Ctrl+Maj+D. N'altère jamais les fichiers produits."))
        form_ui.addRow("🕶️ Confidentialité :", self.chk_discreet)
        self.tabs.addTab(tab_ui, "✨ Apparence && Polices")

        # Onglet 2 : Mots-clés établissement et coordonnées génériques
        # Déclenche le caviardage complet de la ligne détectée
        tab_kw = QWidget()
        kw_layout = QVBoxLayout(tab_kw)
        kw_layout.setContentsMargins(18, 16, 18, 16)
        kw_layout.setSpacing(8)
        lbl_kw = QLabel("🔑 Mots-clés génériques déclenchant le caviardage de ligne (1 par ligne) :")
        lbl_kw.setStyleSheet("font-weight: 700; color: #0f172a;")
        kw_layout.addWidget(lbl_kw)
        self.edit_keywords = QPlainTextEdit()
        self.edit_keywords.setPlainText("\n".join(self.settings.school_keywords))
        kw_layout.addWidget(self.edit_keywords)
        self.tabs.addTab(tab_kw, "🔑 Mots-clés")

        self.tabs.setCurrentIndex(self.initial_tab)
        root.addWidget(self.tabs, stretch=1)

        footer = QHBoxLayout()
        footer.addStretch()
        btn_cancel = QPushButton("✕ Annuler")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 600; }"
        )
        btn_cancel.clicked.connect(self.reject)

        accent = getattr(self.settings, "accent_color", "#e05a2b")
        btn_apply = QPushButton("💾 Appliquer")
        btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_apply.setStyleSheet(
            f"QPushButton {{ background-color: {accent}; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 18px; font-weight: 700; }"
        )
        btn_apply.setToolTip(fmt_tip("💾 Enregistrer et appliquer", "Sauvegarde vos préférences et met à jour immédiatement l'interface."))
        btn_apply.clicked.connect(self._apply_and_accept)

        footer.addWidget(btn_cancel)
        footer.addWidget(btn_apply)
        root.addLayout(footer)

    def _apply_and_accept(self) -> None:
        """Enregistre les nouveaux paramètres et ferme le dialogue."""
        self.settings.ui_font_size = int(self.spin_font.value())
        self.settings.ui_theme = self.combo_theme.currentText()
        self.settings.accent_color = str(self.combo_accent.currentData() or "#e05a2b")
        self.settings.check_updates = self.chk_updates.isChecked()
        self.settings.discreet_mode = self.chk_discreet.isChecked()
        self.settings.redaction_label = self.edit_label.text().strip() or "[ANONYMISÉ RGPD]"
        self.settings.school_keywords = [
            ln.strip() for ln in self.edit_keywords.toPlainText().splitlines() if ln.strip()
        ]
        self.settings.save()
        self.accept()
