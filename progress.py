"""Progrés del jugador que es conserva entre partides: l'Xtrem es desbloqueja en passar-se el Difícil.

A l'escriptori es desa a `data/progress.json`; al navegador, al `localStorage` (el sistema de fitxers de
pygbag es perd en tancar la pàgina). Un error en llegir o escriure no ha de tombar el joc: s'avisa per
`logging` i l'Xtrem es queda com estava.
"""
import json
import logging
import os
import sys

import paths

log = logging.getLogger(__name__)

STORAGE_KEY = "spacex_xtrem_unlocked"


def _web_storage():
    """El `localStorage` del navegador (només a emscripten)."""
    import platform  # al navegador `platform.window` és el `window` de JavaScript
    return platform.window.localStorage


def is_xtrem_unlocked():
    try:
        if sys.platform == "emscripten":
            return str(_web_storage().getItem(STORAGE_KEY)) == "1"
        with open(paths.PROGRESS_PATH, encoding="utf-8") as file:
            return bool(json.load(file).get("xtrem_unlocked"))
    except FileNotFoundError:
        return False
    except (OSError, ValueError, AttributeError) as error:
        log.warning("No s'ha pogut llegir el progrés: %s", error)
        return False


def unlock_xtrem():
    """Desbloqueja l'Xtrem. Retorna `True` si s'ha pogut desar."""
    try:
        if sys.platform == "emscripten":
            _web_storage().setItem(STORAGE_KEY, "1")
        else:
            os.makedirs(os.path.dirname(paths.PROGRESS_PATH), exist_ok=True)
            with open(paths.PROGRESS_PATH, "w", encoding="utf-8") as file:
                json.dump({"xtrem_unlocked": True}, file)
    except (OSError, ValueError, AttributeError) as error:
        log.warning("No s'ha pogut desar el progrés: %s", error)
        return False
    return True
