"""Pantalla base: bucle d'esdeveniments comú a totes les pantalles menys la partida."""
import asyncio

import pygame as pg


class Screen:
    # Mil·lisegons fins a la sortida automàtica; `None` si no en té.
    timeout_ms = None
    # Estat al qual es passa en sortir si no se n'indica un altre.
    next_status = "Start"

    def __init__(self, game):
        self.game = game

    async def run(self):
        self.done = False
        self.status = self.next_status
        # Sortida automàtica: es comprova a mà perquè `pg.time.set_timer` no existeix al navegador (WASM).
        deadline = pg.time.get_ticks() + self.timeout_ms if self.timeout_ms else None
        self.enter()
        while not self.done:
            self.update()
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    self.game.quit()
                elif event.type == pg.KEYDOWN:
                    self.on_key(event)
                elif event.type == pg.MOUSEBUTTONDOWN:
                    self.on_click(event.pos)
            if deadline is not None and pg.time.get_ticks() >= deadline:
                deadline += self.timeout_ms
                self.on_timeout()
            self.draw()
            self.game.update_orientation()
            self.game.draw_rotate_hint()
            pg.display.flip()
            # Cedeix el control al navegador (pygbag); a l'escriptori no té cap efecte.
            await asyncio.sleep(0)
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

    def hotspots(self):
        """Zones tàctils: llista de `(rect, tecla, caràcter)`; un toc equival a prémer la tecla."""
        return [(self.game.escape_rect, pg.K_ESCAPE, "")]

    def on_click(self, pos):
        """Un toc (o clic) a una zona fa el mateix que la seva tecla."""
        for rect, key, char in self.hotspots():
            if rect.collidepoint(pos):
                pg.event.post(pg.event.Event(pg.KEYDOWN, key=key, unicode=char, mod=0))
                break
        self.game.touch_mode = True

    def on_timeout(self):
        self.finish()

    def draw(self):
        pass

    def leave(self):
        pass
