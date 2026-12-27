# B-roll por SIGNIFICADO (spec 2026-12-14-edicion-excelencia): el clip se elige por lo que dice la frase, no por las
# palabras de su nombre. Corre con su propio Python (~/.venvs/clip, torch CPU; "python_clip" en config.json).
#   python indice_broll.py indexar                 -> añade al índice los clips nuevos de las carpetas b-roll*
#   python indice_broll.py buscar "frase de la toma, en español" [--n 8] [--todos]
#       -> los clips que más se parecen, sin los ya usados (--todos los enseña también) y una hoja.jpg para MIRAR
#   python indice_broll.py marcas <fichero.mp4> ... -> qué marcas lleva cada clip (mujer, niño, marca)
# Las marcas (mujer, niño pequeño, logo) son AVISOS para revisar a ojo, nunca un aprobado: la puerta del plan falla si
# un b-roll marcado no lleva "revisado": true en la ficha.
import json, subprocess, sys, time, re, os
from pathlib import Path

import numpy as np
from rutas import CONTENIDO, DATOS

sys.stdout.reconfigure(encoding='utf-8')
IDX = DATOS / 'broll-indice.npz'
META = DATOS / 'broll-indice.json'
MODELO, PESOS = 'xlm-roberta-base-ViT-B-32', 'laion5b_s13b_b90k'   # multilingüe: la frase va en español tal cual
# Zero-shot en dos pasos (14-12, el de "familia contra fondo neutro" marcaba campos vacíos y se dejaba mujeres):
# 1) ¿hay una persona en el fotograma?  2) entre personas, ¿mujer u hombre? ¿niño o mayor? Se multiplican y se toma el
# peor de los 3 fotogramas. La marca (escudo de club) no se detecta bien: sigue siendo a ojo.
PERSONA = (['a photo of a person', 'people playing football', 'a person training'],
           ['an empty football pitch', 'a football on the grass', 'food on a plate', 'gym equipment with nobody', 'an empty room',
            'a close-up of football boots', 'a stadium with no people'])
MARCAS = {
    'mujer': (['a photo of a woman', 'a woman doing sport', 'a female football player', 'a girl'],
              ['a photo of a man', 'a man doing sport', 'a male football player', 'a teenage boy']),
    'nino': (['a small child', 'a little kid playing football', 'a child under ten years old'],
             ['a teenager', 'an adult man', 'a young man playing football', 'an adult woman']),
    'marca': (['a big visible brand logo', 'a sports brand logo on a shirt', 'a club crest on a jersey'],
              ['a plain shirt with no logo', 'a plain background']),
}
# Umbral por familia sobre persona x (mujer|niño): se calibra a ojo (ver spec, bitácora)
UMBRAL = {'mujer': 0.975, 'nino': 0.75, 'marca': 1.01}   # marca apagada: no separa (todo da alto)
marcado = lambda marcas: [k for k, p in marcas.items() if p >= UMBRAL.get(k, 1)]
_m = {}
_txt = {}


def _modelo():
    if not _m:
        import torch, open_clip
        torch.set_num_threads(max(1, (os.cpu_count() or 4) - 2))
        m, _, pre = open_clip.create_model_and_transforms(MODELO, pretrained=PESOS)
        m.eval()
        _m.update(m=m, pre=pre, tok=open_clip.get_tokenizer(MODELO), torch=torch)
    return _m


def _texto(frases):
    k = tuple(frases)
    if k not in _txt:
        _txt[k] = _texto_(frases)
    return _txt[k]


def _texto_(frases):
    M = _modelo()
    with M['torch'].no_grad():
        t = M['m'].encode_text(M['tok'](frases)).float()
    return (t / t.norm(dim=-1, keepdim=True)).numpy()


def _fotogramas(f):
    from PIL import Image
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)],
                               capture_output=True, text=True).stdout or 0)
    ims = []
    for p in (0.2, 0.5, 0.8):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{dur * p:.2f}', '-i', str(f), '-frames:v', '1', '-vf', 'scale=320:-2',
                            '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True)
        if r.stdout:
            import io
            ims.append(Image.open(io.BytesIO(r.stdout)).convert('RGB'))
    return ims, dur


def _clips():
    for raiz, _, fs in os.walk(CONTENIDO):
        if 'b-roll' in Path(raiz).name.lower() or '/b-roll' in raiz.replace('\\', '/').lower():
            for x in fs:
                if x.lower().endswith('.mp4'):
                    yield Path(raiz) / x


def _cargar():
    if IDX.exists() and META.exists():
        return np.load(IDX)['v'], json.load(open(META, encoding='utf-8'))
    return np.zeros((0, 3, 512), np.float32), []


def _p(v, si, no):
    """Probabilidad por fotograma de "si" frente a "no" (softmax de CLIP con temperatura 100)."""
    t = np.vstack([_texto(si), _texto(no)])
    logit = 100 * v @ t.T
    p = np.exp(logit - logit.max(1, keepdims=True)); p /= p.sum(1, keepdims=True)
    return p[:, :len(si)].sum(1)


def _marcas(v):
    """v: (3, d) fotogramas normalizados -> {familia: prob máx por fotograma}."""
    v = v.astype(np.float32)
    persona = _p(v, *PERSONA)
    return {fam: round(float(((_p(v, si, no) * (persona if fam != 'marca' else 1)).max())), 3) for fam, (si, no) in MARCAS.items()}


def recalcular():
    """Rehace las marcas con los vectores guardados (sin volver a abrir los vídeos)."""
    V, meta = _cargar()
    for i, m in enumerate(meta):
        m['marcas'] = _marcas(V[i])
    json.dump(meta, open(META, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('marcas rehechas:', len(meta), {k: sum(bool(k in marcado(m['marcas'])) for m in meta) for k in MARCAS})


def indexar():
    V, meta = _cargar()
    ya = {m['file'] for m in meta}
    nuevos = [c for c in _clips() if c.relative_to(CONTENIDO).as_posix() not in ya]
    print(f'{len(meta)} en el índice, {len(nuevos)} nuevos')
    M = _modelo(); vs = []; t0 = time.time()
    for i, c in enumerate(nuevos, 1):
        try:
            ims, dur = _fotogramas(c)
        except Exception as e:
            print('sin fotogramas:', c.name, type(e).__name__); continue
        if len(ims) < 3:
            ims = (ims * 3)[:3] if ims else None
        if not ims:
            continue
        with M['torch'].no_grad():
            e = M['m'].encode_image(M['torch'].stack([M['pre'](im) for im in ims])).float()
        e = (e / e.norm(dim=-1, keepdim=True)).numpy()
        vs.append(e)
        meta.append({'file': c.relative_to(CONTENIDO).as_posix(), 'dur': round(dur, 1), 'marcas': _marcas(e)})
        if i % 50 == 0 or i == len(nuevos):
            V2 = np.concatenate([V, np.stack(vs)]) if vs else V
            np.savez_compressed(IDX, v=V2.astype(np.float16)); json.dump(meta, open(META, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
            print(f'  {i}/{len(nuevos)}  ({(time.time() - t0) / i:.1f} s por clip)')
    print('índice:', len(meta), 'clips')


def _usados():
    f = DATOS / 'usados.json'
    ya = json.dumps(json.load(open(f, encoding='utf-8'))) if f.exists() else ''
    for fi in (DATOS / 'fichas').glob('*.json'):
        try:
            ya += ' ' + ' '.join(b.get('file', '') for b in json.load(open(fi, encoding='utf-8')).get('broll', []))
        except ValueError:
            pass
    return ya


def buscar(frase, n=8, todos=False):
    V, meta = _cargar()
    if not meta:
        sys.exit('índice vacío: python indice_broll.py indexar')
    q = _texto([frase])[0]
    s = (V.astype(np.float32) @ q).max(1)          # el mejor de sus 3 fotogramas
    ya = '' if todos else _usados()
    # el mismo clip de stock suele estar copiado con varios nombres (uno por pieza): se agrupa por fuente-id, y si
    # cualquiera de sus copias ya se usó, cuenta como usado
    clave = lambda f: (re.search(r'(pexels|pixabay|coverr|mixkit|fran|youtube)-([\w-]+?)\.mp4$', f) or re.search(r'(.*)', f)).group(0)
    usadas = {clave(m['file']) for m in meta if m['file'] in ya}
    vistas, filas = set(), []
    for i in np.argsort(-s):
        m = meta[i]
        k = clave(m['file'])
        if k in vistas or (not todos and k in usadas):
            continue
        vistas.add(k)
        avisos = marcado(m['marcas'])
        filas.append((float(s[i]), m, avisos))
        if len(filas) == n:
            break
    for sc, m, av in filas:
        print(f"{sc:.3f}  {m['file']}  ({m['dur']} s)" + (f"  REVISAR: {', '.join(av)}" if av else ''))
    _hoja(frase, filas)


def _hoja(frase, filas):
    from PIL import Image, ImageDraw
    d = DATOS / 'candidatos' / ('sig-' + re.sub(r'[^a-z0-9]+', '-', frase.lower())[:50].strip('-'))
    d.mkdir(parents=True, exist_ok=True)
    bloques = []
    for sc, m, av in filas:
        ims, _ = _fotogramas(CONTENIDO / m['file'])
        if not ims:
            continue
        ims = [im.resize((200, round(200 * im.height / im.width))) for im in ims]
        h = max(im.height for im in ims)
        b = Image.new('RGB', (620, h + 34), (0, 0, 0))
        for j, im in enumerate(ims):
            b.paste(im, (j * 205, 34))
        ImageDraw.Draw(b).text((6, 6), f"{sc:.3f} {Path(m['file']).name[:70]}" + ('  REVISAR: ' + ','.join(av) if av else ''),
                               fill=(255, 80, 80) if av else (255, 255, 255))
        bloques.append(b)
    if not bloques:
        return
    cols = 2
    filas_ = [bloques[i:i + cols] for i in range(0, len(bloques), cols)]
    H = sum(max(x.height for x in f) for f in filas_)
    hoja = Image.new('RGB', (620 * cols, H)); y = 0
    for f in filas_:
        for j, x in enumerate(f):
            hoja.paste(x, (j * 620, y))
        y += max(x.height for x in f)
    hoja.save(d / 'hoja.jpg', quality=85)
    print('hoja:', d / 'hoja.jpg')


def marcas(ficheros):
    _, meta = _cargar()
    por = {m['file']: m for m in meta}
    for f in ficheros:
        r = Path(f)
        k = (r.relative_to(CONTENIDO) if r.is_absolute() else r).as_posix()
        m = por.get(k)
        print(k, m['marcas'] if m else 'NO ESTÁ EN EL ÍNDICE')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'indexar':
        indexar()
    elif a[0] == 'buscar':
        buscar(a[1], int(a[a.index('--n') + 1]) if '--n' in a else 8, '--todos' in a)
    elif a[0] == 'recalcular':
        recalcular()
    elif a[0] == 'marcas':
        marcas(a[1:])
