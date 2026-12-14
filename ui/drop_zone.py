"""Zone visuelle de glisser-déposer avec icône PDF vectorielle pour bulletin-rgpd."""

# Imports standards et PyQt6 pour le dessin vectoriel et le Drag & Drop
from pathlib import Path
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QDragEnterEvent, QDragLeaveEvent, QDropEvent, QFont, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

def build_pdf_badge_pixmap(size: int = 54) -> QPixmap:
    """Dessine une icône document PDF nette et multiplateforme via QPainter."""
    # Canevas transparent haute netteté
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Feuille blanche avec bordure gris ardoise
    margin = int(size * 0.12)
    w = size - 2 * margin
    h = size - 2 * margin
    painter.setBrush(QColor("#ffffff"))
    painter.setPen(QPen(QColor("#cbd5e1"), 2))
    painter.drawRoundedRect(margin, margin, w, h, 7, 7)

    # Coin supérieur droit replié
    fold = int(w * 0.28)
    painter.setBrush(QColor("#f1f5f9"))
    painter.drawRect(margin + w - fold, margin, fold, fold)

    # Bandeau rouge PDF caractéristique au centre-bas
    band_h = int(h * 0.34)
    band_y = margin + h - band_h - int(h * 0.14)
    painter.setBrush(QColor("#dc2626"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(margin + 4, band_y, w - 8, band_h, 4, 4)

    # Texte blanc "PDF" centré dans le bandeau
    painter.setPen(QColor("#ffffff"))
    font = QFont("Sans", max(8, int(size * 0.17)), QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(margin + 4, band_y, w - 8, band_h, Qt.AlignmentFlag.AlignCenter, "PDF")

    painter.end()
    return pixmap

class PdfDropZone(QFrame):
    """Carte interactive de dépôt de fichiers PDF et listes CSV/TXT."""

    # Signal émis lorsqu'un fichier valide (.pdf, .csv, .txt) est déposé
    file_dropped = pyqtSignal(Path)

    def __init__(self, idle_text: str = "Glissez-déposez votre liste de classe (.csv / .txt) ici", loaded_noun: str = "élève(s)", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # Activation du survol et dépôt de fichiers
        self._loaded_pdf: Path | None = None
        self.setAcceptDrops(True)
        self.setObjectName("PdfDropZone")
        self._set_idle_style()
        self._build_ui()

    def _set_idle_style(self) -> None:
        """Applique le style repos (bordure pointillée douce)."""
        # Style clair harmonisé avec le thème Pure Daylight
        self.setStyleSheet(
            "QFrame#PdfDropZone { background-color: #f8fafc; border: 2px dashed #cbd5e1;"
            "border-radius: 10px; }"
            "QFrame#PdfDropZone:hover { background-color: #fff7ed; border-color: #fdba74; }"
        )

    def _set_active_style(self) -> None:
        """Applique le style actif lors du survol d'un fichier glissé."""
        # Mise en évidence Terracotta lors du glisser-déposer
        self.setStyleSheet(
            "QFrame#PdfDropZone { background-color: #fff7ed; border: 2px dashed #e05a2b;"
            "border-radius: 10px; }"
        )

    def _build_ui(self) -> None:
        """Construit le contenu interne de la zone de dépôt avec icône PDF."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(14)

        # Icône PDF vectorielle à gauche
        self.icon_label = QLabel()
        self.icon_label.setPixmap(build_pdf_badge_pixmap(54))
        self.icon_label.setFixedSize(54, 54)
        self.icon_label.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.icon_label)

        # Textes explicatifs dynamiques
        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        self.lbl_main = QLabel("Glissez-déposez votre fichier PDF de bulletins ici")
        self.lbl_main.setStyleSheet(
            "font-weight: 700; color: #0f172a; background: transparent; border: none;"
        )

        self.lbl_hint = QLabel(
            "Accepte également une liste officielle de classe (.csv ou .txt) par glisser-déposer"
        )
        self.lbl_hint.setStyleSheet(
            "font-size: 12px; color: #64748b; background: transparent; border: none;"
        )

        text_col.addWidget(self.lbl_main)
        text_col.addWidget(self.lbl_hint)
        layout.addLayout(text_col, stretch=1)

    def _set_loaded_style(self) -> None:
        """Applique le style vert de confirmation lorsqu'un PDF est chargé."""
        self.setStyleSheet(
            "QFrame#PdfDropZone { background-color: #f0fdf4; border: 2px solid #86efac; border-radius: 10px; }"
        )

    def set_loaded_pdf(self, pdf_path: Path) -> None:
        """Met à jour l'affichage visuel lorsqu'un PDF est chargé."""
        self._loaded_pdf = pdf_path
        self.lbl_main.setText(f"📄 PDF chargé : {pdf_path.name}")
        self.lbl_hint.setText(f"Dossier : {pdf_path.parent}")
        self._set_loaded_style()

    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        """Allume la zone si le fichier survolé est un PDF, CSV ou TXT."""
        # Vérification des extensions autorisées
        if event is not None and event.mimeData() is not None and event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if Path(url.toLocalFile()).suffix.lower() in {".pdf", ".csv", ".txt"}:
                    self._set_active_style()
                    self.lbl_main.setText("📥 Relâchez pour charger le fichier...")
                    event.acceptProposedAction()
                    return
        if event is not None:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent | None) -> None:
        """Restaure l'état visuel approprié (vert si PDF chargé, sinon repos)."""
        if self._loaded_pdf is not None:
            self._set_loaded_style()
            self.lbl_main.setText(f"📄 PDF chargé : {self._loaded_pdf.name}")
        else:
            self._set_idle_style()
            self.lbl_main.setText("Glissez-déposez votre fichier PDF de bulletins ici")
        if event is not None:
            event.accept()

    def dropEvent(self, event: QDropEvent | None) -> None:
        """Émet le chemin de chaque fichier valide déposé."""
        if self._loaded_pdf is not None:
            self._set_loaded_style()
        else:
            self._set_idle_style()
        if event is None or event.mimeData() is None or not event.mimeData().hasUrls():
            return
        for url in event.mimeData().urls():
            dropped = Path(url.toLocalFile())
            if dropped.is_file() and dropped.suffix.lower() in {".pdf", ".csv", ".txt"}:
                self.file_dropped.emit(dropped)
        event.acceptProposedAction()

def build_csv_badge_pixmap(size: int = 44) -> QPixmap:
    """Dessine une icône document CSV/Tableur nette et multiplateforme via QPainter."""
    # Canevas transparent haute netteté
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Feuille blanche avec bordure gris ardoise
    margin = int(size * 0.12)
    w = size - 2 * margin
    h = size - 2 * margin
    painter.setBrush(QColor("#ffffff"))
    painter.setPen(QPen(QColor("#cbd5e1"), 2))
    painter.drawRoundedRect(margin, margin, w, h, 6, 6)

    # Bandeau vert émeraude CSV au centre-bas
    band_h = int(h * 0.36)
    band_y = margin + h - band_h - int(h * 0.14)
    painter.setBrush(QColor("#16a34a"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(margin + 3, band_y, w - 6, band_h, 4, 4)

    # Texte blanc "CSV" centré dans le bandeau
    painter.setPen(QColor("#ffffff"))
    font = QFont("Sans", max(7, int(size * 0.18)), QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(margin + 3, band_y, w - 6, band_h, Qt.AlignmentFlag.AlignCenter, "CSV")

    painter.end()
    return pixmap

class CsvDropZone(QFrame):
    """Zone compacte de glisser-déposer dédiée aux listes de classe (.csv / .txt)."""

    # Signal émis lorsqu'un fichier CSV ou TXT valide est déposé
    csv_dropped = pyqtSignal(Path)

    def __init__(self, idle_text: str = "Glissez-déposez votre liste de classe (.csv / .txt) ici", loaded_noun: str = "élève(s)", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._idle_text = idle_text
        self._loaded_noun = loaded_noun
        self.setAcceptDrops(True)
        self.setObjectName("CsvDropZone")
        self._set_idle_style()
        self._build_ui()

    def _set_idle_style(self) -> None:
        """Applique le style repos (bordure pointillée douce)."""
        self.setStyleSheet(
            "QFrame#CsvDropZone { background-color: #f8fafc; border: 2px dashed #cbd5e1;"
            "border-radius: 9px; }"
            "QFrame#CsvDropZone:hover { background-color: #fff7ed; border-color: #fdba74; }"
        )

    def _set_active_style(self) -> None:
        """Applique le style actif lors du survol d'un fichier CSV/TXT."""
        self.setStyleSheet(
            "QFrame#CsvDropZone { background-color: #fff7ed; border: 2px dashed #e05a2b;"
            "border-radius: 9px; }"
        )

    def _build_ui(self) -> None:
        """Construit le contenu compact de la zone de dépôt CSV."""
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

    def set_loaded_csv(self, csv_path: Path, count: int) -> None:
        """Affiche la confirmation visuelle du fichier CSV chargé et l'effectif."""
        self.lbl_main.setText(f"✅ {csv_path.name} ({count} {self._loaded_noun} chargé(s))")
        self.lbl_hint.setText("Liste prête pour le contrôle des manquants")
        self.setStyleSheet(
            "QFrame#CsvDropZone { background-color: #f0fdf4; border: 2px solid #86efac;"
            "border-radius: 9px; }"
        )

    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        """Allume la zone si le fichier survolé est un CSV ou TXT."""
        if event is not None and event.mimeData() is not None and event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if Path(url.toLocalFile()).suffix.lower() in {".csv", ".txt"}:
                    self._set_active_style()
                    self.lbl_main.setText("📥 Relâchez pour importer la liste de classe...")
                    event.acceptProposedAction()
                    return
        if event is not None:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent | None) -> None:
        """Restaure le style repos lorsque le curseur quitte la zone."""
        self._set_idle_style()
        if not self.lbl_main.text().startswith("✅"):
            self.lbl_main.setText(self._idle_text)
        if event is not None:
            event.accept()

    def dropEvent(self, event: QDropEvent | None) -> None:
        """Émet le chemin du fichier CSV/TXT déposé."""
        self._set_idle_style()
        if event is None or event.mimeData() is None or not event.mimeData().hasUrls():
            return
        for url in event.mimeData().urls():
            dropped = Path(url.toLocalFile())
            if dropped.is_file() and dropped.suffix.lower() in {".csv", ".txt"}:
                self.csv_dropped.emit(dropped)
        event.acceptProposedAction()
