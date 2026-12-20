"""Le thème et l'accent choisis survivent à un redémarrage (save puis load)."""

from pathlib import Path

import config
from config import AppSettings


def test_theme_and_accent_roundtrip(tmp_path: Path, monkeypatch) -> None:
    cfg = tmp_path / "config_user.json"
    monkeypatch.setattr(config, "get_config_file_path", lambda: cfg)
    s = AppSettings()
    s.ui_theme = "Mode Sombre (Dark)"
    s.accent_color = "#f59e0b"
    s.save()
    loaded = AppSettings.load()
    assert loaded.ui_theme == "Mode Sombre (Dark)"
    assert loaded.accent_color == "#f59e0b"


def test_missing_theme_keys_use_defaults(tmp_path: Path, monkeypatch) -> None:
    cfg = tmp_path / "config_user.json"
    cfg.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(config, "get_config_file_path", lambda: cfg)
    loaded = AppSettings.load()
    assert loaded.ui_theme == "Pure Daylight (Clair)" and loaded.accent_color == "#e05a2b"
