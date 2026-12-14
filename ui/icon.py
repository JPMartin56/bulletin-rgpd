"""Génération de l'icône applicative vectorielle pour Wayland, X11 et Windows."""

# Imports PyQt6 pour dessiner l'icône native sans dépendre d'un fichier externe
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap


def build_app_icon() -> QIcon:
    """Construit une icône carrée arrondie orange avec bouclier blanc."""
    # Création d'un canevas transparent haute densité 64x64
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)

    # Initialisation du peintre avec lissage antialiasing
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Dessin du fond carré arrondi orange accentué (#e05a2b)
    painter.setBrush(QColor("#e05a2b"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(2, 2, 60, 60, 14, 14)

    # Dessin des trois barres blanches horizontales style studio
    painter.setBrush(QColor("#ffffff"))
    painter.drawRoundedRect(16, 19, 32, 5, 2, 2)
    painter.drawRoundedRect(16, 29, 26, 5, 2, 2)
    painter.drawRoundedRect(16, 39, 32, 5, 2, 2)

    # Finalisation du rendu et retour de l'objet QIcon
    painter.end()
    return QIcon(pixmap)
