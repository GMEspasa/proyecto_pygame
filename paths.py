"""Rutes de recursos i de la base de dades, relatives a aquest fitxer."""
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "score.db")


def resource_path(relative):
    """Ruta absoluta d'un fitxer dins de `resources/`."""
    return os.path.join(BASE_DIR, "resources", relative)


def open_score_db():
    """Obre la base de puntuacions; la crea (carpeta i taula) si falta."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        'CREATE TABLE IF NOT EXISTS "score" ('
        '"id" INTEGER UNIQUE, "name" TEXT NOT NULL, "Total" INTEGER, '
        '"score1" INTEGER, "score2" INTEGER, "score3" INTEGER, '
        'PRIMARY KEY("id" AUTOINCREMENT))'
    )
    return conn
