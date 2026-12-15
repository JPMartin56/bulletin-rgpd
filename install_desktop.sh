#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
ICON_DIR="${HOME}/.local/share/icons/hicolor/256x256/apps"
APPS_DIR="${HOME}/.local/share/applications"
ICON_PATH="${ICON_DIR}/bulletin-rgpd.png"
DESKTOP_PATH="${APPS_DIR}/bulletin-rgpd.desktop"

mkdir -p "${ICON_DIR}" "${APPS_DIR}"

# Génération de l'icône PNG 256x256 depuis le moteur graphique ui/icon.py
"${APP_DIR}/.venv/bin/python" - << PYEOF
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtWidgets import QApplication
from ui.icon import build_app_icon

app = QApplication([])
pix = build_app_icon().pixmap(256, 256)
pix.save("${ICON_PATH}", "PNG")
PYEOF

# Création de l'entrée de menu Freedesktop / KDE Plasma
cat << DESKTOP_EOF > "${DESKTOP_PATH}"
[Desktop Entry]
Version=1.0
Type=Application
Name=Bulletin RGPD
GenericName=Anonymisation RGPD des bulletins scolaires
Comment=Caviardage irréversible et audit RGPD des bulletins PDF (sans IA externe)
Exec=${APP_DIR}/.venv/bin/python ${APP_DIR}/main.py
Path=${APP_DIR}
Icon=${ICON_PATH}
Terminal=false
Categories=Office;Education;Utility;
Keywords=RGPD;PDF;Bulletin;Anonymisation;Caviardage;
StartupWMClass=bulletin-rgpd
DESKTOP_EOF

chmod +x "${DESKTOP_PATH}"

# Rafraîchissement immédiat du cache du menu KDE Plasma
update-desktop-database "${APPS_DIR}" 2>/dev/null || true
kbuildsycoca6 2>/dev/null || kbuildsycoca5 2>/dev/null || true

echo "✅ Lanceur KDE Plasma installé : ${DESKTOP_PATH}"
echo "✅ Icône générée : ${ICON_PATH}"
