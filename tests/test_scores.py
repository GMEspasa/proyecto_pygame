"""Proves de la base de puntuacions SQLite, aïllada en una carpeta temporal."""
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import paths
import scores


class ScoresDatabaseTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._db = paths.DB_PATH
        paths.DB_PATH = os.path.join(self._tmp.name, "score.db")

    def tearDown(self):
        paths.DB_PATH = self._db
        self._tmp.cleanup()

    def test_empty_database_has_no_scores(self):
        self.assertEqual(scores.top_scores(), [])

    def test_saves_every_field(self):
        self.assertTrue(scores.save_score("Ana", 60, 10, 20, 30))
        with sqlite3.connect(paths.DB_PATH) as conn:
            row = conn.execute("SELECT name, total, score1, score2, score3 FROM score").fetchone()
        self.assertEqual(row, ("Ana", 60, 10, 20, 30))

    def test_limit_is_respected(self):
        for i in range(5):
            scores.save_score("P%d" % i, i, 0, 0, 0)
        self.assertEqual(len(scores.top_scores(limit=2)), 2)
        self.assertEqual(len(scores.top_scores(limit=10)), 5)
        self.assertEqual(scores.top_scores(limit=1), [("P4", 4)])

    def test_name_is_stored_literally_without_sql_injection(self):
        name = "x'); DROP TABLE score;--"
        self.assertTrue(scores.save_score(name, 1, 0, 0, 0))
        self.assertEqual(scores.top_scores(), [(name, 1)])

    def test_accepts_non_ascii_names(self):
        scores.save_score("Núria ñ", 7, 0, 0, 0)
        self.assertEqual(scores.top_scores(), [("Núria ñ", 7)])

    def test_scores_persist_between_connections(self):
        scores.save_score("A", 1, 0, 0, 0)
        scores.save_score("B", 2, 0, 0, 0)
        self.assertEqual(scores.top_scores(), [("B", 2), ("A", 1)])

    def test_clear_on_an_empty_database_succeeds(self):
        self.assertTrue(scores.clear_scores())
        self.assertEqual(scores.top_scores(), [])

    def test_a_failed_save_does_not_leave_partial_data(self):
        # `name` és NOT NULL: l'INSERT falla, es registra un avís i no queda cap fila.
        with self.assertLogs("scores", "WARNING"):
            self.assertFalse(scores.save_score(None, 1, 0, 0, 0))
        self.assertEqual(scores.top_scores(), [])

    def test_open_score_db_is_idempotent(self):
        scores.save_score("A", 1, 0, 0, 0)
        paths.open_score_db().close()  # reobrir no esborra ni duplica res
        self.assertEqual(scores.top_scores(), [("A", 1)])

    def test_unwritable_database_path_is_handled(self):
        os.makedirs(paths.DB_PATH)  # un directori on hauria d'anar el fitxer
        with self.assertLogs("scores", "WARNING"):
            self.assertFalse(scores.clear_scores())


if __name__ == "__main__":
    unittest.main()
