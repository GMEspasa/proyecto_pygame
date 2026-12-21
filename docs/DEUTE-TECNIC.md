# Inventari de deute tècnic (punt de partida)

Estat del codi a `master` abans de la Fase 1 (commit `16b35c8`). Servirà per comparar-lo amb el balanç final del pas 6.
Càrrega assumida: un sol jugador en local, una sola instància del joc, sense xarxa.

## Deute marcat (`shortcut:`)

0 marcadors, 0 sense trigger. Cap drecera està anotada al codi, així que el deute real és el de les troballes de sota.

## Què fa el repo

Joc d'esquivar asteroides en pygame (1280x720, 3 nivells, 4 dificultats, bonus d'astronauta a Xtrem). Les puntuacions es guarden en SQLite (`data/score.db`). Fitxers: `main.py` (883 línies, classe `Game`) i `sprites.py` (255 línies).

## Cal arreglar

1. **Pygame 1.9.6 no s'instal·la** (`requirements.txt`)
   - Problema: amb Python 3.13 `pip install pygame==1.9.6` falla en compilar. Comprovat. Amb pygame 2.6.1 el joc arrenca i dibuixa (vegeu `tests/test_smoke.py`).
   - Arreglar: pas 1, passar a pygame 2.
2. **Rutes relatives al directori actual** (`main.py` i `sprites.py`, tot `"./resources/..."` i `'./data/score.db'`)
   - Problema: si s'executa des d'una altra carpeta, el joc peta en carregar la primera imatge.
   - Arreglar: pas 1, construir les rutes amb `__file__`.
3. **Si no hi ha `data/score.db`, el joc peta en desar puntuació** (`main.py:610`, `:744`)
   - Problema: `sqlite3.connect` crea un fitxer buit sense taula `score` i l'`INSERT` falla amb `no such table`. L'esquema només viu dins del `.db` versionat.
   - Arreglar: pas 3, `CREATE TABLE IF NOT EXISTS` en arrencar.
4. **`except:` buit amagant errors** (`main.py:654`, `:783`)
   - Problema: a més de l'`IndexError` esperat (menys de 3 puntuacions), amaga qualsevol altre error. Tampoc mostra les files que sí que hi ha: si només hi ha 1 puntuació, no es veu cap, perquè les 3 línies s'escriuen en seqüència dins del mateix `try`.
   - Arreglar: pas 3, iterar sobre les files reals.
5. **Entrada de nom amb `chr(event.key)`** (`main.py:571`)
   - Problema: les tecles especials (fletxes, F1…) tenen codis enormes i `chr()` pot fallar amb `ValueError` en codis fora de rang. A més, `intro` només es defineix en sortir per `SPACE` o `ESC`; en sortir per `QUIT` es crida `sys.exit` abans, però el flux és fràgil.
   - Arreglar: pas 3, fer servir `event.unicode`.
6. **`handlenEvent` barreja estat i teclat** (`main.py:146-202`)
   - Problema: el nom està mal escrit, té `return False` fix (el `gameover = self.handlenEvent()` sempre és `False`) i la mateixa lògica de moviment és a l'`event` i a `get_pressed()`. A més `self.score_time` només existeix després de `loop_game`.
   - Arreglar: pas 3, un sol camí per al teclat.
7. **Estat compartit al `Game` sense inicialitzar** (`self.difficulty`, `self.score_time`, `self.all_score`, `self.x`… només es creen en altres mètodes)
   - Problema: l'ordre dels mètodes importa; si no, `AttributeError`. Exemple: `all_score` no existeix si es va a `game_over` sense jugar (no passa avui, però qualsevol canvi ho pot trencar).
   - Arreglar: pas 2, inicialitzar-ho tot a `__init__`.
8. **Sense proves ni CI**
   - Només hi ha la prova de fum afegida en aquest pas. La lògica de puntuació, col·lisions i SQLite no té cap prova.
   - Arreglar: pas 4.

## Convé arreglar

9. **Recursos carregats dins de bucles o constructors** (`sprites.py:25-27` carrega 3 imatges per cada enemic; `sprites.py:118` recarrega 9 imatges d'explosió a cada fotograma de la col·lisió; `sprites.py:173-177` carrega el planeta en cada `reset`)
   - Problema: lectures de disc repetides al bucle principal. Avui el joc va bé, però és la causa més probable de tirades si s'afegeixen més enemics.
   - Arreglar: pas 2, carregar un cop (caché a nivell de mòdul).
10. **Codi repetit a `main.py`** (`self.live1/2/3` són la mateixa imatge; els tres `if contador_nivel` repetits a `render`, `config_levels` i `loop_game`; els 4 blocs `if event.key == K_e/K_n/K_h/K_x` a `game_difficulty`; els `text_info1..7`)
    - Arreglar: pas 2, taules de dades i bucles.
11. **`main.py` fa massa coses** (883 línies, un `Game` amb totes les pantalles, la partida i la base de dades)
    - Arreglar: pas 2, separar pantalles, partida i puntuacions.
12. **Sons reiniciats cada fotograma** (`main.py:505-506`, `:467-468`, `:800-801`)
    - Problema: `play(-1)` es crida dins del bucle de la pantalla; amb un sol canal és inofensiu, però depèn d'això i pot reiniciar la música.
    - Arreglar: pas 2, cridar-ho un cop abans del bucle.
13. **Temporitzadors d'`USEREVENT+1` compartits** (`pg.time.set_timer` a cada pantalla)
    - Problema: el temporitzador d'una pantalla pot arribar a la següent i sortir-ne abans d'hora.
    - Arreglar: pas 3, aturar-lo en sortir (`set_timer(..., 0)`).
14. **Mides màgiques i `FPS60/30/120`** (`sprites.py:7-9`, `main.py:255-264`, `:373-374`)
    - Problema: la velocitat depèn dels fotogrames, i canviar `FPS` desquadra la dificultat. Només el 60 està provat.
    - Arreglar: documentar-ho al pas 2 i deixar-ho tal com és (canviar-ho canviaria el joc).

## Per netejar

15. **Codi mort** (`sprites.py`: `Planet.LoadImages`, `Planet.w/h`, `Enemy.image2/3` buides abans de carregar, `self.image.blit(self.image, (0,0))` que dibuixa la imatge sobre ella mateixa; `from pygame.locals import *` i `import sys, random` no usats; `main.py:348` línia comentada; `Game.contador_sonido`, `self.y`, `intro = 0` a `credits`)
    - Arreglar: pas 2.
16. **`import *`** (`main.py:2`, `:4`, `sprites.py:2`): amaga d'on ve cada nom. Pas 2.
17. **`tick_busy_loop(FPS)`** (`main.py:349`): ocupa un nucli de CPU al 100 % per ser més precís. `tick` bastaria. Canviar-ho no canvia el joc visible, però és decisió de l'autor.

## Resum

17 troballes, 8 de les quals de robustesa (1-8). Línies que es podrien eliminar al pas 2: unes 120-150, sense dependències.
Veredicte: no hi ha errors que facin perdre dades. Primer de tot el pas 1 (pygame 2 i rutes), que és el que impedeix que arrenqui en una màquina nova.

No comprovat: el balanç dels nivells i la jugabilitat (no s'ha jugat); l'execució amb pygame 1.9.6 (no s'instal·la en aquest entorn).

## Estat després del pas 2

Fet al pas 2 (PR 4 i següent): 7 (estat inicialitzat a `GameState`), 9 (recursos amb memòria cau), 10, 11, 15 (codi mort, excepte `self.image.blit(self.image, ...)`, que no és mort: canvia l'alfa de les vores) i 16 (`import *`). Tot el codi és en anglès.
Queden: 1 i 2 ja fets al pas 1; 3, 4, 5, 6 i 13 al pas 3; 8 al pas 4; 12 només a mitges (la música de Start i Difficulty comença un cop en entrar; la de Game over es repeteix com abans); 14 i 17 es deixen com són (canviarien el joc).
Nota sobre el punt 4: amb menys de 3 puntuacions ja es dibuixaven les files existents; ara s'itera sobre les files reals.

## Estat després del pas 3

Fet: 3 (la base es crea sola amb `CREATE TABLE IF NOT EXISTS`; ja ho feia el pas 2), 4 (cap `except:` buit; `scores.py` només captura `sqlite3.Error` i `OSError`, avisa per `logging` i el joc continua), 5 (el nom s'escriu amb `event.unicode`; les tecles especials s'ignoren), 6 (`PlayScreen.handle_input` només llegeix `get_pressed()`; els esdeveniments només serveixen per a `QUIT`) i 13 (`Screen.run` atura el temporitzador i buida els seus esdeveniments en sortir).
Canvi de comportament visible, conseqüència del punt 6: abans, en prémer una tecla, l'esdeveniment `KEYDOWN` posava la velocitat a ±1 i el sondeig de teclat hi sumava un altre pas el mateix fotograma (nau: -2 en comptes de -1; astronauta: ±1,5 en comptes de ±0,5; tecla L: +6 en comptes de +5). Ara només hi ha el pas del sondeig. Després del primer fotograma la nau accelera igual però amb un punt de velocitat menys.
Queden: 8 al pas 4; 12 parcial; 14 i 17 es deixen com són.
Nota nova: si no hi ha dispositiu d'àudio, `pg.mixer` falla en arrencar (`pygame.error`); no s'ha tractat. Si la base falla, la pantalla de puntuació no ho diu al jugador (només s'avisa per `logging`).

## Balanç final de la Fase 1 (pas 6)

`ponytail-debt` no troba cap marcador `shortcut:` (0 marcadors, 0 sense trigger): cap drecera és oculta. De les 17 troballes del pas 0:

- **Resoltes (14):** 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15 i 16.
- **A mitges (1):** 12. La música de Start i Difficulty comença un sol cop en entrar; la de Game over es repeteix a cada fotograma, com a l'original.
- **Es deixen com són a propòsit (2):** 14 (velocitats lligades a `FPS`; només el 60 està provat, ara documentat a `config.py`) i 17 (`tick_busy_loop`; canviar-ho és decisió de l'autor).

Troballes noves de la revisió final:

- **Corregida:** en començar una partida nova només es posava a zero la puntuació del nivell 1; els nivells 2 i 3 arrossegaven la de la partida anterior i inflaven el total desat. Ja passava a l'original. Té prova.
- **Oberta:** sense dispositiu d'àudio `pg.mixer` falla en arrencar (`pygame.error`).
- **Oberta:** si la base falla, la pantalla de puntuació no ho diu al jugador (només `logging`).
- **Oberta:** `Delete` al Hall of Fame esborra tota la taula sense demanar confirmació.
- **Oberta (comportament de l'original):** al joc bonus els extraterrestres només es comproven en els fotogrames en què n'apareix un.
- **Oberta:** el joc no s'ha jugat a mà; la verificació és per proves i, als refactors, per comparació de fotogrames.
