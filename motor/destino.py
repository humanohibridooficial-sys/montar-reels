# Dónde deja montar.sh cada pieza terminada (31-10, Luismi: "la pieza original como reel y sus 2 versiones como trial").
# El reel va en "<n> - <slug>/REEL - <slug>.mp4", una carpeta por contenido en la salida.
# Las versiones de prueba (spec 2026-12-21-trial-en-serie, fase 1): la pieza `min60` es el reel y `min60a`..`min60f` sus
# trials. Cada versión va en SU carpeta, para que la carga de las 07:10 de Negocio (hh-kpi scripts/que-subir-hoy.mjs) la
# lea como un trial con su versión:
#   2 PARA SUBIR/2 TRIAL/<fecha> - <tema> - TRIAL <L> - <qué cambia>/
#     REEL - <tema> TRIAL <L>.mp4      (la carga busca "REEL …mp4")
#     PORTADA - <tema> TRIAL <L>.jpg   (la de la pieza base)
#     CAPTION - <tema> TRIAL <L>.txt   (el de la pieza base: no se cambia lo que dice)
#     QUE-CAMBIA.txt                   "TRIAL <L> - <qué cambia>: <detalle>" y, si se sabe, "ORIGEN: <código del reel en IG>"
# Lo que cambia sale de la ficha de la versión: "trial": {"cambio": "...", "detalle": "...", "origenReel": "DhHtl6mK1hK",
# "tema": "..."}; "origenReel" y "tema" también valen en la ficha base. El tema, por defecto, es el título de la base.
#   python destino.py <salida> <n> <slug>          -> prepara la carpeta e imprime la ruta del mp4
#   python destino.py <salida> <n> <slug> --seco   -> enseña lo que haría, sin crear ni copiar nada
import datetime, json, pathlib, re, shutil, sys

LETRAS = 'abcdef'
PROHIBIDOS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
CODIGO_REEL = re.compile(r'^[A-Za-z0-9_-]{5,40}$')


def limpio(t, maximo=60):
    """Texto apto para nombre de carpeta en Windows y OneDrive."""
    t = re.sub(r'\s+', ' ', PROHIBIDOS.sub(' ', str(t or ''))).strip(' .')
    return t[:maximo].rstrip(' .')


def partir(n, existe_base):
    """('min60', 'a') si `n` es la versión de una pieza que existe; (n, None) si es un reel. 'vuelta' no es 'vuelt' + a."""
    if len(n) > 1 and n[-1] in LETRAS and existe_base(n[:-1]):
        return n[:-1], n[-1]
    return n, None


def trial_de(ficha, base):
    """Los datos de la versión: qué cambia, detalle, tema y el código del reel original. Error si falta lo que cambia."""
    t = ficha.get('trial') or {}
    cambio = limpio(t.get('cambio'))
    if not cambio:
        raise ValueError('la ficha de la versión no dice qué cambia: falta "trial": {"cambio": "..."}')
    origen = t.get('origenReel') or ficha.get('origenReel') or base.get('origenReel') or ''
    if origen and not CODIGO_REEL.match(origen):
        raise ValueError(f'origenReel "{origen}" no es el código de un reel (el de instagram.com/reel/<código>)')
    tema = limpio(t.get('tema') or base.get('tema') or base.get('titulo') or ficha.get('titulo'), 50).lower()
    if not tema:
        raise ValueError('sin tema: la ficha base no tiene "titulo"')
    detalle = re.sub(r'\s+', ' ', str(t.get('detalle') or '')).strip()
    return {'cambio': cambio, 'detalle': detalle, 'origen': origen, 'tema': tema}


def que_cambia(letra, d):
    """El QUE-CAMBIA.txt: una línea con lo que cambia y, si se sabe, otra con el reel original."""
    linea = f'TRIAL {letra.upper()} - {d["cambio"]}' + (f': {d["detalle"]}' if d['detalle'] else '')
    return linea + (f'\nORIGEN: {d["origen"]}' if d['origen'] else '') + '\n'


def plan_trial(salida, letra, d, fecha, base_dir):
    """Qué se crea para una versión: carpeta, mp4 y lo que lo acompaña ({destino: texto, fichero de la base o None})."""
    L = letra.upper()
    carpeta = pathlib.Path(salida) / '2 TRIAL' / f'{fecha} - {d["tema"]} - TRIAL {L} - {d["cambio"]}'
    nombre = f'{d["tema"]} TRIAL {L}'
    extra = {carpeta / 'QUE-CAMBIA.txt': que_cambia(letra, d)}
    for prefijo, ext in (('PORTADA', '.jpg'), ('CAPTION', '.txt')):
        hallado = next(iter(sorted(base_dir.glob(f'{prefijo}*{ext}'))), None) if base_dir else None
        extra[carpeta / f'{prefijo} - {nombre}{ext}'] = hallado
    return carpeta, carpeta / f'REEL - {nombre}.mp4', extra


def carpeta_base(raices, base):
    """La carpeta entregada de la pieza base ('min60 - fundido-en-el-minuto-60'), en la salida o ya en 5 SUBIDOS."""
    for raiz in map(pathlib.Path, raices):
        if not raiz.is_dir():
            continue
        for patron in (f'{base} - *', f'*/{base} - *', f'*/*/{base} - *'):
            hallada = next((p for p in sorted(raiz.glob(patron)) if p.is_dir() and '2 TRIAL' not in p.parts), None)
            if hallada:
                return hallada
    return None


def main(argv):
    seco = '--seco' in argv
    salida, n, slug = pathlib.Path(argv[0]), argv[1], argv[2]
    from rutas import FICHAS, CONTENIDO
    leer = lambda k: json.load(open(FICHAS / f'{k}.json', encoding='utf-8'))
    base, letra = partir(n, lambda k: (FICHAS / f'{k}.json').exists())
    if not letra:
        carpeta = next(iter(sorted(salida.glob(f'{base} - *'))), salida / f'{base} - {slug}')
        if not seco:
            carpeta.mkdir(parents=True, exist_ok=True)
        print((carpeta / f'REEL - {slug}.mp4').as_posix())
        return 0
    try:
        d = trial_de(leer(n), leer(base))
    except ValueError as e:
        print(f'{n}: {e}', file=sys.stderr)
        return 1
    origen_dir = carpeta_base([salida, CONTENIDO / '5 SUBIDOS'], base)
    carpeta, mp4, extra = plan_trial(salida, letra, d, datetime.date.today().isoformat(), origen_dir)
    faltan = [p.name for p, v in extra.items() if v is None]
    if faltan:
        print(f'{n}: AVISO, no está {" ni ".join(faltan)}: falta en la pieza base ({base} - *); la carga lo marcará', file=sys.stderr)
    if seco:
        for p, v in extra.items():
            print(f'  {p.name} <- {v!r}' if isinstance(v, str) else f'  {p.name} <- {v}', file=sys.stderr)
        print(mp4.as_posix())
        return 0
    carpeta.mkdir(parents=True, exist_ok=True)
    for p, v in extra.items():
        if isinstance(v, str):
            p.write_text(v, encoding='utf-8')
        elif v is not None:
            shutil.copyfile(v, p)
    print(mp4.as_posix())
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
