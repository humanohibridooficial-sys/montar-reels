# Cada corrección de Luismi, a UN solo sitio que el director lee siempre (spec 2026-11-26-editor-que-aprende-y-futbol):
# la sección "Correcciones aprendidas" de mi-estilo/estilo.md. Así cada pieza sale mejor que la anterior.
#   python apuntar.py "subtítulos más grandes en los reels a padres" [--pieza 101]
#   python apuntar.py --ver      -> las últimas 15
import os, sys, time
from pathlib import Path

from rutas import MOTOR, _c

sys.stdout.reconfigure(encoding='utf-8')
ESTILO = Path(os.path.expanduser(_c['estilo'])) if 'estilo' in _c else MOTOR.parent / 'mi-estilo' / 'estilo.md'
SECCION = '## Correcciones aprendidas'


def leer():
    if not ESTILO.exists():
        sys.exit(f'No existe {ESTILO}: copia mi-estilo/estilo.ejemplo.md a estilo.md')
    return ESTILO.read_text(encoding='utf-8')


def apuntar(texto, pieza=None):
    s = leer()
    linea = f"- {time.strftime('%d-%m')}{f' (pieza {pieza})' if pieza else ''}: {texto.strip()}"
    if SECCION not in s:
        s = s.rstrip() + f'\n\n{SECCION}\n'
    i = s.index(SECCION) + len(SECCION)
    j = s.find('\n## ', i)          # la sección acaba donde empieza la siguiente (o al final)
    j = len(s) if j == -1 else j
    s = s[:j].rstrip() + '\n' + linea + '\n' + s[j:]
    ESTILO.write_text(s, encoding='utf-8')
    print(f'apuntado en {ESTILO}:\n{linea}')


def ver(n=15):
    s = leer()
    if SECCION not in s:
        print('sin correcciones todavía'); return
    i = s.index(SECCION) + len(SECCION)
    j = s.find('\n## ', i)
    lineas = [l for l in s[i:None if j == -1 else j].splitlines() if l.startswith('- ')]
    print('\n'.join(lineas[-n:]))


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == '--ver':
        ver()
    else:
        apuntar(a[0], a[a.index('--pieza') + 1] if '--pieza' in a else None)
