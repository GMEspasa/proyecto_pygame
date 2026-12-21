import random

import pygame as pg

from assets import load_image, load_sound

VOLUME = 1

# Velocitats horitzontals possibles dels enemics (només provades a 60 FPS).
ENEMY_SPEEDS = [-9, -8, -7, -6]


class Enemy(pg.sprite.Sprite):
    vx = 0
    vy = 0

    def __init__(self):
        super().__init__()

        self.w = random.randint(40, 80)
        self.h = random.randint(40, 80)
        self.rect = pg.Rect(0, 0, self.w, self.h)

        rock = pg.transform.scale(load_image("images/rock.png"), (self.w, self.h))
        # Dibuixar-la sobre ella mateixa canvia l'alfa de les vores: es manté.
        rock.blit(rock, (0, 0))
        rock2 = pg.transform.scale(load_image("images/rock2.png"), (self.w, self.h))
        ufo = pg.transform.scale(load_image("images/ovni.png"), (self.w, self.h))
        self.image = random.choice([rock, rock2, ufo])
        self.reset()

    def reset(self):
        self.vx = random.choice(ENEMY_SPEEDS)
        self.vy = 0
        self.rect.centerx = 1300
        self.rect.centery = random.randint(50, 700)

    def update(self, limit_x, limit_y):
        self.rect.centerx += self.vx
        self.rect.centery += self.vy

        if self.rect.centerx <= -50:
            self.kill()


class ZigzagEnemy(Enemy):
    """Nivell 1: es mou amunt i avall mentre avança."""

    def reset(self):
        super().reset()
        self.vy = random.choice([-3, 3])
        self.ticks = 0

    def update(self, limit_x, limit_y):
        self.ticks += 1
        if self.ticks % 30 == 0:
            self.vy = -self.vy
        super().update(limit_x, limit_y)
        self.rect.centery = max(30, min(limit_y - 30, self.rect.centery))


class ChaserEnemy(Enemy):
    """Nivell 2: l'OVNI s'acosta a l'altura de la nau, lentament."""
    CHASE_SPEED = 2

    def __init__(self, target):
        self.target = target
        super().__init__()
        self.image = pg.transform.scale(load_image("images/ovni.png"), (self.w, self.h))

    def reset(self):
        super().reset()
        self.vx = random.choice([-5, -4])

    def update(self, limit_x, limit_y):
        # Només persegueix mentre és davant de la nau.
        if self.rect.centerx > self.target.rect.centerx:
            if self.rect.centery < self.target.rect.centery:
                self.vy = self.CHASE_SPEED
            elif self.rect.centery > self.target.rect.centery:
                self.vy = -self.CHASE_SPEED
            else:
                self.vy = 0
        else:
            self.vy = 0
        super().update(limit_x, limit_y)


class CometEnemy(Enemy):
    """Nivell 3: cometa molt ràpid."""

    def __init__(self):
        super().__init__()
        self.image = pg.transform.scale(load_image("images/rock2.png"), (self.w, self.h))

    def reset(self):
        super().reset()
        self.vx = random.choice([-15, -13])


class PowerUp(pg.sprite.Sprite):
    """Bonus que s'apropa per l'esquerra: `shield` protegeix d'un impacte, `life` dóna una vida."""
    SIZE = 40
    SPEED = -5
    KINDS = ("shield", "life")

    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.image = pg.Surface((self.SIZE, self.SIZE), pg.SRCALPHA, 32)
        if kind == "shield":
            center = (self.SIZE // 2, self.SIZE // 2)
            pg.draw.circle(self.image, (80, 160, 255, 120), center, self.SIZE // 2)
            pg.draw.circle(self.image, (180, 220, 255), center, self.SIZE // 2, 3)
        else:
            self.image.blit(pg.transform.scale(load_image("images/lives.png"),
                                               (self.SIZE, self.SIZE)), (0, 0))
        self.rect = self.image.get_rect()
        self.rect.centerx = 1300
        self.rect.centery = random.randint(50, 700)

    def update(self, limit_x, limit_y):
        self.rect.centerx += self.SPEED
        if self.rect.centerx <= -50:
            self.kill()


class SpaceShip(pg.sprite.Sprite):
    vx = 0
    vy = 0

    def __init__(self, x, y):
        super().__init__()
        self.w = 50
        self.h = 50
        self.angle = 0

        self.image = pg.Surface((self.w, self.h), pg.SRCALPHA, 32)
        self.rect = self.image.get_rect()
        self.image_ship = pg.transform.scale(load_image("images/nave.png"), (self.w, self.h))
        self.image.blit(self.image_ship, (0, 0))
        self.rect.x = x
        self.rect.y = y

        self.num_frames = 9
        self.frame = 0
        self.animation_time = 200
        self.current_time = 0
        self.sound_played = False
        self.collided = 0

        self.explosion_frames = [load_image("sprites/e_{}.png".format(i))
                                 for i in range(self.num_frames)]
        self.explosion_sound = load_sound("sounds/space_explosion.wav")
        self.win_sound = load_sound("sounds/pax6.wav")

    def update(self, limit_x, limit_y):
        self.rect.centerx += self.vx
        self.rect.centery += self.vy

        if self.rect.centery < self.rect.h // 2:
            self.rect.centery = self.rect.h // 2

        if self.rect.centery > limit_y - self.rect.h // 2:
            self.rect.centery = limit_y - self.rect.h // 2

    def landing(self):
        """Centra la nau, la gira mitja volta i l'acosta al planeta."""
        if self.rect.centery < 350:
            self.rect.centery += 4
        if self.rect.centery > 350:
            self.rect.centery -= 4

        self.angle += 1
        if self.angle <= 180:
            self.rotate()
        else:
            self.rect.centerx += 4
            if self.rect.centerx >= 930:
                self.rect.centerx = 930
                if not self.sound_played:
                    self.sound_played = True
                    self.win_sound.play()
                    self.win_sound.set_volume(VOLUME)

    def rotate(self):
        self.image = pg.transform.rotate(self.image_ship, self.angle)
        self.rect = self.image.get_rect(center=self.rect.center)

    def check_collision(self, group, dt):
        """Retorna els enemics que toquen la nau i anima l'explosió des de la primera col·lisió."""
        hits = pg.sprite.spritecollide(self, group, False)

        if len(hits) > 0:
            self.collided += 1

        if self.collided > 0:
            self.current_time += dt

            if not self.sound_played:
                self.sound_played = True
                self.explosion_sound.play()
                self.explosion_sound.set_volume(VOLUME)

            if self.current_time >= self.animation_time and self.frame <= 7:
                self.current_time = 0
                self.frame += 1

            self.image = self.explosion_frames[self.frame]

        return hits


class Planet(pg.sprite.Sprite):
    vx = 0
    vy = 0
    IMAGES = {1: "images/mercury.png", 2: "images/venus.png", 3: "images/earth.png"}

    def __init__(self, level):
        super().__init__()
        self.level = level
        self.rect = pg.Rect(0, 0, 500, 500)
        self.image = load_image(self.IMAGES[level])
        self.reset()

    def update(self, limit_x, limit_y):
        self.rect.centerx += self.vx
        self.rect.centery += self.vy

        if self.rect.centerx <= 1200:
            self.rect.centerx = 1200

    def reset(self):
        self.vx = -3
        self.vy = 0
        self.rect.centerx = 1600
        self.rect.centery = 350


class Astronaut(pg.sprite.Sprite):
    vx = 0
    vy = 0

    def __init__(self, x, y):
        super().__init__()
        self.w = 40
        self.h = 80

        self.image = pg.Surface((self.w, self.h), pg.SRCALPHA, 32)
        self.rect = self.image.get_rect()
        self.image_astronaut = pg.transform.scale(load_image("images/astronaut.png"), (self.w, self.h))
        self.image.blit(self.image_astronaut, (0, 0))
        self.rect.x = x
        self.rect.y = y

        self.ping = load_sound("sounds/ping.wav")

    def update(self, limit_x, limit_y):
        self.rect.top += self.vy
        self.rect.bottom += self.vy
        self.rect.left += self.vx
        self.rect.right += self.vx

        if self.rect.centery < self.rect.h // 2:
            self.rect.centery = self.rect.h // 2
        elif self.rect.centerx < self.rect.w // 2:
            self.rect.centerx = self.rect.w // 2

        if self.rect.centery > limit_y - self.rect.h // 2:
            self.rect.centery = limit_y - self.rect.h // 2
        elif self.rect.centerx > limit_x - self.rect.w // 2:
            self.rect.centerx = limit_x - self.rect.w // 2

    def rotate(self, angle):
        self.image = pg.transform.rotate(self.image_astronaut, angle)
        self.rect = self.image.get_rect(center=self.rect.center)

    def check_collision(self, group):
        """Retorna (i elimina del grup) els extraterrestres que toca."""
        hits = pg.sprite.spritecollide(self, group, True)
        if len(hits) > 0:
            self.ping.play()

        return hits


class EnemyBonus(pg.sprite.Sprite):
    vx = 0
    vy = 0

    def __init__(self):
        super().__init__()

        self.w = 50
        self.h = 50
        self.rect = pg.Rect(0, 0, self.w, self.h)

        self.image = pg.transform.scale(load_image("images/alien.png"), (self.w, self.h))
        # Dibuixar-la sobre ella mateixa canvia l'alfa de les vores: es manté.
        self.image.blit(self.image, (0, 0))
        self.reset()

    def reset(self):
        self.vx = 0
        self.vy = random.randint(4, 6)
        self.rect.centerx = random.randint(50, 1200)
        self.rect.centery = 0

    def update(self, limit_x, limit_y):
        self.rect.centerx += self.vx
        self.rect.centery += self.vy

        if self.rect.centery >= 750:
            self.kill()
