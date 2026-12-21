# The SpaceX (Pygame)

Joc d'esquivar asteroides fet amb pygame: pilotes una nau a través de tres nivells (Braxis, Aiur i Tarsonis) i has d'arribar al planeta sense que els asteroides et destrueixin. És el projecte final del Bootcamp 0 (Python) de Keepcoding.

![Pantalla d'inici](docs/img/start.jpg)

## Com es juga

- Tens 3 vides. Cada impacte contra un enemic en treu una; si encara et queden vides, pots reprendre el nivell amb `R`.
- Cada nivell s'acaba en arribar a la puntuació de victòria: la nau aterra al planeta i amb `ESPAI` passes al nivell següent.
- Hi ha quatre dificultats (Easy, Normal, Hard, Xtrem). Com més alta, més enemics i més puntuació per guanyar. L'Xtrem comença bloquejat i es desbloqueja en passar-se el Difícil (nivells 1 a 3); es desa a `data/progress.json` a l'escriptori i al `localStorage` a la web. Per tornar-lo a bloquejar, esborra aquest fitxer.
- Al nivell 3 en Xtrem hi ha un joc bonus: un astronauta que has de moure per recollir extraterrestres.
- En acabar, escrius el teu nom i la puntuació es desa al Hall of Fame (SQLite, `data/score.db`, que es crea sola i no es versiona).

![Partida al nivell Braxis](docs/img/play.jpg)

### Controls

| Tecla | Acció |
| --- | --- |
| `W` / `S` | Mou la nau amunt / avall |
| `P` | Pausa i reprèn la partida |
| `R` | Reinicia el nivell després d'un impacte |
| `M` | Al menú d'inici: mode infinit (sense final, la dificultat puja sola) |
| `ESPAI` | Comença, continua o passa al nivell següent |
| `ESC` | Surt de la pantalla actual |
| `A`, `E`, `N`, `H`, `X` | Al Hall of Fame: totes les puntuacions o només Easy, Normal, Hard, Xtrem |
| `I`, `C`, `H` | Al menú: instruccions, crèdits, Hall of Fame |
| `E`, `N`, `H`, `X` | A la tria de dificultat: Easy, Normal, Hard, Xtrem |
| (bonus) | Agafa l'escut (cercle blau: absorbeix un impacte) i el cor (una vida extra, màxim 4) |
| Fletxes i `L` | Joc bonus: mou l'astronauta i el fa girar |

| Menú d'inici | Dificultat | Instruccions |
| --- | --- | --- |
| ![Menú d'inici](docs/img/start.jpg) | ![Tria de dificultat](docs/img/difficulty.jpg) | ![Instruccions](docs/img/info.jpg) |

## Instal·lació i execució

Cal Python 3.10 o superior. Dins d'un entorn virtual (recomanat):

```
python -m venv .venv
source .venv/bin/activate   # a Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

`requirements.txt` demana `pygame>=2.0`. El joc funciona des de qualsevol directori.

## Proves

```
python -m unittest discover -s tests -v
```

Les proves no necessiten pantalla ni so. En un servidor sense entorn gràfic, o per a captures automàtiques, defineix `SDL_VIDEODRIVER=dummy` i `SDL_AUDIODRIVER=dummy`. A GitHub, l'acció `Proves` les executa amb Python 3.10 i 3.13.

## Estructura

- `main.py`: classe `Game` i bucle principal.
- `screens/`: una classe per pantalla (menús, final de partida, nivell).
- `sprites.py`, `config.py`, `state.py`, `scores.py`, `assets.py`, `paths.py`: elements del joc, constants i nivells, estat de la partida, base de dades, recursos i rutes.
- `docs/DEUTE-TECNIC.md`: inventari de deute tècnic i pla de modernització.

## Històric del projecte

Aquest projecte té dues etapes diferenciades:

* **Etapa 1 · Versió original del bootcamp (juny–juliol 2020).** Projecte final del Bootcamp 0 de Keepcoding, escrit íntegrament per l'autor, picant el codi a mà i buscant informació per canals tradicionals (documentació, tutorials, fòrums). Queda fixada a l'etiqueta [`v1.0-bootcamp`](https://github.com/GMEspasa/proyecto_pygame/releases/tag/v1.0-bootcamp), corresponent a l'últim commit d'aquella etapa (`df9653e`, 6 de juliol de 2020).
* **Etapa 2 · Treball amb assistència d'IA (a partir de desembre de 2026).** Tots els commits posteriors a l'etiqueta s'han fet col·laborant amb Claude, un assistent d'IA.

Per veure exactament com era el joc abans de l'assistència d'IA: `git checkout v1.0-bootcamp`.

## Autor ✒️

* **Genís Moix** - *Proyecto final* - [GCatSword](https://github.com/GCatSword)

## Mòbil (navegador)

El joc es pot empaquetar per al navegador amb [pygbag](https://github.com/pygame-web/pygbag) (WebAssembly):

```
pip install pygbag
pygbag .
```

Obre `http://localhost:8000` des del mòbil (o publica la carpeta `build/web`). En fusionar a `master`, el workflow `pages.yml` el publica a GitHub Pages (cal activar-ho a Settings > Pages > Source: GitHub Actions). Controls tàctils:
arrossega el dit amunt i avall per moure la nau, toca el botó `II` per la pausa i `X` per sortir, i toca la pantalla per continuar o reiniciar el nivell. Als menús, toca el text de cada opció; al nom, hi ha un teclat en pantalla.
En vertical, el joc queda a dalt i a sota la pàgina mostra els controls: un joystick (mou la nau; al joc bonus també l'astronauta) i els botons de pausa i sortir. Estan a `web/touch_controls.html` i el workflow els afegeix amb `web/inject_controls.py`; per provar-ho en local, executa aquest script sobre `build/web/index.html` després de `pygbag --build .`. En horitzontal el joc ocupa tota la pantalla, com abans. El joc bonus de l'astronauta (nivell 3 Xtrem) es mou amb el joystick. El primer toc o clic activa els botons tàctils.
