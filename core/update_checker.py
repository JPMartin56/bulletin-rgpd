"""Vérification asynchrone et non bloquante des nouvelles versions GitHub."""

import json
import re
from urllib.parse import urlparse
import urllib.request
from PyQt6.QtCore import QThread, pyqtSignal

from config import APP_VERSION, RELEASES_URL

def parse_version_tuple(tag: str) -> tuple[int, ...]:
    """Convertit un tag comme 'v3.9.9' en tuple d'entiers (3, 9, 9)."""
    nums = [int(x) for x in re.findall(r"\d+", tag)]
    return tuple(nums) if nums else (0,)

def _build_api_endpoints() -> tuple[str, str]:
    """Construit les endpoints GitHub Releases latest et Tags depuis RELEASES_URL."""
    parsed = urlparse(RELEASES_URL)
    parts = [p for p in parsed.path.split("/") if p]
    if not parsed.netloc or len(parts) < 2:
        return "", ""
    base = f"https://api.{parsed.netloc}/repos/{parts[0]}/{parts[1]}"
    return f"{base}/releases/latest", f"{base}/tags?per_page=5"

class UpdateCheckWorker(QThread):
    """Thread léger vérifiant si une version plus récente existe sur GitHub."""

    update_available = pyqtSignal(str, str)

    def _fetch_json(self, url: str):
        req = urllib.request.Request(url, headers={"User-Agent": "bulletin-rgpd-updater"})
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            return json.loads(resp.read().decode("utf-8", errors="ignore"))

    def run(self) -> None:
        rel_url, tags_url = _build_api_endpoints()
        if not rel_url:
            return
        candidates: list[tuple[str, str]] = []
        try:
            data = self._fetch_json(rel_url)
            tag = str(data.get("tag_name", "")).strip()
            html_u = str(data.get("html_url", RELEASES_URL)).strip() or RELEASES_URL
            if tag:
                candidates.append((tag, html_u))
        except OSError:
            # Réseau indisponible ou délai expiré sur l'API Releases
            candidates.clear()
        try:
            tags_data = self._fetch_json(tags_url)
            if isinstance(tags_data, list):
                for item in tags_data:
                    t_name = str(item.get("name", "")).strip()
                    if t_name:
                        candidates.append((t_name, RELEASES_URL))
        except OSError:
            # Échec silencieux en mode hors-ligne sur l'API Tags
            return

        best_tag, best_url = "", RELEASES_URL
        best_tuple = parse_version_tuple(APP_VERSION)
        for tag, url in candidates:
            tup = parse_version_tuple(tag)
            if tup > best_tuple:
                best_tuple = tup
                best_tag = tag
                best_url = url
        if best_tag:
            self.update_available.emit(best_tag, best_url)
