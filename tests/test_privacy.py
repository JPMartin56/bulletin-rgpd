"""Tests du mode discret (module sans Qt) et de sa persistance."""

from pathlib import Path

import config
from config import AppSettings
from core import privacy


def test_off_by_default_is_transparent() -> None:
    privacy.set_discreet(False)
    assert privacy.display_name("Bulletin X.pdf") == "Bulletin X.pdf"
    assert privacy.hide_names(["A B"]) == ["A B"]
    assert privacy.hide_detail("Page 2 · NOM Prénom : DUPONT X") == "Page 2 · NOM Prénom : DUPONT X"


def test_discreet_masks_names_and_keeps_technical_suffixes() -> None:
    try:
        privacy.set_discreet(True)
        assert privacy.display_name("Bulletin de 3A - DUPONT Camille.pdf") == "••••••.pdf"
        assert privacy.display_name("Bulletin de DUPONT Camille_RGPD.pdf") == "••••••_RGPD.pdf"
        assert privacy.display_name("DUPONT_RGPD_page_3.pdf") == "••••••_RGPD_page_3.pdf"
        assert privacy.display_name("eleves.csv") == "••••••.csv"
        assert privacy.display_path(Path("/home/x/Dupont Camille/b.pdf")) == "••••••.pdf"
        assert privacy.hide_names(["A B", "C D"]) == ["Élève n°1", "Élève n°2"]
        assert privacy.hide_detail("Page 2 · NOM Prénom : DUPONT Camille") == "Page 2 · NOM Prénom"
        assert privacy.hide_detail("Page 3 (DUPONT Camille)") == "Page 3"
    finally:
        privacy.set_discreet(False)


def test_discreet_setting_roundtrip(tmp_path: Path, monkeypatch) -> None:
    cfg = tmp_path / "config_user.json"
    monkeypatch.setattr(config, "get_config_file_path", lambda: cfg)
    assert AppSettings().discreet_mode is False
    s = AppSettings()
    s.discreet_mode = True
    s.save()
    assert AppSettings.load().discreet_mode is True
