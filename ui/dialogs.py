import webbrowser
"""Boîtes de dialogue modernes (À propos et Aide) pour bulletin-rgpd."""

# Imports standards et PyQt6 pour les dialogues et interactions pilules
import platform
from PyQt6.QtCore import PYQT_VERSION_STR, QPoint, Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QGuiApplication
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QTextBrowser,
    QPushButton,
    QSizePolicy,
    QToolTip,
    QVBoxLayout,
    QWidget,
)
import pymupdf

from config import APP_NAME, APP_RELEASE_DATE, APP_VERSION, RELEASES_URL, get_codebase_stats
from ui.icon import build_app_icon


class TechPillButton(QPushButton):
    """Pilule technique cliquable avec infobulle riche (clic gauche / clic droit)."""

    def __init__(
        self,
        label: str,
        title: str,
        url: str,
        verify_cmd: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(label, parent)
        # Stockage des métadonnées d'action et d'infobulle
        self._title = title
        self._url = url
        self._verify_cmd = verify_cmd
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(
            "QPushButton { background-color: #f8fafc; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 7px; padding: 6px 11px; font-weight: 600; font-size: 12px; }"
            "QPushButton:hover { background-color: #fff7ed; border-color: #e05a2b; color: #0f172a; }"
        )
        # Construction de l'infobulle HTML stylisée (fidèle à image 1)
        self.setToolTip(
            f"<div style='padding:4px;'>"
            f"<b>{self._title}</b><br><br>"
            f"Clic gauche : site officiel • Clic droit :<br>"
            f"copier commande terminal<br>"
            f"<span style='color:#0284c7;'>{self._url}</span>"
            f"</div>"
        )
        self.clicked.connect(self._open_official_site)

    def _open_official_site(self) -> None:
        """Ouvre l'URL officielle du composant dans le navigateur par défaut."""
        # Ouverture via QDesktopServices compatible KDE / Windows
        QDesktopServices.openUrl(QUrl(self._url))

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        """Gère le clic droit pour copier la commande de vérification terminal."""
        # Interception du clic droit pour copier la commande de diagnostic
        if event is not None and event.button() == Qt.MouseButton.RightButton:
            clipboard = QGuiApplication.clipboard()
            if clipboard is not None:
                clipboard.setText(self._verify_cmd)
            QToolTip.showText(
                self.mapToGlobal(QPoint(0, self.height())),
                f"📋 Commande copiée : {self._verify_cmd}",
                self,
            )
            return
        super().mousePressEvent(event)


class AboutDialog(QDialog):
    """Dialogue « À propos » fidèle au studio Git & Backup Manager."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Configuration de la fenêtre modale avec icône native et fond clair
        self.setWindowTitle(f"À propos — {APP_NAME} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumWidth(720)
        self.setStyleSheet(
            "QDialog { background-color: #f1f5f9; color: #0f172a; }"
            "QToolTip { background-color: #ffffff; color: #0f172a; "
            "border: 2px solid #e05a2b; border-radius: 8px; padding: 6px; font-size: 12px; }"
        )
        self._build_ui()

    def _build_ui(self) -> None:
        """Construit l'interface claire avec en-tête fixe et carte blanche."""
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 12, 18, 12)
        root.setSpacing(10)
        root.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)

        # Conteneur d'en-tête fixe (ne s'étire jamais au redimensionnement)
        header_widget = QWidget()
        header_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        header_row = QHBoxLayout(header_widget)
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(14)

        # Icône applicative carrée orange 48x48
        app_icon = QLabel()
        app_icon.setPixmap(build_app_icon().pixmap(48, 48))
        app_icon.setFixedSize(48, 48)
        header_row.addWidget(app_icon, alignment=Qt.AlignmentFlag.AlignTop)

        # Colonne titre + pilule version fixe + sous-titre
        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(4)

        top_line = QHBoxLayout()
        top_line.setContentsMargins(0, 0, 0, 0)
        top_line.setSpacing(10)

        lbl_title = QLabel(APP_NAME)
        lbl_title.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        lbl_title.setStyleSheet("font-size: 20px; font-weight: 800; color: #0f172a;")

        lbl_ver = QLabel(APP_VERSION)
        lbl_ver.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        lbl_ver.setStyleSheet(
            "background-color: #fff7ed; color: #c2410c; border: 1px solid #fdba74;"
            "border-radius: 10px; padding: 2px 10px; font-weight: 700; font-size: 12px;"
        )
        top_line.addWidget(lbl_title)
        top_line.addWidget(lbl_ver)
        top_line.addStretch()

        lbl_sub = QLabel(
            f"📅 Release du {APP_RELEASE_DATE}  •  Studio d'anonymisation RGPD  •  📏 {get_codebase_stats()[0]:,} lignes ({get_codebase_stats()[1]} fichiers)".replace(",", " ")
        )
        lbl_sub.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lbl_sub.setStyleSheet("font-size: 12px; color: #475569;")

        title_col.addLayout(top_line)
        title_col.addWidget(lbl_sub)
        header_row.addLayout(title_col)
        root.addWidget(header_widget)

        # Carte centrale blanche structurée
        card = QFrame()
        card.setObjectName("AboutCard")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        card.setStyleSheet(
            "QFrame#AboutCard { background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(14)

        desc = QLabel(
            "Outil visuel multiplateforme pour caviarder définitivement les données personnelles "
            "des bulletins scolaires PDF, purger les images et vérifier la complétude des classes."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("font-size: 13px; color: #1e293b; background: transparent;")
        card_layout.addWidget(desc)

        # Encadré Auteurs sans aucune bordure parasite sur les labels internes
        authors_box = QFrame()
        authors_box.setObjectName("AuthorsBox")
        authors_box.setStyleSheet(
            "QFrame#AuthorsBox { background-color: #fdf6f3; border: none; "
            "border-left: 4px solid #e05a2b; border-radius: 6px; }"
        )
        auth_layout = QVBoxLayout(authors_box)
        auth_layout.setContentsMargins(14, 10, 14, 10)
        auth_layout.setSpacing(6)

        auth_title = QLabel("👥 Auteurs :")
        auth_title.setStyleSheet("font-weight: 700; font-size: 13px; color: #0f172a; background: transparent;")
        auth_jp = QLabel("• <b>Jean-Philippe MARTIN</b> <i>(Conception & Direction)</i>")
        auth_jp.setStyleSheet("font-size: 13px; color: #1e293b; background: transparent;")
        auth_ai = QLabel("• <b>Gemini — alias « Jarvis »</b> <i>(Google, modèle Gemini 3 Flash)</i>")
        auth_ai.setStyleSheet("font-size: 13px; color: #1e293b; background: transparent;")

        auth_layout.addWidget(auth_title)
        auth_layout.addWidget(auth_jp)
        auth_layout.addWidget(auth_ai)
        card_layout.addWidget(authors_box)

        # Rangée de pilules techniques cliquables (sans troncature)
        pills_row = QHBoxLayout()
        pills_row.setSpacing(8)
        py_ver = platform.python_version()
        mupdf_ver = pymupdf.__version__

        pills_row.addWidget(
            TechPillButton(
                f"🐍 Python {py_ver}",
                f"🐍 Python {py_ver}",
                "https://python.org",
                "python3 --version",
            )
        )
        pills_row.addWidget(
            TechPillButton(
                f"🎨 PyQt6 {PYQT_VERSION_STR}",
                f"🎨 PyQt6 {PYQT_VERSION_STR}",
                "https://riverbankcomputing.com",
                "python3 -c 'import PyQt6.QtCore as c; print(c.PYQT_VERSION_STR)'",
            )
        )
        pills_row.addWidget(
            TechPillButton(
                f"📄 PyMuPDF {mupdf_ver}",
                f"📄 PyMuPDF {mupdf_ver}",
                "https://readthedocs.io",
                "python3 -c 'import pymupdf; print(pymupdf.__doc__)'",
            )
        )
        pills_row.addWidget(
            TechPillButton(
                "🔒 RGPD / CNIL",
                "🔒 Conformité RGPD",
                "https://cnil.fr",
                "grep -rn 'apply_redactions' core/",
            )
        )
        pills_row.addWidget(
            TechPillButton(
                "⚖️ Licence GPL v3",
                "⚖️ GNU GPL v3",
                "https://gnu.org",
                "git log -n 1 --oneline",
            )
        )
        pills_row.addStretch()
        card_layout.addLayout(pills_row)
        root.addWidget(card, stretch=1)

        # Pied de dialogue : Copier les infos & Fermer
        footer = QHBoxLayout()
        btn_copy = QPushButton("📋 Copier les infos")
        btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 7px 14px; font-weight: 600; }"
            "QPushButton:hover { background-color: #f8fafc; border-color: #94a3b8; }"
        )
        btn_copy.clicked.connect(self._copy_info)

        btn_close = QPushButton("✓ Fermer")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 7px 18px; font-weight: 700; }"
            "QPushButton:hover { background-color: #c2410c; }"
        )
        btn_close.clicked.connect(self.accept)

        btn_updates = QPushButton("🚀 Nouvelles versions")
        btn_updates.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_updates.setToolTip("Ouvrir la page des Releases GitHub pour télécharger les mises à jour (Windows & Linux)")
        btn_updates.setStyleSheet(
            "QPushButton { background-color: #f0fdf4; color: #15803d; border: 1px solid #86efac;"
            "border-radius: 8px; padding: 7px 14px; font-weight: 700; }"
            "QPushButton:hover { background-color: #dcfce7; border-color: #4ade80; }"
        )
        btn_updates.clicked.connect(lambda: webbrowser.open(RELEASES_URL))

        footer.addWidget(btn_copy)
        footer.addWidget(btn_updates)
        footer.addStretch()
        footer.addWidget(btn_close)
        root.addLayout(footer)

    def _copy_info(self) -> None:
        """Copie les métadonnées de version dans le presse-papiers système."""
        # Formatage propre des informations techniques
        info = (
            f"{APP_NAME} {APP_VERSION} ({APP_RELEASE_DATE}) — {get_codebase_stats()[0]} lignes ({get_codebase_stats()[1]} fichiers)\n"
            f"Python {platform.python_version()} | PyQt6 {PYQT_VERSION_STR} | "
            f"PyMuPDF {pymupdf.__version__} | OS {platform.system()}"
        )
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(info)
        QMessageBox.information(self, "Copié", "Informations techniques copiées dans le presse-papiers.")


class HelpDialog(QDialog):
    """Dialogue d'aide rapide intégré à l'interface."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Fenêtre d'aide claire avec icône native
        self.setWindowTitle(f"Aide rapide — {APP_NAME} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(620, 420)
        self.setStyleSheet("QDialog { background-color: #f8fafc; color: #0f172a; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        title = QLabel("❓ Guide rapide d'anonymisation RGPD")
        title.setStyleSheet("font-size: 16px; font-weight: 800; color: #0f172a;")
        layout.addWidget(title)

        guide = QPlainTextEdit()
        guide.setReadOnly(True)
        guide.setStyleSheet(
            "background-color: #ffffff; color: #1e293b; border: 1px solid #e2e8f0;"
            "border-radius: 8px; padding: 10px; font-size: 13px;"
        )
        guide.setPlainText(
            """📂 ÉTAPE 1 · DONNÉES (Rassembler les fichiers de la classe)
   • Glissez-déposez le PDF multi-pages regroupant les bulletins de la classe.
   • Glissez-déposez ou collez la liste des élèves (NOM Prénom), celle des collègues
     (enseignants) et les coordonnées de l'établissement (mémorisées automatiquement).

⚙️ ÉTAPE 2 · RÉGLAGES (Choisir le niveau d'anonymisation)
   • Cochez vos options RGPD : garder ou masquer les prénoms, supprimer les photos/logos,
     éliminer automatiquement les bulletins en double d'un même élève.
   • Cliquez sur « 🎯 Prétraiter & Définir les zones sur aperçu » pour tracer des masques
     visuels (rectangles, cercles, gomme) appliqués à toutes les pages avec leur motif dédié.

🛡️ ÉTAPE 3 · TRAITEMENT (Caviardage irréversible & Contrôle)
   • Lancez l'anonymisation : les textes et images ciblés sont physiquement détruits du PDF
     (aucun texte caché ne subsiste sous les bandeaux noirs).
   • Contrôlez le bilan : effectif complet de la classe, doublons retirés et zones purgées.

🚀 ÉTAPE 4 · EXPLOITATION (Conseil de classe & Assistant IA)
   • Copiez page par page (texte brut, image HD ou fichier PDF d’un seul élève).
   • Ou cliquez sur « 📋 Copier tout le texte intégral » pour coller toute la classe dans
     une IA (préparation du conseil de classe, synthèse) en toute conformité RGPD."""
        )
        layout.addWidget(guide)

        btn_ok = QPushButton("✓ Compris")
        btn_ok.setStyleSheet(
            "background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 7px 18px; font-weight: 700;"
        )
        btn_ok.clicked.connect(self.accept)
        layout.addWidget(btn_ok, alignment=Qt.AlignmentFlag.AlignRight)
        pills_row.addStretch()
        card_layout.addLayout(pills_row)
        root.addWidget(card, stretch=1)

        # Pied de dialogue : Copier les infos & Fermer
        footer = QHBoxLayout()
        btn_copy = QPushButton("📋 Copier les infos")
        btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 600; font-size: 14px; }"
            "QPushButton:hover { background-color: #f8fafc; border-color: #94a3b8; }"
        )
        btn_copy.clicked.connect(self._copy_info)

        btn_close = QPushButton("✓ Fermer")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 20px; font-weight: 700; font-size: 14px; }"
            "QPushButton:hover { background-color: #c2410c; }"
        )
        btn_close.clicked.connect(self.accept)

        footer.addWidget(btn_copy)
        footer.addStretch()
        footer.addWidget(btn_close)
        root.addLayout(footer)

    def _copy_info(self) -> None:
        """Copie les métadonnées de version dans le presse-papiers système."""
        # Formatage des métadonnées techniques complètes
        info = (
            f"{APP_NAME} {APP_VERSION} ({APP_RELEASE_DATE})\n"
            f"Python {platform.python_version()} | PyQt6 {PYQT_VERSION_STR} | "
            f"PyMuPDF {pymupdf.__version__} | OS {platform.system()}"
        )
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(info)
        QMessageBox.information(self, "Copié", "Informations techniques copiées dans le presse-papiers.")


class HelpDialog(QDialog):
    """Dialogue d'aide rapide intégré à l'interface."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Fenêtre d'aide rapide avec icône native et police lisible
        self.setWindowTitle(f"Aide rapide — {APP_NAME} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(680, 460)
        self.setStyleSheet("QDialog { background-color: #f8fafc; color: #0f172a; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        title = QLabel("❓ Guide rapide d'anonymisation RGPD")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        layout.addWidget(title)

        guide = QPlainTextEdit()
        guide.setReadOnly(True)
        guide.setStyleSheet(
            "background-color: #ffffff; color: #1e293b; border: 1px solid #e2e8f0;"
            "border-radius: 8px; padding: 12px; font-size: 14px;"
        )
        guide.setPlainText(
            """📂 ÉTAPE 1 · DONNÉES (Rassembler les fichiers de la classe)
   • Glissez-déposez le PDF multi-pages regroupant les bulletins de la classe.
   • Glissez-déposez ou collez la liste des élèves (NOM Prénom), celle des collègues
     (enseignants) et les coordonnées de l'établissement (mémorisées automatiquement).

⚙️ ÉTAPE 2 · RÉGLAGES (Choisir le niveau d'anonymisation)
   • Cochez vos options RGPD : garder ou masquer les prénoms, supprimer les photos/logos,
     éliminer automatiquement les bulletins en double d'un même élève.
   • Cliquez sur « 🎯 Prétraiter & Définir les zones sur aperçu » pour tracer des masques
     visuels (rectangles, cercles, gomme) appliqués à toutes les pages avec leur motif dédié.

🛡️ ÉTAPE 3 · TRAITEMENT (Caviardage irréversible & Contrôle)
   • Lancez l'anonymisation : les textes et images ciblés sont physiquement détruits du PDF
     (aucun texte caché ne subsiste sous les bandeaux noirs).
   • Contrôlez le bilan : effectif complet de la classe, doublons retirés et zones purgées.

🚀 ÉTAPE 4 · EXPLOITATION (Conseil de classe & Assistant IA)
   • Copiez page par page (texte brut, image HD ou fichier PDF d’un seul élève).
   • Ou cliquez sur « 📋 Copier tout le texte intégral » pour coller toute la classe dans
     une IA (préparation du conseil de classe, synthèse) en toute conformité RGPD."""
        )
        layout.addWidget(guide)

        btn_ok = QPushButton("✓ Compris")
        btn_ok.setStyleSheet(
            "background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 20px; font-weight: 700; font-size: 14px;"
        )
        btn_ok.clicked.connect(self.accept)
        layout.addWidget(btn_ok, alignment=Qt.AlignmentFlag.AlignRight)
        pills_row.addStretch()
        card_layout.addLayout(pills_row)
        root.addWidget(card, stretch=1)

        # Pied de dialogue : Copier les infos & Fermer
        footer = QHBoxLayout()
        btn_copy = QPushButton("📋 Copier les infos")
        btn_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_copy.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #1e293b; border: 1px solid #cbd5e1;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 600; font-size: 14px; }"
            "QPushButton:hover { background-color: #f8fafc; border-color: #94a3b8; }"
        )
        btn_copy.clicked.connect(self._copy_info)

        btn_close = QPushButton("✓ Fermer")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 20px; font-weight: 700; font-size: 14px; }"
            "QPushButton:hover { background-color: #c2410c; }"
        )
        btn_close.clicked.connect(self.accept)

        footer.addWidget(btn_copy)
        footer.addStretch()
        footer.addWidget(btn_close)
        root.addLayout(footer)

    def _copy_info(self) -> None:
        """Copie les métadonnées de version dans le presse-papiers système."""
        # Formatage des métadonnées techniques complètes
        info = (
            f"{APP_NAME} {APP_VERSION} ({APP_RELEASE_DATE})\n"
            f"Python {platform.python_version()} | PyQt6 {PYQT_VERSION_STR} | "
            f"PyMuPDF {pymupdf.__version__} | OS {platform.system()}"
        )
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(info)
        QMessageBox.information(self, "Copié", "Informations techniques copiées dans le presse-papiers.")


class HelpDialog(QDialog):
    """Dialogue d'aide rapide intégré à l'interface."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Fenêtre d'aide rapide avec icône native et police lisible
        self.setWindowTitle(f"Aide rapide — {APP_NAME} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(740, 580)
        self.setStyleSheet("QDialog { background-color: #f8fafc; color: #0f172a; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        title = QLabel("❓ Guide rapide d'anonymisation RGPD")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        layout.addWidget(title)

        guide = QTextBrowser()
        guide.setOpenExternalLinks(False)
        guide.setStyleSheet(
            "QTextBrowser { background-color: #ffffff; color: #1e293b; border: 1px solid #e2e8f0;"
            "border-radius: 10px; padding: 16px; font-size: 14px; }"
        )
        guide.setHtml("""<div style="font-family: sans-serif; line-height: 1.55; color: #1e293b;">
  <div style="margin-bottom: 16px;">
    <div style="font-size: 15px; font-weight: 800; color: #c2410c; margin-bottom: 6px;">
      📂 <u>ÉTAPE 1 · DONNÉES (Rassembler les fichiers de la classe)</u>
    </div>
    <ul style="margin: 0 0 0 18px; padding: 0;">
      <li style="margin-bottom: 4px;">Glissez-déposez le <b>PDF multi-pages</b> regroupant les bulletins de la classe.</li>
      <li>Glissez-déposez ou collez la <b>liste des élèves</b> (<code>NOM Prénom</code>), celle des <b>collègues (enseignants)</b> et les <b>coordonnées de l'établissement</b> (mémorisées automatiquement).</li>
    </ul>
  </div>
  <div style="margin-bottom: 16px;">
    <div style="font-size: 15px; font-weight: 800; color: #c2410c; margin-bottom: 6px;">
      ⚙️ <u>ÉTAPE 2 · RÉGLAGES (Choisir le niveau d'anonymisation)</u>
    </div>
    <ul style="margin: 0 0 0 18px; padding: 0;">
      <li style="margin-bottom: 4px;">Cochez vos <b>options RGPD</b> : garder ou masquer les prénoms, supprimer les photos/logos, éliminer automatiquement les <b>bulletins en double</b> d'un même élève.</li>
      <li>Cliquez sur <b>« 🎯 Prétraiter &amp; Définir les zones sur aperçu »</b> pour tracer des <b>masques visuels</b> (rectangles, cercles, gomme) appliqués à toutes les pages avec leur motif dédié.</li>
    </ul>
  </div>
  <div style="margin-bottom: 16px;">
    <div style="font-size: 15px; font-weight: 800; color: #15803d; margin-bottom: 6px;">
      🛡️ <u>ÉTAPE 3 · TRAITEMENT (Caviardage irréversible &amp; Contrôle)</u>
    </div>
    <ul style="margin: 0 0 0 18px; padding: 0;">
      <li style="margin-bottom: 4px;">Lancez l'anonymisation : les textes et images ciblés sont <b>physiquement détruits du PDF</b> (aucun texte caché ne subsiste sous les bandeaux noirs).</li>
      <li>Contrôlez le <b>bilan de complétude</b> : effectif complet de la classe, doublons retirés et zones purgées.</li>
    </ul>
  </div>
  <div>
    <div style="font-size: 15px; font-weight: 800; color: #1d4ed8; margin-bottom: 6px;">
      🚀 <u>ÉTAPE 4 · EXPLOITATION (Conseil de classe &amp; Assistant IA)</u>
    </div>
    <ul style="margin: 0 0 0 18px; padding: 0;">
      <li style="margin-bottom: 4px;">Copiez <b>page par page</b> (texte brut, image HD ou fichier PDF d’un seul élève).</li>
      <li>Ou cliquez sur <b>« 📋 Copier tout le texte intégral »</b> pour coller toute la classe dans une <b>IA</b> (préparation du conseil de classe, synthèse) en toute conformité RGPD.</li>
    </ul>
  </div>
</div>""")
        layout.addWidget(guide)

        btn_ok = QPushButton("✓ Compris")
        btn_ok.setStyleSheet(
            "background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 20px; font-weight: 700; font-size: 14px;"
        )
        btn_ok.clicked.connect(self.accept)
        layout.addWidget(btn_ok, alignment=Qt.AlignmentFlag.AlignRight)
