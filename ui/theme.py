"""Thèmes de l'application : palettes, feuilles de style et application en direct.

Source unique des couleurs. Le thème et l'accent se choisissent dans Préférences ; le texte des
boutons principaux s'adapte à l'accent (blanc ou foncé) pour rester lisible, quel que soit le choix.
"""

from dataclasses import dataclass
import re

import tempfile
from pathlib import Path

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPalette, QPolygonF
from PyQt6.QtWidgets import QApplication, QToolTip


@dataclass(frozen=True)
class Palette:
    """Couleurs d'un thème."""

    bg: str
    card: str
    text: str
    muted: str
    border: str
    field: str
    hover: str
    dark: bool = False


PALETTES: dict[str, Palette] = {
    "Pure Daylight (Clair)": Palette("#f1f5f9", "#ffffff", "#0f172a", "#64748b", "#cbd5e1", "#f8fafc", "#fff7ed"),
    "Ardoise Douce (Soft Slate)": Palette("#e2e8f0", "#f8fafc", "#0f172a", "#475569", "#cbd5e1", "#ffffff", "#f1f5f9"),
    "Papier Chaud (Sépia)": Palette("#f5efe3", "#fffaf0", "#3b2f23", "#7a6a58", "#d9ccb4", "#fffdf7", "#f3e6cc"),
    "Contraste Élevé": Palette("#ffffff", "#ffffff", "#000000", "#1f2937", "#111827", "#ffffff", "#f3f4f6"),
    "Mode Sombre (Dark)": Palette("#0f172a", "#1e293b", "#f8fafc", "#94a3b8", "#334155", "#0f172a", "#334155", True),
}
THEME_NAMES = list(PALETTES)
DEFAULT_THEME = THEME_NAMES[0]
DEFAULT_ACCENT = "#e05a2b"


def get_palette(theme: str) -> Palette:
    """Palette du thème, ou du thème clair si le nom est inconnu."""
    return PALETTES.get(theme, PALETTES[DEFAULT_THEME])


_current = {"theme": DEFAULT_THEME, "accent": DEFAULT_ACCENT}


def current_palette() -> Palette:
    """Palette du thème actuellement appliqué (pour les widgets qui dessinent eux-mêmes)."""
    return get_palette(_current["theme"])


def _accent(accent: str) -> str:
    return accent if re.fullmatch(r"#[0-9a-fA-F]{6}", accent or "") else DEFAULT_ACCENT


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def luminance(h: str) -> float:
    """Luminance relative WCAG."""
    def chan(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(v) for v in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """Rapport de contraste WCAG entre deux couleurs (1 à 21)."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def mix(a: str, b: str, t: float) -> str:
    """Mélange a vers b (t de 0 à 1)."""
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def on_accent(accent: str) -> str:
    """Couleur de texte lisible sur l'accent : blanc, sauf accent trop clair (ambre, émeraude)."""
    accent = _accent(accent)
    return "#ffffff" if contrast(accent, "#ffffff") >= 3.0 else "#0f172a"


def accent_hover(accent: str) -> str:
    """Accent légèrement assombri pour le survol."""
    return mix(_accent(accent), "#000000", 0.18)


def accent_text(accent: str, bg: str) -> str:
    """Accent utilisable comme couleur de TEXTE sur le fond bg : assombri (ou éclairci en thème sombre) jusqu'à 3:1."""
    base = _accent(accent)
    target = "#ffffff" if luminance(bg) < 0.4 else "#000000"
    cand = base
    for i in range(11):
        cand = mix(base, target, i / 10)
        if contrast(cand, bg) >= 3.0:
            break
    return cand


def tab_colors(theme: str, accent: str, selected: bool, ok: bool) -> tuple[str, str, str]:
    """(fond, bordure, texte) d'un onglet d'étape ; le texte reste lisible sur tout accent et tout thème."""
    p, accent = get_palette(theme), _accent(accent)
    if selected:
        if ok:
            return "#16a34a", "#15803d", "#ffffff"
        return accent, mix(accent, "#000000", 0.15), on_accent(accent)
    if ok:
        return mix(p.card, "#16a34a", 0.2), mix(p.card, "#16a34a", 0.45), ("#86efac" if p.dark else "#15803d")
    return mix(p.bg, p.border, 0.5), p.border, p.muted


KINDS = {"success": "#16a34a", "info": "#2563eb", "warning": "#c2410c", "danger": "#dc2626"}


def readable(color: str, bg: str, minimum: float = 4.5) -> str:
    """Teinte de `color` ajustée (assombrie ou éclaircie selon le fond) pour atteindre le contraste demandé."""
    target = "#ffffff" if luminance(bg) < 0.4 else "#000000"
    for i in range(21):
        cand = mix(color, target, i / 20)
        if contrast(cand, bg) >= minimum:
            return cand
    return target


def tone(p: Palette, color: str) -> tuple[str, str, str]:
    """(fond, bordure, texte) d'une pastille teintée par `color`, adaptée au thème (claire ou sombre)."""
    bg = mix(p.card, color, 0.22 if p.dark else 0.12)
    return bg, mix(p.card, color, 0.5), readable(color, bg)


def repolish(widget) -> None:
    """Force Qt à réévaluer la feuille de style d'un widget (après changement de nom ou de propriété)."""
    st = widget.style()
    st.unpolish(widget)
    st.polish(widget)
    widget.update()


def set_state(widget, state: str) -> None:
    """Fixe la propriété dynamique `state` utilisée par les sélecteurs [state="..."]."""
    widget.setProperty("state", state)
    repolish(widget)


def widget_rules(p: Palette, accent: str) -> str:
    """Règles par nom d'objet : pastilles, zones de dépôt, bilan, tuiles, étape 4. Suivent le thème en direct."""
    tones = {k: tone(p, c) for k, c in KINDS.items()}
    tones["accent"] = tone(p, accent)
    r: list[str] = []
    for name, kind in (("Accent", "accent"), ("Info", "info"), ("Success", "success"), ("Danger", "danger"), ("Warning", "warning")):
        bg, bd, _ = tones[kind]
        r.append(f"QLabel#Badge{name} {{ background-color: {bg}; border: 1px solid {bd}; }}")
    bg, bd, fg = tones["accent"]
    r.append(f"QLabel#ZoneCount {{ background-color: {bg}; color: {fg}; border: 1px solid {bd}; }}")
    wfg = readable(KINDS["warning"], p.card)
    ofg = readable(KINDS["success"], p.card)
    r += [
        f"QTabBar QToolButton {{ background-color: {p.card}; color: {p.text}; border: 1px solid {p.border}; border-radius: 6px; }}",
        f"QTabBar QToolButton:hover {{ background-color: {accent}; border-color: {accent}; color: {on_accent(accent)}; }}",
        f"QLabel#Muted {{ color: {p.muted}; }}",
        f"QLabel#SecWarn {{ color: {wfg}; }}",
        f"QLabel#SecOk {{ color: {ofg}; }}",
        f"QLabel#FeedbackOk {{ color: {ofg}; }}",
        f"QScrollArea#PreviewScroll {{ background-color: {p.border}; border: 1px solid {p.muted}; border-radius: 8px; }}",
    ]
    ok = KINDS["success"]
    sbg, sbd, _ = tones["success"]
    for zone, rad in (("PdfDropZone", 10), ("CsvDropZone", 9)):
        r.append(f"QFrame#{zone} {{ background-color: {p.field}; border: 2px dashed {p.border}; border-radius: {rad}px; }}")
        r.append(f'QFrame#{zone}[state="idle"]:hover {{ background-color: {sbg}; border-color: {ok}; }}')
        r.append(f'QFrame#{zone}[state="active"] {{ background-color: {sbg}; border: 2px dashed {ok}; }}')
        r.append(f'QFrame#{zone}[state="loaded"] {{ background-color: {sbg}; border: 2px solid {sbd}; }}')
    dbg, dbd, dfg = tones["danger"]
    r.append(
        f"QPushButton#ClearBtn {{ background-color: {p.card}; color: {p.muted}; border: 1px solid {p.border};"
        f" border-radius: 13px; font-weight: 800; padding: 0px; }}"
        f"QPushButton#ClearBtn:hover {{ background-color: {dbg}; color: {dfg}; border-color: {dbd}; }}"
    )
    ibg, ibd, ifg = tones["info"]
    r += [
        f"QDialog#AuditDialog {{ background-color: {p.bg}; color: {p.text}; }}",
        f"QFrame#AuditCard {{ background-color: {p.card}; border: 1px solid {p.border}; border-radius: 12px; }}",
        f"QTextBrowser#AuditView {{ background-color: {p.field}; color: {p.text}; border: 1px solid {p.border};"
        f" border-radius: 8px; padding: 10px; font-size: 13px; }}",
        f"QLabel#AuditTitleRun {{ color: {wfg}; }}",
        f"QLabel#AuditTitleDone {{ color: {ofg}; }}",
        f"QLabel#AuditSub {{ color: {p.muted}; }}",
        f"QPushButton#InfoBtn {{ background-color: {ibg}; color: {ifg}; border: 1px solid {ibd};"
        f" border-radius: 8px; padding: 8px 16px; font-weight: 700; }}",
        f"QProgressBar#AuditBar {{ background-color: {p.card}; border: 2px solid {tones['accent'][1]}; border-radius: 8px;"
        f" text-align: center; font-weight: 800; color: {p.text}; }}",
        f"QProgressBar#AuditBar::chunk {{ background-color: {accent}; border-radius: 6px; }}",
        f'QProgressBar#AuditBar[done="yes"] {{ border: 2px solid {sbd}; }}',
        f'QProgressBar#AuditBar[done="yes"]::chunk {{ background-color: {ok}; }}',
        f"QLabel#StepWait {{ color: {p.muted}; font-weight: 600; padding: 2px 8px; border: none; background: transparent; }}",
        f"QLabel#StepRun {{ color: {tones['warning'][2]}; font-weight: 800; background-color: {tones['warning'][0]};"
        f" padding: 3px 8px; border-radius: 6px; border: none; }}",
        f"QLabel#StepDone {{ color: {tones['success'][2]}; font-weight: 700; background: transparent; padding: 3px 8px; border: none; }}",
        f"QLabel#StepDetailWait {{ color: {p.muted}; border: none; }}",
        f"QLabel#StepDetailRun {{ color: {tones['warning'][2]}; border: none; }}",
        f"QLabel#StepDetailDone {{ color: {tones['success'][2]}; font-weight: 600; border: none; }}",
        f"QLabel#TileSub {{ color: {p.muted}; }}",
    ]
    for name, (tbg, tbd, tfg) in (
        ("Neutral", (p.card, p.border, p.text)), ("Warning", tones["warning"]),
        ("Info", tones["info"]), ("Success", tones["success"]),
    ):
        r.append(f"QFrame#Tile{name} {{ background-color: {tbg}; border: 1px solid {tbd}; border-radius: 10px; }}")
        r.append(f"QLabel#TileVal{name} {{ color: {tfg}; }}")
    return "".join(r)


def _buttons(p: Palette, accent: str, scope: str) -> str:
    on, hov = on_accent(accent), accent_hover(accent)
    return (
        f"{scope} QPushButton {{ background-color: {p.card}; color: {p.text}; border: 1px solid {p.border};"
        f" border-radius: 8px; padding: 7px 18px; font-weight: 600; min-width: 64px; }}"
        f"{scope} QPushButton:hover {{ background-color: {p.hover}; border-color: {accent}; }}"
        f"{scope} QPushButton:default {{ background-color: {accent}; color: {on}; border: none; font-weight: 800; }}"
        f"{scope} QPushButton:default:hover {{ background-color: {hov}; }}"
        f"{scope} QPushButton:disabled {{ color: {p.muted}; }}"
    )


def _fields_base(p: Palette, accent: str, scope: str) -> str:
    on = on_accent(accent)
    return (
        f"{scope} QLineEdit, {scope} QPlainTextEdit, {scope} QTextEdit, {scope} QComboBox, {scope} QSpinBox"
        f" {{ background-color: {p.field}; color: {p.text}; border: 1px solid {p.border}; border-radius: 8px;"
        f" padding: 6px 8px; selection-background-color: {accent}; selection-color: {on}; }}"
        f"{scope} QLineEdit:focus, {scope} QPlainTextEdit:focus, {scope} QComboBox:focus, {scope} QSpinBox:focus"
        f" {{ border: 1.5px solid {accent}; }}"
        f"{scope} QComboBox QAbstractItemView {{ background-color: {p.card}; color: {p.text};"
        f" selection-background-color: {accent}; selection-color: {on}; border: 1px solid {p.border}; }}"
    )


def arrow_png(color: str, up: bool) -> str:
    """Petite flèche pleine (PNG) de la couleur demandée ; générée une fois dans le dossier temporaire."""
    d = Path(tempfile.gettempdir()) / "bulletin-rgpd-theme"
    d.mkdir(exist_ok=True)
    f = d / f"arrow_{'up' if up else 'down'}_{color.lstrip('#')}.png"
    if not f.exists():
        img = QImage(20, 20, QImage.Format.Format_ARGB32)
        img.fill(Qt.GlobalColor.transparent)
        qp = QPainter(img)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        qp.setPen(Qt.PenStyle.NoPen)
        qp.setBrush(QColor(color))
        pts = [(4, 13), (16, 13), (10, 6)] if up else [(4, 7), (16, 7), (10, 14)]
        qp.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))
        qp.end()
        img.save(str(f))
    return f.as_posix()


def _spin(p: Palette, accent: str, scope: str) -> str:
    """Boutons ▲▼ des champs numériques : Qt les masque dès qu'on style le cadre, on les redessine."""
    s = f"{scope} QSpinBox"
    up, down = arrow_png(p.text, True), arrow_png(p.text, False)
    base = f"subcontrol-origin: border; width: 24px; background-color: {p.card}; border-left: 1px solid {p.border};"
    return (
        f"{s} {{ padding-right: 28px; }}"
        f"{s}::up-button {{ {base} subcontrol-position: top right; border-top-right-radius: 7px; border-bottom: 1px solid {p.border}; }}"
        f"{s}::down-button {{ {base} subcontrol-position: bottom right; border-bottom-right-radius: 7px; }}"
        f"{s}::up-button:hover, {s}::down-button:hover {{ background-color: {accent}; }}"
        f"{s}::up-arrow {{ image: url({up}); width: 12px; height: 12px; }}"
        f"{s}::down-arrow {{ image: url({down}); width: 12px; height: 12px; }}"
    )


def _fields(p: Palette, accent: str, scope: str) -> str:
    return _fields_base(p, accent, scope) + _spin(p, accent, scope)


def _scrollbars(p: Palette) -> str:
    return (
        f"QScrollBar:vertical {{ background: {p.bg}; width: 10px; border-radius: 5px; margin: 2px; }}"
        f"QScrollBar::handle:vertical {{ background: {p.border}; min-height: 24px; border-radius: 5px; }}"
        f"QScrollBar::handle:vertical:hover {{ background: {p.muted}; }}"
        "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
        f"QScrollBar:horizontal {{ background: {p.bg}; height: 10px; border-radius: 5px; margin: 2px; }}"
        f"QScrollBar::handle:horizontal {{ background: {p.border}; min-width: 24px; border-radius: 5px; }}"
        f"QScrollBar::handle:horizontal:hover {{ background: {p.muted}; }}"
        "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }"
    )


def build_app_stylesheet(theme: str, accent: str, size: int = 14) -> str:
    """Feuille de style globale : infobulles, menus et boîtes système (messages, saisie, fichiers)."""
    p, accent = get_palette(theme), _accent(accent)
    kinds = ("QMessageBox", "QInputDialog", "QFileDialog")
    out = [
        f"QToolTip {{ background-color: {p.card}; color: {p.text}; border: 2px solid {accent};"
        f" border-radius: 10px; padding: 10px 14px; font-size: {size}px; }}",
        f"QMenu {{ background-color: {p.card}; color: {p.text}; border: 1px solid {p.border}; padding: 4px; }}"
        f"QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}"
        f"QMenu::item:selected {{ background-color: {accent}; color: {on_accent(accent)}; }}",
        ", ".join(kinds) + f" {{ background-color: {p.bg}; color: {p.text}; }}",
    ]
    for k in kinds:
        out.append(f"{k} QLabel {{ color: {p.text}; background: transparent; }}")
        out.append(_buttons(p, accent, k))
        out.append(_fields(p, accent, k))
    out.append(f"QFileDialog QListView, QFileDialog QTreeView {{ background-color: {p.card}; color: {p.text}; }}")
    out.append(dialog_rules(p, accent))
    return "".join(out)


def dialog_stylesheet(theme: str, accent: str) -> str:
    """Feuille de style du dialogue Préférences (fond, onglets, champs, boutons)."""
    p, accent = get_palette(theme), _accent(accent)
    return (
        f"QDialog {{ background-color: {p.bg}; color: {p.text}; font-size: 14px; }}"
        f"QLabel {{ color: {p.text}; background: transparent; }}"
        f"QCheckBox {{ color: {p.text}; }}"
        f"QTabWidget::pane {{ background-color: {p.card}; border: 1px solid {p.border}; border-radius: 10px; }}"
        f"QTabBar::tab {{ background-color: {p.field}; color: {p.muted}; padding: 10px 20px;"
        f" border: 1px solid {p.border}; border-bottom: none; border-top-left-radius: 8px;"
        f" border-top-right-radius: 8px; margin-right: 6px; font-size: 14px; font-weight: 700; }}"
        f"QTabBar::tab:selected {{ background-color: {p.card}; color: {accent_text(accent, p.card)}; border-bottom: 3px solid {accent}; }}"
        + _fields(p, accent, "QDialog") + _buttons(p, accent, "QDialog")
    )


def main_window_stylesheet(theme: str, accent: str, size: int, check_url: str) -> str:
    """Feuille de style de la fenêtre principale."""
    p, accent = get_palette(theme), _accent(accent)
    on, hov = on_accent(accent), accent_hover(accent)
    return (
        f"QMainWindow, QWidget#CentralRoot {{ background-color: {p.bg}; color: {p.text}; font-size: {size}px; }}"
        f"QLabel, QCheckBox, QLineEdit, QPlainTextEdit {{ font-size: {size}px; color: {p.text}; }}"
        f"QFrame#WhiteCard, QFrame#SectionCard {{ background-color: {p.card}; border: 1px solid {p.border}; border-radius: 12px; }}"
        f"QFrame#VerCapsule {{ background-color: {p.card}; border: 1px solid {p.border}; border-radius: 10px; }}"
        "QFrame#VerCapsuleUpdate { background-color: #f3e8ff; border: 2px solid #7c3aed; border-radius: 10px; }"
        "QFrame#VerCapsuleUpdate:hover { background-color: #e9d5ff; }"
        f"QLineEdit, QPlainTextEdit {{ background-color: {p.field}; color: {p.text}; "
        f"border: 1px solid {p.border}; border-radius: 7px; padding: 5px 8px; }}"
        f"QLineEdit:focus, QPlainTextEdit:focus {{ background-color: {p.card}; border: 1px solid {accent}; }}"
        "QCheckBox { spacing: 8px; background: transparent; }"
        f"QCheckBox::indicator {{ width: 17px; height: 17px; border-radius: 4px; border: 2px solid {p.muted}; background-color: {p.card}; }}"
        f"QCheckBox::indicator:hover {{ border-color: {accent}; }}"
        f"QCheckBox::indicator:checked {{ background-color: {accent}; border-color: {accent}; image: url({check_url}); }}"
        + _scrollbars(p) +
        f"QPushButton {{ background-color: {p.card}; color: {p.text}; border: 1px solid {p.border}; "
        "border-radius: 8px; padding: 6px 13px; font-weight: 600; }"
        f"QPushButton:hover {{ background-color: {p.hover}; border-color: {accent}; }}"
        "QPushButton#IconBtn { font-size: 16px; padding: 6px 12px; border-radius: 9px; }"
        f"QPushButton#PrimaryAction {{ background-color: {accent}; color: {on}; border: none; "
        "border-radius: 9px; font-weight: 800; font-size: 15px; padding: 9px 18px; }"
        f"QPushButton#PrimaryAction:hover {{ background-color: {hov}; color: {on}; }}"
        + widget_rules(p, accent)
    )


def dialog_rules(p: Palette, accent: str) -> str:
    """Règles des fenêtres secondaires (objectName TDlg) : fond, cartes, champs, boutons, étiquettes teintées."""
    on = on_accent(accent)
    t = {k: tone(p, c) for k, c in KINDS.items()}
    t["accent"] = tone(p, accent)
    S = "QDialog#TDlg"
    ok_fg = readable(KINDS["success"], p.card)
    warn_fg = readable(KINDS["warning"], p.card)
    dan_fg = readable(KINDS["danger"], p.card)
    r = [
        f"{S} {{ background-color: {p.bg}; color: {p.text}; }}",
        f"{S} QLabel {{ color: {p.text}; background: transparent; }}",
        f"{S} QFrame#TCard, {S} QFrame#AboutCard {{ background-color: {p.card}; border: 1px solid {p.border}; border-radius: 12px; }}",
        f"{S} QFrame#AuthorsBox {{ background-color: {mix(p.card, accent, 0.1)}; border: none; border-left: 4px solid {accent}; border-radius: 6px; }}",
        f"{S} QPlainTextEdit, {S} QTextBrowser, {S} QTextEdit {{ background-color: {p.field}; color: {p.text};"
        f" border: 1px solid {p.border}; border-radius: 8px; padding: 10px; selection-background-color: {accent}; selection-color: {on}; }}",
        f"{S} QPlainTextEdit#LogOk {{ color: {ok_fg}; border: none; }}",
        f"{S} QPlainTextEdit#LogErr {{ color: {dan_fg}; border: none; }}",
        f"QScrollArea#PreviewScroll {{ background-color: {p.border}; border: 1px solid {p.muted}; border-radius: 8px; }}",
        f"{S} QPushButton {{ background-color: {p.card}; color: {p.text}; border: 1px solid {p.border};"
        f" border-radius: 8px; padding: 7px 16px; font-weight: 600; }}",
        f"{S} QPushButton:hover {{ background-color: {p.hover}; border-color: {accent}; }}",
        f"{S} QPushButton:disabled {{ color: {p.muted}; }}",
        f"{S} QPushButton#PrimaryAction {{ background-color: {accent}; color: {on}; border: none; font-weight: 800; }}",
        f"{S} QPushButton#PrimaryAction:hover {{ background-color: {accent_hover(accent)}; color: {on}; }}",
        f"{S} QPushButton#PillBtn {{ padding: 6px 11px; border-radius: 7px; font-size: 12px; }}",
        f"{S} QPushButton#ToolBtn {{ padding: 6px 11px; border-radius: 7px; }}",
        f"{S} QPushButton#ToolBtn:checked {{ background-color: {t['accent'][0]}; color: {t['accent'][2]}; border: 2px solid {accent}; }}",
        f"{S} QPushButton#InfoBtn {{ background-color: {t['info'][0]}; color: {t['info'][2]}; border: 1px solid {t['info'][1]}; font-weight: 700; }}",
        f"{S} QPushButton#OkBtn {{ background-color: {t['success'][0]}; color: {t['success'][2]}; border: 1px solid {t['success'][1]}; font-weight: 700; }}",
        f"{S} QLabel#PillAccent {{ background-color: {t['accent'][0]}; color: {t['accent'][2]}; border: 1px solid {t['accent'][1]}; }}",
        f"{S} QLabel#TileSub {{ color: {p.muted}; }}",
        f"QProgressBar#AuditBar {{ background-color: {p.card}; border: 2px solid {t['accent'][1]}; border-radius: 8px;"
        f" text-align: center; font-weight: 800; color: {p.text}; }}",
        f"QProgressBar#AuditBar::chunk {{ background-color: {accent}; border-radius: 6px; }}",
    ]
    for name, color in (("Muted", p.muted), ("SecWarn", warn_fg), ("SecOk", ok_fg), ("SecDanger", dan_fg)):
        r.append(f"{S} QLabel#{name} {{ color: {color}; }}")
    r.append(f"QFrame#TileNeutral {{ background-color: {p.card}; border: 1px solid {p.border}; border-radius: 10px; }}")
    r.append(f"{S} QLabel#TileValNeutral {{ color: {p.text}; }}")
    for name, key in (("Warning", "warning"), ("Info", "info"), ("Success", "success"), ("Danger", "danger")):
        bg, bd, fg = t[key]
        r.append(f"QFrame#Tile{name} {{ background-color: {bg}; border: 1px solid {bd}; border-radius: 10px; }}")
        r.append(f"{S} QLabel#TileVal{name} {{ color: {fg}; }}")
    return "".join(r)


def apply_theme(theme: str, accent: str, size: int = 14) -> None:
    """Applique le thème à toute l'application (infobulles, menus, boîtes système) en direct."""
    p, accent = get_palette(theme), _accent(accent)
    _current["theme"] = theme if theme in PALETTES else DEFAULT_THEME
    _current["accent"] = accent
    pal = QToolTip.palette()
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(p.card))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor(p.text))
    QToolTip.setPalette(pal)
    app = QApplication.instance()
    if isinstance(app, QApplication):
        app.setStyleSheet(build_app_stylesheet(theme, accent, size))
