"""Les boutons flèches du champ « taille de police » restent visibles dans les 5 thèmes."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
from PyQt6.QtWidgets import QApplication, QDialog, QSpinBox, QVBoxLayout

from ui import theme


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.mark.parametrize("name", theme.THEME_NAMES)
def test_spin_buttons_are_drawn(app, name) -> None:
    p = theme.get_palette(name)
    dlg = QDialog()
    dlg.setStyleSheet(theme.dialog_stylesheet(name, "#f59e0b"))
    lay = QVBoxLayout(dlg)
    spin = QSpinBox()
    spin.setRange(11, 22)
    spin.setSuffix(" px")
    lay.addWidget(spin)
    dlg.show()
    app.processEvents()
    img = spin.grab().toImage()
    right = [img.pixelColor(x, y).name() for x in range(img.width() - 26, img.width() - 2) for y in range(2, img.height() - 2)]
    assert p.text in right, "fleche absente"
    assert p.card in right, "boutons non dessines"
    dlg.close()


def test_arrow_png_is_cached_and_valid(app) -> None:
    from PyQt6.QtGui import QImage

    path = theme.arrow_png("#123456", True)
    assert not QImage(path).isNull() and theme.arrow_png("#123456", True) == path
