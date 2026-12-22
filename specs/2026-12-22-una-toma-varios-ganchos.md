# Una toma, varios ganchos: varios trials sin una ficha por versión

Fecha: 2026-12-22. Luismi dio el sí a construirlo. Sigue a `2026-12-21-trial-en-serie.md` (PR #103).

## Qué

Luismi graba el cuerpo una vez y, sueltos, 3-4 ganchos con ~2 s de silencio antes y después (lista
`1 TOMAS EN BRUTO/LISTA DE GRABACION - angulos sin probar (22-12).txt`: 5 tomas, unos 17 trials). Hasta hoy eso
obligaba a escribir a mano una ficha por gancho (como `min60a..e`). Ahora:

1. `python motor/ganchos.py proponer <n>` propone los ganchos sueltos de la toma y dice lo que no tiene claro.
   No escribe nada: el director (`director-montaje`) o Luismi confirman.
2. La ficha base lleva la lista confirmada en `"ganchos"`; `sh motor/montar.sh <n>` escribe una ficha de trial por
   gancho y las monta en serie, una detrás de otra, por el camino de siempre (puerta, render, mezcla, revisión,
   `destino.py` a `2 PARA SUBIR/2 TRIAL`).
3. Una ficha sin `"ganchos"` se monta exactamente igual que antes.

## Formato

Ficha base (`fichas/grada1.json`), segundos de la toma como en `keep`:

```json
"keep": [[0.4, 24.6]],
"ganchos": [
  {"in": 26.85, "out": 29.6},
  {"in": 32.35, "out": 34.5, "texto": "Desde la grada lo ves todo."},
  {"in": 37.85, "out": 40.0, "tops": [[0, "llega>", "Lo que gritas", "no le LLEGA", false]]}
]
```

- `texto` es opcional: sale de `palabras.json`. Va en `trial.cambio` ("gancho a: <texto>") y en el detalle.
- Cualquier otra clave de un gancho sustituye a la de la base solo en esa versión (p. ej. su propio titular).
- Como mucho 6 (las letras `a`..`f` de `destino.py`). Un gancho no pisa `keep` ni a otro gancho.

Cada versión (`grada1a.json`...) es la base sin `ganchos` y con `gancho: [in, out]`, `vozDe: "grada1"` (usa la voz
limpia y las palabras de la base, no se copian), `generadaDe: "grada1"` y `trial: {cambio, detalle}` (más
`origenReel`/`tema` si la base los trae en `trial`; `origenReel` de la base ya lo lee `destino.py`).

## Decisiones

- **Las versiones son ficheros de verdad** (`<n>a.json`), no algo en memoria: `destino.py`, `puerta_plan.py`,
  `prueba.py` y `revisar_export.py` trabajan por nombre de pieza y así no se tocan. Se rehacen en cada
  `montar.sh`. Solo se pisa una ficha con `generadaDe` igual a la base: una hecha a mano (como `min60a`) para el
  proceso con su motivo. Si la lista de ganchos encoge, avisa de la versión que sobra; no borra nada.
- **Las cues de la base son las del cuerpo.** `montar.py` pone el gancho delante; una cue de palabra se busca
  después del gancho (un "fundido" dicho en el gancho no le quita el sitio al del cuerpo) y una cue numérica > 0
  se corre lo que dure el gancho. La cue 0 sigue siendo el fotograma 0: el titular de gancho de la base sale encima
  del gancho hablado (es la misma variable en todas las versiones; si un gancho quiere el suyo, lleva `tops`).
  89 de las 191 fichas usan cues numéricas, por eso se corren en vez de prohibirlas.
- **El gancho grabado después del cuerpo.** `select` de ffmpeg no reordena fotogramas. Con los tramos en orden
  (todas las fichas de hoy: 191 de 191) el filtro es el de siempre, carácter a carácter (test). Si un tramo va antes
  que otro anterior en la toma, cada tanda en orden va en su propia entrada de la toma y se concatenan. La voz
  (`atrim` por tramo) ya admitía cualquier orden.
- **Detectar sin adivinar.** Un gancho es un trozo de 0,5-8 s de palabras con 1 s o más sin palabras a cada lado
  (se graban con 2 s; whisper estira la última palabra). Si la ficha marca el cuerpo, son los trozos que no lo
  tocan; si `keep` es la toma entera (el borrador de `preparar.py`), los trozos cortos seguidos al principio o al
  final. Un trozo corto en mitad del cuerpo, uno largo fuera del cuerpo o más de 6 van a DUDA con su motivo y el
  comando sale con 2. Sin ninguno: "no distingo ningún gancho suelto", sale con 2.
- **Puerta.** Cada versión pasa la puerta del plan como cualquier pieza. Las hermanas (`generadaDe` en `plan.json`)
  no se comparan entre sí en "igual que la pieza X", porque son el mismo cuerpo a propósito; contra el resto de
  piezas, sí. Sin `generadaDe`, la regla de siempre (`[ab]`).
- **En serie.** `montar.sh` ya monta una pieza detrás de otra (2 workers): las versiones se meten en esa misma
  cola. Nunca en paralelo (el 21-12 el equipo se quedó sin memoria).

## Criterio de hecho

- [x] `proponer` encuentra los ganchos grabados después o antes del cuerpo, y dice "no distingo" con una toma de un
      tirón (la del minuto 60: el hueco más largo es 0,64 s). Tests.
- [x] De una base con 3 ganchos salen 3 fichas con el mismo cuerpo y su `trial.cambio`; las paradas (pisa el cuerpo,
      más de 6, sin palabras, se pisan, sin in/out) dicen el motivo. Tests.
- [x] Sin `ganchos`: `expandir` devuelve la pieza tal cual y no escribe nada; el filtro de vídeo y las cues son las
      de antes (comparadas con la copia literal del código anterior). Tests.
- [x] Montaje real (PRUEBA=1) de 2 versiones de una copia del minuto 60 con datos aparte (`MOTOR_CONFIG`): las dos
      pasan la puerta, el vídeo empieza en el gancho (fotograma de 0,1 s = toma 24,90 s) y sigue en el cuerpo
      (2,5 s = toma 1,27 s), y la hermana no se compara (control: sin `generadaDe` falla por "igual que la pieza").
- [ ] Render completo de una versión: no hecho, ver bitácora.
- [ ] Primera toma real de la lista (la grada) pasada por `proponer` con sus silencios de verdad.

## Fuera

- Portada y caption de los trials de una toma nueva: `destino.py` los copia de la pieza base entregada, y una base
  con ganchos no se entrega como reel. Hoy salen sin ellos y la carga de Negocio lo marca (ya pasaba igual).
- Elegir los ganchos con datos o escribirlos: los escribe Luismi (lista de grabación).

## Bitácora

- 22-12: rama `feat/una-toma-varios-ganchos`, worktree `montar-reels-ganchos`. `motor/ganchos.py` (proponer,
  generar, expandir y lo que usa `montar.py`: `video()` y `cue()`), `montar.py` (`gancho`, `vozDe`, `generadaDe` a
  `plan.json`), `montar.sh` (expande antes del bucle), `puerta_plan.py` (hermanas por `generadaDe`), agente
  `director-montaje` (cómo usarlo). Tests `tests/test_ganchos.py`: 20; 71 en total, OK. Sin `ganchos.py`, falla.
- 22-12, prueba con datos aparte en `C:\Users\luism\herramientas\prueba-ganchos-2212\` (config, copia de
  `motor-datos` sin backups, voz y palabras del minuto 60 como `minprueba`, render y salida propios; nada en
  `2 PARA SUBIR` ni en las fichas reales). Base `minprueba` = min60 con `keep` sin dos frases y esas dos frases
  como ganchos ("Y aquí va lo importante", grabada a los 24,9 s; "Muchos juveniles...", a los 8,4 s): las dos van
  delante del cuerpo aunque en la toma estén detrás o en medio. `proponer` sobre esa toma: "no distingo" (correcto,
  no tiene silencios). `destino.py --seco`: `2 TRIAL/2026-12-22 - prueba ganchos minuto 60 - TRIAL A - gancho a Y
  aquí va lo importante/`. La primera pasada paró en la puerta por "igual que min60a/min60b": era la copia de
  `usados.json` con el minuto 60 real (la base es el minuto 60); quitado en la copia de prueba.
- 22-12: sin render completo. El equipo tenía 3,7 GB libres de 31 y el render ya se cortó dos veces por memoria el
  21-12. Siguiente paso: render de una versión con el equipo libre, o directamente la primera toma real.
