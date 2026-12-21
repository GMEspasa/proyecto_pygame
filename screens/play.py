"""Pantalla de partida: un nivell per execució de `run`."""
import asyncio
import math
import random
import sys

import pygame as pg

import progress
from assets import load_image, load_sound
from config import (COLOR_SCORE, COLOR_SCORE2, DIFFICULTY_MULTIPLIER, FPS, LEVELS,
                    LIVES_BONUS, MAX_LIVES, POWERUP_INTERVAL, SCREEN_SIZE, SPECIAL_ENEMY_CHANCE,
                    SHAKE_FRAMES, STAR_COUNT,
                    DEATH_FRAMES, ENDLESS_MAX_RAMP, ENDLESS_RAMP_FRAMES,
                    TOUCH_EXIT_RECT, TOUCH_PAUSE_RECT, SPAWN_INTERVAL, VOLUME, WIN_SCORE_PER_LEVEL)
from sprites import (Astronaut, ChaserEnemy, CometEnemy, Enemy, EnemyBonus, Planet, PowerUp,
                     SpaceShip, ZigzagEnemy)
from screens.play_input import PlayInputMixin
from screens.play_render import BACKGROUND_WIDTH, PlayRenderMixin


class PlayScreen(PlayInputMixin, PlayRenderMixin):
    # Valor de partida perquè es pugui consultar abans del primer `run`.
    score_time = 1

    def __init__(self, game):
        self.game = game
        self.lives_image = load_image("images/lives.png")
        self.restart_text = game.font.render("<R> - Restart level", True, COLOR_SCORE)
        self.restart_text_touch = game.font.render("Tap to restart level", True, COLOR_SCORE)
        self.next_text_touch = game.font.render("Tap to continue", True, COLOR_SCORE)
        self.pause_text = game.font.render("PAUSE - <P> to continue", True, COLOR_SCORE)
        self.pause_text_touch = game.font.render("PAUSE - tap II to continue", True, COLOR_SCORE)
        self.pause_rect = pg.Rect(TOUCH_PAUSE_RECT)
        self.exit_rect = pg.Rect(TOUCH_EXIT_RECT)
        self.pause_button = game.font.render("II", True, COLOR_SCORE)
        self.exit_button = game.font.render("X", True, COLOR_SCORE2)
        self.level_names = {n: game.font.render(data["name"], True, COLOR_SCORE)
                            for n, data in LEVELS.items()}
        self.level_music = {n: load_sound(data["music"]) for n, data in LEVELS.items()}
        # Text de la puntuació: es conserva entre fotogrames, com a l'original.
        self.score_text = game.font.render("0", True, COLOR_SCORE)
        self.pickup_sound = load_sound("sounds/ping.wav")

    async def run(self):
        game = self.game
        state = game.state
        self.score_time = 1
        self.paused = False
        self.tap = False
        self.exit_requested = False
        self.touch_origin = None
        self.stick_speed = 0.0
        self.death_frames = 0
        self.powerup_time = POWERUP_INTERVAL[FPS]
        self.shake = 0
        # Generador propi: les estrelles no toquen la seqüència aleatòria del joc.
        rng = random.Random(7)
        self.stars = [[rng.randrange(SCREEN_SIZE[0]), rng.randrange(SCREEN_SIZE[1]),
                       rng.choice([1, 2, 3])] for _ in range(STAR_COUNT)]
        state.shield = False
        state.bonus_score = 0
        self.bg_x = 0

        pg.mixer.set_num_channels(3)
        self.clock = pg.time.Clock()
        # Al navegador no es pot fer espera activa.
        tick = self.clock.tick if sys.platform == "emscripten" else self.clock.tick_busy_loop

        self.ship = SpaceShip(100, 350)
        self.astronaut = Astronaut(660, 350)
        self.planets = pg.sprite.Group()
        self.enemies = pg.sprite.Group()
        self.bonus_enemies = pg.sprite.Group()
        self.powerups = pg.sprite.Group()
        self.all_sprites = pg.sprite.Group(self.ship)

        self.config_level()
        state.win_score = round(self.win_score_level * state.level * self.multiplier)
        if state.endless:
            state.win_score = -1  # no s'arriba mai: el nivell no s'acaba
            self.score_time = max(1, state.endless_score)  # continua amb la puntuació després d'un impacte

        finished = False
        while not finished:
            self.handle_input()
            tick(FPS)  # `tick_busy_loop` és més precís però gasta més CPU

            if self.paused:
                # En pausa no s'avança res; només es pot reprendre o sortir amb ESC.
                if pg.key.get_pressed()[pg.K_ESCAPE] or self.exit_requested:
                    pg.mixer.stop()
                    state.collision_count = 0
                    state.level = 5
                    finished = True
                self.render()
                await asyncio.sleep(0)
                continue

            if self.score_time != state.win_score:
                if self.update_play():
                    pg.mixer.stop()
                    state.collision_count = 0
                    finished = True

            if self.score_time == state.win_score:
                self.update_landing()
                if pg.key.get_pressed()[pg.K_SPACE] or self.tap:
                    state.level += 1
                    pg.mixer.stop()
                    finished = True
                if state.level == 3 and state.difficulty == "Xtrem":
                    self.update_bonus()

            self.all_sprites.update(*SCREEN_SIZE)
            self.update_scores()

            if pg.key.get_pressed()[pg.K_ESCAPE] or self.exit_requested:
                pg.mixer.stop()
                state.collision_count = 0
                state.level = 5
                finished = True
            self.render()
            await asyncio.sleep(0)  # cedeix el control al navegador (pygbag)

        if state.level == 4 and not state.endless and state.difficulty in ("Hard", "Xtrem"):
            # Passar-se el Difícil desbloqueja l'Xtrem per sempre.
            if not progress.is_xtrem_unlocked() and progress.unlock_xtrem():
                state.xtrem_just_unlocked = True
        if state.level == 4:
            game.status = "End"
        elif state.level == 5:
            game.status = "Game over"
        else:
            game.status = "Game"

    def config_level(self):
        state = self.game.state
        self.spawn_interval = SPAWN_INTERVAL[FPS]
        self.win_score_level = WIN_SCORE_PER_LEVEL[FPS]
        self.multiplier = DIFFICULTY_MULTIPLIER[state.difficulty]

        # Després d'acabar o abandonar una partida, torna a començar des del nivell 1.
        if state.level >= 4:
            state.level = 1
            state.lives = 3
            state.win_score = 0
            state.bonus_score = 0
            state.level_scores = [0, 0, 0]
            state.endless_score = 0
        if state.endless:
            state.level = 1  # el mode infinit fa servir el fons i la música del nivell 1

        level = state.level
        data = LEVELS[level]
        self.planets.add(Planet(level))
        self.spawn_left = math.inf if state.endless else data["enemies"]
        self.spawn_time = 0
        state.level_scores[level - 1] = 0
        music = self.level_music[level]
        music.play(-1)
        music.set_volume(VOLUME)
        self.spawn_step = data["spawn_speed"] * self.multiplier

    def update_play(self):
        """Partida en marxa: enemics, col·lisions, puntuació i fons.

        Retorna `True` si el jugador demana reiniciar el nivell.
        """
        state = self.game.state
        if state.endless and self.score_time > 0:
            state.endless_score = self.score_time
        self.spawn_time -= self.current_spawn_step()
        if self.spawn_time <= 0 and self.spawn_left > 0:
            self.spawn_left -= 1
            self.spawn_time = self.spawn_interval
            self.enemies.add(self.new_enemy())
            self.all_sprites.add(self.enemies)

        self.update_powerups()

        if state.shield:
            # L'escut destrueix l'enemic que toca la nau i es gasta.
            if pg.sprite.spritecollide(self.ship, self.enemies, True):
                state.shield = False
        else:
            for _ in self.ship.check_collision(self.enemies, FPS):
                state.collision_count += 1
                self.spawn_left = 0
                self.score_time = 0

        if state.collision_count == 1:
            self.shake = SHAKE_FRAMES

        if state.collision_count < self.score_time:
            self.score_time += 1
            for star in self.stars:
                star[0] = (star[0] - star[2] * 2) % SCREEN_SIZE[0]
            self.bg_x -= 2
            if self.bg_x <= -BACKGROUND_WIDTH:
                self.bg_x = 0

        if state.collision_count == 1:
            state.lives -= 1

        restart = (state.collision_count > 0 and state.lives >= 1
                   and (pg.key.get_pressed()[pg.K_r] or self.tap))
        if state.collision_count > 0 and state.lives < 1:
            # Sense vides: es veu l'explosió i la partida s'acaba (nom al mode infinit, game over als altres).
            self.death_frames += 1
            if self.death_frames >= DEATH_FRAMES:
                state.level = 4 if state.endless else 5
                restart = True
        self.score_text = self.game.font.render(str(self.score_time), True, COLOR_SCORE)
        return restart

    def current_spawn_step(self):
        """Velocitat d'aparició d'enemics; al mode infinit puja amb el temps fins a un màxim."""
        if not self.game.state.endless:
            return self.spawn_step
        # Cada ENDLESS_RAMP_FRAMES la cadència puja una vegada la inicial.
        return self.spawn_step * min(1 + self.score_time / ENDLESS_RAMP_FRAMES, ENDLESS_MAX_RAMP)

    def new_enemy(self):
        """Enemic normal o, de tant en tant, l'especial del nivell."""
        if random.random() < SPECIAL_ENEMY_CHANCE:
            state = self.game.state
            level = state.level
            if state.endless:
                # Al mode infinit l'enemic especial canvia amb el temps.
                level = 1 + self.score_time // ENDLESS_RAMP_FRAMES % 3
            if level == 1:
                return ZigzagEnemy()
            if level == 2:
                return ChaserEnemy(self.ship)
            return CometEnemy()
        return Enemy()

    def update_powerups(self):
        """Fa aparèixer i recollir bonus mentre la nau no ha xocat."""
        state = self.game.state
        if state.collision_count > 0:
            return
        self.powerup_time -= 1
        if self.powerup_time <= 0:
            self.powerup_time = POWERUP_INTERVAL[FPS]
            kinds = [kind for kind in PowerUp.KINDS
                     if (kind == "shield" and not state.shield)
                     or (kind == "life" and state.lives < MAX_LIVES)]
            if kinds:
                self.powerups.add(PowerUp(random.choice(kinds)))
                self.all_sprites.add(self.powerups)
        for powerup in pg.sprite.spritecollide(self.ship, self.powerups, True):
            self.pickup_sound.play()
            if powerup.kind == "shield":
                state.shield = True
            else:
                state.lives = min(state.lives + 1, MAX_LIVES)

    def update_landing(self):
        """Nivell superat: la nau aterra al planeta."""
        self.all_sprites.add(self.planets)
        self.ship.landing()

    def update_bonus(self):
        """Joc bonus de l'astronauta (nivell 3 en dificultat Xtrem)."""
        state = self.game.state
        self.all_sprites.add(self.astronaut)
        self.astronaut.rotate(state.angle)
        self.spawn_time -= self.spawn_step
        if self.spawn_time <= 0 and self.spawn_left > 0:
            self.spawn_left -= 1
            self.spawn_time = self.spawn_interval
            self.bonus_enemies.add(EnemyBonus())
            self.all_sprites.add(self.bonus_enemies)
        # Es comprova a cada fotograma: els extraterrestres que cauen també es poden recollir.
        for _ in self.astronaut.check_collision(self.bonus_enemies):
            state.bonus_score += 10

    def update_scores(self):
        state = self.game.state
        level = state.level
        if state.endless:
            state.level_scores = [state.endless_score, 0, 0]
            state.all_score = state.endless_score
            return
        if level in LEVELS:
            score = self.score_time + LEVELS[level]["base_score"]
            if level == 3:
                if state.lives in LIVES_BONUS:
                    state.level_scores[2] = score + LIVES_BONUS[state.lives]
            else:
                state.level_scores[level - 1] = score
        state.all_score = sum(state.level_scores) + state.bonus_score
