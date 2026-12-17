"""Mini-jeux vectoriels supplémentaires (Pong & Casse-Briques RGPD) pour la salle des profs."""

import random
from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from config import get_config_file_path

class BaseArcadeCanvas(QWidget):
    """Socle commun avec gestion du timer, du score et du record sur disque."""

    def __init__(self, game_key: str, on_stats_changed, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(560, 270)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self._on_stats = on_stats_changed
        self._score_file = get_config_file_path().parent / f"best_{game_key}.txt"
        self.best_score = self._load_best()
        self.score = 0
        self.running = True
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def set_active(self, active: bool) -> None:
        """Démarre ou met en pause la boucle selon l'onglet de jeu affiché."""
        if active:
            self.setFocus()
            if not self._timer.isActive():
                self._timer.start(22)
        else:
            self._timer.stop()

    def _load_best(self) -> int:
        try:
            return int(self._score_file.read_text(encoding="utf-8").strip())
        except Exception:
            return 0

    def _save_best(self) -> None:
        try:
            self._score_file.parent.mkdir(parents=True, exist_ok=True)
            self._score_file.write_text(str(self.best_score), encoding="utf-8")
        except OSError:
            # Ignoré si le répertoire de configuration est en lecture seule
            return

    def _tick(self) -> None:
        raise NotImplementedError

class PongCoffeeCanvas(BaseArcadeCanvas):
    """Pong solo : renvoyez la balle dorée avec la raquette (souris ou ← →)."""

    def __init__(self, on_stats_changed, parent: QWidget | None = None) -> None:
        super().__init__("pong", on_stats_changed, parent)
        self.paddle_x = 280.0
        self.bx, self.by = 280.0, 120.0
        self.vx, self.vy = 4.2, 4.2
        self.lives = 3

    def restart(self) -> None:
        self.score = 0
        self.lives = 3
        self.bx, self.by = 280.0, 110.0
        self.vx = random.choice([-4.2, 4.2])
        self.vy = 4.2
        self.running = True
        self.setFocus()
        self._on_stats(self.score, self.best_score, float(self.lives), True)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self.paddle_x = max(52.0, min(508.0, float(event.position().x())))

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Left:
            self.paddle_x = max(52.0, self.paddle_x - 32.0)
        elif event.key() == Qt.Key.Key_Right:
            self.paddle_x = min(508.0, self.paddle_x + 32.0)
        else:
            super().keyPressEvent(event)

    def _tick(self) -> None:
        if not self.running:
            self.update()
            return
        self.bx += self.vx
        self.by += self.vy
        if self.bx <= 12 or self.bx >= 548:
            self.vx = -self.vx
        if self.by <= 12:
            self.vy = abs(self.vy)
        if 232 <= self.by <= 248 and abs(self.bx - self.paddle_x) <= 54 and self.vy > 0:
            self.vy = -min(9.5, abs(self.vy) * 1.05)
            self.vx += (self.bx - self.paddle_x) * 0.04
            self.score += 10
            if self.score > self.best_score:
                self.best_score = self.score
                self._save_best()
        elif self.by > 275:
            self.lives -= 1
            if self.lives <= 0:
                self.running = False
            else:
                self.bx, self.by = 280.0, 100.0
                self.vx, self.vy = random.choice([-4.2, 4.2]), 4.2
        self._on_stats(self.score, self.best_score, float(self.lives), self.running)
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setClipRect(0, 0, 560, 270)
        bg = QLinearGradient(0, 0, 0, 270)
        bg.setColorAt(0.0, QColor("#0f172a"))
        bg.setColorAt(1.0, QColor("#1e293b"))
        p.fillRect(0, 0, 560, 270, bg)

        p.setPen(QPen(QColor("#334155"), 2, Qt.PenStyle.DashLine))
        p.drawLine(0, 135, 560, 135)

        # Raquette
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#e05a2b"))
        p.drawRoundedRect(QRectF(self.paddle_x - 48, 240, 96, 13), 6, 6)

        # Balle dorée
        p.setBrush(QColor("#facc15"))
        p.drawEllipse(QRectF(self.bx - 9, self.by - 9, 18, 18))

        if not self.running:
            p.fillRect(0, 0, 560, 270, QColor(15, 23, 42, 190))
            p.setPen(QColor("#ffffff"))
            p.setFont(QFont("Sans", 18, QFont.Weight.Bold))
            p.drawText(QRectF(0, 82, 560, 34), Qt.AlignmentFlag.AlignCenter, f"🏓 Fin de partie ! Score : {self.score} pts")
            p.setPen(QColor("#fde047"))
            p.setFont(QFont("Sans", 13))
            p.drawText(QRectF(0, 122, 560, 28), Qt.AlignmentFlag.AlignCenter, f"🏆 Record Pong : {self.best_score} pts")
        p.end()

class BreakoutRgpdCanvas(BaseArcadeCanvas):
    """Casse-Briques RGPD : caviardez toutes les briques avec la balle."""

    def __init__(self, on_stats_changed, parent: QWidget | None = None) -> None:
        super().__init__("breakout", on_stats_changed, parent)
        self.paddle_x = 280.0
        self.bx, self.by = 280.0, 210.0
        self.vx, self.vy = 3.8, -4.0
        self.bricks: list[tuple[QRectF, QColor]] = []
        self._build_bricks()

    def _build_bricks(self) -> None:
        colors = ["#ef4444", "#f97316", "#eab308", "#22c55e"]
        self.bricks.clear()
        for row in range(4):
            for col in range(8):
                rx = 22 + col * 65
                ry = 24 + row * 24
                self.bricks.append((QRectF(rx, ry, 58, 17), QColor(colors[row])))

    def restart(self) -> None:
        self.score = 0
        self.bx, self.by = 280.0, 210.0
        self.vx, self.vy = random.choice([-3.8, 3.8]), -4.0
        self._build_bricks()
        self.running = True
        self.setFocus()
        self._on_stats(self.score, self.best_score, float(len(self.bricks)), True)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self.paddle_x = max(52.0, min(508.0, float(event.position().x())))

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Left:
            self.paddle_x = max(52.0, self.paddle_x - 32.0)
        elif event.key() == Qt.Key.Key_Right:
            self.paddle_x = min(508.0, self.paddle_x + 32.0)
        else:
            super().keyPressEvent(event)

    def _tick(self) -> None:
        if not self.running:
            self.update()
            return
        self.bx += self.vx
        self.by += self.vy
        if self.bx <= 10 or self.bx >= 550:
            self.vx = -self.vx
        if self.by <= 10:
            self.vy = abs(self.vy)
        if 232 <= self.by <= 248 and abs(self.bx - self.paddle_x) <= 54 and self.vy > 0:
            self.vy = -abs(self.vy)
            self.vx += (self.bx - self.paddle_x) * 0.04

        ball_rect = QRectF(self.bx - 7, self.by - 7, 14, 14)
        remaining = []
        for rect, col in self.bricks:
            if rect.intersects(ball_rect):
                self.vy = -self.vy
                self.score += 15
                if self.score > self.best_score:
                    self.best_score = self.score
                    self._save_best()
            else:
                remaining.append((rect, col))
        self.bricks = remaining

        if not self.bricks or self.by > 275:
            self.running = False
        self._on_stats(self.score, self.best_score, float(len(self.bricks)), self.running)
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setClipRect(0, 0, 560, 270)
        p.fillRect(0, 0, 560, 270, QColor("#0f172a"))

        p.setPen(Qt.PenStyle.NoPen)
        for rect, col in self.bricks:
            p.setBrush(col)
            p.drawRoundedRect(rect, 4, 4)

        p.setBrush(QColor("#38bdf8"))
        p.drawRoundedRect(QRectF(self.paddle_x - 48, 240, 96, 13), 6, 6)

        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(self.bx - 8, self.by - 8, 16, 16))

        if not self.running:
            msg = "🎉 Classe 100 % caviardée !" if not self.bricks else "🧱 Fin de partie !"
            p.fillRect(0, 0, 560, 270, QColor(15, 23, 42, 190))
            p.setPen(QColor("#ffffff"))
            p.setFont(QFont("Sans", 18, QFont.Weight.Bold))
            p.drawText(QRectF(0, 82, 560, 34), Qt.AlignmentFlag.AlignCenter, f"{msg} Score : {self.score} pts")
            p.setPen(QColor("#fde047"))
            p.setFont(QFont("Sans", 13))
            p.drawText(QRectF(0, 122, 560, 28), Qt.AlignmentFlag.AlignCenter, f"🏆 Record Casse-Briques : {self.best_score} pts")
        p.end()
