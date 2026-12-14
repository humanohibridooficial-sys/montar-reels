# Edición de excelencia: b-roll por significado, sonido con variedad, zoom en el énfasis (14-12)

Luismi, 14-12: "quiero que sea la jodida excelencia de la edición, así que dótalo de herramientas". Aprobó las cinco
mejoras propuestas y abrir el b-roll a más fuentes con licencia para anuncios. **Nada de pagos de música** (14-12):
solo opciones gratis.

Dato que manda (`mi-estilo/lo-que-funciona.md`): las piezas con más recursos retienen peor (98, 94, 101: 22-26 %),
el bruto casi sin montar llegó al 91 %. **Las herramientas son para elegir mejor, no para meter más.**

## 1. B-roll por significado (`motor/indice_broll.py`)

- Índice local de todos los mp4 de las carpetas `b-roll*` de `CONTENIDO`: 3 fotogramas por clip, embebidos con
  open_clip `xlm-roberta-base-ViT-B-32` (laion5b), que entiende español: la frase de la toma se busca tal cual.
- Entorno propio `~/.venvs/clip` (torch CPU). Ruta configurable `python_clip` en config.json.
- `indexar` es incremental (solo lo nuevo). Guarda `DATOS/broll-indice.npz` + `broll-indice.json`.
- `buscar "frase" [--n 8]`: ranking por parecido, quita los ya usados (`_usados()` de buscar_broll) y deja una hoja.
- `buscar_broll.py buscar` lo llama primero si hay índice.

## 2. Regla de marca en el b-roll (mismo índice)

- Pasada zero-shot por clip: mujer, niño pequeño, logo o marca visible. Solo MARCA para revisar; nunca aprueba.
- `montar.py` lleva las marcas de los b-roll de la ficha a `plan.json` (`brollRevisar`) y `puerta_plan.py` falla si un
  b-roll marcado no lleva `"revisado": true` en la ficha.

## 3. Sonido con variedad (`motor/sonidos.py`)

- Familias (whoosh, golpe, pop, tic, subida, brillo...) con varias variantes cada una, sacadas de lo que ya hay y del
  pack 2.0 comprado (sin los `ES_*` de Epidemic ni `05_MÚSICA`, licencia desconocida).
- mezcla.py elige la variante por pieza (estable con el número de pieza): el mismo evento no suena igual en todos los
  reels. Un efecto por evento, como hasta ahora; nada de efectos nuevos por su cuenta.
- Música: las `PX-*` de Pixabay quedan marcadas "no anuncios" (Content ID posible). La pista por defecto pasa a una de
  Mixkit. Fuente gratis recomendada para anuncios: Meta Sound Collection (a mano).

## 4. Zoom en el énfasis (`motor/enfasis.py`)

- Propone cues de `punch` donde la voz sube de verdad (RMS de la palabra frente a su entorno) y cae en una clave dorada.
- Solo propone (imprime cues listos para la ficha); el director decide. Máximo 1 cada 4 s.

## 5. Animaciones Lottie

- Pendiente de comprobar en la plantilla de Huashu; se hace aparte, cuando lo anterior esté probado con una pieza.

## Fuera

- Música de pago (Epidemic, Artlist): no (Luismi, 14-12).
- Cambiar de motor de render: no compensa.

## Bitácora

- 14-12: spec, entorno `clip` instalándose.
- 14-12: hecho y en PR #102: índice + aviso (calibrado con 8 clips: mujer y niños sí, escudo del Barça NO), variantes
  de sonido (15 del PACK 2.0), música por defecto Mixkit + aviso PX, enfasis.py, extra lottie (check-dorado.json propio).
  El aviso ya encontró clips con mujer (vuelta en coche, toma 47) y niños pequeños (tomas 40, 48, 49) en b-roll usado.
  Índice: ~5 s por clip; la primera pasada de los 1.218 tarda unas 2 h (incremental).
- 14-12 tarde: índice completo (1.218 clips, 2,2 s por clip). El primer aviso marcaba 655 "mujer" (campos vacíos) y se
  dejaba una mujer real. Rehecho en dos pasos (¿hay persona? x ¿mujer u hombre? / ¿niño o mayor?) y recalibrado con 26
  clips etiquetados a ojo: mujer >= 0,975 (6 de 6 mujeres, 0 hombres), niño >= 0,75 (5 de 5 niños, 1 juvenil de más).
  Marca apagada (no separa). Quedan 330 clips marcados (165 mujer, 198 niño). Resultados agrupados por id de stock.
