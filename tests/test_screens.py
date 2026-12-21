"""Proves de les pantalles, la puntuació i el flux entre nivells (sense pantalla ni so)."""
import asyncio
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
import progress
import scores
import sprites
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
        self._progress = paths.PROGRESS_PATH
        paths.PROGRESS_PATH = os.path.join(self._tmp.name, "progress.json")
        self._flip = pg.display.flip
        self._keys = pg.key.get_pressed
        import main
        self.game = main.Game()

    def tearDown(self):
        pg.display.flip = self._flip
        pg.key.get_pressed = self._keys
        paths.DB_PATH = self._db
        paths.PROGRESS_PATH = self._progress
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

    def press(self, key, unicode=None):
        if unicode is None:  # com un teclat real: les lletres tenen caràcter, les especials no
            unicode = chr(key) if 32 < key < 127 else ""
        pg.event.post(pg.event.Event(pg.KEYDOWN, key=key, unicode=unicode, mod=0))


class ScoresTest(ScreensTestCase):
    def test_top_is_sorted_and_limited_to_three(self):
        for name, total in [("A", 10), ("B", 50), ("C", 30), ("D", 40)]:
            scores.save_score(name, total, 0, 0, 0)
        self.assertEqual(scores.top_scores(), [("B", 50), ("D", 40), ("C", 30)])

    def test_clear(self):
        scores.save_score("A", 10, 0, 0, 0)
        scores.clear_scores()
        self.assertEqual(scores.top_scores(), [])


class HallOfFameTest(ScreensTestCase):
    def setUp(self):
        super().setUp()
        scores.save_score("EAS", 10, 0, 0, 0, difficulty="Easy")
        scores.save_score("HAR", 30, 0, 0, 0, difficulty="Hard")
        scores.save_score("HA2", 20, 0, 0, 0, difficulty="Hard")

    def _visit(self, *keys):
        screen = self.game.screens["Hall of fame"]
        for key in keys:
            self.press(key)
        self.press(pg.K_ESCAPE)
        asyncio.run(screen.run())
        return screen

    def test_shows_every_score_by_default(self):
        self.assertEqual([e[0] for e in self._visit().top], ["HAR", "HA2", "EAS"])

    def test_keys_filter_by_difficulty_and_a_shows_all(self):
        self.assertEqual([e[0] for e in self._visit(pg.K_h).top], ["HAR", "HA2"])
        self.assertEqual([e[0] for e in self._visit(pg.K_e).top], ["EAS"])
        self.assertEqual(self._visit(pg.K_x).top, [])
        self.assertEqual(len(self._visit(pg.K_h, pg.K_a).top), 3)

    def test_filter_is_reset_on_each_visit(self):
        self._visit(pg.K_h)
        self.assertEqual(len(self._visit().top), 3)

    def test_tap_on_a_filter_acts_like_its_key(self):
        screen = self.game.screens["Hall of fame"]
        _, key, _, rect = screen.filter_texts[3]  # Hard
        pg.event.clear()
        screen.on_click(rect.center)
        posted = [e for e in pg.event.get() if e.type == pg.KEYDOWN]
        self.assertEqual([e.key for e in posted], [pg.K_h])

    def test_screen_draws_with_and_without_details(self):
        scores.save_score("OLD", 5, 0, 0, 0)  # sense dificultat
        self.stop_after(3)
        with self.assertRaises(_Enough):
            asyncio.run(self.game.screens["Hall of fame"].run())


class MenuScreensTest(ScreensTestCase):
    def test_every_screen_draws_frames(self):
        scores.save_score("AAA", 100, 1, 2, 3)
        for status in ["Start", "Difficulty", "Info", "Credits", "Hall of fame",
                       "Game over", "End", "Score"]:
            with self.subTest(status=status):
                self.stop_after(5)
                with self.assertRaises(_Enough):
                    asyncio.run(self.game.screens[status].run())

    def test_start_then_difficulty(self):
        self.press(pg.K_SPACE)
        asyncio.run(self.game.screens["Start"].run())
        self.assertEqual(self.game.status, "Difficulty")
        progress.unlock_xtrem()
        self.press(pg.K_x)
        asyncio.run(self.game.screens["Difficulty"].run())
        self.assertEqual(self.game.status, "Game")
        self.assertEqual(self.game.state.difficulty, "Xtrem")

    def test_escape_returns_to_start(self):
        self.press(pg.K_ESCAPE)
        asyncio.run(self.game.screens["Difficulty"].run())
        self.assertEqual(self.game.status, "Start")

    def test_name_and_score_are_saved(self):
        state = self.game.state
        state.all_score = 1234
        state.level_scores = [1, 2, 3]
        for key in (pg.K_a, pg.K_b, pg.K_c, pg.K_d, pg.K_SPACE):
            self.press(key)
        asyncio.run(self.game.screens["End"].run())
        self.assertEqual(state.name, "ABC")  # només 3 caràcters
        self.assertEqual(self.game.status, "Score")
        self.press(pg.K_ESCAPE)
        asyncio.run(self.game.screens["Score"].run())
        self.assertEqual(scores.top_scores(), [("ABC", 1234)])
        self.assertEqual(scores.top_entries()[0][2:4], (self.game.state.difficulty, 0))

    def test_hall_of_fame_clears_with_delete_and_confirmation(self):
        scores.save_score("A", 10, 0, 0, 0)
        self.press(pg.K_DELETE)
        self.press(pg.K_y)
        asyncio.run(self.game.screens["Hall of fame"].run())
        self.assertEqual(scores.top_scores(), [])

    def test_hall_of_fame_delete_without_confirmation_keeps_scores(self):
        scores.save_score("A", 10, 0, 0, 0)
        screen = self.game.screens["Hall of fame"]
        # Delete + una altra tecla cancel·la, i ESC només surt després.
        for key in (pg.K_DELETE, pg.K_n, pg.K_DELETE, pg.K_ESCAPE, pg.K_ESCAPE):
            self.press(key)
        asyncio.run(screen.run())
        self.assertEqual(scores.top_scores(), [("A", 10)])

    def test_hall_of_fame_warns_when_database_fails(self):
        screen = self.game.screens["Hall of fame"]
        os.makedirs(paths.DB_PATH)
        for key in (pg.K_DELETE, pg.K_y):
            self.press(key)
        self.stop_after(3)
        with self.assertLogs("scores", "WARNING"), self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertTrue(screen.delete_failed)


class RobustnessTest(ScreensTestCase):
    def test_name_ignores_special_keys_and_accepts_layout_characters(self):
        # Fletxes, F1 i una tecla amb codi enorme no han de fer caure el joc ni escriure res.
        for key in (pg.K_UP, pg.K_F1, pg.K_KP_ENTER, 1 << 30):
            self.press(key)
        self.press(pg.K_n, "ñ")
        self.press(pg.K_KP1, "1")
        self.press(pg.K_COMMA, ",")
        self.press(pg.K_SPACE)
        asyncio.run(self.game.screens["End"].run())
        self.assertEqual(self.game.state.name, "Ñ1")

    def test_screen_leaves_by_itself_after_its_timeout(self):
        ticks = {"now": 1000}
        original = pg.time.get_ticks
        pg.time.get_ticks = lambda: ticks["now"]
        self.addCleanup(setattr, pg.time, "get_ticks", original)
        real_flip = pg.display.flip

        def flip():
            ticks["now"] += 5000  # cada fotograma "passen" 5 s
            real_flip()

        pg.display.flip = flip
        asyncio.run(self.game.screens["Game over"].run())  # té sortida automàtica (20 s)
        self.assertEqual(self.game.status, "Start")
        self.assertGreaterEqual(ticks["now"], 21000)

    def test_screen_does_not_use_timers_that_wasm_lacks(self):
        def forbidden(*args):
            raise AssertionError("pg.time.set_timer no existeix al navegador")

        original = pg.time.set_timer
        pg.time.set_timer = forbidden
        self.addCleanup(setattr, pg.time, "set_timer", original)
        self.press(pg.K_ESCAPE)
        asyncio.run(self.game.screens["Game over"].run())

    def test_database_is_created_when_missing(self):
        self.assertFalse(os.path.exists(paths.DB_PATH))
        self.assertTrue(scores.save_score("A", 1, 0, 0, 0))
        self.assertEqual(scores.top_scores(), [("A", 1)])

    def test_database_errors_do_not_crash(self):
        # Un directori en lloc del fitxer: `sqlite3.connect` falla amb `OperationalError`.
        os.makedirs(paths.DB_PATH)
        with self.assertLogs("scores", "WARNING"):
            self.assertFalse(scores.save_score("A", 1, 0, 0, 0))
            self.assertEqual(scores.top_scores(), [])
            self.assertFalse(scores.clear_scores())

    def test_score_screen_survives_a_broken_database(self):
        os.makedirs(paths.DB_PATH)
        self.stop_after(3)
        with self.assertLogs("scores", "WARNING"), self.assertRaises(_Enough):
            asyncio.run(self.game.screens["Score"].run())

    def test_ship_moves_only_while_key_is_held(self):
        screen = self.game.screens["Game"]
        self.stop_after(3)
        pg.key.get_pressed = lambda: _Keys(pg.K_w)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertEqual(screen.ship.vy, -3)  # accelera un punt per fotograma mentre es prem
        pg.key.get_pressed = lambda: _Keys()
        screen.handle_input()
        self.assertEqual(screen.ship.vy, 0)


class BonusTest(ScreensTestCase):
    """Joc bonus de l'astronauta: nivell 3 superat en dificultat Xtrem."""

    def _bonus_screen(self):
        play_module.WIN_SCORE_PER_LEVEL = {60: 0.15}  # 0,15 x nivell 3 x 1,8 (Xtrem) = 1 punt
        self.addCleanup(setattr, play_module, "WIN_SCORE_PER_LEVEL", {30: 1000, 60: 2000, 120: 4000})
        state = self.game.state
        state.difficulty = "Xtrem"
        state.level = 3
        screen = self.game.screens["Game"]
        self.stop_after(4)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertTrue(screen.bonus_active)
        return screen

    def test_astronaut_collects_a_falling_alien_between_spawns(self):
        screen = self._bonus_screen()
        alien = sprites.EnemyBonus()
        alien.rect.center = screen.astronaut.rect.center
        screen.bonus_enemies.add(alien)
        screen.spawn_time = 1000  # no n'apareix cap de nou en aquest fotograma
        before = self.game.state.bonus_score
        screen.update_bonus()
        self.assertEqual(self.game.state.bonus_score, before + 10)

    def test_astronaut_moves_in_diagonal(self):
        screen = self._bonus_screen()
        screen.handle_input()  # buida la cua i deixa l'estat net
        pg.key.get_pressed = lambda: _Keys(pg.K_UP, pg.K_RIGHT)
        screen.handle_input()
        self.assertEqual((screen.astronaut.vx, screen.astronaut.vy), (0.5, -0.5))

    def test_a_tap_outside_the_continue_text_does_not_end_the_bonus(self):
        screen = self._bonus_screen()
        screen.handle_tap((100, 100))
        self.assertFalse(screen.tap)
        screen.handle_tap((450, 665))
        self.assertTrue(screen.tap)

    def test_finger_drag_moves_the_astronaut(self):
        screen = self._bonus_screen()
        self.game.touch_mode = True
        for name in ("get_pressed", "get_pos"):
            self.addCleanup(setattr, pg.mouse, name, getattr(pg.mouse, name))
        pg.mouse.get_pressed = lambda *a, **k: (True, False, False)
        pos = {"now": (300, 300)}
        pg.mouse.get_pos = lambda: pos["now"]
        screen.handle_input()
        pos["now"] = (400, 200)
        screen.handle_input()
        self.assertGreater(screen.astronaut.vx, 0)
        self.assertLess(screen.astronaut.vy, 0)


class PlayTest(ScreensTestCase):
    def test_win_score_depends_on_difficulty(self):
        # 2000 punts per nivell a 60 FPS, multiplicats per la dificultat.
        self.game.state.difficulty = "Normal"
        self.stop_after(2)
        with self.assertRaises(_Enough):
            asyncio.run(self.game.screens["Game"].run())
        self.assertEqual(self.game.state.win_score, 2800)

    def test_finishing_a_level_moves_to_the_next(self):
        play_module.WIN_SCORE_PER_LEVEL = {60: 1}  # es guanya al primer fotograma
        self.addCleanup(setattr, play_module, "WIN_SCORE_PER_LEVEL", {30: 1000, 60: 2000, 120: 4000})
        pg.key.get_pressed = lambda: _Keys(pg.K_SPACE)
        asyncio.run(self.game.screens["Game"].run())
        self.assertEqual(self.game.state.level, 2)
        self.assertEqual(self.game.status, "Game")

    def test_finishing_three_levels_leads_to_name_input(self):
        play_module.WIN_SCORE_PER_LEVEL = {60: 1}
        self.addCleanup(setattr, play_module, "WIN_SCORE_PER_LEVEL", {30: 1000, 60: 2000, 120: 4000})
        pg.key.get_pressed = lambda: _Keys(pg.K_SPACE)
        for _ in range(3):
            asyncio.run(self.game.screens["Game"].run())
        self.assertEqual(self.game.status, "End")

    def test_escape_abandons_the_game(self):
        pg.key.get_pressed = lambda: _Keys(pg.K_ESCAPE)
        asyncio.run(self.game.screens["Game"].run())
        self.assertEqual(self.game.status, "Game over")

    def test_after_finishing_it_restarts_at_level_1(self):
        self.game.state.level = 4
        self.game.state.lives = 1
        self.stop_after(2)
        with self.assertRaises(_Enough):
            asyncio.run(self.game.screens["Game"].run())
        self.assertEqual((self.game.state.level, self.game.state.lives), (1, 3))

    def test_new_game_does_not_keep_scores_of_the_previous_one(self):
        state = self.game.state
        state.level = 4
        state.level_scores = [1500, 2000, 3000]
        pg.key.get_pressed = lambda: _Keys(pg.K_ESCAPE)
        asyncio.run(self.game.screens["Game"].run())
        self.assertEqual(state.level_scores[1:], [0, 0])
        self.assertLess(state.all_score, 1000)

    def test_pause_freezes_the_game_and_resumes(self):
        screen = self.game.screens["Game"]
        self.stop_after(6)
        self.press(pg.K_p)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertTrue(screen.paused)
        self.assertEqual(screen.score_time, 1)  # la puntuació no avança en pausa
        self.assertEqual(len(screen.enemies), 0)

    def test_second_p_resumes(self):
        screen = self.game.screens["Game"]
        self.stop_after(3)
        self.press(pg.K_p)
        self.press(pg.K_p)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertFalse(screen.paused)
        self.assertGreater(screen.score_time, 1)

    def test_escape_works_while_paused(self):
        screen = self.game.screens["Game"]
        self.press(pg.K_p)
        pg.key.get_pressed = lambda: _Keys(pg.K_ESCAPE)
        asyncio.run(screen.run())
        self.assertEqual(self.game.status, "Game over")

    def test_shield_absorbs_one_hit(self):
        state = self.game.state
        screen = self.game.screens["Game"]
        # Es dona l'escut i s'hi posa un enemic a sobre de la nau.
        orig_update_play = screen.update_play

        def update_play():
            if state.collision_count == 0 and not hasattr(screen, "_given"):
                screen._given = True
                state.shield = True
                screen._enemy = play_module.Enemy()
                screen._enemy.rect.center = screen.ship.rect.center
                screen.enemies.add(screen._enemy)
            return orig_update_play()

        screen.update_play = update_play
        self.stop_after(3)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertFalse(state.shield)
        self.assertEqual((state.collision_count, state.lives), (0, 3))
        self.assertFalse(screen._enemy.alive() and screen._enemy in screen.enemies)

    def test_extra_life_is_capped(self):
        state = self.game.state
        screen = self.game.screens["Game"]
        state.level = 4  # nova partida: 3 vides
        orig = screen.update_powerups

        def update_powerups():
            if not hasattr(screen, "_given"):
                screen._given = True
                powerup = play_module.PowerUp("life")
                powerup.rect.center = screen.ship.rect.center
                screen.powerups.add(powerup)
                screen.all_sprites.add(powerup)
            orig()

        screen.update_powerups = update_powerups
        self.stop_after(3)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertEqual(state.lives, 4)

    def test_collision_starts_a_screen_shake_that_ends(self):
        screen = self.game.screens["Game"]
        orig = screen.update_play
        state = self.game.state

        def update_play():
            if not hasattr(screen, "_hit"):
                screen._hit = True
                enemy = play_module.Enemy()
                enemy.rect.center = screen.ship.rect.center
                screen.enemies.add(enemy)
            return orig()

        screen.update_play = update_play
        self.stop_after(60)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertEqual(state.collision_count > 0, True)
        self.assertEqual(screen.shake, 0)  # han passat més fotogrames que el tremolor

    def test_stars_scroll_and_stay_on_screen(self):
        screen = self.game.screens["Game"]
        self.stop_after(30)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        for x, y, speed in screen.stars:
            self.assertTrue(0 <= x < 1280 and 0 <= y < 720)


class EndlessTest(ScreensTestCase):
    def setUp(self):
        super().setUp()
        self.game.state.endless = True

    def test_start_menu_sets_the_mode(self):
        screen = self.game.screens["Start"]
        self.press(pg.K_m)
        asyncio.run(screen.run())
        self.assertTrue(self.game.state.endless)
        self.assertEqual(self.game.status, "Difficulty")
        self.press(pg.K_SPACE)
        asyncio.run(screen.run())
        self.assertFalse(self.game.state.endless)

    def test_level_never_ends_and_keeps_scoring(self):
        screen = self.game.screens["Game"]
        state = self.game.state
        play_module.WIN_SCORE_PER_LEVEL = {60: 3}  # al mode normal s'acabaria al tercer fotograma
        self.addCleanup(setattr, play_module, "WIN_SCORE_PER_LEVEL", {30: 1000, 60: 2000, 120: 4000})
        self.stop_after(30)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertEqual(state.level, 1)
        self.assertEqual(state.win_score, -1)
        self.assertGreater(state.all_score, 20)
        self.assertEqual(state.all_score, state.endless_score)  # sense bonificacions de nivell

    def test_spawn_rate_grows_with_time_up_to_a_limit(self):
        screen = self.game.screens["Game"]
        screen.spawn_step = 1.0
        steps = []
        for score_time in (0, play_module.ENDLESS_RAMP_FRAMES, 100 * play_module.ENDLESS_RAMP_FRAMES):
            screen.score_time = score_time
            steps.append(screen.current_spawn_step())
        self.assertEqual(steps, [1.0, 2.0, play_module.ENDLESS_MAX_RAMP])

    def test_normal_mode_keeps_a_constant_spawn_rate(self):
        screen = self.game.screens["Game"]
        self.game.state.endless = False
        screen.spawn_step = 0.5
        screen.score_time = 5000
        self.assertEqual(screen.current_spawn_step(), 0.5)

    def test_score_is_kept_after_a_hit_and_game_ends_without_lives(self):
        screen = self.game.screens["Game"]
        state = self.game.state
        state.level = 4
        state.lives = 1  # es reinicia a 3 en començar una partida nova
        hits = {"n": 0}
        orig = screen.update_play

        def update_play():
            if state.collision_count == 0 and hits["n"] < 2 and screen.score_time > 10:
                hits["n"] += 1
                state.lives = 1 if hits["n"] == 2 else state.lives
                enemy = play_module.Enemy()
                enemy.rect.center = screen.ship.rect.center
                screen.enemies.add(enemy)
            return orig()

        screen.update_play = update_play
        pg.key.get_pressed = lambda: _Keys(pg.K_r)  # reinicia després del primer impacte
        asyncio.run(screen.run())  # primer impacte: queden vides, es reinicia
        self.assertEqual(self.game.status, "Game")
        kept = state.endless_score
        self.assertGreater(kept, 10)
        asyncio.run(screen.run())  # el segon nivell continua amb la puntuació
        self.assertGreaterEqual(state.endless_score, kept)
        self.assertEqual(self.game.status, "End")  # sense vides, passa a escriure el nom


class XtremUnlockTest(ScreensTestCase):
    """L'Xtrem es desbloqueja en passar-se el Difícil i el progrés es conserva."""

    def _choose(self, key):
        self.press(key)
        self.press(pg.K_ESCAPE)  # surt si la tecla no ha fet res
        asyncio.run(self.game.screens["Difficulty"].run())

    def test_xtrem_is_locked_by_default(self):
        self.assertFalse(progress.is_xtrem_unlocked())
        self._choose(pg.K_x)
        self.assertEqual(self.game.status, "Start")  # ha acabat per l'ESC, no ha triat l'Xtrem
        self.assertNotEqual(self.game.state.difficulty, "Xtrem")

    def test_other_difficulties_are_always_available(self):
        self._choose(pg.K_h)
        self.assertEqual((self.game.status, self.game.state.difficulty), ("Game", "Hard"))

    def test_locked_xtrem_is_drawn_in_grey_with_a_hint(self):
        self.stop_after(3)
        with self.assertRaises(_Enough):
            asyncio.run(self.game.screens["Difficulty"].run())
        self.assertFalse(self.game.screens["Difficulty"].xtrem_unlocked)

    def test_unlocked_xtrem_can_be_chosen(self):
        progress.unlock_xtrem()
        self._choose(pg.K_x)
        self.assertEqual((self.game.status, self.game.state.difficulty), ("Game", "Xtrem"))

    def _finish_three_levels(self, difficulty, endless=False):
        play_module.WIN_SCORE_PER_LEVEL = {60: 1}
        self.addCleanup(setattr, play_module, "WIN_SCORE_PER_LEVEL", {30: 1000, 60: 2000, 120: 4000})
        self.game.state.difficulty, self.game.state.endless = difficulty, endless
        pg.key.get_pressed = lambda: _Keys(pg.K_SPACE)
        for _ in range(3):
            asyncio.run(self.game.screens["Game"].run())

    def test_finishing_hard_unlocks_xtrem_for_good(self):
        self._finish_three_levels("Hard")
        self.assertEqual(self.game.status, "End")
        self.assertTrue(self.game.state.xtrem_just_unlocked)
        self.assertTrue(progress.is_xtrem_unlocked())

    def test_finishing_other_difficulties_does_not_unlock(self):
        self._finish_three_levels("Normal")
        self.assertEqual(self.game.status, "End")
        self.assertFalse(progress.is_xtrem_unlocked())

    def test_score_screen_announces_the_unlock_once(self):
        self._finish_three_levels("Hard")
        screen = self.game.screens["Score"]
        self.press(pg.K_ESCAPE)
        asyncio.run(screen.run())
        self.assertFalse(self.game.state.xtrem_just_unlocked)

    def test_progress_survives_a_corrupt_or_unwritable_file(self):
        with open(paths.PROGRESS_PATH, "w") as file:
            file.write("no és json")
        with self.assertLogs("progress", "WARNING"):
            self.assertFalse(progress.is_xtrem_unlocked())
        os.remove(paths.PROGRESS_PATH)
        os.makedirs(paths.PROGRESS_PATH)  # un directori on hauria d'anar el fitxer
        with self.assertLogs("progress", "WARNING"):
            self.assertFalse(progress.unlock_xtrem())

    def test_web_storage_is_used_on_emscripten(self):
        store = {}

        class Storage:
            def getItem(self, key):
                return store.get(key)

            def setItem(self, key, value):
                store[key] = value

        original = progress.sys.platform
        progress.sys.platform = "emscripten"
        self.addCleanup(setattr, progress.sys, "platform", original)
        progress._web_storage = Storage
        self.addCleanup(delattr, progress, "_web_storage")
        self.assertFalse(progress.is_xtrem_unlocked())
        self.assertTrue(progress.unlock_xtrem())
        self.assertTrue(progress.is_xtrem_unlocked())
        self.assertFalse(os.path.exists(paths.PROGRESS_PATH))


class NoLivesTest(ScreensTestCase):
    def test_game_ends_by_itself_after_the_last_life(self):
        screen = self.game.screens["Game"]
        state = self.game.state
        state.level = 4  # partida nova
        orig = screen.update_play

        def update_play():
            if state.collision_count == 0 and screen.score_time > 5:
                state.lives = 1
                enemy = play_module.Enemy()
                enemy.rect.center = screen.ship.rect.center
                screen.enemies.add(enemy)
            return orig()

        screen.update_play = update_play
        asyncio.run(screen.run())  # cap tecla: abans es quedava parat per sempre
        self.assertEqual(self.game.status, "Game over")


class PageControlsTest(ScreensTestCase):
    def test_tap_texts_are_used_when_the_page_has_controls(self):
        self.assertFalse(self.game.tap_mode)
        self.game.page_controls = True
        self.assertTrue(self.game.tap_mode)

    def test_desktop_has_no_page_controls(self):
        self.assertFalse(self.game.read_page_controls())

    def test_escape_text_is_hidden_when_the_page_has_controls(self):
        self.assertGreater(self.game.escape_text.get_width(), 0)
        self.assertGreater(self.game.escape_rect.width, 0)
        self.game.page_controls = True
        self.assertEqual(self.game.escape_text.get_size(), (0, 0))
        self.assertFalse(self.game.escape_rect.collidepoint(950, 40))

    def test_no_rotate_hint_and_no_automatic_pause(self):
        screen = self.game.screens["Game"]
        self.game.read_page_controls = lambda: True
        self.stop_after(5)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertFalse(screen.paused)
        self.assertTrue(self.game.page_controls)

    def test_ship_follows_the_stick_smoothly_and_proportionally(self):
        screen = self.game.screens["Game"]
        self.game.page_controls = True
        self.game.read_page_controls = lambda: True
        self.game.read_stick_y = lambda: stick["y"]
        stick = {"y": 1.0}
        speeds = []
        real_flip = pg.display.flip

        def flip():
            speeds.append(screen.ship.vy)
            if len(speeds) == 20:
                stick["y"] = 0.0
            if len(speeds) >= 45:
                raise _Enough
            real_flip()

        pg.display.flip = flip
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertLess(speeds[0], 6)  # arrenca poc a poc
        self.assertEqual(max(speeds), 12)  # i arriba a la velocitat màxima
        self.assertEqual(speeds[-1], 0)  # frena sense quedar-se mogut
        self.assertTrue(all(abs(b - a) <= 4 for a, b in zip(speeds, speeds[1:])))

    def test_in_game_buttons_do_not_answer_when_the_page_has_controls(self):
        screen = self.game.screens["Game"]
        self.game.page_controls = True
        screen.paused = False
        screen.exit_requested = False
        screen.handle_tap(screen.pause_rect.center)
        screen.handle_tap(screen.exit_rect.center)
        self.assertFalse(screen.paused)
        self.assertFalse(screen.exit_requested)


class TouchTest(ScreensTestCase):
    def click(self, x, y):
        pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN, pos=(x, y), button=1))

    def test_tap_on_menu_option_acts_like_its_key(self):
        screen = self.game.screens["Start"]
        self.click(500, 570)  # primera opció, un cop el text ha acabat de pujar
        screen.update = lambda: setattr(screen, "y", 0)
        self.stop_after(6)
        asyncio.run(screen.run())
        self.assertEqual(self.game.status, "Difficulty")
        self.assertTrue(self.game.touch_mode)

    def test_mouse_click_does_not_type_when_keyboard_is_hidden(self):
        self.click(130, 370)  # on seria la "A" si el teclat es veiés
        self.click(500, 668)
        asyncio.run(self.game.screens["End"].run())
        self.assertEqual(self.game.state.name, "")

    def test_tap_on_escape_text_exits_a_screen(self):
        self.click(950, 40)
        asyncio.run(self.game.screens["Info"].run())
        self.assertEqual(self.game.status, "Start")

    def test_on_screen_keyboard_types_a_name(self):
        screen = self.game.screens["End"]
        self.game.touch_mode = True  # com al mòbil: ja s'ha tocat la pantalla abans
        x0, y0 = 120, 360
        for index in (0, 1, 2):  # A, B, C
            self.click(x0 + 80 * index + 10, y0 + 10)
        self.click(500, 660)  # "continua"
        asyncio.run(screen.run())
        self.assertEqual(self.game.state.name, "ABC")
        self.assertEqual(self.game.status, "Score")

    def test_ship_moves_like_the_finger_even_far_from_it(self):
        screen = self.game.screens["Game"]
        frame = {"n": 0}
        pg.mouse.get_pressed = lambda *a, **k: (True, False, False)
        # El dit comença a baix a l'esquerra (lluny de la nau, que és a dalt) i baixa 120 px.
        pg.mouse.get_pos = lambda: (100, 600 + min(frame["n"], 120))
        self.addCleanup(setattr, pg.mouse, "get_pressed", pg.mouse.get_pressed)
        self.game.touch_mode = True
        real_flip = pg.display.flip
        start = {}

        def flip():
            frame["n"] += 1
            start.setdefault("y", screen.ship.rect.centery)
            if frame["n"] >= 150:
                raise _Enough
            real_flip()

        pg.display.flip = flip
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        # La nau no salta al dit (y=600): només es mou aprox. 120 * guany cap avall.
        moved = screen.ship.rect.centery - start["y"]
        self.assertGreater(moved, 100)
        self.assertLess(screen.ship.rect.centery, 600)

    def test_releasing_the_finger_sets_a_new_origin(self):
        screen = self.game.screens["Game"]
        pg.mouse.get_pressed = lambda *a, **k: (False, False, False)
        self.addCleanup(setattr, pg.mouse, "get_pressed", pg.mouse.get_pressed)
        real_flip = pg.display.flip
        frame = {"n": 0}

        def flip():
            frame["n"] += 1
            if frame["n"] == 1:
                screen.touch_origin = (500, 300)  # com si el dit hagués estat a la pantalla
            if frame["n"] >= 3:
                raise _Enough
            real_flip()

        pg.display.flip = flip
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertIsNone(screen.touch_origin)

    def test_pause_and_exit_buttons(self):
        screen = self.game.screens["Game"]
        self.click(1230, 680)  # pausa
        self.stop_after(4)
        with self.assertRaises(_Enough):
            asyncio.run(screen.run())
        self.assertTrue(screen.paused)
        pg.display.flip = self._flip
        self.click(1160, 680)  # sortir
        asyncio.run(screen.run())
        self.assertEqual(self.game.status, "Game over")


if __name__ == "__main__":
    unittest.main()
