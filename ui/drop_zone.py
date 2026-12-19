"""Zones visuelles de glisser-déposer (PDF et CSV) sans interférence de survol."""

# Imports standards et PyQt6 pour le dessin vectoriel et le Drag & Drop
from pathlib import Path
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QDragEnterEvent, QDragLeaveEvent, QDropEvent, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from core.privacy import display_name

# Méthode _extract_dropped_paths
def _extract_dropped_paths(mime_data) -> list[Path]:
    """Extrait les chemins locaux depuis mimeData (compatible Wayland, X11 et Windows)."""
    if mime_data is None:
        return []
    paths: list[Path] = []
    if mime_data.hasUrls():
        for url in mime_data.urls():
            local = url.toLocalFile()
            if local:
                paths.append(Path(local))
    elif mime_data.hasText():
        for line in mime_data.text().splitlines():
            clean = line.strip()
            if clean.startswith("file://"):
                paths.append(Path(clean.removeprefix("file://")))
    return paths

# Méthode build_pdf_badge_pixmap
def build_pdf_badge_pixmap(size: int = 54, loaded: bool = False) -> QPixmap:
    """Dessine une icône document PDF nette et multiplateforme via QPainter."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    margin = int(size * 0.12)
    w = size - 2 * margin
    h = size - 2 * margin
    painter.setBrush(QColor("#ffffff"))
    painter.setPen(QPen(QColor("#cbd5e1"), 2))
    painter.drawRoundedRect(margin, margin, w, h, 7, 7)

    fold = int(w * 0.28)
    painter.setBrush(QColor("#f1f5f9"))
    painter.drawRect(margin + w - fold, margin, fold, fold)

    band_h = int(h * 0.34)
    band_y = margin + h - band_h - int(h * 0.14)
    painter.setBrush(QColor("#16a34a" if loaded else "#dc2626"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(margin + 4, band_y, w - 8, band_h, 4, 4)

    painter.setPen(QColor("#ffffff"))
    font = QFont("Sans", max(8, int(size * 0.17)), QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(margin + 4, band_y, w - 8, band_h, Qt.AlignmentFlag.AlignCenter, "PDF")

    painter.end()
    return pixmap

# Méthode build_csv_badge_pixmap
def build_csv_badge_pixmap(size: int = 44) -> QPixmap:
    """Dessine une icône document CSV/Tableur nette et multiplateforme via QPainter."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    margin = int(size * 0.12)
    w = size - 2 * margin
    h = size - 2 * margin
    painter.setBrush(QColor("#ffffff"))
    painter.setPen(QPen(QColor("#cbd5e1"), 2))
    painter.drawRoundedRect(margin, margin, w, h, 6, 6)

    band_h = int(h * 0.36)
    band_y = margin + h - band_h - int(h * 0.14)
    painter.setBrush(QColor("#16a34a"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(margin + 3, band_y, w - 6, band_h, 4, 4)

    painter.setPen(QColor("#ffffff"))
    font = QFont("Sans", max(7, int(size * 0.18)), QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(margin + 3, band_y, w - 6, band_h, Qt.AlignmentFlag.AlignCenter, "CSV")

    painter.end()
    return pixmap

# Classe PdfDropZone
class PdfDropZone(QFrame):
    """Carte interactive dédiée exclusivement aux fichiers PDF."""

    file_dropped = pyqtSignal(Path)
    cleared = pyqtSignal()

    # Méthode __init__
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._loaded_pdf: Path | None = None
        self.setAcceptDrops(True)
        self.setObjectName("PdfDropZone")
        self._set_idle_style()
        self._build_ui()

    # Méthode _set_idle_style
    def _set_idle_style(self) -> None:
        """Applique le style repos (bordure pointillée douce)."""
        self.setStyleSheet(
            "QFrame#PdfDropZone { background-color: #f8fafc; border: 2px dashed #cbd5e1;"
            "border-radius: 10px; }"
            "QFrame#PdfDropZone:hover { background-color: #f0fdf4; border-color: #4ade80; }"
        )

    # Méthode _set_active_style
    def _set_active_style(self) -> None:
        """Applique le style actif lors du survol d'un PDF."""
        self.setStyleSheet(
            "QFrame#PdfDropZone { background-color: #f0fdf4; border: 2px dashed #16a34a;"
            "border-radius: 10px; }"
        )

    # Méthode _set_loaded_style
    def _set_loaded_style(self) -> None:
        """Applique le style vert persistant lorsqu'un PDF est chargé."""
        self.setStyleSheet(
            "QFrame#PdfDropZone { background-color: #f0fdf4; border: 2px solid #86efac;"
            "border-radius: 10px; }"
        )

    # Méthode _build_ui
    def _build_ui(self) -> None:
        """Construit le contenu interne de la zone PDF."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(14)

        self.icon_label = QLabel()
        self.icon_label.setPixmap(build_pdf_badge_pixmap(54))
        self.icon_label.setFixedSize(54, 54)
        self.icon_label.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.icon_label)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        self.lbl_main = QLabel("Glissez-déposez votre fichier PDF de bulletins ici")
        self.lbl_main.setStyleSheet(
            "font-weight: 700; color: #0f172a; background: transparent; border: none;"
        )

        self.lbl_hint = QLabel("Format accepté : document PDF multi-pages (.pdf)")
        self.lbl_hint.setStyleSheet(
            "font-size: 12px; color: #64748b; background: transparent; border: none;"
        )

        text_col.addWidget(self.lbl_main)
        text_col.addWidget(self.lbl_hint)
        layout.addLayout(text_col, stretch=1)
        self.btn_clear = QPushButton("✕")
        self.btn_clear.setFixedSize(26, 26)
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.setToolTip("Effacer la liste chargée")
        self.btn_clear.setVisible(False)
        self.btn_clear.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #64748b; border: 1px solid #cbd5e1;"
            "border-radius: 13px; font-weight: 800; padding: 0px; }"
            "QPushButton:hover { background-color: #fef2f2; color: #dc2626; border-color: #fca5a5; }"
        )
        self.btn_clear.clicked.connect(self.clear)
        layout.addWidget(self.btn_clear)
        self.btn_clear = QPushButton("✕")
        self.btn_clear.setFixedSize(28, 28)
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.setToolTip("Retirer le fichier PDF sélectionné")
        self.btn_clear.setVisible(False)
        self.btn_clear.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #64748b; border: 1px solid #cbd5e1;"
            "border-radius: 14px; font-weight: 800; padding: 0px; }"
            "QPushButton:hover { background-color: #fef2f2; color: #dc2626; border-color: #fca5a5; }"
        )
        self.btn_clear.clicked.connect(self.clear)
        layout.addWidget(self.btn_clear)

    # Méthode set_loaded_pdf
    def set_loaded_pdf(self, pdf_path: Path) -> None:
        """Enregistre et affiche le PDF chargé en vert."""
        self._loaded_pdf = pdf_path
        self.lbl_main.setText(f"✅ PDF chargé : {display_name(pdf_path.name)}")
        self.lbl_hint.setText(f"Dossier : {pdf_path.parent}")
        self.icon_label.setPixmap(build_pdf_badge_pixmap(54, loaded=True))
        self.btn_clear.setVisible(True)
        self._set_loaded_style()

    # Méthode clear
    def clear(self) -> None:
        """Réinitialise la zone PDF à l'état vide."""
        self._loaded_pdf = None
        self.icon_label.setPixmap(build_pdf_badge_pixmap(54, loaded=False))
        self.lbl_hint.setText("Format accepté : document PDF multi-pages (.pdf)")
        self.btn_clear.setVisible(False)
        self._restore_state()
        self.cleared.emit()

    # Méthode _restore_state
    def _restore_state(self) -> None:
        """Restaure l'apparence exacte (vert si PDF chargé, sinon repos)."""
        if self._loaded_pdf is not None:
            self._set_loaded_style()
            self.lbl_main.setText(f"📄 PDF chargé : {display_name(self._loaded_pdf.name)}")
        else:
            self._set_idle_style()
            self.lbl_main.setText("Glissez-déposez votre fichier PDF de bulletins ici")

    # Méthode dragEnterEvent
    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        """Accepte le survol PDF (compatible KDE Wayland où l'URL arrive au drop)."""
        if event is None or event.mimeData() is None:
            return
        paths = _extract_dropped_paths(event.mimeData())
        if paths:
            if not any(p.suffix.lower() == ".pdf" for p in paths):
                event.ignore()
                return
            if self._loaded_pdf is None:
                self._set_active_style()
                self.lbl_main.setText("📥 Relâchez pour charger le PDF...")
            event.acceptProposedAction()
            return
        # Cas Wayland : mimeData sans URL avant le relâchement
        if event.mimeData().hasUrls() or event.mimeData().hasFormat("text/uri-list"):
            if self._loaded_pdf is None:
                self._set_active_style()
                self.lbl_main.setText("📥 Relâchez votre fichier PDF ici...")
            event.acceptProposedAction()
            return
        event.ignore()

    # Méthode dragLeaveEvent
    def dragLeaveEvent(self, event: QDragLeaveEvent | None) -> None:
        """Restaure l'état précédent sans jamais perdre le vert."""
        self._restore_state()
        if event is not None:
            event.accept()

    # Méthode dropEvent
    def dropEvent(self, event: QDropEvent | None) -> None:
        """Émet le chemin du fichier PDF déposé."""
        self._restore_state()
        if event is None:
            return
        for dropped in _extract_dropped_paths(event.mimeData()):
            if dropped.is_file() and dropped.suffix.lower() == ".pdf":
                self.file_dropped.emit(dropped)
                event.acceptProposedAction()
                return
        event.ignore()

# Classe CsvDropZone
class CsvDropZone(QFrame):
    """Zone compacte dédiée exclusivement aux listes (.csv / .txt)."""

    csv_dropped = pyqtSignal(Path)
    cleared = pyqtSignal()

    # Méthode __init__
    def __init__(
        self,
        idle_text: str = "Glissez-déposez votre liste de classe (.csv / .txt) ici",
        loaded_noun: str = "élève(s)",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._idle_text = idle_text
        self._loaded_noun = loaded_noun
        self._loaded_info: tuple[Path, int] | None = None
        self.setAcceptDrops(True)
        self.setObjectName("CsvDropZone")
        self._set_idle_style()
        self._build_ui()

    # Méthode _set_idle_style
    def _set_idle_style(self) -> None:
        """Applique le style repos."""
        self.setStyleSheet(
            "QFrame#CsvDropZone { background-color: #f8fafc; border: 2px dashed #cbd5e1;"
            "border-radius: 9px; }"
            "QFrame#CsvDropZone:hover { background-color: #f0fdf4; border-color: #4ade80; }"
        )

    # Méthode _set_active_style
    def _set_active_style(self) -> None:
        """Applique le style actif lors du survol d'un CSV/TXT."""
        self.setStyleSheet(
            "QFrame#CsvDropZone { background-color: #f0fdf4; border: 2px dashed #16a34a;"
            "border-radius: 9px; }"
        )

    # Méthode _set_loaded_style
    def _set_loaded_style(self) -> None:
        """Applique le style vert persistant lorsqu'une liste est chargée."""
        self.setStyleSheet(
            "QFrame#CsvDropZone { background-color: #f0fdf4; border: 2px solid #86efac;"
            "border-radius: 9px; }"
        )

    # Méthode _build_ui
    def _build_ui(self) -> None:
        """Construit le contenu compact de la zone CSV."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        self.icon_label = QLabel()
        self.icon_label.setPixmap(build_csv_badge_pixmap(42))
        self.icon_label.setFixedSize(42, 42)
        self.icon_label.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.icon_label)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)

        self.lbl_main = QLabel(self._idle_text)
        self.lbl_main.setStyleSheet(
            "font-weight: 700; font-size: 13px; color: #0f172a; background: transparent; border: none;"
        )

        self.lbl_hint = QLabel("Séparateurs ; , tabulation ou NOM Prénom (UTF-8 / Latin-1)")
        self.lbl_hint.setStyleSheet(
            "font-size: 11px; color: #64748b; background: transparent; border: none;"
        )

        text_col.addWidget(self.lbl_main)
        text_col.addWidget(self.lbl_hint)
        layout.addLayout(text_col, stretch=1)
        self.btn_clear = QPushButton("✕")
        self.btn_clear.setFixedSize(26, 26)
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.setToolTip("Effacer la liste chargée")
        self.btn_clear.setVisible(False)
        self.btn_clear.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #64748b; border: 1px solid #cbd5e1;"
            "border-radius: 13px; font-weight: 800; padding: 0px; }"
            "QPushButton:hover { background-color: #fef2f2; color: #dc2626; border-color: #fca5a5; }"
        )
        self.btn_clear.clicked.connect(self.clear)
        layout.addWidget(self.btn_clear)
        self.btn_clear = QPushButton("✕")
        self.btn_clear.setFixedSize(28, 28)
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.setToolTip("Retirer le fichier PDF sélectionné")
        self.btn_clear.setVisible(False)
        self.btn_clear.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #64748b; border: 1px solid #cbd5e1;"
            "border-radius: 14px; font-weight: 800; padding: 0px; }"
            "QPushButton:hover { background-color: #fef2f2; color: #dc2626; border-color: #fca5a5; }"
        )
        self.btn_clear.clicked.connect(self.clear)
        layout.addWidget(self.btn_clear)

    # Méthode set_loaded_csv
    def set_loaded_csv(self, csv_path: Path, count: int) -> None:
        """Enregistre et affiche la liste chargée en vert."""
        self._loaded_info = (csv_path, count)
        self.lbl_main.setText(f"✅ {display_name(csv_path.name)} ({count} {self._loaded_noun} chargé(s))")
        self.lbl_hint.setText("Liste prête (glissez un autre CSV pour remplacer ou cliquez ✕)")
        self.btn_clear.setVisible(True)
        self._set_loaded_style()

    # Méthode clear
    def clear(self) -> None:
        """Réinitialise la zone CSV à l'état vide."""
        self._loaded_info = None
        self.lbl_hint.setText("Séparateurs ; , tabulation ou NOM Prénom (UTF-8 / Latin-1)")
        self.btn_clear.setVisible(False)
        self._restore_state()
        self.cleared.emit()

    # Méthode _restore_state
    def _restore_state(self) -> None:
        """Restaure l'état précédent (vert si liste chargée, sinon repos)."""
        if self._loaded_info is not None:
            csv_path, count = self._loaded_info
            self._set_loaded_style()
            self.lbl_main.setText(f"✅ {display_name(csv_path.name)} ({count} {self._loaded_noun} chargé(s))")
        else:
            self._set_idle_style()
            self.lbl_main.setText(self._idle_text)

    # Méthode dragEnterEvent
    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        """Accepte le survol CSV/TXT (compatible KDE Wayland où l'URL arrive au drop)."""
        if event is None or event.mimeData() is None:
            return
        paths = _extract_dropped_paths(event.mimeData())
        if paths:
            if not any(p.suffix.lower() in {".csv", ".txt"} for p in paths):
                event.ignore()
                return
            if self._loaded_info is None:
                self._set_active_style()
                self.lbl_main.setText("📥 Relâchez pour importer la liste...")
            event.acceptProposedAction()
            return
        if event.mimeData().hasUrls() or event.mimeData().hasFormat("text/uri-list"):
            if self._loaded_info is None:
                self._set_active_style()
                self.lbl_main.setText("📥 Relâchez votre liste CSV/TXT ici...")
            event.acceptProposedAction()
            return
        event.ignore()

    # Méthode dragLeaveEvent
    def dragLeaveEvent(self, event: QDragLeaveEvent | None) -> None:
        """Restaure l'état précédent sans perdre le vert."""
        self._restore_state()
        if event is not None:
            event.accept()

    # Méthode dropEvent
    def dropEvent(self, event: QDropEvent | None) -> None:
        """Émet le chemin du fichier CSV/TXT déposé."""
        self._restore_state()
        if event is None:
            return
        for dropped in _extract_dropped_paths(event.mimeData()):
            if dropped.is_file() and dropped.suffix.lower() in {".csv", ".txt"}:
                self.csv_dropped.emit(dropped)
                event.acceptProposedAction()
                return
        event.ignore()
