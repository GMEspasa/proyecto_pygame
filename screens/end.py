"""Pantalles de final de partida: game over, nom, puntuació i Hall of Fame."""
import pygame as pg

from assets import load_image, load_sound
from config import BLACK, COLOR_SCORE, COLOR_SCORE2, COLOR_START, VOLUME
from scores import clear_scores, save_score, top_entries
from screens.base import Screen

ACCEPTED_KEYS = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ0123456789"

# Teclat en pantalla (només amb tàctil): 13 tecles per fila.
KEYBOARD_COLUMNS = 13
KEYBOARD_ORIGIN = (120, 360)
KEY_SIZE = (80, 52)
DELETE_RECT = pg.Rect(700, 524, 150, 44)


class GameOverScreen(Screen):
    timeout_ms = 20000

    def __init__(self, game):
        super().__init__(game)
        self.sound = load_sound("sounds/pax7.wav")
        self.text = game.font_big.render("GAME OVER", True, COLOR_SCORE2)

    def enter(self):
        pg.mixer.set_num_channels(1)

    def update(self):
        # Si el so acaba, es repeteix (com a l'original); no es torna a demanar mentre sona.
        if not pg.mixer.get_busy():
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
        self.keyboard = []
        for i, char in enumerate(ACCEPTED_KEYS):
            x = KEYBOARD_ORIGIN[0] + (i % KEYBOARD_COLUMNS) * KEY_SIZE[0]
            y = KEYBOARD_ORIGIN[1] + (i // KEYBOARD_COLUMNS) * KEY_SIZE[1]
            self.keyboard.append((pg.Rect(x, y, KEY_SIZE[0] - 4, KEY_SIZE[1] - 4), char,
                                  game.font_small.render(char, True, COLOR_START)))
        self.delete_button = game.font_small.render("DEL", True, COLOR_START)

    def enter(self):
        self.game.state.name = ""

    def hotspots(self):
        spots = super().hotspots()
        spots.append((self.game.next_text.get_rect(topleft=(400, 650)), pg.K_SPACE, ""))
        # El teclat en pantalla només respon quan es veu (després del primer toc).
        if self.game.touch_mode:
            spots.append((DELETE_RECT, pg.K_DELETE, ""))
            for rect, char, _ in self.keyboard:
                spots.append((rect, ord(char.lower()) if char.isascii() else 0, char))
        return spots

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
        ])
        if game.touch_mode:
            self.draw_keyboard()
        else:
            game.screen.blits([(game.delete_text, (800, 500)), (self.text_accepted, (300, 500))])
        game.draw_text("Please enter your name", 450, 170, COLOR_SCORE)
        game.draw_text(game.state.name, 590, 300, COLOR_SCORE2)

    def draw_keyboard(self):
        screen = self.game.screen
        for rect, _, text in self.keyboard:
            pg.draw.rect(screen, COLOR_START, rect, 2)
            screen.blit(text, text.get_rect(center=rect.center))
        pg.draw.rect(screen, COLOR_SCORE2, DELETE_RECT, 2)
        screen.blit(self.delete_button, self.delete_button.get_rect(center=DELETE_RECT.center))


class RankingScreen(Screen):
    """Base de les pantalles amb el podi de les tres millors puntuacions."""
    timeout_ms = 20000

    def __init__(self, game):
        super().__init__(game)
        self.cups = [load_image("images/cup{}.png".format(i)) for i in (1, 2, 3)]

    # Dificultat per la qual es filtra el rànquing; `None` mostra totes.
    difficulty_filter = None

    def enter(self):
        self.top = top_entries(difficulty=self.difficulty_filter)

    def draw_ranking(self, extra=()):
        game = self.game
        game.screen.blits([
            (game.backgrounds[3], (0, 0)),
            (game.escape_text, (900, 20)),
            *[(cup, (350, 250 + 100 * i)) for i, cup in enumerate(self.cups)],
            *extra,
        ])

    def draw_top(self):
        game = self.game
        for i, (name, total, difficulty, endless, date) in enumerate(self.top):
            game.draw_text("Player: {} | Score: {}".format(name, total),
                           450, 300 + 100 * i, COLOR_SCORE2)
            # Dificultat, mode i data (les puntuacions antigues no en tenen).
            details = [text for text in (difficulty, "Endless" if endless else None, date) if text]
            if details:
                game.screen.blit(game.font_mini.render(" | ".join(details), True, COLOR_START),
                                 (450, 345 + 100 * i))


class ScoreScreen(RankingScreen):
    def __init__(self, game):
        super().__init__(game)
        self.sound = load_sound("sounds/pax10.wav")

    def enter(self):
        state = self.game.state
        self.sound.set_volume(VOLUME)
        self.sound.play(0)
        save_score(state.name, state.all_score, *state.level_scores,
                   difficulty=state.difficulty, endless=state.endless)
        super().enter()

    def leave(self):
        pg.mixer.stop()

    def draw(self):
        game = self.game
        self.draw_ranking()
        game.draw_text("Congratulations {}, your score is: {}".format(
            game.state.name, game.state.all_score), 300, 150, COLOR_SCORE)
        self.draw_top()


# Tecla, dificultat (`None` = totes) i text de cada filtre del Hall of Fame.
FILTERS = [
    (pg.K_a, None, "<A> All"),
    (pg.K_e, "Easy", "<E> Easy"),
    (pg.K_n, "Normal", "<N> Normal"),
    (pg.K_h, "Hard", "<H> Hard"),
    (pg.K_x, "Xtrem", "<X> Xtrem"),
]


class HallOfFameScreen(RankingScreen):
    def __init__(self, game):
        super().__init__(game)
        self.title = game.font_big.render("Hall of Fame", True, COLOR_SCORE)
        # Els filtres es dibuixen en una fila; el rectangle serveix també per al tàctil.
        self.filter_texts = []
        x = 300
        for key, difficulty, text in FILTERS:
            label = game.font_mini.render(text, True, COLOR_START)
            self.filter_texts.append((label, key, difficulty, label.get_rect(topleft=(x, 215))))
            x += label.get_width() + 40

    def enter(self):
        # Cada vegada que s'entra es veuen totes les puntuacions.
        self.difficulty_filter = None
        super().enter()

    def hotspots(self):
        return super().hotspots() + [(rect.inflate(20, 30), key, "")
                                     for _, key, _, rect in self.filter_texts]

    def on_key(self, event):
        super().on_key(event)
        if event.key == pg.K_DELETE:
            clear_scores()
            self.finish()
        for key, difficulty, _ in FILTERS:
            if event.key == key:
                self.difficulty_filter = difficulty
                self.top = top_entries(difficulty=difficulty)

    def draw(self):
        game = self.game
        self.draw_ranking([(self.title, (500, 150)), (game.delete_text, (1100, 680))])
        for label, _, difficulty, rect in self.filter_texts:
            game.screen.blit(label, rect)
            if difficulty == self.difficulty_filter:
                pg.draw.line(game.screen, COLOR_SCORE, rect.bottomleft, rect.bottomright, 2)
        self.draw_top()
