"""Càrrega de recursos amb memòria cau: cada fitxer es llegeix una sola vegada."""
from functools import lru_cache

import pygame as pg

from paths import resource_path


@lru_cache(maxsize=None)
def load_image(name):
    """Imatge sense modificar; no s'ha de mutar perquè es comparteix."""
    return pg.image.load(resource_path(name))


@lru_cache(maxsize=None)
def load_sound(name):
    return pg.mixer.Sound(resource_path(name))


@lru_cache(maxsize=None)
def load_font(size):
    return pg.font.Font(resource_path("fonts/font.ttf"), size)


def clear_cache():
    """Descarta els recursos carregats; cal fer-ho si es reinicia pygame (`pg.quit()`)."""
    for loader in (load_image, load_sound, load_font):
        loader.cache_clear()
