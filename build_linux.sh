#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

# Lecture dynamique de la version depuis config.py
APP_VER=$(python3 -c "import config; print(config.APP_VERSION)")
APP_NAME="bulletin-rgpd-${APP_VER}"

echo "============================================================"
echo " Compilation Linux autonome : ${APP_NAME}"
echo "============================================================"

# Création / activation de l'environnement virtuel de build
if [ ! -d ".venv_build" ]; then
    python3 -m venv .venv_build
fi
source .venv_build/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller

# Nettoyage des artefacts précédents
rm -rf build dist "${APP_NAME}.spec"

# Compilation PyInstaller en binaire autonome (--onefile --windowed)
pyinstaller \
    --noconfirm \
    --clean \
    --onefile \
    --windowed \
    --name "${APP_NAME}" \
    main.py

chmod +x "dist/${APP_NAME}"

echo "============================================================"
echo " Succes ! Binaire genere : dist/${APP_NAME}"
echo "============================================================"
