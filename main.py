import asyncio
import sys

import pygame as pg

from assets import load_font, load_image
from config import BLACK, COLOR_SCORE, COLOR_START, LEVELS, SCREEN_SIZE, WEB_AUDIO_BUFFER
from screens.end import GameOverScreen, HallOfFameScreen, NameInputScreen, ScoreScreen
from screens.menus import CreditsScreen, DifficultyScreen, InfoScreen, StartScreen
from screens.play import PlayScreen
from state import GameState


class Game:
    def __init__(self):
        self.screen = pg.display.set_mode(SCREEN_SIZE)
        self.screen.fill(BLACK)
        pg.display.set_caption("SpaceX")

        self.state = GameState()
        # Es posa a `True` en el primer toc o clic: llavors es mostren els botons tàctils.
        self.touch_mode = False
        # Al navegador del mòbil en vertical el joc es veu petit: es demana de girar-lo.
        self.portrait = False
        self._orientation_frames = 0
        self.status = "Start"

        self.font_mini = load_font(20)
        self.font_small = load_font(30)
        self.font = load_font(40)
        self.font_big = load_font(60)

        # Fons de cada nivell, i el del 3 serveix també per al podi i el game over.
        self.backgrounds = {n: load_image(data["background"]) for n, data in LEVELS.items()}

        # Textos compartits per diverses pantalles.
        self.title_text = self.font_big.render("The SpaceX", True, COLOR_SCORE)
        self.escape_text = self.font.render("Press <ESC> for exit", True, COLOR_SCORE)
        self.next_text = self.font.render("Press <SPACE> for continue", True, COLOR_SCORE)
        self.score_label = self.font.render("Score:", True, COLOR_SCORE)
        self.escape_rect = self.escape_text.get_rect(topleft=(900, 20))
        # Lletra grossa: en vertical el joc es redueix a l'amplada del mòbil.
        self.rotate_texts = [load_font(90).render("Please rotate your phone", True, COLOR_SCORE),
                             load_font(56).render("The game is played in landscape", True, COLOR_START)]
        self.delete_text = self.font_mini.render("<SUPR> - Delete", True, COLOR_START)

        # Cada estat té la seva pantalla; el nom és el valor de `self.status`.
        self.screens = {
            "Start": StartScreen(self),
            "Difficulty": DifficultyScreen(self),
            "Game": PlayScreen(self),
            "End": NameInputScreen(self),
            "Score": ScoreScreen(self),
            "Game over": GameOverScreen(self),
            "Info": InfoScreen(self),
            "Credits": CreditsScreen(self),
            "Hall of fame": HallOfFameScreen(self),
        }

    def draw_text(self, text, x, y, color):
        self.screen.blit(self.font.render(str(text), True, color), (x, y))

    def read_portrait(self):
        """Si la finestra del navegador és més alta que ampla; a l'escriptori sempre és fals."""
        if sys.platform != "emscripten":
            return False
        import platform  # al navegador `platform.window` és el `window` de JavaScript
        window = platform.window
        return window.innerHeight > window.innerWidth

    def update_orientation(self):
        """Es mira l'orientació cada mig segon, no a cada fotograma."""
        self._orientation_frames += 1
        if self._orientation_frames % 30 == 1:
            self.portrait = self.read_portrait()

    def draw_rotate_hint(self):
        """En vertical tapa la pantalla amb l'avís de girar el mòbil."""
        if not self.portrait:
            return
        self.screen.fill(BLACK)
        y = SCREEN_SIZE[1] // 2 - 100
        for text in self.rotate_texts:
            self.screen.blit(text, text.get_rect(centerx=SCREEN_SIZE[0] // 2, y=y))
            y += 130

    async def main_loop(self):
        while True:
            await self.screens[self.status].run()

    def quit(self):
        pg.quit()
        sys.exit()


async def main():
    if sys.platform == "emscripten":
        pg.mixer.pre_init(44100, -16, 2, WEB_AUDIO_BUFFER)
    pg.init()
    game = Game()
    await game.main_loop()
    game.quit()


if __name__ == "__main__":
    asyncio.run(main())
