# The SpaceX v2.0

Modernització del projecte del Bootcamp 0 de Keepcoding (2020). El joc es juga igual que l'original (`v1.0-bootcamp`); canvia tot el que hi ha per sota.

## Novetats

- Funciona amb pygame 2 (`pygame>=2.0`) i Python 3.10 o superior; la 1.9.6 original ja no s'instal·la.
- Funciona des de qualsevol directori; la base `data/score.db` es crea sola si falta.
- Codi modular i en anglès: `main.py` (de 883 línies a 66), `screens/`, `sprites.py`, `state.py`, `config.py`, `scores.py`, `assets.py`, `paths.py`.
- Més robust: l'entrada del nom accepta només lletres i xifres, els errors de SQLite no tomben el joc i els temporitzadors no passen d'una pantalla a l'altra.
- 50 proves sense pantalla ni so, i una GitHub Action que les executa amb Python 3.10 i 3.13.
- README nou amb descripció, controls i captures, i `docs/DEUTE-TECNIC.md` amb l'inventari de deute.

## Canvis visibles

- En prémer una tecla, la nau i l'astronauta acceleren un punt menys en el primer fotograma (un sol camí per al teclat).
- Una partida nova ja no arrossega les puntuacions dels nivells de l'anterior.

## Coneguts

Sense dispositiu d'àudio el joc no arrenca; `Delete` al Hall of Fame esborra tot sense confirmar; `tick_busy_loop` ocupa un nucli de CPU. Vegeu `docs/DEUTE-TECNIC.md`.
