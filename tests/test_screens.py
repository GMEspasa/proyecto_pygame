"""Proves de les pantalles, la puntuació i el flux entre nivells (sense pantalla ni so)."""
import os
import sys
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import assets
import paths
import scores
from screens import play as play_module


class _Enough(Exception):
    pass


class _Keys:
    """Substitut de `pg.key.get_pressed()` amb unes tecles premudes."""

    def __init__(self, *pressed):
        self.pressed = set(pressed)

    def __getitem__(self, key):
        return key in self.pressed


class ScreensTestCase(unittest.TestCase):
    def setUp(self):
        pg.init()
        assets.clear_cache()
        self._tmp = tempfile.TemporaryDirectory()
        self._db = paths.DB_PATH
        paths.DB_PATH = os.path.join(self._tmp.name, "score.db")
        self._flip = pg.display.flip
        self._keys = pg.key.get_pressed
        import main
        self.game = main.Game()

    def tearDown(self):
        pg.display.flip = self._flip
        pg.key.get_pressed = self._keys
        paths.DB_PATH = self._db
        self._tmp.cleanup()
        pg.quit()
        assets.clear_cache()

    def stop_after(self, frames):
        counter = {"n": 0}

        def flip():
            counter["n"] += 1
            if counter["n"] >= frames:
                raise _Enough

        pg.display.flip = flip

    def press(self, key):
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=key, unicode="", mod=0))


class ScoresTest(ScreensTestCase):
    def test_top_is_sorted_and_limited_to_three(self):
        for name, total in [("A", 10), ("B", 50), ("C", 30), ("D", 40)]:
            scores.save_score(name, total, 0, 0, 0)
        self.assertEqual(scores.top_scores(), [("B", 50), ("D", 40), ("C", 30)])

    def test_clear(self):
        scores.save_score("A", 10, 0, 0, 0)
        scores.clear_scores()
        self.assertEqual(scores.top_scores(), [])


class MenuScreensTest(ScreensTestCase):
    def test_every_screen_draws_frames(self):
        scores.save_score("AAA", 100, 1, 2, 3)
        for status in ["Start", "Difficulty", "Info", "Credits", "Hall of fame",
                       "Game over", "End", "Score"]:
            with self.subTest(status=status):
                self.stop_after(5)
                with self.assertRaises(_Enough):
                    self.game.screens[status].run()

    def test_start_then_difficulty(self):
        self.press(pg.K_SPACE)
        self.game.screens["Start"].run()
        self.assertEqual(self.game.status, "Difficulty")
        self.press(pg.K_x)
        self.game.screens["Difficulty"].run()
        self.assertEqual(self.game.status, "Game")
        self.assertEqual(self.game.state.difficulty, "Xtrem")

    def test_escape_returns_to_start(self):
        self.press(pg.K_ESCAPE)
        self.game.screens["Difficulty"].run()
        self.assertEqual(self.game.status, "Start")

    def test_name_and_score_are_saved(self):
        state = self.game.state
        state.all_score = 1234
        state.level_scores = [1, 2, 3]
        for key in (pg.K_a, pg.K_b, pg.K_c, pg.K_d, pg.K_SPACE):
            self.press(key)
        self.game.screens["End"].run()
        self.assertEqual(state.name, "ABC")  # només 3 caràcters
        self.assertEqual(self.game.status, "Score")
        self.press(pg.K_ESCAPE)
        self.game.screens["Score"].run()
        self.assertEqual(scores.top_scores(), [("ABC", 1234)])

    def test_hall_of_fame_clears_with_delete(self):
        scores.save_score("A", 10, 0, 0, 0)
        self.press(pg.K_DELETE)
        self.game.screens["Hall of fame"].run()
        self.assertEqual(scores.top_scores(), [])


class PlayTest(ScreensTestCase):
    def test_win_score_depends_on_difficulty(self):
        # 2000 punts per nivell a 60 FPS, multiplicats per la dificultat.
        self.game.state.difficulty = "Normal"
        self.stop_after(2)
        with self.assertRaises(_Enough):
            self.game.screens["Game"].run()
        self.assertEqual(self.game.state.win_score, 2800)

    def test_finishing_a_level_moves_to_the_next(self):
        play_module.WIN_SCORE_PER_LEVEL = {60: 1}  # es guanya al primer fotograma
        self.addCleanup(setattr, play_module, "WIN_SCORE_PER_LEVEL", {30: 1000, 60: 2000, 120: 4000})
        pg.key.get_pressed = lambda: _Keys(pg.K_SPACE)
        self.game.screens["Game"].run()
        self.assertEqual(self.game.state.level, 2)
        self.assertEqual(self.game.status, "Game")

    def test_finishing_three_levels_leads_to_name_input(self):
        play_module.WIN_SCORE_PER_LEVEL = {60: 1}
        self.addCleanup(setattr, play_module, "WIN_SCORE_PER_LEVEL", {30: 1000, 60: 2000, 120: 4000})
        pg.key.get_pressed = lambda: _Keys(pg.K_SPACE)
        for _ in range(3):
            self.game.screens["Game"].run()
        self.assertEqual(self.game.status, "End")

    def test_escape_abandons_the_game(self):
        pg.key.get_pressed = lambda: _Keys(pg.K_ESCAPE)
        self.game.screens["Game"].run()
        self.assertEqual(self.game.status, "Game over")

    def test_after_finishing_it_restarts_at_level_1(self):
        self.game.state.level = 4
        self.game.state.lives = 1
        self.stop_after(2)
        with self.assertRaises(_Enough):
            self.game.screens["Game"].run()
        self.assertEqual((self.game.state.level, self.game.state.lives), (1, 3))


if __name__ == "__main__":
    unittest.main()
