"""Point d'entrée principal de l'application bulletin-rgpd."""

import sys

from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> int:
    """Initialise l'application Qt et affiche la fenêtre principale."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
