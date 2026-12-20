"""Pantalles de final de partida: game over, nom, puntuació i Hall of Fame."""
import pygame as pg

from assets import load_image, load_sound
from config import COLOR_SCORE, COLOR_SCORE2, COLOR_START, VOLUME, BLACK
from scores import clear_scores, save_score, top_scores
from screens.base import Screen

ACCEPTED_KEYS = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ0123456789"


class GameOverScreen(Screen):
    timeout_ms = 20000

    def __init__(self, game):
        super().__init__(game)
        self.sound = load_sound("sounds/pax7.wav")
        self.text = game.font_big.render("GAME OVER", True, COLOR_SCORE2)

    def enter(self):
        pg.mixer.set_num_channels(1)

    def update(self):
        # Es torna a demanar a cada fotograma: si el so acaba, es repeteix (com a l'original).
        self.sound.play(0)
        self.sound.set_volume(VOLUME)

    def leave(self):
        pg.mixer.stop()

    def draw(self):
        game = self.game
        game.screen.fill(BLACK)
        level = game.state.level
        # El nivell 1 no té fons (pantalla negra).
        if level >= 4:
            game.screen.blit(game.backgrounds[3], (0, 0))
        elif level in (2, 3):
            game.screen.blit(game.backgrounds[level - 1], (0, 0))
        game.screen.blit(self.text, (480, 300))
        game.screen.blit(game.escape_text, (900, 20))
        game.draw_text(":( your score is: {}".format(game.state.all_score), 450, 400, COLOR_SCORE)


class NameInputScreen(Screen):
    def __init__(self, game):
        super().__init__(game)
        self.background = load_image("images/fondo_info.jpg")
        self.text_accepted = game.font_mini.render("Enter only numbers and letters", True, COLOR_START)

    def enter(self):
        self.game.state.name = ""

    def on_key(self, event):
        state = self.game.state
        # `event.unicode` és buit en les tecles especials (fletxes, F1...), i llavors s'ignora.
        char = event.unicode.upper()
        if len(state.name) <= 2 and len(char) == 1 and char in ACCEPTED_KEYS:
            state.name += char
        if event.key == pg.K_DELETE:
            state.name = ""
        if event.key == pg.K_SPACE:
            self.finish("Score")
        if event.key == pg.K_ESCAPE:
            self.finish("Start")

    def draw(self):
        game = self.game
        game.screen.blits([
            (self.background, (0, 0)),
            (game.escape_text, (900, 20)),
            (game.next_text, (400, 650)),
            (game.delete_text, (800, 500)),
            (self.text_accepted, (300, 500)),
        ])
        game.draw_text("Please enter your name", 450, 170, COLOR_SCORE)
        game.draw_text(game.state.name, 590, 300, COLOR_SCORE2)


class RankingScreen(Screen):
    """Base de les pantalles amb el podi de les tres millors puntuacions."""
    timeout_ms = 20000

    def __init__(self, game):
        super().__init__(game)
        self.cups = [load_image("images/cup{}.png".format(i)) for i in (1, 2, 3)]

    def enter(self):
        self.top = top_scores()

    def draw_ranking(self, extra=()):
        game = self.game
        game.screen.blits([
            (game.backgrounds[3], (0, 0)),
            (game.escape_text, (900, 20)),
            *[(cup, (350, 250 + 100 * i)) for i, cup in enumerate(self.cups)],
            *extra,
        ])


    def draw_top(self):
        for i, (name, total) in enumerate(self.top):
            self.game.draw_text("Player: {} | Score: {}".format(name, total),
                                450, 300 + 100 * i, COLOR_SCORE2)


class ScoreScreen(RankingScreen):
    def __init__(self, game):
        super().__init__(game)
        self.sound = load_sound("sounds/pax10.wav")

    def enter(self):
        state = self.game.state
        self.sound.set_volume(VOLUME)
        self.sound.play(0)
        save_score(state.name, state.all_score, *state.level_scores)
        super().enter()

    def leave(self):
        pg.mixer.stop()

    def draw(self):
        game = self.game
        self.draw_ranking()
        game.draw_text("Congratulations {}, your score is: {}".format(
            game.state.name, game.state.all_score), 300, 150, COLOR_SCORE)
        self.draw_top()


class HallOfFameScreen(RankingScreen):
    def __init__(self, game):
        super().__init__(game)
        self.title = game.font_big.render("Hall of Fame", True, COLOR_SCORE)

    def on_key(self, event):
        super().on_key(event)
        if event.key == pg.K_DELETE:
            clear_scores()
            self.finish()

    def draw(self):
        game = self.game
        self.draw_ranking([(self.title, (500, 150)), (game.delete_text, (1100, 680))])
        self.draw_top()
