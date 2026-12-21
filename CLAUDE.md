# The SpaceX (pygame)

Joc d'esquivar asteroides amb pygame, projecte del Bootcamp 0 de Keepcoding (2020). `master` és la base; l'etiqueta `v1.0-bootcamp` és l'original sense IA i no es toca. Durant la Fase 1 el joc ha de funcionar exactament igual.

## Executar i verificar

- Joc: `python main.py` (funciona des de qualsevol directori; les rutes vénen de `paths.py`).
- Prova de fum, sense pantalla ni so: `python -m unittest discover -s tests -v`. Fer-la córrer abans de dir que una cosa funciona. La CI també mesura la cobertura (`coverage run -m unittest discover -s tests`, mínim 90 %).
- Partides simulades: `python tools/playtest_bot.py [carpeta]` (amb `BOT_REACTION`/`BOT_HORIZON` el bot és més o menys hàbil) juga els 3 nivells, les 4 dificultats, el bonus Xtrem i el mode infinit amb un bot; desa captures i `report.txt` (tarda uns minuts).
- `requirements.txt` demana `pygame>=2.0` (1.9.6 no s'instal·la amb Python 3.13).

## Estructura

- `main.py`: classe `Game` (finestra, fonts, textos compartits) i `main_loop`, que executa la pantalla de `self.screens[self.status]`.
- `screens/`: una classe per pantalla. `base.py` (`Screen`, bucle comú), `menus.py` (inici, dificultat, instruccions, crèdits), `end.py` (game over, nom, puntuació, Hall of Fame), `play.py` (`PlayScreen`, un nivell per `run`), amb l'entrada a `play_input.py` i el dibuix a `play_render.py` (mixins).
- `state.py`: `GameState`, estat de la partida compartit entre pantalles. `config.py`: constants i taules de nivells. `scores.py`: SQLite. `assets.py`: càrrega de recursos amb memòria cau.
- `paths.py`: rutes de recursos i obertura de la base de dades (la crea si falta). `progress.py`: l'Xtrem es desbloqueja en passar-se el Difícil (`data/progress.json` a l'escriptori, `localStorage` a la web).
- `sprites.py`: `SpaceShip`, `Enemy`, `Planet`, `Astronaut`, `EnemyBonus`.
- `resources/`: imatges, sons, tipografia. `data/score.db`: SQLite local (ignorat per git, es crea sola en desar la primera puntuació), taula `score`.
- `docs/DEUTE-TECNIC.md`: inventari de deute i punt de partida del pla de la Fase 1.

## Convenis

- Codi (noms de variables, funcions, mètodes, proves, textos del joc) en anglès; comentaris i docstrings en català. El castellà ve del bootcamp i ja no s'usa.
- Tot el codi ja és en anglès (pas 2 fet). No tornis a introduir noms en castellà.
- Un PR petit per pas del pla, amb la prova de fum en verd.
- Missatges de commit i PR en català.
- Un canvi de comportament visible (velocitats, puntuació, dificultat) només si es demana explícitament.

## Errors a no repetir

Afegeix aquí una línia cada cop que t'equivoquis.

- No escriguis rutes `./resources/...` ni `./data/...`: fes servir `resource_path()` i `open_score_db()` de `paths.py`. Les proves han de córrer també des d'un altre directori.
- Un refactor "sense canvi de comportament" es comprova comparant fotogrames amb la versió anterior (mateixa llavor de `random`, entrada simulada, hash de la pantalla a cada `flip`), no només amb les proves. Així es veuen coses com que `self.image.blit(self.image, ...)` no és codi mort: canvia l'alfa de les vores.
- La memòria cau d'`assets.py` s'ha de buidar (`assets.clear_cache()`) si es fa `pg.quit()` i `pg.init()` a les proves; si no, `Font` i `Sound` antics fan caure Python (segfault).
- No facis servir `chr(event.key)` per escriure text: fes servir `event.unicode` (buit a les tecles especials) i comprova que té un sol caràcter, perquè `"" in "ABC"` és `True`.
- Les funcions de `scores.py` no deixen sortir errors de SQLite: capturen `sqlite3.Error` i `OSError` (mai `except:` buit) i avisen per `logging`. Una prova de la base trencada es fa posant un directori on hauria d'anar `score.db`.
