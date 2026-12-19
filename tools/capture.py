"""Captures hors écran du parcours complet (Étapes 1 à 4) avec un PDF 100 % fictif.

Aucune donnée réelle : le PDF, les listes et les noms sont inventés, et le HOME est isolé
dans un dossier temporaire (vos réglages et vos listes ne sont ni lus ni modifiés).

Usage : QT_QPA_PLATFORM=offscreen .venv/bin/python tools/capture.py [dossier_sortie]
"""
import os
import sys
import tempfile

TMP = tempfile.mkdtemp(prefix="rgpd_capture_")
os.environ["HOME"] = TMP  # isole config_user.json et le journal
sys.path.insert(0, os.getcwd())

import pymupdf
from PyQt6.QtWidgets import QApplication

app = QApplication(sys.argv)
from ui import main_window

# Aucune vérification réseau pendant une capture
main_window.MainWindow._start_update_check = lambda self, from_hover=False: None

STUDENTS = [("TESTEUR", "Alice", "123456789AB", "12/03/2012"),
            ("EXEMPLE", "Bob", "987654321CD", "05/11/2011"),
            ("MODELE", "Chloé", "111222333EF", "28/07/2012")]
PROFS = ["LEMAITRE Paul", "DEMO Karine", "FICTIVE Marie"]


def make_fake_pdf(path: str) -> None:
    doc = pymupdf.open()
    for n, p, ine, dn in STUDENTS:
        pg = doc.new_page()
        y = 60
        for s in ["Lycée Fictif Jean Dupré - 1 rue de l'Exemple - 00000 VILLETEST",
                  "Tel : 01 23 45 67 89 - contact@lycee-fictif.example",
                  "Bulletin du 1er trimestre - Classe de 2TNE",
                  f"Élève : {n} {p}", f"INE : {ine}   Né le {dn}",
                  "Adresse des parents : 12 avenue des Tests, 00000 VILLETEST",
                  "Parents : Mme PARENTFICTIF Sophie - 06 12 34 56 78",
                  f"Professeur principal : {PROFS[0]}",
                  "Mathématiques : 14,5/20 - Bon trimestre, travail régulier.",
                  f"Français ({PROFS[1]}) : 12/20 - Résultats satisfaisants.",
                  f"Histoire-Géographie ({PROFS[2]}) : 15/20 - Très bon investissement.",
                  "Appréciation générale : Ensemble sérieux, à poursuivre."]:
            pg.insert_text((50, y), s, fontsize=11)
            y += 24
    doc.save(path)
    doc.close()


out = sys.argv[1] if len(sys.argv) > 1 else "captures"
os.makedirs(out, exist_ok=True)
src = os.path.join(TMP, "Bulletins_FICTIFS.pdf")
make_fake_pdf(src)

w = main_window.MainWindow()
w.resize(1120, 960)
w.show()
w.input_edit.setText(src)
w.output_edit.setText(os.path.join(TMP, "Bulletins_FICTIFS_RGPD.pdf"))
w.roster_edit.setPlainText("\n".join(f"{n} {p}" for n, p, _, _ in STUDENTS))
w.teachers_edit.setPlainText("\n".join(PROFS))
w.school_lines_edit.setPlainText("Lycée Fictif Jean Dupré\n1 rue de l'Exemple\n00000 VILLETEST")
w.chk_generic.setChecked(True)
w.chk_keep_first.setChecked(False)
app.processEvents()

w.steps_tabs.setCurrentIndex(0); app.processEvents(); w.grab().save(f"{out}/etape1.png")
w.steps_tabs.setCurrentIndex(1); app.processEvents(); w.grab().save(f"{out}/etape2.png")
w._run_anonymization()
app.processEvents()
w.steps_tabs.setCurrentIndex(2); app.processEvents(); w.grab().save(f"{out}/etape3.png")
w.steps_tabs.setCurrentIndex(3); app.processEvents(); w.grab().save(f"{out}/etape4.png")
print("ok : etape1..4 dans", out, flush=True)
os._exit(0)  # évite l'arrêt brutal des threads Qt à la fermeture
