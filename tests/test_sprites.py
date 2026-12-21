"""Proves de la lògica dels sprites i de l'estat/configuració (sense pantalla ni so)."""
import os
import random
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import assets
import config
import sprites
from state import GameState


class SpritesTestCase(unittest.TestCase):
    def setUp(self):
        pg.init()
        pg.display.set_mode(config.SCREEN_SIZE)
        assets.clear_cache()
        random.seed(1)

    def tearDown(self):
        pg.quit()
        assets.clear_cache()


class SpecialEnemyTest(SpritesTestCase):
    def test_zigzag_moves_vertically_and_stays_on_screen(self):
        enemy = sprites.ZigzagEnemy()
        ys = set()
        for _ in range(200):
            enemy.update(*config.SCREEN_SIZE)
            ys.add(enemy.rect.centery)
            self.assertTrue(0 < enemy.rect.centery < config.SCREEN_SIZE[1])
        self.assertGreater(len(ys), 5)

    def test_chaser_approaches_the_ship_height(self):
        ship = sprites.SpaceShip(100, 350)
        enemy = sprites.ChaserEnemy(ship)
        enemy.rect.centery = 100
        for _ in range(30):
            enemy.update(*config.SCREEN_SIZE)
        self.assertGreater(enemy.rect.centery, 100)

    def test_comet_is_faster_than_a_normal_enemy(self):
        for _ in range(20):
            self.assertLess(sprites.CometEnemy().vx, min(sprites.ENEMY_SPEEDS))


class EnemyTest(SpritesTestCase):
    def test_spawns_off_screen_on_the_right_with_a_valid_speed(self):
        for _ in range(20):
            enemy = sprites.Enemy()
            self.assertEqual(enemy.rect.centerx, 1300)
            self.assertIn(enemy.vx, sprites.ENEMY_SPEEDS)
            self.assertTrue(50 <= enemy.rect.centery <= 700)
            self.assertTrue(40 <= enemy.rect.w <= 80)

    def test_is_removed_when_leaving_the_screen(self):
        group = pg.sprite.Group()
        enemy = sprites.Enemy()
        group.add(enemy)
        enemy.rect.centerx = -49
        enemy.vx = -1
        enemy.update(*config.SCREEN_SIZE)
        self.assertNotIn(enemy, group)

    def test_moves_by_its_speed(self):
        enemy = sprites.Enemy()
        x = enemy.rect.centerx
        enemy.update(*config.SCREEN_SIZE)
        self.assertEqual(enemy.rect.centerx, x + enemy.vx)


class EnemyBonusTest(SpritesTestCase):
    def test_falls_and_is_removed_below_the_screen(self):
        group = pg.sprite.Group()
        alien = sprites.EnemyBonus()
        group.add(alien)
        self.assertEqual(alien.rect.centery, 0)
        self.assertTrue(4 <= alien.vy <= 6)
        alien.rect.centery = 749
        alien.vy = 4
        alien.update(*config.SCREEN_SIZE)
        self.assertNotIn(alien, group)


class SpaceShipTest(SpritesTestCase):
    def test_is_kept_inside_the_vertical_limits(self):
        ship = sprites.SpaceShip(100, 300)
        ship.vy = -10000
        ship.update(*config.SCREEN_SIZE)
        self.assertEqual(ship.rect.centery, ship.rect.h // 2)
        ship.vy = 10000
        ship.update(*config.SCREEN_SIZE)
        self.assertEqual(ship.rect.centery, config.SCREEN_SIZE[1] - ship.rect.h // 2)

    def test_collision_returns_hits_and_starts_the_explosion(self):
        ship = sprites.SpaceShip(100, 300)
        enemy = sprites.Enemy()
        enemy.rect.center = ship.rect.center
        group = pg.sprite.Group(enemy)
        hits = ship.check_collision(group, 300)
        self.assertEqual(hits, [enemy])
        self.assertEqual(ship.collided, 1)
        self.assertEqual(ship.frame, 1)  # 300 ms >= 200 ms d'animació

    def test_no_collision_leaves_the_ship_untouched(self):
        ship = sprites.SpaceShip(100, 300)
        enemy = sprites.Enemy()
        group = pg.sprite.Group(enemy)  # surt a x=1300, lluny de la nau
        self.assertEqual(ship.check_collision(group, 300), [])
        self.assertEqual(ship.collided, 0)
        self.assertEqual(ship.frame, 0)

    def test_explosion_animation_stops_at_the_last_frame(self):
        ship = sprites.SpaceShip(100, 300)
        enemy = sprites.Enemy()
        enemy.rect.center = ship.rect.center
        group = pg.sprite.Group(enemy)
        for _ in range(30):
            ship.check_collision(group, 300)
        self.assertEqual(ship.frame, 8)
        self.assertIs(ship.image, ship.explosion_frames[8])

    def test_landing_stops_at_the_planet(self):
        ship = sprites.SpaceShip(100, 300)
        for _ in range(2000):
            ship.landing()
        self.assertEqual(ship.rect.centerx, 930)
        self.assertAlmostEqual(ship.rect.centery, 350, delta=2)  # la rotació arrodoneix el centre
        self.assertTrue(ship.sound_played)


class PlanetTest(SpritesTestCase):
    def test_enters_and_stops_at_x_1200(self):
        planet = sprites.Planet(1)
        self.assertEqual((planet.rect.centerx, planet.vx), (1600, -3))
        for _ in range(500):
            planet.update(*config.SCREEN_SIZE)
        self.assertEqual(planet.rect.centerx, 1200)

    def test_every_level_has_an_image(self):
        for level in config.LEVELS:
            self.assertIsNotNone(sprites.Planet(level).image)


class AstronautTest(SpritesTestCase):
    def test_is_kept_inside_the_screen(self):
        astronaut = sprites.Astronaut(100, 100)
        astronaut.vy = -10000
        astronaut.update(*config.SCREEN_SIZE)
        self.assertEqual(astronaut.rect.centery, astronaut.rect.h // 2)
        astronaut.vy = 10000
        astronaut.update(*config.SCREEN_SIZE)
        self.assertEqual(astronaut.rect.centery, config.SCREEN_SIZE[1] - astronaut.rect.h // 2)

    def test_collision_removes_the_aliens_it_touches(self):
        astronaut = sprites.Astronaut(100, 100)
        near, far = sprites.EnemyBonus(), sprites.EnemyBonus()
        near.rect.center = astronaut.rect.center
        far.rect.center = (1000, 600)
        group = pg.sprite.Group(near, far)
        self.assertEqual(astronaut.check_collision(group), [near])
        self.assertEqual(group.sprites(), [far])


class StateAndConfigTest(unittest.TestCase):
    def test_new_game_state_starts_clean(self):
        state = GameState()
        self.assertEqual((state.difficulty, state.level, state.lives), ("Easy", 1, 3))
        self.assertEqual(state.level_scores, [0, 0, 0])
        self.assertEqual(state.all_score, 0)

    def test_states_do_not_share_their_score_list(self):
        a, b = GameState(), GameState()
        a.level_scores[0] = 5
        self.assertEqual(b.level_scores, [0, 0, 0])

    def test_config_tables_are_consistent(self):
        self.assertEqual(sorted(config.LEVELS), [1, 2, 3])
        self.assertEqual(set(config.DIFFICULTY_MULTIPLIER), {"Easy", "Normal", "Hard", "Xtrem"})
        self.assertEqual(set(config.SPAWN_INTERVAL), set(config.WIN_SCORE_PER_LEVEL))
        self.assertIn(config.FPS, config.SPAWN_INTERVAL)
        self.assertEqual(set(config.LIVES_BONUS), {1, 2, 3})

    def test_level_resources_exist(self):
        from paths import resource_path
        for data in config.LEVELS.values():
            self.assertTrue(os.path.exists(resource_path(data["background"])))
            self.assertTrue(os.path.exists(resource_path(data["music"])))


if __name__ == "__main__":
    unittest.main()
