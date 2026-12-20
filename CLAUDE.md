# The SpaceX (pygame)

Joc d'esquivar asteroides amb pygame, projecte del Bootcamp 0 de Keepcoding (2020). `master` és la base; l'etiqueta `v1.0-bootcamp` és l'original sense IA i no es toca. Durant la Fase 1 el joc ha de funcionar exactament igual.

## Executar i verificar

- Joc: `python main.py` (funciona des de qualsevol directori; les rutes vénen de `paths.py`).
- Prova de fum, sense pantalla ni so: `python -m unittest discover -s tests -v`. Fer-la córrer abans de dir que una cosa funciona.
- `requirements.txt` demana `pygame>=2.0` (1.9.6 no s'instal·la amb Python 3.13).

## Estructura

- `main.py`: classe `Game`, una pantalla per mètode (`start_game`, `game_difficulty`, `loop_game`, `inpt`, `score_list`, `hall_of_fame`…). `main_loop` tria el mètode segons `self.status`.
- `paths.py`: rutes de recursos i obertura de la base de dades (la crea si falta).
- `sprites.py`: `SpaceShip`, `Enemy`, `Planet`, `Astronaut`, `EnemyBonus`.
- `resources/`: imatges, sons, tipografia. `data/score.db`: SQLite versionat, taula `score`.
- `docs/DEUTE-TECNIC.md`: inventari de deute i punt de partida del pla de la Fase 1.

## Convenis

- Codi nou (noms de variables, funcions, textos del joc) en anglès; comentaris en català. El castellà ve del bootcamp i ja no s'usa.
- El codi existent barreja castellà i anglès: es tradueix durant la neteja del pas 2, no abans.
- Un PR petit per pas del pla, amb la prova de fum en verd.
- Missatges de commit i PR en català.
- Un canvi de comportament visible (velocitats, puntuació, dificultat) només si es demana explícitament.

## Errors a no repetir

Afegeix aquí una línia cada cop que t'equivoquis.

- No escriguis rutes `./resources/...` ni `./data/...`: fes servir `resource_path()` i `open_score_db()` de `paths.py`. Les proves han de córrer també des d'un altre directori.
