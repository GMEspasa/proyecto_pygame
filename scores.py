"""Puntuacions desades a SQLite.

Un error de la base de dades (fitxer bloquejat, disc ple, només lectura...) no ha de tombar el joc:
s'avisa per `logging` i les funcions retornen un valor neutre.
"""
import logging
import sqlite3
from contextlib import closing

from paths import open_score_db

log = logging.getLogger(__name__)


def save_score(name, total, score1, score2, score3):
    """Desa una puntuació. Retorna `True` si s'ha pogut desar."""
    try:
        with closing(open_score_db()) as conn, conn:  # `conn` com a context fa commit o rollback
            conn.execute(
                "INSERT INTO score (name, total, score1, score2, score3) VALUES (?, ?, ?, ?, ?);",
                (name, total, score1, score2, score3),
            )
    except (sqlite3.Error, OSError) as error:
        log.warning("No s'ha pogut desar la puntuació: %s", error)
        return False
    return True


def top_scores(limit=3):
    """Llista de `(nom, total)` ordenada de més a menys puntuació; buida si la base falla."""
    try:
        with closing(open_score_db()) as conn:
            return conn.execute(
                "SELECT name, total FROM score ORDER BY total DESC LIMIT ?;", (limit,)
            ).fetchall()
    except (sqlite3.Error, OSError) as error:
        log.warning("No s'ha pogut llegir el rànquing: %s", error)
        return []


def clear_scores():
    """Esborra totes les puntuacions. Retorna `True` si s'ha pogut fer."""
    try:
        with closing(open_score_db()) as conn, conn:
            conn.execute("DELETE FROM score;")
    except (sqlite3.Error, OSError) as error:
        log.warning("No s'han pogut esborrar les puntuacions: %s", error)
        return False
    return True
