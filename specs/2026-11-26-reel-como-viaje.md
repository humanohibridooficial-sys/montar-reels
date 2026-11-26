# El reel como viaje (26-11)

## Por qué
Luismi, sobre la 94 ligera: "nada del otro mundo, metería más creatividad... que ver un reel sea un viaje y una
experiencia". Y el cierre con bucle abierto ("Sígueme y mañana te cuento...") no se corta.
Los datos (lo-que-funciona.md) dicen que los recursos sueltos bajan la retención; un viaje no es amontonar: es un hilo
(problema -> vuelta atrás -> recorrido -> llegada) que se entiende sin sonido y da motivo para ver el final.

## Qué se construye (extras nuevos de la ficha)
| tipo | Para | Campos |
|---|---|---|
| `energia` | la batería del jugador que sube y baja con lo que dice (el hilo del viaje) | `niveles` [[cue, 0-100]], `etiqueta`, `lado` izq/der, `y` |
| `rebobinar` | volver atrás en el tiempo (del domingo a la víspera) | `texto` (a dónde llega: "SÁBADO 21:00"), in/out ~0,8 s |
| `tinte` | dos colores más: `calido` (cocina) y `noche` | `color` |
| `ambiente` (clave de ficha, no extra) | sonido de fondo de cada tramo, en bucle y con fundidos | [[cue in, cue out, fichero de 3 RECURSOS, dB]] |

Sonido: `rebobinar` con SFX-rebobinar.wav (whoosh invertido y acelerado, derivado de un efecto con licencia);
`energia` con un pop en cada cambio de nivel.

## Hecho cuando
- La 94l monta como viaje, pasa la puerta y su hoja de prueba enseña el hilo (batería, rebobinado, reloj, plato).
- Render con el revisor y control de manos; entregada en 2 PARA SUBIR.

## Bitácora
- 26-11: spec. Rama feat/viaje en el worktree montar-reels-aprende.
