# Lo que funcionó de verdad (spec 2026-11-26-editor-que-aprende-y-futbol): cruza la retención real de Instagram
# (tabla kpi_ig_pieza de Negocio, solo lectura) con cada pieza del motor y lo que llevó (usados.json).
#   python resultados.py [--desde kpi.json]   -> mi-estilo/lo-que-funciona.md (lo lee el director) y <datos>/resultados.json
# Credenciales: SUPABASE_URL (o NEXT_PUBLIC_SUPABASE_URL) y SUPABASE_SERVICE_ROLE_KEY, del .env del repo o de
# HH-DIETAS/.env.local. Solo hace un GET; nunca escribe en la base. Las claves no se imprimen.
import json, re, subprocess, sys, unicodedata, urllib.parse, urllib.request
from pathlib import Path

from rutas import DATOS, SALIDA, MOTOR
from buscar_broll import clave

sys.stdout.reconfigure(encoding='utf-8')
ENV_HH = [Path.home() / 'HH-DIETAS' / '.env.local']
MD = MOTOR.parent / 'mi-estilo' / 'lo-que-funciona.md'


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def reels():
    url = clave('SUPABASE_URL', ficheros=ENV_HH) or clave('NEXT_PUBLIC_SUPABASE_URL', ficheros=ENV_HH)
    k = clave('SUPABASE_SERVICE_ROLE_KEY', ficheros=ENV_HH)
    if not (url and k):
        sys.exit('Faltan SUPABASE_URL y SUPABASE_SERVICE_ROLE_KEY (.env del repo o HH-DIETAS/.env.local)')
    q = urllib.parse.urlencode({'select': 'publicado_en,caption,permalink,visualizaciones,alcance,retencion_media_ms,skip_rate,'
                                          'guardados,compartidos,seguidores_ganados',
                                'tipo_producto': 'in.(CLIPS,REELS)', 'order': 'publicado_en.desc', 'limit': '120'})
    req = urllib.request.Request(f'{url}/rest/v1/kpi_ig_pieza?{q}', headers={'apikey': k, 'Authorization': f'Bearer {k}'})
    return json.load(urllib.request.urlopen(req, timeout=30))


def _dur(mp4):
    if not mp4:
        return None
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(mp4)],
                       capture_output=True, text=True)
    return float(r.stdout) if r.stdout.strip() else None


def piezas():
    # cada CAPTION*.txt de la salida, también en subcarpetas ("1 NORMAL/D01 - 61 - slug", "2 TRIAL/41 - slug" con
    # CAPTION TRIAL A y B). La pieza es el número que va antes del slug; su vídeo, el REEL de esa carpeta.
    out = []
    for cap in SALIDA.rglob('CAPTION*.txt'):
        d = cap.parent
        partes = d.name.split(' - ')
        if len(partes) < 2:
            continue
        pieza = partes[-2] if len(partes) >= 3 else partes[0]
        lineas = [l for l in cap.read_text(encoding='utf-8', errors='ignore').splitlines() if l.strip()]
        variante = re.search(r'TRIAL ([AB])', cap.name)
        reel = (next(d.glob(f'*{variante.group(0)}*.mp4'), None) if variante else None) or next(d.glob('REEL*.mp4'), None) \
            or next(d.glob('*.mp4'), None)
        out.append({'pieza': pieza + (variante.group(1).lower() if variante else ''), 'carpeta': d.name,
                    'texto': norm(' '.join(lineas[:3])), 'dur': _dur(reel)})
    return out


def casa(caption, p):
    # el caption publicado empieza como el del .txt, o comparte casi todas sus primeras palabras (se retoca al publicar)
    c = norm(caption)
    if not c or not p['texto']:
        return False
    if c[:30] and p['texto'].startswith(c[:30]):
        return True
    a, b = c.split()[:12], set(p['texto'].split()[:20])
    return len(a) >= 6 and sum(w in b for w in a) / len(a) >= 0.75


def enlaces():
    # publicados.json (en <datos>): {"<permalink>": "<pieza>"} o {"<permalink>": {"pieza": ..., "dur": segundos}}
    # para los reels que no se pueden cruzar por el caption
    # (publicados sin caption, o con uno que no tiene nada que ver con el .txt)
    f = DATOS / 'publicados.json'
    return json.load(open(f, encoding='utf-8')) if f.exists() else {}


def main(desde=None):
    # --desde <fichero.json>: las filas de kpi_ig_pieza ya exportadas (p. ej. por el MCP de Supabase), sin tocar claves
    rs = json.load(open(desde, encoding='utf-8')) if desde else reels()
    ps = piezas()
    usados = {u['pieza']: u for u in json.load(open(DATOS / 'usados.json', encoding='utf-8'))} if (DATOS / 'usados.json').exists() else {}
    a_mano = enlaces()
    filas = []
    for r in rs:
        fijo = a_mano.get(r.get('permalink') or '')
        fijo = fijo if isinstance(fijo, dict) else ({'pieza': fijo} if fijo else None)
        p = ({'pieza': fijo['pieza'], 'dur': fijo.get('dur') or next((q['dur'] for q in ps if q['pieza'] == fijo['pieza']), None)}
             if fijo else None) \
            or next((p for p in ps if casa(r.get('caption'), p)), None)
        ret = (r.get('retencion_media_ms') or 0) / 1000
        u = usados.get(p['pieza'], usados.get(p['pieza'].rstrip('ab'), {})) if p else {}
        filas.append({
            'fecha': (r.get('publicado_en') or '')[:10], 'pieza': p['pieza'] if p else None,
            'texto': (r.get('caption') or '(sin caption)').split('\n')[0][:60], 'dur_s': round(p['dur'], 1) if p and p['dur'] else None,
            'ret_s': round(ret, 1), 'visto_pct': round(100 * ret / p['dur']) if p and p['dur'] else None,
            'skip': r.get('skip_rate'), 'vistas': r.get('visualizaciones'), 'guardados': r.get('guardados'),
            'compartidos': r.get('compartidos'), 'gancho': u.get('gancho'), 'recursos': u.get('recursos'),
            'permalink': r.get('permalink')})
    json.dump(filas, open(DATOS / 'resultados.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    del_motor = sorted([f for f in filas if f['pieza']], key=lambda f: -(f['visto_pct'] if f['visto_pct'] is not None else -1))
    fuera = [f for f in filas if not f['pieza']][:15]
    L = ['# Lo que funciona (sale de resultados.py; no se edita a mano)', '',
         'Retención real de Instagram por pieza del motor, ordenada por % visto (retención media / duración).',
         'Comparar en %, no en segundos: un reel corto retiene menos segundos aunque lo vean entero.',
         'Skip = % que se va en los primeros segundos (cuanto más bajo, mejor gancho).', '',
         '| % visto | skip | pieza | fecha | dur | ret | vistas | guard. | comp. | gancho | recursos |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    for f in del_motor:
        L.append(f"| {f['visto_pct']} % | {f['skip']} | {f['pieza']} | {f['fecha']} | {f['dur_s']} s | {f['ret_s']} s | {f['vistas']} | "
                 f"{f['guardados']} | {f['compartidos']} | {', '.join(f['gancho'] or [])} | {', '.join(f['recursos'] or [])} |")
    L += ['', '## Reels publicados que no salieron del motor (o sin caption que cruzar)', '',
          'Sirven de contraste: brutos, montajes a mano, otras versiones.', '',
          '| fecha | ret | skip | vistas | texto |', '|---|---|---|---|---|']
    for f in fuera:
        L.append(f"| {f['fecha']} | {f['ret_s']} s | {f['skip']} | {f['vistas']} | {f['texto']} |")
    MD.parent.mkdir(exist_ok=True)
    MD.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print(f'{len(rs)} reels de Instagram; {len(del_motor)} cruzados con su pieza; {len(fuera)} fuera del motor')
    print(f'-> {MD}')
    for f in del_motor[:5]:
        print(f"  {f['visto_pct']:>3} %  skip {f['skip']}  {f['pieza']}")


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[a.index('--desde') + 1] if '--desde' in a else None)
