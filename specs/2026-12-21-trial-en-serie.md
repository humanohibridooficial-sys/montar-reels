# Trial en serie: versiones de los reels que funcionan, listas en el móvil

Fecha: 2026-12-21. Pedido por Luismi tras ver el sistema de Xavier López Vega (TikTok, 10-11):
coger un reel que ya funcionó, sacar varias versiones cambiando la edición y publicarlas como
reels de prueba. Luismi: "me gusta, pero hay que ser muy muy buenos montando esto".

## Decisiones de Luismi (21-12)

1. **Publica él, a mano, desde el móvil.** El sistema fabrica y entrega; no publica nada.
   Motivo: @nutretufutbol fue suspendida el 15-10 y el 05-11 por actividad automatizada y la
   cuenta personal se perdió para siempre (memoria `instagram-ia-con-mucho-cuidado`). Ninguna
   pieza de este spec llama a Instagram.
2. **Volumen: 2-3 reels de prueba al día** (unos 70 al mes). Subir el volumen o pasar a
   publicación automática es otra decisión, suya, tras un mes de datos.
3. Piloto: **5 versiones del reel del minuto 60** (`min60`, publicado el 19-12: 1.484
   visualizaciones, 43,6 % de skip, el mejor de la semana).

## Qué hay ya y no se rehace

- `destino.py` ya entiende variantes: la pieza `41` es el REEL y `41a`/`41b` sus trials
  ("mismo montaje, otro gancho", 31-10). Se amplía de `a`/`b` a `a`...`f`, no se reescribe.
- `montar.sh` ya monta, pasa la puerta del plan, renderiza, mezcla y revisa el fichero
  (`revisar_export.py`). Solo llega a la carpeta lo que pasa la revisión.
- `resultados.py` cruza `kpi_ig_pieza` (retención, skip) con cada pieza.
- En Negocio (hh-kpi), el piloto ya propone "otra versión de un reel TUYO" desde el 14-12.
  Este spec **no toca hh-kpi**: la elección del reel a repetir se hace en el motor. Enlazarlo
  con el piloto de Negocio es una fase posterior y necesita el OK de la sesión del Edificio.

## El listón ("muy muy buenos")

Una versión solo llega al móvil si cumple las seis cosas:

1. **Cambia UNA variable** respecto al original. Si cambian dos, cuando gane no sabremos por qué.
2. **La voz y el mensaje son los suyos.** No se reescribe lo que dice, no se añaden cifras, no se
   cambia el CTA. Lo que cambia es la edición.
3. **Pasa los controles de siempre**: puerta del plan, `revisar_export.py` (negro, silencio,
   -16 LUFS, pico, empalmes), zona segura de IG.
4. **Pasa el `revisor-montaje`** con su hoja de fotogramas. Si dice que no, no se entrega.
5. **No se parece a la versión de al lado.** Dos versiones con el mismo primer fotograma y el
   mismo rótulo son la misma versión: el control compara el primer segundo de cada par.
6. **Lleva su ficha de qué cambia**, en una línea, para que Luismi sepa qué está probando y
   para medir después.

## Las variables (una por versión)

Salen de campos que la ficha del motor ya admite; no hace falta código de render nuevo.

| Variable | Campo de la ficha | Ejemplo |
|---|---|---|
| Rótulo del gancho | `tops` | "¿Fundido en el minuto 60?" frente a "En el 60 ya no llega" |
| Primer plano | `broll` (el primer tramo) o empezar en él a cámara | b-roll frente a su cara |
| Arranque | `keep` (dónde empieza) | empezar en la frase más fuerte |
| Subtítulos | `subsGrandes`, `subsCaja`, `serif` | grandes en caja frente a pequeños |
| Música | `musica` / `sinMusica` | otra pista libre o sin música |
| Color | `color`, `byn` | normal frente a blanco y negro al inicio |

El rótulo del gancho tiene que salir de **sus palabras en la toma** o de un gancho ya escrito en
el guion. No se inventan ganchos con promesas ni cifras.

## Cómo se elige qué repetir

- Candidatos: reels del feed con datos de al menos 48 h en `kpi_ig_pieza`.
- Orden: menos skip y más visualizaciones respecto a la mediana de los últimos 30 reels.
  (Umbral inicial a revisar con datos; no es un número medido todavía.)
- Una pieza no se repite si su toma tiene un fallo conocido (rótulo corregido, b-roll retirado):
  se usa la versión corregida como base.

## Entrega en el móvil

- (Cambiado el 21-12, ver bitácora.) Una carpeta POR VERSIÓN, para que la carga de las 07:10 de
  Negocio la cree sola como trial con su versión:
  `edicion/2 PARA SUBIR/2 TRIAL/<fecha> - <tema> - TRIAL <L> - <qué cambia>/` con
  `REEL - <tema> TRIAL <L>.mp4`, `PORTADA - <tema> TRIAL <L>.jpg` y `CAPTION - <tema> TRIAL <L>.txt`
  (los de la pieza base) y `QUE-CAMBIA.txt`:
  `TRIAL <L> - <qué cambia>: <detalle>` y, si la ficha lo sabe, una segunda línea `ORIGEN: <código>`
  (el del permalink del reel original, `instagram.com/reel/<código>`).
- La ficha de la versión lleva `"trial": {"cambio", "detalle", "origenReel", "tema"}`; solo
  `cambio` es obligatorio. `origenReel` y `tema` también valen en la ficha base.
- OneDrive la sincroniza al móvil. Luismi la abre, sube cada una marcando "reel de prueba" y la
  mueve a `5 SUBIDOS`.

## Medir

- ⚠️ **Por comprobar antes de construir la fase 3**: si la lectura diaria (`/api/ig/sync`)
  trae los reels de prueba. Si no los trae, no hay forma de saber cuál gana sin mirar la app, y
  la fase 3 se replantea. Control: Luismi sube UNA versión del piloto y al día siguiente se
  busca en `kpi_ig_pieza`.
- Si los trae: cada versión se compara con su original en skip y retención media. La que gane
  con margen pasa al feed, y su variable queda apuntada en `mi-estilo/lo-que-funciona.md`.

## Fases

| Fase | Qué | Hecho cuando |
|---|---|---|
| 0 | Piloto a mano: 5 versiones de `min60` con el motor actual (`min60a`..`min60e`) | Las 5 en la carpeta del móvil, revisadas, y Luismi sube una |
| 1 | `variantes.py`: de una ficha saca N fichas con una variable cambiada cada una, y `destino.py` acepta `a`..`f` | Saca las 5 del piloto solo; tests |
| 2 | Control de "no se parece a la de al lado" + `QUE-CAMBIA.txt` + revisor en cada una | Una versión repetida se para con su motivo |
| 3 | Medir: depende de la comprobación de arriba | Tabla versión frente a original tras 7 días |
| 4 | Elegir solo cada semana y dejar 2-3 al día en la carpeta | Una semana sin tocar nada |

## Fuera de este spec

- Publicar por API (decisión 1).
- Cambiar lo que dice Luismi o generar voz.
- Tocar hh-kpi.

## Lo que dice la API de Meta (doc oficial, leída el 21-12)

- Publicar trial por API existe: `trial_params` en `POST /<IG_ID>/media` con `media_type=REELS`,
  `graduation_strategy` `MANUAL` o `SS_PERFORMANCE` (changelog 03-12-2025). Permiso
  `instagram_content_publish`. Límite 50 o 100 por 24 h (la doc se contradice): leer
  `GET /<IG_ID>/content_publishing_limit`. No se usa (decisión 1), queda anotado.
- IG Media **no tiene campo de trial ni de graduación** y la doc no dice si `/media` los lista:
  la comprobación de la fase 3 sigue en pie. Si algún día se publica por API, guardar el id al publicar.
- `reels_skip_rate` existe (estimada, "en desarrollo") y los insights tardan hasta 48 h.
  hh-kpi `lib/instagram.ts` ya lee `reels_skip_rate`, `ig_reels_avg_watch_time` e
  `ig_reels_video_view_total_time`; ninguna deprecada. Comparar versiones a partir de 48 h.
- Un reel orgánico se puede convertir en anuncio (`source_instagram_media_id`), salvo con música
  con copyright: seguir con música libre.

## Bitácora

- 21-12: spec escrito. Rama `feat/trial-en-serie`, worktree `montar-reels-trial`.
- 21-12, fase 0: fichas `min60a..e` (copias de la voz y de las palabras con su clave; copia
  previa de `palabras.json` en `motor-datos/copias/`). Entregadas A (rótulo), B (empieza con su
  cara), D (sin música) en `2 PARA SUBIR/2 TRIAL/2026-12-21 - minuto 60/`, -16,6 LUFS.
  Aprendido para la fase 1:
  - La puerta del plan para C y D por "igual que min60" (no ve música ni tamaño de subtítulos):
    la puerta tiene que saber que es un trial y exigir UNA diferencia, no muchas.
  - `subsGrandes` solo pasa de 54 a 62 px: no se nota en el móvil. Descartada C. Una variable
    tiene que verse en el primer segundo o no mide nada.
  - El render se cortó dos veces por falta de memoria del equipo (varias sesiones + Chrome):
    la fase 4 tiene que renderizar de noche o con el equipo libre.
  - Pendiente: E (blanco y negro), cortada a mitad de render.
- 21-12, medición (fase 3): los trials SÍ entran en la sincronización. Los 8 de `kpi_trials`
  con estado `subido` tienen su `media_id` y su fila en `kpi_ig_pieza` (p. ej. 47x "solo trial",
  1.793 visualizaciones). Falta confirmarlo con A, B y D del minuto 60 (A subido a las 11:16).
  Y la lista de `kpi_trials` está sucia: de 45 "pendiente", 6 ya subidos con otra fila, 6
  repetidos, 15 ganchos del banco sin vídeo y 5 publicados como reel normal; quedan ~13. Nada
  marca la fila cuando la pieza sale como reel normal: la fase 1 tiene que escribir la versión y
  el estado "fabricado" al entregar. Maqueta de la Lanzadera (diseño de Muse) en
  `Downloads/muse-lanzadera-21-12/`.
- 21-12, fase 1 (entrega): `destino.py` reescrito. Sufijos `a`..`f` (solo si existe la ficha base:
  `vuelta` no es `vuelt` + a) van cada uno a su carpeta bajo `2 PARA SUBIR/2 TRIAL/`, con REEL,
  portada y caption de la base (la busca en la salida y en `5 SUBIDOS`, hasta dos niveles) y
  `QUE-CAMBIA.txt`. Sin `trial.cambio` en la ficha no se entrega (`montar.sh` dice "SIN DESTINO").
  `--seco` enseña lo que haría sin crear nada. Tests en `tests/test_destino.py` (sin render).
  Probado en seco con `min60b` + `trial` en una copia de las fichas (`MOTOR_CONFIG`): sale
  `2 TRIAL/2026-12-21 - minuto 60 - TRIAL B - empieza con tu cara/REEL - minuto 60 TRIAL B.mp4` y
  encuentra la portada y el caption en `5 SUBIDOS/min60 - fundido-en-el-minuto-60/`.
  La carpeta a mano `2026-12-21 - minuto 60/` no se toca: sus filas ya están en Negocio.
  Formato acordado con hh-kpi (rama `feat/trials-del-motor`): la carga manda `QUE-CAMBIA.txt` como
  `queCambia`, la versión sale `{clave, origen, cambio, caption}` y `origen` es el código de la
  línea `ORIGEN:` (sin ella, el nombre de la carpeta antes de "TRIAL").
  Pendiente: las fichas `min60a..e` aún no llevan `trial` ni la base `origenReel`; ponerlos antes
  del siguiente render.
