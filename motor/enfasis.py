# Zoom en el énfasis de verdad (spec 2026-12-14-edicion-excelencia): propone los "punch" de la ficha donde la voz SUBE
# (la palabra suena más fuerte que lo que la rodea) y, si es posible, en una palabra dorada. Solo propone: el director
# decide. Necesita la pieza montada una vez (lee <render>/p<n>/assets/voice.wav y voice.words.json).
#   python enfasis.py <n> [--max 6] [--hueco 4]
import json, re, subprocess, sys

import numpy as np
from rutas import FICHAS, RENDER

sys.stdout.reconfigure(encoding='utf-8')
norm = lambda x: re.sub(r'[^\wáéíóúüñ]', '', x.lower())


def proponer(n, maximo=6, hueco=4.0):
    P = RENDER / f'p{n}' / 'assets'
    F = json.load(open(FICHAS / f'{n}.json', encoding='utf-8'))
    words = json.load(open(P / 'voice.words.json', encoding='utf-8'))['words']
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(P / 'voice.wav'), '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
                                     capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    db = lambda t0, t1: 20 * np.log10(np.sqrt((a[int(t0 * 16000):int(t1 * 16000)] ** 2).mean() + 1e-12))
    claves = {norm(c) for c in F.get('claves', [])}
    fin = words[-1]['end']
    cuenta, cands = {}, []
    for w in words:
        k = norm(w['word'])
        cuenta[k] = cuenta.get(k, 0) + 1
        if len(k) < 3 or w['end'] - w['start'] < 0.12 or w['start'] < 1.5 or w['start'] > fin - 3:
            continue
        nivel = db(w['start'], w['end'])
        entorno = np.median([db(x['start'], x['end']) for x in words if 0 < abs(x['start'] - w['start']) < 3 and x['end'] > x['start']] or [nivel])
        sube = nivel - entorno
        punt = sube + (4 if k in claves else 0)
        if sube >= 2.5 or (k in claves and sube >= 0):   # una clave dicha más bajo no es un énfasis
            cue = k if cuenta[k] == 1 else f'{k}#{cuenta[k]}'
            cands.append((punt, w['start'], cue, round(float(sube), 1), k in claves))
    elegidos = []
    for c in sorted(cands, reverse=True):
        if all(abs(c[1] - e[1]) >= hueco for e in elegidos):
            elegidos.append(c)
        if len(elegidos) == maximo:
            break
    elegidos.sort(key=lambda c: c[1])
    for p, t, cue, sube, es_clave in elegidos:
        print(f'{t:6.1f} s  {cue:18} voz +{sube} dB' + ('  (palabra dorada)' if es_clave else ''))
    print('\n"punch":', json.dumps([c[2] for c in elegidos], ensure_ascii=False))
    if F.get('punch'):
        print('la ficha ya lleva:', json.dumps(F['punch'], ensure_ascii=False))


if __name__ == '__main__':
    a = sys.argv[1:]
    proponer(a[0], int(a[a.index('--max') + 1]) if '--max' in a else 6, float(a[a.index('--hueco') + 1]) if '--hueco' in a else 4.0)
