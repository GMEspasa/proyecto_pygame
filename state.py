"""Estat de la partida compartit entre pantalles."""


class GameState:
    def __init__(self):
        self.difficulty = "Easy"
        self.level = 1
        self.endless = False  # mode infinit: sense final, només compta la puntuació
        self.endless_score = 0  # puntuació que es conserva entre vides al mode infinit
        self.lives = 3
        self.collision_count = 0
        self.shield = False  # escut actiu: absorbeix el proper impacte
        self.bonus_score = 10
        self.angle = 0  # rotació de l'astronauta al joc bonus
        self.level_scores = [0, 0, 0]
        self.all_score = 0
        self.name = " "
        self.win_score = 0  # puntuació que cal assolir per acabar el nivell
        self.xtrem_just_unlocked = False  # s'acaba de desbloquejar l'Xtrem (es diu a la pantalla de puntuació)
