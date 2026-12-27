# Despiece: de una toma hablada, varios trials casi sin montaje

Fecha: 2026-12-27. Idea de Luismi: grabar una pieza sobre un tema, muy de trial, y que la IA busque 3 ganchos, 2 cuerpos
y el CTA y la recorte. Pidió montar lo que falta para poder probarlo. Sigue a `2026-12-22-una-toma-varios-ganchos.md`.

## Qué hace
1. `python motor/despiece.py proponer <toma.mp4>`: transcribe, numera las frases y la IA elige hasta 3 ganchos, hasta 2
   cuerpos y el CTA **por número de frase**. No puede escribir texto hablado: todo sale de la toma. Deja `PROPUESTA.txt`.
2. Luismi lee la propuesta y dice que sí o cambia frases (en `propuesta.json`).
3. `cortar <toma.mp4>`: paso 1, cada gancho fuerte con el cuerpo A. `cortar <toma.mp4> <n>`: paso 2, a los 7 días, el gancho
   que ganó con el cuerpo B. Como mucho 4 vídeos, y cada paso cambia una sola cosa.

## Decisiones
- El CTA es fijo: si cambia todo a la vez no se sabe qué funcionó.
- Si la toma no da 3 ganchos o 2 cuerpos distintos, salen menos y se dice por qué. No se rellena.
- Dos cuerpos comparten como mucho el 30 % de su duración; si no, son el mismo.
- Si el gancho estaba dentro del cuerpo, se quita del cuerpo en esa versión para no decirlo dos veces; si estaba entre
  las 3 primeras frases, el cuerpo sigue desde ahí. Si así el cuerpo baja de 12 s, esa versión no sale y se dice.
- Al gancho se le quita la "y" o el "pero" inicial.
- Una entrada de ffmpeg por tramo: con una sola, un gancho del final de la toma deja medio vídeo en memoria.
- Las pausas de más de 1,3 s se recortan; las cortas se respetan (la pausa antes del giro es a propósito).
- No pasa por el motor de montaje: ffmpeg directo, vertical 1080x1920, voz a -16 LUFS, zoom leve alterno en cada corte.
- Sale a `edicion/DESPIECE/<toma>/`, **no** a `2 PARA SUBIR`: esa carpeta la lee Negocio y una prueba no es un trial.
- Los originales no se tocan. Nada se publica.

- Mejoras del 27-12 (con el ok de Luismi): pasos en vez de mezcla; cada gancho lleva otro encuadre y su rótulo (solo palabras
  dichas en la toma); los ganchos flojos no se montan y la propuesta dice qué frase suelta falta grabar; `proponer` admite
  varias tomas. Las palabras prohibidas se leen de `~/.fabrica/qa_kaizen.py`, no se copian.

## Fuera hasta que Luismi vea la prueba
La pantalla en la Lanzadera, el envío al PC, portada y caption por versión.

## Hecho cuando
- [x] Tests de las reglas de corte y de la propuesta.
- [x] Una toma real suya pasada entera; cada vídeo dice lo que tenía que decir (retranscrito) y sin cortes a media palabra.
- [ ] Luismi ve los vídeos y decide si pasa a la Lanzadera.

## Bitácora
- 27-12: rama `feat/despiece-de-una-toma`. Prueba con `VID_20261222_112017` (94 s, la del duelo): 3 ganchos y 2 cuerpos, la IA
  descartó sola la toma falsa del principio. Salen 5 vídeos en 85 s (3B no: el cuerpo se quedaba en 8 s).
- 27-12, segunda pasada: la misma toma más tres vídeos sueltos del mismo día. 3 ganchos fuertes, 1 cuerpo, 3 vídeos. Retranscritos:
  todas las palabras previstas (solo cambia un "lo"/"la" que Whisper oye distinto). Duran 72-79 s: largo; la orden pide ya
  cuerpos de 25-40 s, sin probar. El paso 2 está cubierto por tests, no por un vídeo real: esta toma no tiene cuerpo B.
- 27-12, tercera pasada (Luismi: "si te vas a tomas en bruto, podrías probarlo"): cuatro tomas del mismo tema (gastar sin saber si
  llegará) del 27-10, 19-11 y 10-12. 2 ganchos fuertes, 2 cuerpos; paso 1 (1A, 2A) y paso 2 (2B). Duran 51, 52 y 25 s.
  Fallos que sacó y se arreglaron: Whisper sin puntos (`transcribir_toma.py --puntos`, solo aquí), frases largas (`partir`) y
  salto de 5 dB entre micros (`niveles`; queda en menos de 2 dB).
- Límite conocido: si se habla sin pausas, el "sígueme" puede quedar pegado al cuerpo y ese trozo no se aprovecha.
