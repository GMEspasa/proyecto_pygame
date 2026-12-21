import asyncio
import logging
import os
import sys

import pygame as pg

from assets import load_font, load_image
from config import BLACK, COLOR_SCORE, COLOR_START, LEVELS, SCREEN_SIZE, WEB_AUDIO_BUFFER, WEB_CONTROLS_QUERY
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
        # Al navegador del mòbil en vertical, la pàgina mostra el joc a dalt i els controls (joystick,
        # pausa i sortir) a la zona de sota; llavors no cal el text "Press <ESC>" ni els botons del joc.
        self.page_controls = False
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
        self._escape_text = self.font.render("Press <ESC> for exit", True, COLOR_SCORE)
        self._no_text = pg.Surface((0, 0))
        self.next_text = self.font.render("Press <SPACE> for continue", True, COLOR_SCORE)
        self.score_label = self.font.render("Score:", True, COLOR_SCORE)
        self._escape_rect = self._escape_text.get_rect(topleft=(900, 20))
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

    @property
    def tap_mode(self):
        """Si cal mostrar textos i teclat tàctils: s'ha tocat el canvas o la pàgina té els seus controls."""
        return self.touch_mode or self.page_controls

    @property
    def escape_text(self):
        """El text de sortir, que no té sentit quan els controls són a la pàgina."""
        return self._no_text if self.page_controls else self._escape_text

    @property
    def escape_rect(self):
        return pg.Rect(self._escape_rect.topleft, (0, 0)) if self.page_controls else self._escape_rect

    def read_page_controls(self):
        """Si la pàgina mostra els controls tàctils; a l'escriptori sempre és fals.

        La consulta és la mateixa que fa servir el CSS de `web/touch_controls.html`.
        """
        if sys.platform != "emscripten":
            return False
        import platform  # al navegador `platform.window` és el `window` de JavaScript
        return bool(platform.window.matchMedia(WEB_CONTROLS_QUERY).matches)

    def read_stick_y(self):
        """Vertical del joystick de la pàgina, de -1 (amunt) a 1 (avall); 0 si no hi és o no es toca."""
        if not self.page_controls or sys.platform != "emscripten":
            return 0.0
        import platform
        return float(getattr(platform.window, "touchStickY", 0) or 0)

    def update_page_controls(self):
        """Es mira cada mig segon, no a cada fotograma."""
        self._orientation_frames += 1
        if self._orientation_frames % 30 == 1:
            self.page_controls = self.read_page_controls()

    async def main_loop(self):
        while True:
            await self.screens[self.status].run()

    def quit(self):
        pg.quit()
        sys.exit()


def ensure_audio():
    """Deixa el mòdul de so llest; sense dispositiu d'àudio fa servir el controlador mut.

    Així el joc arrenca igual (sense sentir res) en lloc de petar a `Sound(...)`.
    """
    if pg.mixer.get_init():
        return
    logging.warning("No hi ha dispositiu d'àudio: el joc anirà sense so.")
    pg.mixer.quit()
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    pg.mixer.init()


async def main():
    if sys.platform == "emscripten":
        pg.mixer.pre_init(44100, -16, 2, WEB_AUDIO_BUFFER)
    pg.init()
    ensure_audio()
    game = Game()
    await game.main_loop()
    game.quit()


if __name__ == "__main__":
    asyncio.run(main())
