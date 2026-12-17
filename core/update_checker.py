"""Vérification asynchrone et non bloquante des nouvelles Releases GitHub."""

import json
import re
from urllib.parse import urlparse
import urllib.request
from PyQt6.QtCore import QThread, pyqtSignal

from config import APP_VERSION, RELEASES_URL

def parse_version_tuple(tag: str) -> tuple[int, ...]:
    """Convertit un tag comme 'v3.9.8' en tuple d'entiers (3, 9, 8)."""
    nums = [int(x) for x in re.findall(r"\d+", tag)]
    return tuple(nums) if nums else (0,)

def _build_latest_api_url() -> str:
    """Construit proprement l'URL API GitHub Releases latest à partir de RELEASES_URL."""
    parsed = urlparse(RELEASES_URL)
    parts = [p for p in parsed.path.split("/") if p]
    if not parsed.netloc or len(parts) < 2:
        return ""
    owner, repo = parts[0], parts[1]
    return f"https://api.{parsed.netloc}/repos/{owner}/{repo}/releases/latest"

class UpdateCheckWorker(QThread):
    """Thread léger vérifiant si une version plus récente existe sur GitHub."""

    update_available = pyqtSignal(str, str)

    def run(self) -> None:
        api_url = _build_latest_api_url()
        if not api_url:
            return
        try:
            req = urllib.request.Request(api_url, headers={"User-Agent": "bulletin-rgpd-updater"})
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            latest_tag = str(data.get("tag_name", "")).strip()
            html_url = str(data.get("html_url", RELEASES_URL)).strip() or RELEASES_URL
            if latest_tag and parse_version_tuple(latest_tag) > parse_version_tuple(APP_VERSION):
                self.update_available.emit(latest_tag, html_url)
        except Exception:
            return
