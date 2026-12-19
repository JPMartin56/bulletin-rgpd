"""Point d'entrée principal de l'application bulletin-rgpd."""

# Imports standards et PyQt6 pour le démarrage de l'application
import sys

from PyQt6.QtWidgets import QApplication

from core.sys_logger import init_system_logger
from ui.icon import build_app_icon
from ui.main_window import MainWindow


def main() -> int:
    """Initialise l'application Qt et affiche la fenêtre principale."""
    # Activation du journal système et faulthandler avant Qt
    init_system_logger()
    # Création de l'instance principale QApplication avec les arguments système
    app = QApplication(sys.argv)
    app.setWindowIcon(build_app_icon())
    # Instanciation et affichage de la fenêtre principale de bulletin-rgpd
    window = MainWindow()
    window.show()
    # Lancement de la boucle événementielle Qt jusqu'à fermeture
    return app.exec()


if __name__ == "__main__":
    # Sortie propre avec le code de retour de l'application Qt
    sys.exit(main())
