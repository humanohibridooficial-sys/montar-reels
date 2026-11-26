# Prueba antes del render (spec 2026-11-26-editor-que-aprende-y-futbol): fotogramas de los momentos clave en una hoja,
# para corregir ANTES de gastar 2-5 min en el render entero. Sale de p<n>/plan.json, así que va después de montar.py.
#   python prueba.py <n> [--cada 6]   -> <render>/p<n>/out/prueba.jpg
import json, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

from rutas import RENDER, OM

sys.stdout.reconfigure(encoding='utf-8')
MAX = 16


def momentos(plan, cada=6.0):
    m = [(0.4, 'gancho')]
    for s in plan.get('spans', []):
        m.append(((s[1] + s[2]) / 2, f'b-roll {s[0]}'))
    for e in plan.get('extras', []):
        if 'in' in e:
            m.append((e['in'] + min(0.5, (e.get('out', e['in'] + 1) - e['in']) / 2), e.get('tipo', 'extra')))
        for t in e.get('items', [])[1:]:   # 26-11: cada cambio de la batería, el reloj o la lista también se mira
            m.append((t + 0.45, e.get('tipo', 'extra')))
    for t in plan.get('tops', []):
        if t[3]:
            m.append((t[0] + 0.4, 'rótulo'))
    if plan.get('follow'):
        m.append((plan['follow'][0] + 0.4, 'sígueme'))
    fin = max([t for t, _ in m] + [0])
    t = cada
    while t < fin:
        m.append((t, 'relleno'))
        t += cada
    m.sort()
    # uno por zona de 1,5 s; los que explican algo ganan al relleno
    out = []
    for t, q in m:
        if out and t - out[-1][0] < 1.5:
            if out[-1][1] == 'relleno' and q != 'relleno':
                out[-1] = (t, q)
            continue
        out.append((t, q))
    if len(out) > MAX:   # por importancia, no por orden: el cierre y los extras nunca se caen por estar al final
        peso = lambda q: 0 if q in ('gancho', 'sígueme') else 3 if q == 'rótulo' else 4 if q == 'relleno' else 1 if not q.startswith('b-roll') else 2
        out = sorted(sorted(out, key=lambda x: (peso(x[1]), x[0]))[:MAX])
    return [(round(t, 2), q) for t, q in out]


def hoja(pngs, dest):
    cols = 4
    w, h = 270, 480
    filas = (len(pngs) + cols - 1) // cols
    lienzo = Image.new('RGB', (cols * w, filas * (h + 34)), (10, 14, 22))
    d = ImageDraw.Draw(lienzo)
    try:
        f = ImageFont.truetype('arialbd.ttf', 20)
    except OSError:
        f = ImageFont.load_default()
    for i, (p, t, q) in enumerate(pngs):
        x, y = (i % cols) * w, (i // cols) * (h + 34)
        lienzo.paste(Image.open(p).convert('RGB').resize((w, h)), (x, y + 34))
        d.text((x + 8, y + 6), f'{t:.1f} s  {q}', fill=(224, 184, 60), font=f)
    lienzo.save(dest, quality=88)


def main(n, cada=6.0):
    P = RENDER / f'p{n}'
    if not (P / 'plan.json').exists():
        sys.exit(f'Falta {P / "plan.json"}: lanza antes montar.py {n}')
    ms = momentos(json.load(open(P / 'plan.json', encoding='utf-8')), cada)
    # bin/om es un script de sh que lanza node con cli/om.js; desde PowerShell no hay sh, así que se va directo a node
    js = OM.resolve().parents[3] / 'cli' / 'om.js'
    cmd = ['node', str(js)] if js.exists() else ['sh', str(OM)]
    r = subprocess.run(cmd + ['still', str(P), '--at', ','.join(str(t) for t, _ in ms)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    pngs = []
    for t, q in ms:
        p = next((x for x in P.glob('*.png') if re.fullmatch(rf'.*-{t:.2f}s\.png', x.name)), None)
        if p:
            pngs.append((p, t, q))
    if not pngs:
        sys.exit('om still no dejó fotogramas:\n' + (r.stderr or r.stdout)[-600:])
    (P / 'out').mkdir(exist_ok=True)
    dest = P / 'out' / 'prueba.jpg'
    hoja(pngs, dest)
    for p, _, _ in pngs:
        p.unlink()
    print(f'{len(pngs)} fotogramas -> {dest}')
    print('Enséñasela a Luismi. Cada corrección: python apuntar.py "lo que ha dicho" --pieza ' + str(n))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], float(a[a.index('--cada') + 1]) if '--cada' in a else 6.0)
