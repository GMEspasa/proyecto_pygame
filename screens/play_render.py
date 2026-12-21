"""Dibuix de la partida: fons, sprites, marcadors, textos d'estat i tremolor."""
import random

import pygame as pg

from config import COLOR_SCORE, COLOR_SCORE2, LEVELS, SHAKE_AMPLITUDE

BACKGROUND_WIDTH = 2560


class PlayRenderMixin:
    """Mètode de dibuix de `PlayScreen`; llegeix els atributs que `run` deixa a la pantalla."""

    def render(self):
        game = self.game
        state = game.state
        screen = game.screen
        level = state.level
        won = self.score_time == state.win_score

        if level in LEVELS:
            background = game.backgrounds[level]
            screen.blit(background, (self.bg_x, 0))
            screen.blit(background, (self.bg_x + BACKGROUND_WIDTH, 0))
            for x, y, speed in self.stars:
                pg.draw.rect(screen, (255, 255, 255), (x, y, speed, speed))

        self.all_sprites.draw(screen)
        if state.shield and state.collision_count == 0:
            pg.draw.circle(screen, (180, 220, 255), self.ship.rect.center, 38, 3)

        screen.blit(game.score_label, (10, 20))
        screen.blit(self.score_text, (150, 20))
        screen.blit(game.escape_text, (900, 20))

        for i in range(state.lives):
            screen.blit(self.lives_image, (270 + 70 * i, -10))

        if level in LEVELS:
            # Es veu la puntuació final del nivell (vermell) a partir del fotograma següent.
            self.score_text = game.font.render(str(state.level_scores[level - 1]), True, COLOR_SCORE2)
            screen.blit(self.level_names[level], (550, 20))

        if won:
            screen.blit(self.next_text_touch if game.touch_mode else game.next_text, (400, 650))
            if level == 3 and state.difficulty == "Xtrem":
                bonus = game.font.render(str(state.bonus_score), True, COLOR_SCORE)
                screen.blit(bonus, (150, 60))
        if state.collision_count > 0 and state.lives >= 1:
            screen.blit(self.restart_text_touch if game.touch_mode else self.restart_text, (500, 500))
        if game.touch_mode and not game.page_controls:
            screen.blit(self.pause_button, self.pause_button.get_rect(center=self.pause_rect.center))
            screen.blit(self.exit_button, self.exit_button.get_rect(center=self.exit_rect.center))
        if self.paused:
            screen.blit(self.pause_text_touch if game.touch_mode else self.pause_text, (400, 330))
        elif self.shake > 0:
            # Tremolor: es desplaça el fotograma ja dibuixat uns píxels.
            self.shake -= 1
            offset = (random.randint(-SHAKE_AMPLITUDE, SHAKE_AMPLITUDE),
                      random.randint(-SHAKE_AMPLITUDE, SHAKE_AMPLITUDE))
            screen.blit(screen.copy(), offset)

        pg.display.flip()
