"""Puntuacions desades a SQLite."""
from paths import open_score_db


def save_score(name, total, score1, score2, score3):
    conn = open_score_db()
    conn.execute(
        "INSERT INTO score (name, total, score1, score2, score3) VALUES (?, ?, ?, ?, ?);",
        (name, total, score1, score2, score3),
    )
    conn.commit()
    conn.close()


def top_scores(limit=3):
    """Llista de `(nom, total)` ordenada de més a menys puntuació."""
    conn = open_score_db()
    rows = conn.execute(
        "SELECT name, total FROM score ORDER BY total DESC LIMIT ?;", (limit,)
    ).fetchall()
    conn.close()
    return rows


def clear_scores():
    conn = open_score_db()
    conn.execute("DELETE FROM score;")
    conn.commit()
    conn.close()
