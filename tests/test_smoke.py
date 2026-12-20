"""Prova de fum: el joc arrenca sense pantalla i dibuixa fotogrames.

Executar des de l'arrel del repo:  python -m unittest discover -s tests -v
"""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _Enough(Exception):
    """Es llança quan ja s'han dibuixat prou fotogrames."""


class SmokeTest(unittest.TestCase):
    def setUp(self):
        # El codi carrega recursos amb rutes relatives ("./resources/...").
        self._cwd = os.getcwd()
        os.chdir(ROOT)
        pg.init()
        self._flip = pg.display.flip
        self.frames = 0

        def flip():
            self.frames += 1
            if self.frames >= 30:
                raise _Enough
            self._flip()

        pg.display.flip = flip

    def tearDown(self):
        pg.display.flip = self._flip
        pg.quit()
        os.chdir(self._cwd)

    def _game(self):
        import main
        return main.Game()

    def test_pantalla_inicial(self):
        game = self._game()
        with self.assertRaises(_Enough):
            game.start_game()
        self.assertEqual(self.frames, 30)

    def test_partida_nivell_1(self):
        game = self._game()
        game.difficulty = "Easy"
        with self.assertRaises(_Enough):
            game.loop_game()
        self.assertEqual(self.frames, 30)


if __name__ == "__main__":
    unittest.main()
