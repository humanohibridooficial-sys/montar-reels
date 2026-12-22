# Una toma, varios ganchos (spec 2026-12-22-una-toma-varios-ganchos). Luismi graba el cuerpo una vez y, sueltos, 3-4
# ganchos con ~2 s de silencio antes y después. De UNA ficha base con "ganchos" salen las fichas de trial, una por gancho:
# el mismo cuerpo con ese gancho delante, entregadas por destino.py en 2 TRIAL como cualquier trial.
#
# Ficha base (los segundos son de la toma, como "keep"):
#   "keep": [[12.4, 55.0]],                       solo el cuerpo
#   "ganchos": [{"in": 58.1, "out": 61.0}, {"in": 63.2, "out": 66.9, "texto": "..."}, ...]
#   "texto" es opcional (sale de palabras.json). Cualquier otra clave del gancho ("tops", "broll"...) sustituye a la de la
#   ficha base solo en esa versión. Como mucho 6 (a..f, las letras de destino.py).
# Cada versión (<n>a.json, <n>b.json...) es la base sin "ganchos" y con:
#   "gancho": [in, out]   montar.py pone ese tramo delante del cuerpo y corre las cues (ver montar.py)
#   "vozDe": "<n>"        usa la voz limpia y las palabras de la base (no se copian)
#   "generadaDe": "<n>"   marca de fichero generado: solo estos se sobrescriben; la puerta no compara hermanas entre sí
#   "trial": {"cambio": "gancho a: <texto>", "detalle": ...}
#
#   python ganchos.py proponer <n>         -> propone los ganchos sueltos de la toma (no escribe nada)
#   python ganchos.py generar <n> [--seco] -> escribe las fichas de versión e imprime sus nombres
#   python ganchos.py expandir <n> ...     -> lo usa montar.sh: una ficha con "ganchos" se cambia por sus versiones
import json, re, sys

LETRAS = 'abcdef'          # las de destino.py
SILENCIO = 1.0             # s sin palabras a cada lado para que un trozo cuente como suelto (grabados con ~2 s; whisper estira)
GANCHO_MAX = 8.0           # s: más largo ya no es un gancho
GANCHO_MIN = 0.5


# ---- proponer ---------------------------------------------------------------------------------------------------------
def bloques(palabras, silencio=SILENCIO):
    """Trozos de voz separados por al menos `silencio` s: [{in, out, texto, antes, despues}] (antes/despues: s de silencio)."""
    ws = sorted((w for s in palabras for w in s['words']), key=lambda w: w['start'])
    out = []
    for w in ws:
        if out and w['start'] - out[-1]['out'] < silencio:
            out[-1]['out'] = max(out[-1]['out'], w['end']); out[-1]['ws'].append(w['word'])
        else:
            out.append({'in': w['start'], 'out': w['end'], 'ws': [w['word']]})
    for i, b in enumerate(out):
        b['texto'] = ' '.join(x.strip() for x in b.pop('ws')).strip()
        b['antes'] = round(b['in'] - out[i - 1]['out'], 2) if i else None      # None: empieza la toma
        b['despues'] = round(out[i + 1]['in'] - b['out'], 2) if i + 1 < len(out) else None
    return out


def _corto(b):
    return GANCHO_MIN <= b['out'] - b['in'] <= GANCHO_MAX


def proponer(palabras, keep=None, silencio=SILENCIO):
    """Ganchos sueltos de una toma. Devuelve {'ganchos': [...], 'dudas': [...], 'cuerpo': [a, b] o None}.
    Un gancho es un trozo corto con silencio a los dos lados. Si la ficha ya marca el cuerpo ("keep" que deja trozos fuera),
    son los trozos de fuera; si "keep" es la toma entera (el borrador de preparar.py), los trozos cortos seguidos al principio o
    al final de la toma. Lo que no encaja va a 'dudas' con su motivo: nunca se decide en silencio."""
    bs = bloques(palabras, silencio)
    toca = lambda b: any(b['in'] < z and a < b['out'] for a, z in (keep or []))
    fuera = [b for b in bs if not toca(b)]
    ganchos, dudas = [], []
    if keep and fuera:
        for b in fuera:
            if _corto(b):
                ganchos.append(b)
            else:
                dudas.append({**b, 'motivo': f'fuera del cuerpo pero dura {b["out"] - b["in"]:.1f} s'})
        cuerpo = None
    else:
        cab = 0
        while cab < len(bs) - 1 and _corto(bs[cab]):
            cab += 1
        col = len(bs)
        while col - 1 > cab and _corto(bs[col - 1]):
            col -= 1
        ganchos = bs[:cab] + bs[col:]
        medio = bs[cab:col]
        dudas = [{**b, 'motivo': 'trozo corto suelto entre el cuerpo: ¿gancho o una pausa larga?'} for b in medio[1:-1] if _corto(b)]
        cuerpo = [medio[0]['in'], medio[-1]['out']] if medio else None
    if len(ganchos) > len(LETRAS):
        dudas.append({'motivo': f'{len(ganchos)} trozos sueltos: más de {len(LETRAS)} ganchos (a..f); marca a mano cuáles van'})
    return {'ganchos': ganchos, 'dudas': dudas, 'cuerpo': cuerpo}


def entrada(b):
    """Lo que va en "ganchos" de la ficha: el trozo con un poco de aire (montar.py recorta el silencio que sobre)."""
    a = b['in'] - min(0.15, (b['antes'] or 0.3) / 2)
    z = b['out'] + min(0.25, (b['despues'] or 0.5) / 2)
    return {'in': round(max(0.0, a), 2), 'out': round(z, 2), 'texto': b['texto']}


# ---- generar ----------------------------------------------------------------------------------------------------------
def texto_de(palabras, a, b):
    return ' '.join(w['word'].strip() for s in palabras for w in s['words'] if a <= (w['start'] + w['end']) / 2 <= b).strip()


def versiones(n, base, palabras=None):
    """{'<n>a': ficha, ...} de una ficha base con "ganchos". ValueError con el motivo si algo no cuadra."""
    gs = base.get('ganchos')
    if not isinstance(gs, list) or not gs:
        raise ValueError(f'{n}: "ganchos" tiene que ser una lista con al menos un gancho')
    if len(gs) > len(LETRAS):
        raise ValueError(f'{n}: {len(gs)} ganchos; como mucho {len(LETRAS)} (a..f)')
    if base.get('gancho') or base.get('generadaDe'):
        raise ValueError(f'{n}: es una versión generada; los ganchos van en la ficha base')
    tramos = [list(t) for t in base.get('keep', [])]
    out = {}
    for i, g in enumerate(gs):
        L = LETRAS[i]
        try:
            a, z = float(g['in']), float(g['out'])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f'{n}: el gancho {L} necesita "in" y "out" en segundos de la toma')
        if not GANCHO_MIN <= z - a <= GANCHO_MAX + 2:
            raise ValueError(f'{n}: el gancho {L} ({a}-{z}) dura {z - a:.1f} s; un gancho va de {GANCHO_MIN} a {GANCHO_MAX + 2:.0f} s')
        for k, (p, q) in enumerate(tramos):
            if a < q and p < z:
                raise ValueError(f'{n}: el gancho {L} ({a}-{z}) se pisa con el cuerpo ({p}-{q}): sácalo de "keep"')
        for j, h in enumerate(gs[:i]):
            if a < float(h['out']) and float(h['in']) < z:
                raise ValueError(f'{n}: los ganchos {LETRAS[j]} y {L} se pisan')
        texto = re.sub(r'\s+', ' ', str(g.get('texto') or (texto_de(palabras, a, z) if palabras else ''))).strip()
        if not texto:
            raise ValueError(f'{n}: el gancho {L} ({a}-{z}) no tiene palabras; ¿están bien los segundos?')
        f = {k: v for k, v in base.items() if k not in ('ganchos', 'trial')}
        f.update({k: v for k, v in g.items() if k not in ('in', 'out', 'texto')})
        f.update({'gancho': [a, z], 'vozDe': base.get('vozDe', n), 'generadaDe': n,
                  'trial': {**{k: v for k, v in (base.get('trial') or {}).items() if k in ('origenReel', 'tema')},
                            'cambio': f'gancho {L}: {texto}', 'detalle': f'mismo cuerpo; el gancho dice "{texto}"'}})
        out[n + L] = f
    return out


def escribir(fichas_dir, fs, seco=False):
    """Escribe las versiones. No pisa una ficha hecha a mano (sin "generadaDe"). Devuelve los avisos."""
    avisos = []
    for k, f in fs.items():
        p = fichas_dir / f'{k}.json'
        if p.exists():
            vieja = json.load(open(p, encoding='utf-8'))
            if vieja.get('generadaDe') != f['generadaDe']:
                raise ValueError(f'{k}.json ya existe y no la generó ganchos.py: no se pisa (muévela o cambia el nombre de la base)')
        if not seco:
            with open(p, 'w', encoding='utf-8') as fh:
                json.dump(f, fh, ensure_ascii=False, indent=1)
    base = next(iter(fs.values()))['generadaDe']
    for L in LETRAS[len(fs):]:
        p = fichas_dir / f'{base}{L}.json'
        if p.exists() and json.load(open(p, encoding='utf-8')).get('generadaDe') == base:
            avisos.append(f'{p.name} es de una lista de ganchos anterior y ya no está en la base: bórrala si no la quieres')
    return avisos


# ---- lo que usa montar.py ---------------------------------------------------------------------------------------------
def video(keep, fps):
    """Cómo coge montar.py la imagen de la toma: (entradas extra de la toma, filtro hasta antes de tpad/LUT).
    Con los tramos en orden (todas las piezas sin gancho) es el mismo filtro de siempre, una sola pasada con select. Un
    select no reordena, así que si un tramo va antes que otro anterior en la toma (el gancho grabado después del cuerpo), cada
    tanda en orden va en su propia entrada de la toma y se concatenan. La entrada 1 sigue siendo la voz."""
    tandas = [[keep[0]]]
    for t in keep[1:]:
        if t[0] >= tandas[-1][-1][1]:
            tandas[-1].append(t)
        else:
            tandas.append([t])
    sel = lambda ks: '+'.join(f'between(n,{round(a * fps)},{round(b * fps) - 1})' for a, b in ks)
    if len(tandas) == 1:
        return 0, f"[0:v]fps={fps},select='{sel(keep)}',setpts=N/{fps}/TB"
    ent = [0] + [i + 1 for i in range(1, len(tandas))]          # 0, 2, 3...: la 1 es la voz
    partes = ''.join(f"[{e}:v]fps={fps},select='{sel(ks)}',setpts=N/{fps}/TB[t{i}];" for i, (e, ks) in enumerate(zip(ent, tandas)))
    return len(tandas) - 1, partes + ''.join(f'[t{i}]' for i in range(len(tandas))) + f'concat=n={len(tandas)}:v=1:a=0'


def cue(c, words, norm, despl=0.0):
    """Segundo del montaje de una cue de la ficha. Con gancho (despl > 0) las cues siguen siendo las del cuerpo: un número
    > 0 se corre lo que dura el gancho (el 0 sigue siendo el fotograma 0, el del titular de gancho) y una palabra se busca
    desde donde acaba el gancho. Con despl 0, lo de siempre."""
    if isinstance(c, (int, float)):
        return float(c) + despl if c > 0 else float(c)
    fin = c.endswith('>')
    c = c.rstrip('>')
    w, _, n = c.partition('#')
    n = int(n or 1)
    hits = [x for x in words if norm(x['word']) == norm(w) and (not despl or x['start'] >= despl - 1e-3)]
    if len(hits) < n:
        raise KeyError(f'cue {c!r}: sale {len(hits)} veces' + (' en el cuerpo (sin contar el gancho)' if despl else ''))
    return round(hits[n - 1]['end' if fin else 'start'], 3)


# ---- línea de órdenes -------------------------------------------------------------------------------------------------
def _leer(FICHAS, n):
    return json.load(open(FICHAS / f'{n}.json', encoding='utf-8'))


def _palabras(PALABRAS, clave):
    pal = json.load(open(PALABRAS, encoding='utf-8'))
    if f'{clave}-limpio.wav' not in pal:
        raise ValueError(f'{clave}: no hay palabras en palabras.json; pasa antes preparar.py')
    return pal[f'{clave}-limpio.wav']


def main(argv):
    from rutas import FICHAS, PALABRAS
    orden, ns = argv[0], [a for a in argv[1:] if not a.startswith('--')]
    if orden == 'proponer':
        n = ns[0]; base = _leer(FICHAS, n)
        r = proponer(_palabras(PALABRAS, base.get('vozDe', n)), base.get('keep'))
        for b in r['ganchos']:
            print(f'GANCHO {b["in"]:6.2f}-{b["out"]:6.2f} s  (silencio {b["antes"]} / {b["despues"]} s)  "{b["texto"]}"')
        for b in r['dudas']:
            print(f'DUDA   {b["in"]:6.2f}-{b["out"]:6.2f} s  "{b["texto"]}": {b["motivo"]}' if 'in' in b else f'DUDA   {b["motivo"]}')
        if not r['ganchos']:
            print(f'{n}: no distingo ningún gancho suelto (trozo de {GANCHO_MIN}-{GANCHO_MAX:.0f} s con {SILENCIO} s de silencio a '
                  'cada lado). Márcalos a mano en "ganchos" o vuelve a grabarlos con silencio.')
            return 2
        sug = {'ganchos': [entrada(b) for b in r['ganchos']]}
        if r['cuerpo']:
            sug['keep'] = [[round(r['cuerpo'][0] - 0.12, 2), round(r['cuerpo'][1] + 0.25, 2)]]
        print('\nPropuesta para la ficha (confírmala antes de generar; no se ha escrito nada):')
        print(json.dumps(sug, ensure_ascii=False, indent=1))
        return 2 if r['dudas'] else 0
    if orden in ('generar', 'expandir'):
        todas = []
        for n in ns:
            if not (FICHAS / f'{n}.json').exists():
                todas.append(n); continue
            base = _leer(FICHAS, n)
            if 'ganchos' not in base:
                todas.append(n); continue                     # una pieza sin ganchos sigue igual
            try:
                fs = versiones(n, base, _palabras(PALABRAS, base.get('vozDe', n)))
                for a in escribir(FICHAS, fs, seco='--seco' in argv):
                    print(f'{n}: AVISO, {a}', file=sys.stderr)
            except ValueError as e:
                print(f'{n} GANCHOS PARADOS: {e}', file=sys.stderr)
                if orden == 'generar':
                    return 1
                continue
            todas += list(fs)
        print(' '.join(todas))
        return 0
    print('uso: ganchos.py proponer|generar|expandir <n> [--seco]', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
