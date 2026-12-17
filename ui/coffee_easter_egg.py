"""Clin d'œil aux collègues (mini-jeu de Noël) et signalement de bug pour bulletin-rgpd."""

# Imports standards pour le mini-jeu de Noël et le diagnostic système
import platform
import random

import pymupdf
from PyQt6.QtCore import PYQT_VERSION_STR, QPointF, QRectF, Qt, QTimer, QUrl
from PyQt6.QtGui import QColor, QDesktopServices, QFont, QGuiApplication, QLinearGradient, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QMessageBox,
    QPlainTextEdit, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from config import APP_NAME, APP_VERSION, ISSUES_URL, get_config_file_path
from core.sys_logger import read_system_log
from ui.icon import build_app_icon
from ui.mini_games_extra import BreakoutRgpdCanvas, PongCoffeeCanvas
from ui.tooltips import fmt_tip

ITEMS_SPEC = [
    ("☕", 10, "Café salle des profs"),
    ("🎁", 20, "Cadeau de Noël"),
    ("🎄", 30, "Sapin RGPD"),
    ("📄", -15, "Fuite de données !"),
]


class XmasGameCanvas(QWidget):
    """Mini-jeu d'arcade de Noël dessiné en QPainter pur (souris ou flèches ← →)."""

    def __init__(self, on_stats_changed, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(560, 270)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self._on_stats = on_stats_changed
        self._score_file = get_config_file_path().parent / "xmas_best.txt"
        self.best_score = self._load_best()
        self.player_x = 280.0
        self.score = 0
        self.time_left = 25.0
        self.running = True
        self.items: list[dict] = []
        self.pops: list[dict] = []
        self.snow = [
            [random.uniform(0, 560), random.uniform(0, 270), random.uniform(1.5, 3.8), random.uniform(0.6, 1.8)]
            for _ in range(42)
        ]
        self._spawn_cd = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(25)

    # Lecture du meilleur score enregistré sur le poste
    def _load_best(self) -> int:
        try:
            return int(self._score_file.read_text(encoding="utf-8").strip())
        except Exception:
            return 0

    # Sauvegarde du meilleur score sur le disque
    def _save_best(self) -> None:
        try:
            self._score_file.parent.mkdir(parents=True, exist_ok=True)
            self._score_file.write_text(str(self.best_score), encoding="utf-8")
        except OSError:
            return

    def restart(self) -> None:
        """Relance une manche de 25 secondes."""
        self.score = 0
        self.time_left = 25.0
        self.items.clear()
        self.pops.clear()
        self.running = True
        self.setFocus()
        self._on_stats(self.score, self.best_score, self.time_left, True)

    # Déplacement horizontal du traîneau à la souris
    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self.player_x = max(34.0, min(526.0, float(event.position().x())))

    # Déplacement horizontal du traîneau aux flèches clavier
    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Left:
            self.player_x = max(34.0, self.player_x - 28.0)
        elif event.key() == Qt.Key.Key_Right:
            self.player_x = min(526.0, self.player_x + 28.0)
        else:
            super().keyPressEvent(event)

    # Boucle d'animation temps réel (40 images/seconde)
    def _tick(self) -> None:
        dt = 0.025
        for fl in self.snow:
            fl[1] += fl[3]
            fl[0] += 0.35 * (1 if int(fl[1]) % 40 < 20 else -1)
            if fl[1] > 270:
                fl[1], fl[0] = 0.0, random.uniform(0, 560)

        for p in self.pops:
            p["y"] -= 1.1
            p["ttl"] -= dt
        self.pops = [p for p in self.pops if p["ttl"] > 0]

        if not self.running:
            self.update()
            return

        self.time_left = max(0.0, self.time_left - dt)
        if self.time_left <= 0.0:
            self.running = False
            if self.score > self.best_score:
                self.best_score = self.score
                self._save_best()
            self._on_stats(self.score, self.best_score, 0.0, False)
            self.update()
            return

        self._spawn_cd -= dt
        if self._spawn_cd <= 0.0:
            self._spawn_cd = random.uniform(0.32, 0.58)
            emo, pts, _ = random.choices(ITEMS_SPEC, weights=[42, 26, 12, 20], k=1)[0]
            self.items.append({
                "x": random.uniform(28, 532),
                "y": -18.0,
                "vy": random.uniform(2.6, 4.6),
                "emo": emo,
                "pts": pts,
            })

        kept = []
        for it in self.items:
            it["y"] += it["vy"]
            if 205 <= it["y"] <= 248 and abs(it["x"] - self.player_x) <= 36:
                self.score = max(0, self.score + it["pts"])
                if self.score > self.best_score:
                    self.best_score = self.score
                sign = "+" if it["pts"] > 0 else ""
                self.pops.append({
                    "x": it["x"], "y": 200.0, "ttl": 0.75,
                    "txt": f"{sign}{it['pts']}",
                    "col": "#4ade80" if it["pts"] > 0 else "#f87171",
                })
            elif it["y"] < 246:
                kept.append(it)
        self.items = kept
        self._on_stats(self.score, self.best_score, self.time_left, True)
        self.update()

    def _draw_vector_item(self, p: QPainter, emo: str, cx: float, cy: float) -> None:
        """Dessine chaque objet en vectoriel pur (indépendant des polices emoji)."""
        p.save()
        p.translate(cx, cy)
        if emo == "☕":
            p.setBrush(QColor("#ffffff"))
            p.setPen(QPen(QColor("#cbd5e1"), 1.5))
            p.drawRoundedRect(QRectF(-11, -7, 20, 18), 4, 4)
            p.setBrush(QColor("#78350f"))
            p.drawRect(QRectF(-9, -5, 16, 5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#ffffff"), 2.2))
            p.drawArc(QRectF(6, -4, 8, 10), -90 * 16, 180 * 16)
        elif emo == "🎁":
            p.setBrush(QColor("#ef4444"))
            p.setPen(QPen(QColor("#991b1b"), 1.5))
            p.drawRoundedRect(QRectF(-12, -10, 24, 22), 3, 3)
            p.setBrush(QColor("#facc15"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(-2.5, -10, 5, 22))
            p.drawRect(QRectF(-12, -1.5, 24, 5))
        elif emo == "🎄":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#78350f"))
            p.drawRect(QRectF(-3, 8, 6, 6))
            p.setBrush(QColor("#16a34a"))
            for top_y, bot_y, half_w in [(-15, -3, 9), (-8, 3, 13), (-1, 9, 16)]:
                from PyQt6.QtCore import QPointF
                from PyQt6.QtGui import QPolygonF
                p.drawPolygon(QPolygonF([QPointF(0, top_y), QPointF(-half_w, bot_y), QPointF(half_w, bot_y)]))
            p.setBrush(QColor("#facc15"))
            p.drawEllipse(QRectF(-3, -18, 6, 6))
        else:
            p.setBrush(QColor("#f8fafc"))
            p.setPen(QPen(QColor("#ef4444"), 2))
            p.drawRoundedRect(QRectF(-10, -13, 20, 26), 3, 3)
            p.setPen(QPen(QColor("#dc2626"), 2.2))
            p.drawLine(-5, -5, 5, 5)
            p.drawLine(5, -5, -5, 5)
        p.restore()

    def _draw_sleigh(self, p: QPainter, cx: float, cy: float) -> None:
        """Dessine le traîneau rouge et le Père Noël en vectoriel pur."""
        from PyQt6.QtCore import QPointF
        from PyQt6.QtGui import QPen, QPolygonF
        p.save()
        p.translate(cx, cy)
        # Patins dorés
        p.setPen(QPen(QColor("#facc15"), 3.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(-32, 16, 30, 16)
        p.drawArc(QRectF(22, 6, 14, 10), -90 * 16, 150 * 16)
        p.drawLine(-18, 10, -18, 16)
        p.drawLine(14, 10, 14, 16)
        # Corps du traîneau rouge
        p.setBrush(QColor("#dc2626"))
        p.setPen(QPen(QColor("#991b1b"), 1.5))
        p.drawRoundedRect(QRectF(-28, -4, 54, 15), 6, 6)
        p.setPen(QPen(QColor("#fde047"), 2.0))
        p.drawLine(-25, 2, 23, 2)
        # Père Noël (tête + bonnet rouge + pompon blanc)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#fed7aa"))
        p.drawEllipse(QRectF(-7, -19, 14, 14))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(-8, -11, 16, 9))
        p.setBrush(QColor("#dc2626"))
        p.drawPolygon(QPolygonF([QPointF(-8, -16), QPointF(8, -16), QPointF(-2, -29)]))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(-5, -32, 6, 6))
        p.restore()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        from PyQt6.QtGui import QPen
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setClipRect(0, 0, 560, 270)

        sky = QLinearGradient(0, 0, 0, 270)
        sky.setColorAt(0.0, QColor("#0f172a"))
        sky.setColorAt(0.75, QColor("#1e293b"))
        sky.setColorAt(1.0, QColor("#14532d"))
        p.fillRect(0, 0, 560, 270, sky)

        bulbs = ["#ef4444", "#f59e0b", "#22c55e", "#38bdf8", "#e879f9"]
        for i in range(14):
            p.setBrush(QColor(bulbs[i % len(bulbs)]))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(20 + i * 40, 6, 8, 8)

        p.setBrush(QColor(255, 255, 255, 190))
        for fx, fy, fr, _ in self.snow:
            p.drawEllipse(QRectF(fx, fy, fr, fr))

        p.setBrush(QColor("#f8fafc"))
        p.drawRoundedRect(-10, 244, 580, 36, 12, 12)

        for it in self.items:
            self._draw_vector_item(p, it["emo"], it["x"], it["y"])

        self._draw_sleigh(p, self.player_x, 228)

        p.setFont(QFont("Sans", 12, QFont.Weight.Bold))
        for pop in self.pops:
            p.setPen(QColor(pop["col"]))
            p.drawText(QRectF(pop["x"] - 24, pop["y"] - 12, 48, 24), Qt.AlignmentFlag.AlignCenter, pop["txt"])

        if not self.running:
            p.fillRect(0, 0, 560, 270, QColor(15, 23, 42, 185))
            p.setPen(QColor("#ffffff"))
            p.setFont(QFont("Sans", 18, QFont.Weight.Bold))
            p.drawText(QRectF(0, 75, 560, 36), Qt.AlignmentFlag.AlignCenter, f"Fin de partie ! Score : {self.score} pts")
            p.setFont(QFont("Sans", 13))
            p.setPen(QColor("#fde047"))
            p.drawText(QRectF(0, 118, 560, 30), Qt.AlignmentFlag.AlignCenter, f"Record salle des profs : {self.best_score} pts")
            p.setPen(QColor("#cbd5e1"))
            p.drawText(QRectF(0, 154, 560, 28), Qt.AlignmentFlag.AlignCenter, "Cliquez sur « Rejouer » pour défier vos collègues !")
        p.end()

class ChristmasCoffeeDialog(QDialog):
    """Fenêtre clin d'œil aux collègues avec choix de 3 mini-jeux d'arcade."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"☕ Offrir un café & Pause Salle des Profs — {APP_NAME} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setFixedSize(600, 545)
        self.setStyleSheet("QDialog { background-color: #f8fafc; color: #0f172a; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(10)

        card = QFrame()
        card.setStyleSheet(
            "QFrame { background-color: #fff7ed; border: 1.5px solid #fdba74; border-radius: 12px; }"
        )
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(14, 10, 14, 10)
        c_lay.setSpacing(4)
        t_lbl = QLabel("☕ 100 % gratuit pour les collègues — aucun virement requis !")
        t_lbl.setStyleSheet("font-size: 15px; font-weight: 800; color: #c2410c; border: none;")
        b_lbl = QLabel(
            "Ce logiciel est offert pour alléger la préparation des conseils de classe.\n"
            "Seul tarif officiel : un café en salle des profs (ou un carré de chocolat) !"
        )
        b_lbl.setStyleSheet("font-size: 13px; color: #334155; border: none;")
        c_lay.addWidget(t_lbl)
        c_lay.addWidget(b_lbl)
        root.addWidget(card)

        sel_row = QHBoxLayout()
        lbl_sel = QLabel("🎮 Choisir un mini-jeu :")
        lbl_sel.setStyleSheet("font-weight: 800; font-size: 13px; color: #0f172a;")
        self.combo_game = QComboBox()
        self.combo_game.addItems([
            "🎅 Mission RGPD de Noël",
            "🏓 Pong Salle des Profs",
            "🧱 Casse-Briques RGPD",
        ])
        self.combo_game.setStyleSheet(
            "QComboBox { background-color: #ffffff; color: #0f172a; border: 1.5px solid #cbd5e1;"
            "border-radius: 8px; padding: 5px 12px; font-weight: 700; font-size: 13px; }"
        )
        self.combo_game.currentIndexChanged.connect(self._switch_game)
        sel_row.addWidget(lbl_sel)
        sel_row.addWidget(self.combo_game, stretch=1)
        root.addLayout(sel_row)

        hud = QHBoxLayout()
        self.lbl_hud = QLabel("⏱ 25.0 s   |   🎯 Score : 0   |   🏆 Record : 0")
        self.lbl_hud.setStyleSheet("font-weight: 800; font-size: 13px; color: #0f172a;")
        self.lbl_rules = QLabel("☕ +10   🎁 +20   🎄 +30   📄 -15")
        self.lbl_rules.setStyleSheet("font-size: 12px; font-weight: 700; color: #475569;")
        hud.addWidget(self.lbl_hud)
        hud.addStretch()
        hud.addWidget(self.lbl_rules)
        root.addLayout(hud)

        self.stack = QStackedWidget()
        self.xmas_canvas = XmasGameCanvas(self._update_hud, self)
        self.pong_canvas = PongCoffeeCanvas(self._update_hud, self)
        self.breakout_canvas = BreakoutRgpdCanvas(self._update_hud, self)
        self.stack.addWidget(self.xmas_canvas)
        self.stack.addWidget(self.pong_canvas)
        self.stack.addWidget(self.breakout_canvas)
        root.addWidget(self.stack, alignment=Qt.AlignmentFlag.AlignCenter)

        footer = QHBoxLayout()
        btn_replay = QPushButton("🔄 Rejouer")
        btn_replay.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_replay.clicked.connect(self._restart_current)

        btn_close = QPushButton("😏 On verra si j'ai le temps !")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 9px; padding: 8px 18px; font-weight: 800; }"
        )
        btn_close.clicked.connect(self.accept)
        footer.addWidget(btn_replay)
        footer.addStretch()
        footer.addWidget(btn_close)
        root.addLayout(footer)
        self._switch_game(0)

    def _switch_game(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        self.xmas_canvas._timer.start(25) if idx == 0 else self.xmas_canvas._timer.stop()
        self.pong_canvas.set_active(idx == 1)
        self.breakout_canvas.set_active(idx == 2)
        if idx == 0:
            self.lbl_rules.setText("☕ +10   🎁 +20   🎄 +30   📄 -15")
            self._update_hud(self.xmas_canvas.score, self.xmas_canvas.best_score, self.xmas_canvas.time_left, True)
        elif idx == 1:
            self.lbl_rules.setText("🏓 +10 pts / rebond  •  3 vies")
            self._update_hud(self.pong_canvas.score, self.pong_canvas.best_score, float(self.pong_canvas.lives), True)
        else:
            self.lbl_rules.setText("🧱 +15 pts / brique caviardée")
            self._update_hud(self.breakout_canvas.score, self.breakout_canvas.best_score, float(len(self.breakout_canvas.bricks)), True)

    def _restart_current(self) -> None:
        cur = self.stack.currentWidget()
        if hasattr(cur, "restart"):
            cur.restart()

    def _update_hud(self, score: int, best: int, metric: float, _running: bool) -> None:
        idx = self.stack.currentIndex()
        if idx == 0:
            self.lbl_hud.setText(f"⏱ {metric:04.1f} s   |   🎯 Score : {score}   |   🏆 Record : {best}")
        elif idx == 1:
            self.lbl_hud.setText(f"❤️ Vies : {int(metric)}   |   🎯 Score : {score}   |   🏆 Record : {best}")
        else:
            self.lbl_hud.setText(f"🧱 Briques : {int(metric)}   |   🎯 Score : {score}   |   🏆 Record : {best}")

class BugReportDialog(QDialog):
    """Dialogue de signalement de bug avec diagnostic système prêt à copier."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"🐞 Signaler un bug — {APP_NAME} ({APP_VERSION})")
        self.setWindowIcon(build_app_icon())
        self.setMinimumSize(640, 440)
        self.setStyleSheet("QDialog { background-color: #f8fafc; color: #0f172a; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        hdr = QLabel("🐞 Signaler une anomalie ou proposer une amélioration")
        hdr.setStyleSheet("font-size: 16px; font-weight: 800; color: #0f172a;")
        root.addWidget(hdr)

        sub = QLabel(
            "Copiez le bloc technique ci-dessous (sans aucune donnée personnelle d'élève) "
            "pour le joindre à votre ticket GitHub :"
        )
        sub.setWordWrap(True)
        sub.setStyleSheet("font-size: 13px; color: #475569;")
        root.addWidget(sub)

        log_txt, _ = read_system_log()
        last_lines = "\n".join(log_txt.splitlines()[-12:]) or "Aucune erreur enregistrée."
        diag = (
            f"Application : {APP_NAME} {APP_VERSION}\n"
            f"Système : {platform.system()} {platform.release()} ({platform.machine()})\n"
            f"Python : {platform.python_version()} | PyQt6 : {PYQT_VERSION_STR} | PyMuPDF : {pymupdf.__version__}\n"
            f"--- Dernières lignes du journal ---\n{last_lines}"
        )
        self.diag_box = QPlainTextEdit(diag)
        self.diag_box.setReadOnly(True)
        root.addWidget(self.diag_box, stretch=1)

        footer = QHBoxLayout()
        btn_copy = QPushButton("📋 Copier le diagnostic")
        btn_copy.setToolTip(fmt_tip("📋 Copier le bloc diagnostic", "Copie les informations de version et le journal technique dans le presse-papiers."))
        btn_copy.clicked.connect(self._copy_diag)

        btn_gh = QPushButton("🌐 Ouvrir GitHub Issues")
        btn_gh.setStyleSheet(
            "QPushButton { background-color: #e05a2b; color: #ffffff; border: none;"
            "border-radius: 8px; padding: 8px 16px; font-weight: 700; }"
        )
        btn_gh.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(ISSUES_URL)))

        btn_close = QPushButton("Fermer")
        btn_close.clicked.connect(self.accept)

        footer.addWidget(btn_copy)
        footer.addWidget(btn_gh)
        footer.addStretch()
        footer.addWidget(btn_close)
        root.addLayout(footer)

    def _copy_diag(self) -> None:
        cb = QGuiApplication.clipboard()
        if cb is not None:
            cb.setText(self.diag_box.toPlainText())
        QMessageBox.information(self, "Copié", "Diagnostic technique copié dans le presse-papiers.")
