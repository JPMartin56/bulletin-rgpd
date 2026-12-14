@echo off
setlocal
echo === Compilation portable Windows de bulletin-rgpd v1.6.1 ===
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
pyinstaller --noconfirm --clean --onefile --windowed --name bulletin-rgpd main.py
echo === Termine : dist\bulletin-rgpd.exe ===
endlocal
