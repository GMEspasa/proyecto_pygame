"""Bot que juga partides senceres sense pantalla ni so i desa captures i un informe.

Ús:  python tools/playtest_bot.py [carpeta_de_sortida]

Passa per les 4 dificultats (3 nivells i el bonus de l'astronauta a Xtrem) i pel mode infinit.
Un bot senzill esquiva els enemics; el mode "invulnerable" (escut sempre posat) assegura que arriba al
final de tots els nivells. Els errors que salten es recullen a l'informe.
"""
import asyncio
import os
import random
import sys
import tempfile
import traceback

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import paths  # noqa: E402
from sprites import ChaserEnemy, ZigzagEnemy  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "playtest")
MAX_FRAMES = 60000  # límit de seguretat per partida
ENDLESS_FRAMES = 6000


class _Keys:
    def __init__(self, *pressed):
        self.pressed = set(pressed)

    def __getitem__(self, key):
        return key in self.pressed


class _FastClock:
    """Rellotge que no espera: la partida va tan de pressa com pot."""

    def tick(self, fps=0):
        return 0

    tick_busy_loop = tick


class Bot:
    def __init__(self, game, tag, invulnerable=False):
        self.game, self.tag, self.invulnerable = game, tag, invulnerable
        self.frames = 0
        self.stats = {"frames": 0, "collisions": 0, "levels": [], "errors": []}
        self.limit = MAX_FRAMES
        self.shots = set()

    def keys(self):
        screen = self.game.screens["Game"]
        state = self.game.state
        if not hasattr(screen, "ship"):
            return _Keys()
        if state.endless and self.frames >= ENDLESS_FRAMES:
            return _Keys(pg.K_ESCAPE)
        if self.invulnerable and state.collision_count == 0:
            state.shield = True  # l'escut es gasta en xocar i es torna a posar al fotograma següent
        if state.collision_count > 0 and state.lives >= 1:
            return _Keys(pg.K_r)
        if state.collision_count > 0:
            return _Keys(pg.K_ESCAPE)  # sense vides, el joc espera que el jugador surti
        if screen.score_time == state.win_score:
            if screen.bonus_active:
                return self.bonus_keys(screen)
            return _Keys(pg.K_SPACE)
        return self.dodge_keys(screen)

    # Fotogrames que mira endavant i cada quants torna a decidir (temps de reacció): es poden canviar amb
    # les variables d'entorn BOT_HORIZON i BOT_REACTION per fer un bot més o menys hàbil.
    HORIZON = int(os.environ.get("BOT_HORIZON", 60))
    REACTION = int(os.environ.get("BOT_REACTION", 2))

    def dodge_keys(self, screen):
        """Tria entre plans «prémer W/S k fotogrames i parar» el que no xoca i es mou menys."""
        if self.frames % self.REACTION == 0 or not hasattr(self, "plan"):
            self.plan = (self.frames, *self.best_plan(screen))
        start, direction, hold = self.plan
        if self.frames - start < hold:
            return {0: _Keys(), -1: _Keys(pg.K_w), 1: _Keys(pg.K_s)}[direction]
        return _Keys()

    def best_plan(self, screen):
        ship = screen.ship
        enemies = [(e.rect.copy(), e.vx, e.vy, e) for e in screen.enemies
                   if e.rect.right > ship.rect.left - 120 and e.rect.left < ship.rect.right + 15 * self.HORIZON]
        best, best_score = (0, 0), None
        for direction in (0, -1, 1):
            for hold in ((0,) if direction == 0 else range(1, self.HORIZON, 4)):
                free = self.free_frames(ship, enemies, direction, hold)
                score = (free, -hold)
                if best_score is None or score > best_score:
                    best, best_score = (direction, hold), score
        return best

    def free_frames(self, ship, enemies, direction, hold):
        """Fotogrames sense xocar (com a màxim l'horitzó) si es prem `direction` durant `hold` fotogrames."""
        rect = ship.rect.copy()
        vy = ship.vy
        boxes = [[r.copy(), vx, vy_e, e, getattr(e, "ticks", 0)] for r, vx, vy_e, e in enemies]
        for frame in range(self.HORIZON):
            if frame < hold:
                vy += direction
            else:
                vy = 0
            rect.centery = max(25, min(695, rect.centery + vy))
            for box in boxes:
                if isinstance(box[3], ChaserEnemy):  # s'acosta a l'altura de la nau mentre és davant seu
                    box[2] = 0
                    if box[0].centerx > rect.centerx:
                        box[2] = ChaserEnemy.CHASE_SPEED * ((rect.centery > box[0].centery) - (rect.centery < box[0].centery))
                if isinstance(box[3], ZigzagEnemy):  # inverteix el sentit vertical cada 30 fotogrames
                    box[4] += 1
                    if box[4] % 30 == 0:
                        box[2] = -box[2]
                box[0].centerx += box[1]
                box[0].centery += box[2]
                if rect.colliderect(box[0]):
                    return frame
        return self.HORIZON

    def bonus_keys(self, screen):
        self.bonus_frames = getattr(self, "bonus_frames", 0) + 1
        if self.bonus_frames > 900:
            return _Keys(pg.K_SPACE)
        astro = screen.astronaut.rect
        aliens = sorted(screen.bonus_enemies, key=lambda a: -a.rect.centery)
        pressed = []
        if aliens:
            target = aliens[0].rect
            pressed.append(pg.K_LEFT if target.centerx < astro.centerx - 10 else pg.K_RIGHT)
            if abs(target.centerx - astro.centerx) <= 10:
                pressed = []
            pressed.append(pg.K_DOWN if target.centery > astro.centery + 30 else pg.K_UP)
        return _Keys(*pressed)


def run_game(difficulty, endless=False, invulnerable=False, seed=None):
    import main
    tag = ("endless" if endless else difficulty.lower()) + ("_god" if invulnerable else "")
    if seed is not None:
        random.seed(seed)
    game = main.Game()
    state = game.state
    state.difficulty, state.endless = difficulty, endless
    bot = Bot(game, tag, invulnerable)
    real_flip = pg.display.flip
    pg.key.get_pressed = bot.keys

    def flip():
        bot.frames += 1
        screen = game.screens["Game"]
        if bot.frames in (200, 1500, 4000) and bot.frames not in bot.shots:
            bot.shots.add(bot.frames)
            pg.image.save(game.screen, os.path.join(OUT, "{}_level{}_f{}.png".format(tag, state.level, bot.frames)))
        if hasattr(screen, "bonus_active") and screen.bonus_active and "bonus" not in bot.shots and bot.frames % 50 == 0 \
                and screen.bonus_enemies:
            bot.shots.add("bonus")
            pg.image.save(game.screen, os.path.join(OUT, "{}_bonus.png".format(tag)))
        if bot.frames >= bot.limit:
            raise TimeoutError("límit de fotogrames superat (la partida no acaba)")
        real_flip()

    pg.display.flip = flip
    pg.time.Clock = _FastClock
    seen = []
    try:
        for _ in range(12):  # nivells + reinicis
            if game.status not in ("Game", "Start"):
                break
            game.status = "Game"
            level = state.level
            asyncio.run(game.screens["Game"].run())
            seen.append((level, game.status, state.lives, state.bonus_score, state.all_score))
            if game.status != "Game":
                break
        if game.status == "End":
            pg.image.save(game.screen, os.path.join(OUT, "{}_end.png".format(tag)))
    except Exception:
        bot.stats["errors"].append(traceback.format_exc())
    finally:
        pg.display.flip = real_flip
    bot.stats["frames"], bot.stats["levels"] = bot.frames, seen
    bot.stats["final_status"] = game.status
    return bot.stats


def main_script():
    import assets
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.TemporaryDirectory()
    paths.DB_PATH = os.path.join(tmp.name, "score.db")
    paths.PROGRESS_PATH = os.path.join(tmp.name, "progress.json")  # no toca el progrés real
    report = []
    for difficulty, endless, god in [("Easy", False, False), ("Xtrem", False, False), ("Easy", False, True),
                                     ("Normal", False, True), ("Hard", False, True), ("Xtrem", False, True),
                                     ("Easy", True, False)]:
        pg.init()
        assets.clear_cache()
        stats = run_game(difficulty, endless, god)
        report.append(("endless" if endless else difficulty + (" invulnerable" if god else " amb bot normal"), stats))
        pg.quit()
        assets.clear_cache()
    lines = []
    for name, stats in report:
        lines.append("== {} ({} fotogrames, acaba a '{}')".format(name, stats["frames"], stats.get("final_status")))
        for level, status, lives, bonus, score in stats["levels"]:
            lines.append("   nivell {} -> {} | vides {} | bonus {} | puntuació {}".format(level, status, lives, bonus, score))
        for error in stats["errors"]:
            lines.append("   ERROR:\n" + error)
    text = "\n".join(lines)
    with open(os.path.join(OUT, "report.txt"), "w") as f:
        f.write(text)
    print(text)
    return 1 if any(s["errors"] for _, s in report) else 0


if __name__ == "__main__":
    sys.exit(main_script())
