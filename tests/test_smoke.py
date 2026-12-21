"""Prova de fum: el joc arrenca sense pantalla i dibuixa fotogrames.

Executar des de l'arrel del repo:  python -m unittest discover -s tests -v
"""
import asyncio
import os
import subprocess
import sys
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import assets


class _Enough(Exception):
    """Es llança quan ja s'han dibuixat prou fotogrames."""


class SmokeTest(unittest.TestCase):
    def setUp(self):
        # Les rutes es resolen amb __file__: no cal canviar de directori.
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
        assets.clear_cache()

    def _game(self):
        import main
        return main.Game()

    def test_start_screen(self):
        game = self._game()
        with self.assertRaises(_Enough):
            asyncio.run(game.screens["Start"].run())
        self.assertEqual(self.frames, 30)

    def test_level_1_play(self):
        game = self._game()
        game.state.difficulty = "Easy"
        with self.assertRaises(_Enough):
            asyncio.run(game.screens["Game"].run())
        self.assertEqual(self.frames, 30)


class PathsTest(unittest.TestCase):
    def test_runs_from_another_directory(self):
        # Executa el joc en un procés net des de /tmp (fora de l'arrel del repo).
        code = (
            "import sys; sys.path.insert(0, %r); import pygame as pg; pg.init(); "
            "import main; g = main.Game(); "
            "pg.display.flip = lambda: sys.exit(0); import asyncio; asyncio.run(g.screens['Start'].run())" % ROOT
        )
        env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        with tempfile.TemporaryDirectory() as tmp:
            res = subprocess.run([sys.executable, "-c", code], cwd=tmp, env=env,
                                 capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_creates_the_database_if_missing(self):
        import paths
        with tempfile.TemporaryDirectory() as tmp:
            old = paths.DB_PATH
            paths.DB_PATH = os.path.join(tmp, "nou", "score.db")
            try:
                conn = paths.open_score_db()
                conn.execute("INSERT INTO score (name, Total) VALUES ('A', 5)")
                rows = conn.execute("SELECT name, total FROM score").fetchall()
                conn.close()
            finally:
                paths.DB_PATH = old
        self.assertEqual(rows, [("A", 5)])


class NoAudioTest(unittest.TestCase):
    def test_starts_without_audio_device(self):
        """Amb un controlador d'àudio inexistent el joc crea `Game` igualment."""
        code = (
            "import asyncio, main, pygame as pg\n"
            "pg.init(); main.ensure_audio(); main.Game()\n"
            "assert pg.mixer.get_init()\n"
        )
        env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="no-existeix")
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
