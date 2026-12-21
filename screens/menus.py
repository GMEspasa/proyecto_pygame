"""Pantalles de menú: inici, dificultat, instruccions i crèdits."""
import pygame as pg

import progress
from assets import load_image, load_sound
from config import (COLOR_EASY, COLOR_HARD, COLOR_NORMAL, COLOR_SCORE, COLOR_START,
                    COLOR_LOCKED, COLOR_XTREM, VOLUME)
from screens.base import Screen


class StartScreen(Screen):
    timeout_ms = 20000

    def __init__(self, game):
        super().__init__(game)
        self.background = load_image("images/fondo_start.jpg")
        self.cockpit = load_image("images/cabina.png")
        self.sound = load_sound("sounds/casa-asteroide.wav")
        font = game.font_small
        # Opcions: tecla, estat de destinació, text.
        self.options = [
            (pg.K_SPACE, "Difficulty", "<SPACE> - Start game"),
            (pg.K_m, "Difficulty", "<M> - Endless mode"),
            (pg.K_i, "Info", "<I> - Instructions"),
            (pg.K_c, "Credits", "<C> - Credits"),
            (pg.K_h, "Hall of fame", "<H> - Hall of Fame"),
        ]
        self.option_texts = [font.render(text, True, COLOR_SCORE) for _, _, text in self.options]

    def enter(self):
        self.y = 170
        pg.mixer.set_num_channels(1)
        self.sound.set_volume(VOLUME)
        self.sound.play(-1)

    def update(self):
        # El text puja fins a quedar fix.
        self.y = max(self.y - 0.3, 0)

    def on_key(self, event):
        for key, status, _ in self.options:
            if event.key == key:
                # Només <M> inicia el mode infinit; la resta el desactiva.
                self.game.state.endless = key == pg.K_m
                self.finish(status)

    def hotspots(self):
        # Cada línia del menú ocupa 36 px d'alçada, com al dibuix.
        return [(pg.Rect(480, self.y + 540 + 36 * i, 420, 36), key, "")
                for i, (key, _, _) in enumerate(self.options)]

    def on_timeout(self):
        self.finish("Hall of fame")

    def leave(self):
        if self.status == "Difficulty":
            pg.mixer.stop()

    def draw(self):
        screen = self.game.screen
        screen.blits([
            (self.background, (0, 0)),
            (self.cockpit, (0, 100)),
            (self.game.title_text, (500, 100)),
        ])
        for i, text in enumerate(self.option_texts):
            screen.blit(text, (480, self.y + 540 + 36 * i))


class DifficultyScreen(Screen):
    timeout_ms = 90000

    def __init__(self, game):
        super().__init__(game)
        self.background = load_image("images/fondo_difficulty.jpg")
        self.sound = load_sound("sounds/pax4.wav")
        font = game.font_small
        self.title = game.font.render("Choose the difficulty", True, COLOR_SCORE)
        # Tecla, dificultat, text, color, posició.
        self.options = [
            (pg.K_e, "Easy", "<E> - Easy", COLOR_EASY, (280, 250)),
            (pg.K_n, "Normal", "<N> - Normal", COLOR_NORMAL, (280, 420)),
            (pg.K_h, "Hard", "<H> - Hard", COLOR_HARD, (800, 250)),
            (pg.K_x, "Xtrem", "<X> - eXtrem", COLOR_XTREM, (800, 420)),
        ]
        self.option_texts = [font.render(text, True, color) for _, _, text, color, _ in self.options]
        # L'Xtrem es desbloqueja en passar-se el Difícil: mentrestant es veu en gris amb una pista.
        self.locked_text = font.render("<X> - eXtrem (locked)", True, COLOR_LOCKED)
        self.locked_hint = game.font_mini.render("Finish Hard to unlock", True, COLOR_LOCKED)
        self.xtrem_unlocked = True

    def enter(self):
        self.xtrem_unlocked = progress.is_xtrem_unlocked()
        pg.mixer.set_num_channels(1)
        self.sound.set_volume(VOLUME)
        self.sound.play(-1)

    def on_key(self, event):
        super().on_key(event)
        for key, difficulty, *_ in self.options:
            if event.key == key and (difficulty != "Xtrem" or self.xtrem_unlocked):
                self.game.state.difficulty = difficulty
                self.finish("Game")

    def hotspots(self):
        spots = super().hotspots()
        for option, text in zip(self.options, self.option_texts):
            spots.append((text.get_rect(topleft=option[4]).inflate(60, 60), option[0], ""))
        return spots

    def leave(self):
        pg.mixer.stop()

    def draw(self):
        screen = self.game.screen
        screen.blits([
            (self.background, (0, 0)),
            (self.game.escape_text, (900, 20)),
            (self.title, (450, 100)),
        ])
        for text, option in zip(self.option_texts, self.options):
            if option[1] == "Xtrem" and not self.xtrem_unlocked:
                screen.blit(self.locked_text, option[4])
                screen.blit(self.locked_hint, (option[4][0], option[4][1] + 55))
            else:
                screen.blit(text, option[4])


INFO_LINES = [
    "Welcome to the SpaceX project",
    "As you know, planet earth is in decline because of global warming",
    "The world's best experts have come together to create the SpaceX project",
    "The goal is to save humanity from inevitable extinction",
    "We have high hopes of finding a habitable planet in the TRAPPIST-1 system",
    "Let's not waste any more time! You must board immediately",
    "Choose well the way to go and discover the secret (Easy, Normal, Hard, Xtrem)",
]

# Text i posició dels controls.
CONTROLS = [
    ("Spaceship controls:", (270, 470)),
    ("<W> - Move up spaceship", (470, 440)),
    ("<S> - Move down spaceship", (470, 470)),
    ("<L> - Rotate...", (470, 500)),
    ("<UP> - Move up...", (750, 420)),
    ("<DOWN> - Move down...", (750, 450)),
    ("<LEFT> - Move left...", (750, 480)),
    ("<RIGHT> - Move right...", (750, 510)),
]


class InfoScreen(Screen):
    timeout_ms = 60000

    def __init__(self, game):
        super().__init__(game)
        self.background = load_image("images/fondo_info.jpg")
        font = game.font_mini
        self.lines = [(font.render(text, True, COLOR_START), (270, 200 + 30 * i))
                      for i, text in enumerate(INFO_LINES)]
        self.controls = [(font.render(text, True, COLOR_SCORE), pos) for text, pos in CONTROLS]

    def draw(self):
        game = self.game
        game.screen.blits([
            (self.background, (0, 0)),
            (game.title_text, (500, 50)),
            (game.escape_text, (900, 20)),
            *self.lines,
            *self.controls,
        ])


class CreditsScreen(Screen):
    timeout_ms = 30000

    def __init__(self, game):
        super().__init__(game)
        self.background = load_image("images/fondo_info.jpg")
        font = game.font_small
        lines = [
            "Game creator: Genís Moix",
            "Game music: Pax una aventura espacial - Jaime Altozano",
            "Translation: Google Translator :)",
            "Game created in Pygame",
        ]
        self.lines = [font.render(text, True, COLOR_START) for text in lines]

    def enter(self):
        self.y = 100

    def update(self):
        self.y = max(self.y - 0.2, 0)

    def draw(self):
        game = self.game
        game.screen.blits([
            (self.background, (0, 0)),
            (game.escape_text, (900, 20)),
            (game.title_text, (500, self.y + 170)),
        ])
        for i, text in enumerate(self.lines):
            game.screen.blit(text, (270, self.y + 270 + 50 * i))
