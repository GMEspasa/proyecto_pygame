"""Constants del joc: colors, pantalla, nivells i dificultats."""
import pygame as pg

SCREEN_SIZE = (1280, 720)
FPS = 60
VOLUME = 0.5

BLACK = (0, 0, 0)
COLOR_SCORE = (204, 153, 0)
COLOR_SCORE2 = (204, 0, 0)
COLOR_START = (51, 133, 255)

COLOR_EASY = (81, 186, 26)
COLOR_NORMAL = (189, 210, 30)
COLOR_HARD = (228, 138, 33)
COLOR_XTREM = (228, 33, 33)
COLOR_LOCKED = (110, 110, 110)  # opció bloquejada al menú de dificultat

# Cada dificultat multiplica la velocitat d'aparició d'enemics i la puntuació de victòria.
DIFFICULTY_MULTIPLIER = {"Easy": 1, "Normal": 1.4, "Hard": 1.6, "Xtrem": 1.8}

# Els valors depenen dels fotogrames per segon (només el 60 està provat).
SPAWN_INTERVAL = {30: 5, 60: 10, 120: 20}
WIN_SCORE_PER_LEVEL = {30: 1000, 60: 2000, 120: 4000}

# Dades de cada nivell. `spawn_speed` es multiplica pel multiplicador de dificultat.
LEVELS = {
    1: {"name": "Braxis", "background": "images/fondo444.jpg", "music": "sounds/pax3.wav",
        "enemies": 400, "spawn_speed": 0.1, "base_score": 500},
    2: {"name": "Aiur", "background": "images/fondo555.jpg", "music": "sounds/pax5.wav",
        "enemies": 600, "spawn_speed": 0.2, "base_score": 1000},
    3: {"name": "Tarsonis", "background": "images/fondo3.jpg", "music": "sounds/pax8.wav",
        "enemies": 1200, "spawn_speed": 0.3, "base_score": 1500},
}

# Bonificació del nivell 3 segons les vides que queden.
LIVES_BONUS = {3: 600, 2: 400, 1: 200}

# Bonus que cauen durant el nivell (escut i vida extra): fotogrames entre aparicions.
POWERUP_INTERVAL = {30: 300, 60: 600, 120: 1200}
# Màxim de vides; més no hi caben a la pantalla.
MAX_LIVES = 4

# Probabilitat que un enemic que apareix sigui l'especial del nivell (zigzag, perseguidor, cometa).
SPECIAL_ENEMY_CHANCE = 0.2

# Efectes visuals: estrelles del fons i tremolor en xocar (en fotogrames).
STAR_COUNT = 60
SHAKE_FRAMES = 20
SHAKE_AMPLITUDE = 8

# Controls tàctils: botons de la partida (pausa i sortir) i velocitat màxima en seguir el dit.
TOUCH_PAUSE_RECT = (1200, 655, 60, 50)
TOUCH_EXIT_RECT = (1130, 655, 60, 50)
TOUCH_MAX_SPEED = 12

# Mode infinit: cada tants fotogrames la cadència d'enemics creix una vegada la velocitat inicial,
# fins a un màxim (multiplicador), i l'enemic especial canvia com si s'avancés de nivell.
ENDLESS_RAMP_FRAMES = 1800
ENDLESS_MAX_RAMP = 4
# Fotogrames que es veu l'explosió en perdre l'última vida, abans del nom (infinit) o del game over.
DEATH_FRAMES = 120

# Control tàctil relatiu: la nau es mou el que es mou el dit (per aquest factor), vingui d'on vingui.
TOUCH_GAIN = 1.5
# Buffer de so al navegador: més gran evita els cruixits si un fotograma triga massa (més latència).
WEB_AUDIO_BUFFER = 4096
# Consulta CSS que activa els controls tàctils de la pàgina web (mòbil en vertical); ha de ser
# la mateixa que `web/touch_controls.html`.
WEB_CONTROLS_QUERY = "(pointer: coarse) and (orientation: portrait)"
# Part de la diferència entre la velocitat desitjada i l'actual que es recorre a cada fotograma amb el joystick.
STICK_SMOOTHING = 0.25
