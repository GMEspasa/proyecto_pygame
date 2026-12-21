"""Bot que juga partides senceres sense pantalla ni so i desa captures i un informe.

Ús:  python tools/playtest_bot.py [carpeta_de_sortida]

Passa per les 4 dificultats (3 nivells i el bonus de l'astronauta a Xtrem) i pel mode infinit.
Un bot senzill esquiva els enemics; el mode "invulnerable" (escut sempre posat) assegura que arriba al
final de tots els nivells. Els errors que salten es recullen a l'informe.
"""
import asyncio
import os
import sys
import tempfile
import traceback

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import paths  # noqa: E402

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

    def dodge_keys(self, screen):
        ship = screen.ship.rect
        threats = [e.rect for e in screen.enemies if ship.left - 80 < e.rect.right and e.rect.left < ship.right + 420]
        best, best_cost = ship.centery, None
        for y in range(40, 700, 10):
            cost = abs(y - ship.centery) * 0.02
            probe = ship.copy()
            probe.centery = y
            for r in threats:
                gap = max(r.top - probe.bottom, probe.top - r.bottom)
                if gap < 30:
                    cost += 1000 - 10 * gap
            if best_cost is None or cost < best_cost:
                best, best_cost = y, cost
        if abs(best - ship.centery) < 12:
            return _Keys()
        return _Keys(pg.K_w if best < ship.centery else pg.K_s)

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


def run_game(difficulty, endless=False, invulnerable=False):
    import assets
    import main
    tag = ("endless" if endless else difficulty.lower()) + ("_god" if invulnerable else "")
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
