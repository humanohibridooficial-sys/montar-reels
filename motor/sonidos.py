# Variedad de sonido (spec 2026-12-14-edicion-excelencia): el mismo evento no suena igual en todos los reels.
# Cada efecto "base" de mezcla.py tiene una familia de variantes. La pieza elige UNA por familia (estable con su número),
# así dentro de un reel cada tipo de evento suena siempre igual (coherencia) y entre reels cambia.
#   python sonidos.py importar   -> recorta las variantes del PACK 2.0 alrededor de su golpe a SFX-W-<familia>-<n>.wav
#                                   (en carpeta_reutilizables) y las apunta en SFX-W-ORIGEN.txt
#   python sonidos.py ver <n>    -> qué variante le toca a la pieza n en cada familia
# La ficha puede fijar "sfxVariante": {"whoosh": 0, ...} (0 = el sonido de siempre) o "sfxVariado": false (todo como antes).
import hashlib, subprocess, sys
from pathlib import Path

from rutas import REUTILIZABLES

PACK = REUTILIZABLES / 'PACK DE RECURSOS 2.0' / '04_SFX'
# (familia, origen dentro del pack, segundos antes del golpe, segundos después). El golpe es el pico del fichero.
IMPORTAR = [
    ('whoosh', 'Whoosh/15 Quick B.wav.wav', 0.45, 0.25),
    ('whoosh', 'Whoosh/29. Whoosh Swoosh.wav', 0.45, 0.25),
    ('whoosh', 'SFX/Fast Whoosh.mp3', 0.45, 0.25),
    ('whoosh', 'Whoosh/06 Flyby C.wav', 0.45, 0.25),
    ('barrido', 'Whoosh/22. Whoosh Swoosh.wav', 0.30, 0.15),
    ('barrido', 'Whoosh/25. Whoosh Swoosh.wav', 0.30, 0.15),
    ('barrido', 'Whoosh/1. Whoosh Swoosh.wav', 0.30, 0.15),
    ('golpe', 'Hits/02 Deep.wav', 0.02, 1.4),
    ('golpe', 'PACK MASTER DE EDICION - VCNA/Hit Slam Cymbal 02.wav', 0.02, 1.4),
    ('golpe', 'PACK MASTER DE EDICION - VCNA/Cinematic SFX - Hollywood Hit v2.wav', 0.02, 1.4),
    ('boom', 'SFX/boom-geomorphism-cinematic-trailer-sound-effects-123876.mp3', 0.02, 1.4),
    ('boom', 'PACK MASTER DE EDICION - VCNA/Cinematic SFX - Massive Impact v2.wav', 0.02, 1.4),
    ('subida', 'Risers/04 Airy Long.wav', 1.8, 0.1),
    ('subida', 'PACK MASTER DE EDICION - VCNA/H2W Ramp 01.wav', 1.8, 0.1),
    ('subida', 'PACK MASTER DE EDICION - VCNA/Reverse Hit 02.wav', 1.8, 0.1),
]
# efecto base de mezcla.py -> familia. La variante 0 es siempre el base: nada de lo que gustó desaparece.
FAMILIA = {
    'SFX-whoosh.wav': 'whoosh', 'SFX-V-titular.wav': 'whoosh',
    'SFX-P-barrido.wav': 'barrido',
    'SFX-P-golpe.wav': 'golpe', 'SFX-golpe.wav': 'golpe',
    'SFX-boom.wav': 'boom',
    'SFX-P-subida.wav': 'subida', 'SFX-riser.wav': 'subida',
}


def variantes(fam):
    return sorted(p.name for p in REUTILIZABLES.glob(f'SFX-W-{fam}-*.wav'))


def elegir(base, pieza, ficha=None):
    """Fichero que suena en lugar de `base` en esta pieza (el propio base si no hay familia o variación)."""
    ficha = ficha or {}
    fam = FAMILIA.get(base)
    if not fam or ficha.get('sfxVariado') is False:
        return base
    ops = [base] + variantes(fam)
    fijo = (ficha.get('sfxVariante') or {}).get(fam)
    if fijo is not None:
        return ops[int(fijo) % len(ops)]
    k = int(hashlib.sha1(f'{pieza}:{fam}'.encode()).hexdigest(), 16)
    return ops[k % len(ops)]


def _pico(f):
    import numpy as np
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-ac', '1', '-ar', '8000', '-f', 's16le', '-'],
                                     capture_output=True).stdout, np.int16).astype(np.float32)
    return int(np.argmax(np.abs(a))) / 8000 if len(a) else 0.0


def importar():
    origen = []
    n = {}
    for fam, rel, antes, despues in IMPORTAR:
        src = PACK / rel
        if not src.exists():
            print('no está:', rel); continue
        if Path(rel).name.startswith('ES_'):
            continue   # Epidemic Sound: suscripción propia
        n[fam] = n.get(fam, 0) + 1
        out = REUTILIZABLES / f'SFX-W-{fam}-{n[fam]}.wav'
        p = _pico(src)
        a = max(0.0, p - antes); dur = (p - a) + despues
        fi = min(0.03, dur / 4); fo = min(0.25, dur / 3)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{dur:.3f}', '-i', str(src),
                        '-af', f'afade=t=in:d={fi:.3f},afade=t=out:st={max(0, dur - fo):.3f}:d={fo:.3f},loudnorm=I=-18:TP=-3',
                        '-ar', '48000', '-ac', '2', str(out)], check=True)
        origen.append(f'{out.name:28} <- 04_SFX/{rel} (golpe a {p:.2f} s, recorte {a:.2f}-{a + dur:.2f} s)')
        print(origen[-1])
    (REUTILIZABLES / 'SFX-W-ORIGEN.txt').write_text(
        'SFX-W-* (14-12-2026): variantes recortadas del PACK DE RECURSOS 2.0/04_SFX (comprado por Luismi: orgánico y anuncios;\n'
        'sin los ES_* de Epidemic). Las genera motor/sonidos.py importar.\n' + '\n'.join(origen) + '\n', encoding='utf-8')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'importar':
        importar()
    elif sys.argv[1] == 'ver':
        for base in FAMILIA:
            print(f'{base:22} -> {elegir(base, sys.argv[2])}')
