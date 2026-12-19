"""Point d'entrée principal de l'application bulletin-rgpd (interface graphique ou ligne de commande)."""

import sys

# Arguments qui basculent en mode ligne de commande (sans charger PyQt6)
CLI_FLAGS = {"--pdf", "--help", "-h", "--version"}


def main() -> int:
    """Lance la ligne de commande si demandé, sinon initialise l'application Qt."""
    if CLI_FLAGS & set(sys.argv[1:]):
        from core.cli import run_cli

        return run_cli(sys.argv[1:])

    from PyQt6.QtWidgets import QApplication

    from core.sys_logger import init_system_logger
    from ui.icon import build_app_icon
    from ui.main_window import MainWindow

    # Activation du journal système et faulthandler avant Qt
    init_system_logger()
    app = QApplication(sys.argv)
    app.setWindowIcon(build_app_icon())
    window = MainWindow()
    window.show()
    # Lancement de la boucle événementielle Qt jusqu'à fermeture
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
