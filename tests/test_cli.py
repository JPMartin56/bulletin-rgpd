"""Tests du mode ligne de commande."""

import json
from pathlib import Path

import pymupdf
import pytest

from core.cli import run_cli


def _pdf(path: Path, password: str | None = None) -> None:
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 100), "Bulletin de DUPONT Camille - Tres bien")
    if password:
        doc.save(str(path), encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password + "x")
    else:
        doc.save(str(path))
    doc.close()


def _text(path: Path) -> str:
    d = pymupdf.open(str(path))
    t = "".join(p.get_text("text") for p in d)
    d.close()
    return t


def test_cli_basic_and_anonymous_audit(tmp_path: Path, capsys) -> None:
    src = tmp_path / "b.pdf"; _pdf(src)
    (tmp_path / "e.csv").write_text("DUPONT;Camille\n", encoding="utf-8")
    audit = tmp_path / "audit.json"
    rc = run_cli(["--pdf", str(src), "--eleves", str(tmp_path / "e.csv"), "--masquer-prenoms", "--audit-json", str(audit)])
    out = tmp_path / "b_RGPD.pdf"
    assert rc == 0 and out.exists()
    assert "DUPONT" not in _text(out) and "Camille" not in _text(out)
    assert "aucun reste" in capsys.readouterr().out
    data = json.loads(audit.read_text(encoding="utf-8"))
    assert data["eleves_trouves"] == 1 and data["controle_final_ok"] is True
    assert "DUPONT" not in audit.read_text(encoding="utf-8")


def test_cli_errors(tmp_path: Path) -> None:
    assert run_cli(["--pdf", str(tmp_path / "absent.pdf")]) == 1
    src = tmp_path / "s.pdf"; _pdf(src, "pw2026")
    assert run_cli(["--pdf", str(src)]) == 1
    assert run_cli(["--pdf", str(src), "--mot-de-passe", "pw2026"]) == 0
    plain = tmp_path / "p.pdf"; _pdf(plain)
    assert run_cli(["--pdf", str(plain), "--out", str(plain)]) == 1


def test_cli_scan_gives_exit_2(tmp_path: Path) -> None:
    src = tmp_path / "scan.pdf"
    doc = pymupdf.open()
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 32, 32), False)
    pix.set_rect(pix.irect, (10, 10, 10))
    doc.new_page().insert_image(pymupdf.Rect(50, 50, 300, 300), stream=pix.tobytes("png"))
    doc.save(str(src)); doc.close()
    assert run_cli(["--pdf", str(src)]) == 2


def test_cli_version_flag() -> None:
    with pytest.raises(SystemExit) as e:
        run_cli(["--version"])
    assert e.value.code == 0
