"""Entrada de la partida: teclat, tàctil (arrossegar i tocs), joystick de la pàgina i pausa."""
import math

import pygame as pg

from config import STICK_SMOOTHING, TOUCH_GAIN, TOUCH_MAX_SPEED


class PlayInputMixin:
    """Mètodes d'entrada de `PlayScreen`; fan servir els atributs que `run` deixa a la pantalla."""

    def handle_input(self):
        """Es mira l'estat del teclat; els esdeveniments serveixen per tancar la finestra i per la pausa."""
        state = self.game.state
        events = pg.event.get()
        if any(event.type == pg.QUIT for event in events):
            self.game.quit()
        self.tap = False
        self.game.update_page_controls()
        if not pg.mouse.get_pressed()[0]:
            self.touch_origin = None  # el proper toc fixa un origen nou
        for event in events:
            if event.type == pg.KEYDOWN and event.key == pg.K_p:
                self.toggle_pause()
            elif event.type == pg.MOUSEBUTTONDOWN:
                self.handle_tap(event.pos)
        if self.paused:
            return

        keys = pg.key.get_pressed()
        if self.score_time != state.win_score:
            if state.collision_count >= 1:
                self.ship.vy = 0
            elif self.game.touch_mode and pg.mouse.get_pressed()[0]:
                # Control relatiu: la nau es mou en vertical el que es mou el dit des d'on s'ha posat,
                # així el dit pot estar lluny de la nau i no la tapa.
                finger_y = pg.mouse.get_pos()[1]
                if self.touch_origin is None:
                    self.touch_origin = (finger_y, self.ship.rect.centery)
                finger_start, ship_start = self.touch_origin
                target = ship_start + TOUCH_GAIN * (finger_y - finger_start)
                offset = int(target - self.ship.rect.centery) // 3
                self.ship.vy = max(-TOUCH_MAX_SPEED, min(TOUCH_MAX_SPEED, offset))
            elif self.game.page_controls:
                # Joystick de la pàgina: velocitat proporcional (amb corba suau a prop del centre) i
                # inèrcia, perquè la nau no arrenqui ni freni de cop.
                stick = self.game.read_stick_y()
                target = TOUCH_MAX_SPEED * math.copysign(abs(stick) ** 1.5, stick)
                self.stick_speed += (target - self.stick_speed) * STICK_SMOOTHING
                self.ship.vy = round(self.stick_speed)
            elif keys[pg.K_w]:
                self.touch_origin = None
                self.ship.vy -= 1
            elif keys[pg.K_s]:
                self.ship.vy += 1
            else:
                self.ship.vy = 0
        else:
            self.ship.vy = 0
            self.move_astronaut(keys)

    @property
    def bonus_active(self):
        """Si és el joc bonus de l'astronauta (nivell 3 superat en dificultat Xtrem)."""
        state = self.game.state
        return (self.score_time == state.win_score and state.level == 3
                and state.difficulty == "Xtrem")

    def move_astronaut(self, keys):
        """Mou l'astronauta amb les fletxes (els dos eixos són independents) o amb el dit."""
        state = self.game.state
        astronaut = self.astronaut
        if self.bonus_active and self.game.touch_mode and pg.mouse.get_pressed()[0]:
            # Igual que la nau: es mou el que es mou el dit des d'on s'ha posat, en els dos eixos.
            finger = pg.mouse.get_pos()
            if self.touch_origin is None:
                self.touch_origin = (finger, astronaut.rect.center)
            (start_x, start_y), (astro_x, astro_y) = self.touch_origin
            target = (astro_x + TOUCH_GAIN * (finger[0] - start_x),
                      astro_y + TOUCH_GAIN * (finger[1] - start_y))
            # `Astronaut.update` mou el rectangle dues vegades per fotograma: aquí la meitat.
            limit = TOUCH_MAX_SPEED // 2
            astronaut.vx = max(-limit, min(limit, int(target[0] - astronaut.rect.centerx) // 6))
            astronaut.vy = max(-limit, min(limit, int(target[1] - astronaut.rect.centery) // 6))
            return
        # Acceleració de mig punt per fotograma, com a l'original, però cada eix per separat
        # (abans amb dues tecles només es mirava una i no es podia anar en diagonal).
        self.touch_origin = None
        if keys[pg.K_UP]:
            astronaut.vy -= 0.5
        elif keys[pg.K_DOWN]:
            astronaut.vy += 0.5
        else:
            astronaut.vy = 0
        if keys[pg.K_LEFT]:
            astronaut.vx -= 0.5
        elif keys[pg.K_RIGHT]:
            astronaut.vx += 0.5
        else:
            astronaut.vx = 0
        if keys[pg.K_l]:
            state.angle += 5

    def handle_tap(self, pos):
        """Un toc: botons de pausa i sortir, o bé "continua" / "reinicia" segons l'estat."""
        self.game.touch_mode = True
        # Amb els controls a la pàgina, els botons del joc no es veuen i no han de respondre.
        buttons = not self.game.page_controls
        if buttons and self.pause_rect.collidepoint(pos):
            self.toggle_pause()
        elif buttons and self.exit_rect.collidepoint(pos):
            self.exit_requested = True
        elif self.bonus_active and not self.game.next_text.get_rect(topleft=(400, 650)).collidepoint(pos):
            # Al joc bonus un toc és el principi d'un arrossegament; només "Tap to continue" continua.
            pass
        else:
            self.tap = True

    def toggle_pause(self):
        """Posa o treu la pausa; els sons s'aturen i es reprenen on eren."""
        self.paused = not self.paused
        if self.paused:
            pg.mixer.pause()
        else:
            pg.mixer.unpause()
