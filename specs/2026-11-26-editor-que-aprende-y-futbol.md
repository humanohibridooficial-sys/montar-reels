# Editor que aprende + gestor de recursos de fútbol (26-11)

## Por qué
Luismi pasó el tutorial de @xabatz ("editar con Claude", 4 pasos). El motor ya hace sus pasos 1-3. Faltan dos cosas
de su flujo y una que no tiene nadie:
1. **Ver antes de renderizar.** Hoy se monta entera (2-5 min) y se mira después. Xabatz: fotogramas -> corriges -> OK.
2. **Un solo sitio donde se apunta cada corrección.** `estilo.md` tiene "Correcciones aprendidas", pero la última es
   del 05-11: desde entonces las correcciones se han ido a memorias y skills que el director no lee.
3. **Aprender de los resultados.** `kpi_ig_pieza` tiene retención y skip rate de cada reel y el motor no lo lee nunca.
   Dato que lo motiva: el bruto sin editar "modo fútbol" (25-11) retiene 26,8 s de media; los montados, 10-17 s
   (duran más: comparar en % y no en segundos; y es un solo vídeo).
4. **Recursos "muy fútbol".** La biblioteca tiene 330 clips, 141 sin tema y "futbol" como una sola etiqueta: no se
   puede pedir "un choque" o "el banquillo".

## Qué NO se hace
- **Nada de descargar de TikTok** (ni de Instagram/YouTube ajenos). Son de otros; todo puede ir a anuncio y Meta
  silencia o bloquea lo que no es tuyo. TikTok sirve de referencia de planos, no de fuente.
- La prueba de 15 s renderizada: probado el 26-11, el render (om) no se recorta cambiando `length` ni los
  `data-duration`; tarda lo mismo (~130 s). Se sustituye por fotogramas con `om still` (11 s para 9 fotogramas).

## Qué se hace
| # | Pieza | Hecho cuando |
|---|---|---|
| 1 | `motor/prueba.py <n>`: fotogramas de los momentos clave (gancho, cada b-roll, cada extra, cierre) en una hoja `p<n>/out/prueba.jpg`. `PRUEBA=1 sh motor/montar.sh <n>` monta, pasa la puerta, hace la hoja y para sin renderizar | la hoja sale para el 101 en menos de 30 s |
| 2 | `motor/apuntar.py "corrección" [--pieza n]`: añade la línea fechada a "Correcciones aprendidas" de `estilo.md` | la línea aparece y el director la lee (ya lee estilo.md) |
| 3 | `motor/resultados.py`: cruza `kpi_ig_pieza` con las carpetas de `2 PARA SUBIR` (por el caption) y con `usados.json`; deja `mi-estilo/lo-que-funciona.md` (tabla por % visto) y `motor-datos/resultados.json`. Los reels que no salieron del motor salen como "fuera del motor" | la tabla enlaza las piezas recientes con su retención |
| 4 | A/B con Trial Reels: regla en el director (misma toma en bruto y montada cuando haya duda de cuánto montaje) | escrito en el agente |
| 5 | `motor/futbol.py`: situaciones de fútbol (choque, sprint, banquillo, cansancio, grada, vestuario, comida previa, recuperación, fuerza juvenil...) con palabras en español y consultas en inglés. `estado` cuenta clips por situación y marca huecos; `etiquetar` pone `situacion` a la biblioteca (con copia antes); `buscar <situacion>` lista lo que hay; `rellenar <situacion>` lanza el buscador con licencia y deja hojas; `propia <carpeta> <situacion>` apunta grabaciones propias de campo | `estado` da cifras reales y los huecos |

## Director (agente) y skill
El director lee además `mi-estilo/lo-que-funciona.md` y usa `futbol.py buscar` como primer paso del b-roll.
Antes de renderizar enseña `prueba.jpg`.

## Bitácora
- 26-11: spec. Worktree `montar-reels-aprende`, rama `feat/editor-aprende` desde origin/main (el checkout principal
  tiene cambios de otra sesión en montar.py y mezcla.py: no se tocan).
- 26-11: hecho y probado con datos reales:
  - `prueba.py 101`: 16 momentos, hoja en 14 s (render entero: 130 s + mezcla).
  - `apuntar.py`: probado sobre una copia de estilo.md.
  - `resultados.py --desde`: 45 reels, 9 cruzados con su pieza. Con la clave directa no se pudo probar desde la
    sesión (el permiso no deja leer HH-DIETAS/.env.local); Luismi puede lanzarlo sin `--desde`.
  - `futbol.py estado`: 1.211 clips, 881 en disco sin apuntar en biblioteca.json; huecos: lesión, estudio,
    recuperación. `rellenar choque`: Pexels devuelve 0 nuevos (todo lo que tiene ya está usado): el stock de
    fútbol se agota y lo que falta son grabaciones propias.
  - Director y skill editor-reels-ff360 actualizados (fuera del repo, en ~/.claude).
