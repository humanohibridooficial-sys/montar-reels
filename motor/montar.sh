#!/bin/sh
# Monta, renderiza, mezcla, revisa y entrega las piezas que se le pasen. Las rutas salen de motor/config.json.
# Una a una y con 2 workers: con más, el ordenador se quedó sin memoria el 28-10.
#   sh motor/montar.sh 75 76 ...      (SALTAR_MONTAR=1 si p<n>/ ya está montado; SALIDA=<carpeta> para otra salida;
#                                      FORZAR=1 renderiza aunque la puerta del plan falle;
#                                      PRUEBA=1 solo monta y deja p<n>/out/prueba.jpg, sin renderizar)
# Solo llega a la carpeta de salida lo que pasa la revisión del fichero; lo demás se queda en el render con su qc.json.
cd "$(dirname "$0")"
# Si el "python" del sistema no tiene las librerías del motor (un Mac, o un PC recién instalado), usa el del editor
if ! python -c "import numpy, PIL" > /dev/null 2>&1; then
  for c in "../.venv/Scripts/python.exe" "../.venv/bin/python"; do
    if [ -x "$c" ]; then PYEDITOR="$(cd "$(dirname "$c")" && pwd)/$(basename "$c")"; python() { "$PYEDITOR" "$@"; }; break; fi
  done
fi
cfg() { PYTHONIOENCODING=utf-8 python -c "import rutas; print(rutas.$1)"; }
RENDER="$(cfg RENDER)"; OM="$(cfg OM)"; DEST="${SALIDA:-$(cfg SALIDA)}"
mkdir -p "$RENDER" "$DEST"
slug() { PYTHONIOENCODING=utf-8 python -c "
import json, re, unicodedata, rutas
t = json.load(open(rutas.FICHAS / '$1.json', encoding='utf-8'))['titulo']
t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
print(re.sub(r'[^a-z0-9]+', '-', t).strip('-'))"; }
# 22-12: una ficha con "ganchos" (una toma, varios ganchos) se cambia por sus versiones <n>a, <n>b... (ganchos.py las
# escribe) y se montan aquí en serie, una detrás de otra, como cualquier pieza. Las fichas sin "ganchos" pasan tal cual.
set -- $(PYTHONIOENCODING=utf-8 python ganchos.py expandir "$@")
for n in "$@"; do
  P="$RENDER/p$n"; LOG="$RENDER/p$n.montar.log"
  if [ -z "$SALTAR_MONTAR" ]; then
    PYTHONIOENCODING=utf-8 python montar.py $n > "$LOG" 2>&1 || { echo "$n MONTAR FALLIDO: $(tail -1 "$LOG")"; continue; }
  fi
  PYTHONIOENCODING=utf-8 python puerta_plan.py $n || [ -n "$FORZAR" ] || { echo "$n PARADO EN LA PUERTA DEL PLAN (arregla la ficha o FORZAR=1)"; continue; }
  # 26-11: PRUEBA=1 para aquí: hoja de fotogramas (unos 15 s) para corregir antes de gastar el render entero
  if [ -n "$PRUEBA" ]; then
    PYTHONIOENCODING=utf-8 python prueba.py $n || echo "$n PRUEBA FALLIDA"
    continue
  fi
  touch "$P/.marca"; R=""
  for i in 1 2 3; do
    (cd "$P" && sh "$OM" render . --workers 2 --frames jpg -o out/p$n.mp4 > out.log 2>&1)
    R=$(find "$P/out" -name "p$n-v*.mp4" -newer "$P/.marca" | head -1)
    [ -n "$R" ] && break
  done
  [ -z "$R" ] && { echo "$n RENDER FALLIDO (mira $P/out.log)"; continue; }
  # 11-11: overlays, transiciones y elementos del pack van encima del render, con ffmpeg (sin "pack" en la ficha, copia)
  PYTHONIOENCODING=utf-8 python capas.py $n "$R" "$P/out/p$n-capas.mp4" || { echo "$n CAPAS DEL PACK FALLIDAS"; continue; }
  PYTHONIOENCODING=utf-8 python mezcla.py $n "$P/out/p$n-capas.mp4" "$P/out/p$n-final.mp4" > /dev/null || { echo "$n MEZCLA FALLIDA"; continue; }
  # Huashu guarda cada fotograma de cada render (13-17 GB por pieza): el 28-10 llenó el disco C. Hecha la pieza, sobra.
  rm -rf "$P/.om/cache/frames"
  PYTHONIOENCODING=utf-8 python revisar_export.py $n "$P/out/p$n-final.mp4" || { echo "$n NO SE ENTREGA: mira $P/out/qc.json"; continue; }
  PYTHONIOENCODING=utf-8 python puerta_plan.py $n --anotar > /dev/null || true
  # 21-12: una versión (min60a..f) va en su carpeta de 2 TRIAL con portada, caption y QUE-CAMBIA.txt (destino.py)
  F=$(PYTHONIOENCODING=utf-8 python destino.py "$DEST" $n "$(slug $n)") || { echo "$n SIN DESTINO: arregla la ficha (trial.cambio)"; continue; }
  cp "$P/out/p$n-final.mp4" "$F"
  echo "$n HECHO -> $F"
  echo "   para el revisor-montaje: $P/out/hoja.jpg y $P/out/qc.json"
done
