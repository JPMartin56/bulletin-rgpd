"""Tests de l'option check_updates (persistance)."""

from pathlib import Path

import config
from config import AppSettings


def test_check_updates_default_and_roundtrip(tmp_path: Path, monkeypatch) -> None:
    cfg = tmp_path / "config_user.json"
    monkeypatch.setattr(config, "get_config_file_path", lambda: cfg)
    assert AppSettings().check_updates is True
    s = AppSettings()
    s.check_updates = False
    s.save()
    assert AppSettings.load().check_updates is False
    s.check_updates = True
    s.save()
    assert AppSettings.load().check_updates is True
