"""Pantalla base: bucle d'esdeveniments comú a totes les pantalles menys la partida."""
import pygame as pg

from config import TIMER_EVENT


class Screen:
    # Mil·lisegons fins a la sortida automàtica; `None` si no en té.
    timeout_ms = None
    # Estat al qual es passa en sortir si no se n'indica un altre.
    next_status = "Start"

    def __init__(self, game):
        self.game = game

    def run(self):
        self.done = False
        self.status = self.next_status
        if self.timeout_ms:
            pg.time.set_timer(TIMER_EVENT, self.timeout_ms)
        self.enter()
        while not self.done:
            self.update()
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    self.game.quit()
                elif event.type == TIMER_EVENT:
                    self.on_timeout()
                elif event.type == pg.KEYDOWN:
                    self.on_key(event)
            self.draw()
            pg.display.flip()
        # Un temporitzador viu (o un esdeveniment ja en cua) tancaria la pantalla següent.
        pg.time.set_timer(TIMER_EVENT, 0)
        pg.event.clear(TIMER_EVENT)
        self.leave()
        self.game.status = self.status

    def finish(self, status=None):
        """Marca la sortida; el bucle acaba en acabar de processar els esdeveniments."""
        if status is not None:
            self.status = status
        self.done = True

    # Ganxos que les pantalles poden sobreescriure.
    def enter(self):
        pass

    def update(self):
        pass

    def on_key(self, event):
        if event.key == pg.K_ESCAPE:
            self.finish()

    def on_timeout(self):
        self.finish()

    def draw(self):
        pass

    def leave(self):
        pass
