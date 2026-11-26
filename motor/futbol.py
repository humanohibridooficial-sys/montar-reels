# Gestor de recursos de fútbol (spec 2026-11-26-editor-que-aprende-y-futbol). El b-roll se pide por SITUACIÓN de
# fútbol ("un choque", "el banquillo"), no por "fútbol". Fuentes: la biblioteca con licencia, el buscador gratis
# (Pexels, Pixabay, Coverr, canal de Fran) y tus propias grabaciones. Nada de TikTok ni de vídeos de otros: todo
# puede ir a anuncio. TikTok vale como referencia de qué plano buscar, no como fuente.
#   python futbol.py estado                      -> clips por situación y huecos (menos de MINIMO)
#   python futbol.py etiquetar                   -> pone "situacion" en biblioteca.json (copia antes)
#   python futbol.py buscar <situacion>          -> los clips que hay de esa situación
#   python futbol.py rellenar <situacion> [--n 3] -> lanza el buscador con licencia; deja hojas para elegir
#   python futbol.py propia <carpeta> <situacion> -> apunta tus grabaciones de campo (la carpeta, dentro del contenido)
import json, shutil, sys, time
from pathlib import Path

import broll
from rutas import DATOS, CONTENIDO

sys.stdout.reconfigure(encoding='utf-8')
BIB = DATOS / 'biblioteca.json'
MINIMO = 4
# situación: (palabras en español que la delatan en fichero/descripción, consultas en inglés para el buscador)
SITUACIONES = {
    'choque':       (['choque', 'duelo', 'contacto', 'rebotado', 'entrada', 'disputa', 'hombro'],
                     ['football players shoulder challenge', 'soccer tackle duel', 'soccer players fighting for the ball']),
    'sprint':       (['sprint', 'carrera', 'espacio', 'velocidad', 'arrancada', 'correr con balon'],
                     ['soccer player sprinting with ball', 'football player running fast pitch']),
    'cansancio':    (['cansado', 'cansancio', 'sin piernas', 'agotado', 'minuto 70', 'rodillas', 'no llega'],
                     ['tired soccer player hands on knees', 'exhausted football player breathing']),
    'banquillo':    (['banquillo', 'suplente', 'cambio', 'sentado', 'no juega', 'mister le'],
                     ['soccer substitute bench', 'football player sitting on bench watching']),
    'grada':        (['grada', 'padre', 'padres', 'madre', 'animando', 'desde fuera'],
                     ['parents watching youth soccer match', 'father watching football game stands']),
    'vestuario':    (['vestuario', 'charla', 'taquilla', 'botas', 'atarse'],
                     ['football locker room', 'soccer player tying boots', 'coach team talk locker room']),
    'partido':      (['partido', 'gol', 'porteria', 'celebracion', 'focos', 'estadio', 'carpa'],
                     ['soccer match night floodlights', 'youth football match goal celebration']),
    'entreno':      (['entreno', 'conos', 'rondo', 'calentamiento', 'trote', 'ejercicio con balon'],
                     ['soccer training cones drill', 'football team warm up training']),
    'fuerza':       (['fuerza', 'gimnasio', 'sentadilla', 'peso muerto', 'pesas', 'salto', 'nordico'],
                     ['young athlete squat gym', 'soccer player strength training gym', 'box jump athlete']),
    'recuperacion': (['recuperar', 'recuperacion', 'estirar', 'estiramiento', 'hielo', 'foam', 'masaje', 'fisio'],
                     ['athlete stretching after training', 'foam roller recovery athlete', 'ice bath athlete']),
    'comida':       (['comida', 'comer', 'plato', 'pasta', 'arroz', 'cena', 'cocina', 'nevera', 'desayuno', 'hambre'],
                     ['healthy pasta dinner plate', 'teenager eating meal kitchen', 'meal prep chicken rice']),
    'hidratacion':  (['agua', 'beber', 'botella', 'isotonica', 'sudor', 'peso'],
                     ['soccer player drinking water bottle', 'athlete hydration sweat']),
    'descanso':     (['dormir', 'cama', 'sueno', 'despertador', 'noche', 'descanso'],
                     ['teenager sleeping bed', 'alarm clock morning bedroom']),
    'lesion':       (['lesion', 'isquio', 'dolor', 'tobillo', 'rodilla', 'camilla'],
                     ['soccer player injury holding leg', 'football player hamstring pain']),
    'estudio':      (['estudiar', 'bachillerato', 'universidad', 'clase', 'deberes', 'examen'],
                     ['teenager studying desk', 'student homework laptop night']),
    'viaje':        (['autobus', 'viaje', 'fuera de casa', 'mochila', 'coche'],
                     ['team bus travel', 'teenager backpack bus window']),
}
LIC_PROPIA = ('Grabado por Luismi: uso libre. Si salen menores reconocibles, permiso firmado de sus padres '
              'antes de usarlo en anuncio.')


def carga(con_disco=False):
    bib = json.load(open(BIB, encoding='utf-8')) if BIB.exists() else []
    if con_disco:   # clips bajados que nunca se apuntaron en biblioteca.json (el nombre del fichero dice la frase)
        from rutas import REUTILIZABLES
        ya = {b['file'] for b in bib}
        for f in REUTILIZABLES.rglob('*.mp4'):
            rel = f.relative_to(CONTENIDO).as_posix()
            if rel not in ya and ('b-roll' in rel or 'biblioteca' in rel):
                bib.append({'file': rel, 'describe': f.stem, 'sin_apuntar': True})
    return bib


def texto(b):
    return broll.sin_tildes(' '.join(str(b.get(k, '')) for k in ('tema', 'subtema', 'describe', 'file')).replace('-', ' ').replace('_', ' '))


def situacion(b):
    # la etiqueta puesta gana; si no, la situación con más palabras que aparezcan (empate o cero: ninguna)
    if b.get('situacion'):
        return b['situacion']
    t = texto(b)
    puntos = sorted(((sum(p in t for p in es), s) for s, (es, _) in SITUACIONES.items()), reverse=True)
    if puntos[0][0] and (len(puntos) == 1 or puntos[0][0] > puntos[1][0]):
        return puntos[0][1]
    return None


def estado():
    bib = carga(con_disco=True)
    cuenta = {s: 0 for s in SITUACIONES}
    sin = 0
    for b in bib:
        s = situacion(b)
        if s in cuenta:
            cuenta[s] += 1
        else:
            sin += 1
    fuera = sum(1 for b in bib if b.get('sin_apuntar'))
    print(f'{len(bib)} clips ({fuera} en disco sin apuntar en biblioteca.json); {sin} sin situación clara\n')
    for s, n in sorted(cuenta.items(), key=lambda x: x[1]):
        print(f"  {'HUECO ' if n < MINIMO else '      '}{s:<13} {n:>3}")
    huecos = [s for s, n in cuenta.items() if n < MINIMO]
    if huecos:
        print(f'\nPara rellenar: python futbol.py rellenar <situacion>   ({", ".join(huecos)})')


def etiquetar():
    bib = carga()
    copia = BIB.with_name(f"biblioteca.backup-futbol-{time.strftime('%Y%m%d-%H%M%S')}.json")
    shutil.copy2(BIB, copia)
    n = 0
    for b in bib:
        if not b.get('situacion'):
            s = situacion(b)
            if s:
                b['situacion'] = s; n += 1
    json.dump(bib, open(BIB, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{n} clips etiquetados; copia de antes en {copia.name}')


def buscar(s):
    if s not in SITUACIONES:
        sys.exit(f'situaciones: {", ".join(SITUACIONES)}')
    hits = [b for b in carga(con_disco=True) if situacion(b) == s]
    for b in hits:
        f = b.get('fuente') or next((x for x in ('pexels', 'pixabay', 'mixkit', 'coverr') if x in b['file']), '?')
        print(f"  {b['file']}  ({f}{', IA' if b.get('ia') else ''})  {b.get('describe', '')[:60]}")
    print(f'{len(hits)} clips de "{s}"' + ('' if hits else f': python futbol.py rellenar {s}'))


def rellenar(s, n=3):
    if s not in SITUACIONES:
        sys.exit(f'situaciones: {", ".join(SITUACIONES)}')
    import buscar_broll
    es, en = SITUACIONES[s]
    for q in en:
        print(f'\n######## {s}: "{q}"')
        buscar_broll.buscar(q, ' '.join(es[:3]), n)
    print(f'\nMira cada hoja y baja el bueno con: python buscar_broll.py bajar "<consulta>" <fuente:id> {s}-<lo-que-se-ve>'
          f'\nDespués: python futbol.py etiquetar')


def propia(carpeta, s):
    if s not in SITUACIONES:
        sys.exit(f'situaciones: {", ".join(SITUACIONES)}')
    d = Path(carpeta).resolve()
    try:
        d.relative_to(CONTENIDO.resolve())
    except ValueError:
        sys.exit(f'La carpeta tiene que estar dentro de {CONTENIDO} (las fichas usan rutas relativas a ella)')
    bib = carga()
    ya = {b['file'] for b in bib}
    nuevos = 0
    for f in sorted(d.glob('*')):
        if f.suffix.lower() not in ('.mp4', '.mov'):
            continue
        rel = f.relative_to(CONTENIDO.resolve()).as_posix()
        if rel in ya:
            continue
        bib.append({'file': rel, 'tema': 'futbol', 'situacion': s, 'describe': f.stem, 'fuente': 'propia',
                    'licencia': LIC_PROPIA, 'autor': 'Luismi', 'bajado': time.strftime('%Y-%m-%d')})
        nuevos += 1
    if nuevos:
        shutil.copy2(BIB, BIB.with_name(f"biblioteca.backup-propia-{time.strftime('%Y%m%d-%H%M%S')}.json"))
        json.dump(bib, open(BIB, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{nuevos} grabaciones propias apuntadas como "{s}". Pon en "describe" lo que se ve si el nombre no lo dice.')


if __name__ == '__main__':
    a = sys.argv[1:] or ['estado']
    if a[0] == 'estado':
        estado()
    elif a[0] == 'etiquetar':
        etiquetar()
    elif a[0] == 'buscar':
        buscar(a[1])
    elif a[0] == 'rellenar':
        rellenar(a[1], int(a[a.index('--n') + 1]) if '--n' in a else 3)
    elif a[0] == 'propia':
        propia(a[1], a[2])
    else:
        sys.exit(__doc__ if __doc__ else 'estado | etiquetar | buscar | rellenar | propia')
