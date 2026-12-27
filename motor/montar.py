# Monta una pieza de "1 TOMAS EN BRUTO" con el estilo de los ejemplos (Carla y los otros tres), sobre la plantilla talking-head
# de Huashu. Todo lo propio de cada pieza vive en su ficha piezas/<n>.json; esto es común.
#   python montar.py 76        -> deja p76/ listo para "om render" (y p76/plan.json para mezcla.py)
# Ficha: video, keep [[a,b],...] en segundos de la toma, fix {palabra: corregida}, subsTop, origin,
#   broll [{id, file, ss, in: cue, out: cue, modo: ''|'split'}], tops [[cue, cue, linea1, linea2, cursiva]] ("\n" o "|" parte la línea),
#   panel {items: [[cue, h1, h2, bala, broll_id]], fin: cue}, byn [cue, cue], tachado {texto, in, raya, out},
#   num {texto, in, out}, leaks [cue], claves [...], serif [...], follow cue,
#   Un extra con "conSubs": true no esconde el subtítulo (16-11, revisor 28x: el marcador a y 290 deja sitio al subtítulo debajo).
#   Y uno con "sinSubs": true lo esconde aunque su tipo no lo haga (20-11, revisor 94: la palabra "detras" a la altura del subtítulo).
#   extras [{tipo, in: cue, out: cue, ...}] (recursos del 30-10, ver el apartado 5).  Una cue es "palabra", "palabra#2"
#   (la segunda vez que sale en el montaje), "palabra#2>" (su final) o un número (segundo del montaje).
#   22-12 (fichas que escribe ganchos.py): "gancho" [in, out] (s de la toma) va DELANTE del cuerpo; las cues de la ficha
#   siguen siendo las del cuerpo (una palabra se busca a partir del gancho; un número > 0 se corre lo que dure el gancho).
#   "vozDe": la voz limpia y las palabras son las de esa pieza (la base). Sin las dos claves, todo igual que antes.
import json, subprocess, re, sys, shutil, pathlib, html

N = sys.argv[1]
from rutas import CONTENIDO, TOMAS, FICHAS, PALABRAS, VOZ, RENDER, PLANTILLA, SCRIPTS, PY_SILUETA, PERFIL, REUTILIZABLES, DATOS
from estilo import CSS, JS, REALISMO
import ganchos
F = json.load(open(FICHAS / f'{N}.json', encoding='utf-8'))
P = RENDER / f'p{N}'
VN = F.get('vozDe', N)   # de qué pieza son la voz limpia y las palabras
GANCHO = F.get('gancho')
# Con carpeta: relativa a carpeta_contenido. Sin ella, en carpeta_tomas (las DJI) o en carpeta_contenido (las del móvil, m1-m7).
SRC = CONTENIDO / F['video'] if '/' in F['video'] or not (TOMAS / F['video']).exists() else TOMAS / F['video']
def run(*a):
    subprocess.run(a, check=True)

# Tramos finales: los de la ficha, menos lo que dice "quitar" (muletillas, repeticiones) y menos las pausas
# de más de 0,35 s que mide la voz limpia, que se dejan en ~0,22 s (ritmo de los ejemplos).
# "pausaGiro" (ficha, opcional): segundos de la toma donde empieza la palabra del giro ("necesitas", "lo que
# hago"...). El silencio grabado justo antes se deja en ~0,65 s en vez de ~0,22 (método Miralles; prueba del
# 09-11 en 3-4 reels antes de dejarlo fijo: medido, el hueco antes del giro quedaba en 0,0-0,4 s).
GIROS = F.get('pausaGiro', [])
def recortar(keep, quitar, pausas):
    def tramo(s, e):
        if any(0 <= g - e <= 0.3 for g in GIROS):
            return [s + 0.10, e - 0.55] if e - s > 0.75 else None
        return [s + 0.12, e - 0.10]
    fuera = sorted([list(q) for q in quitar] + [t for s, e in pausas if e - s > 0.35 for t in [tramo(s, e)] if t])
    out = []
    for a, b in keep:
        cur = a
        for s, e in fuera:
            if e <= cur or s >= b:
                continue
            if s - cur > 0.15:
                out.append([round(cur, 3), round(s, 3)])
            cur = max(cur, e)
        if b - cur > 0.15:
            out.append([round(cur, 3), round(b, 3)])
    return out

_sd = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(VOZ / f'{VN}-limpio.wav'), '-af', 'silencedetect=noise=-38dB:d=0.35',
                      '-f', 'null', '-'], capture_output=True, text=True).stderr
PAUSAS = [(float(a), float(b)) for a, b in re.findall(r'silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)', _sd)] if F.get('apretar', True) else []
KEEP = recortar(F['keep'], F.get('quitar', []), PAUSAS)
# 22-12: el gancho, recortado como el cuerpo (fuera el silencio grabado antes y después), va delante
KEEP_G = recortar([GANCHO], F.get('quitar', []), PAUSAS) if GANCHO else []
if GANCHO and not KEEP_G:
    sys.exit(f'{N}: el gancho {GANCHO} se queda vacío al quitar los silencios; revisa sus segundos')
NG = len(KEEP_G)
KEEP = KEEP_G + KEEP
# Un tramo no acaba a mitad de palabra (30-10: el 76 cortaba "banquillo" en 46,15 y la voz seguía hasta 46,31).
# Si al final del tramo aún hay voz, se alarga hasta el silencio siguiente + 0,08 s (o la mitad del silencio, si es corto, para no
# coger el arranque de la palabra de después): como mucho 0,4 s y sin pisar el tramo de después.
_sd = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(VOZ / f'{VN}-limpio.wav'), '-af', 'silencedetect=noise=-38dB:d=0.06',
                      '-f', 'null', '-'], capture_output=True, text=True).stderr
_sil = [(float(a), float(b)) for a, b in re.findall(r'silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)', _sd)]
for i, (a, b) in enumerate(KEEP):
    if any(s <= b <= e for s, e in _sil):
        continue
    # "cortesExactos" (ficha, 30-11 marca8ad): finales de tramo (s de la toma) que no se alargan, para dejar fuera una
    # muletilla pegada a la palabra ("familia, ¿no?"); el empalme lo tapa un efecto de la ficha ("sfx").
    if any(abs(b - x) < 0.02 for x in F.get('cortesExactos', [])):
        continue
    sig =[(s, e) for s, e in _sil if b < s <= b + 0.4]
    tope = KEEP[i + 1][0] if i + 1 < len(KEEP) and KEEP[i + 1][0] > b else float('inf')
    if sig:
        KEEP[i][1] = round(min(sig[0][0] + 0.08, (sig[0][0] + sig[0][1]) / 2, tope), 3)
# El "sígueme" no se puede cortar: el último tramo acaba 0,15 s después de que acabe la voz de verdad.
_sd = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(VOZ / f'{VN}-limpio.wav'), '-af', 'silencedetect=noise=-38dB:d=0.3',
                      '-f', 'null', '-'], capture_output=True, text=True).stderr
_b = KEEP[-1][1]
_fin = [float(s) for s, e in re.findall(r'silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)', _sd)
        if float(e) > _b and _b - 0.6 < float(s) < _b + 1.0]
if _fin and not F.get('finExacto'):
    # "cola" (ficha, opcional): segundos de silencio tras la última palabra. Con apretar activo el motor deja ~0,15 s
    # y la cola se queda corta (pieza 90, 09-11): las piezas piden 0,5-0,8 s sin tener que apagar apretar.
    KEEP[-1][1] = round(_fin[0] + F.get('cola', 0.15), 3)

if not (P / 'vendor').exists():
    shutil.copytree(PLANTILLA / 'vendor', P / 'vendor')
(P / 'assets/broll').mkdir(parents=True, exist_ok=True)
shutil.copytree(PLANTILLA / 'fonts', P / 'assets/fonts', dirs_exist_ok=True)
# "lut" (ficha, opcional, 11-11): {nombre: un LUT .cube del pack, fuerza: 0-1}. Tiñe la toma y el b-roll, nunca los rótulos.
LUT = F.get('lut')
VF_LUT = ''
if LUT:
    import pack
    shutil.copy(REUTILIZABLES / pack.buscar('lut', LUT['nombre'])['file'], P / 'assets/lut.cube')
    _l = (P / 'assets/lut.cube').as_posix().replace(':', r'\:')
    VF_LUT = (f",split[lo][ll];[ll]lut3d=file='{_l}',format=yuv420p[lt];"
              f"[lo][lt]blend=all_mode=normal:all_opacity={float(LUT.get('fuerza', 0.6))}")
# "color" (ficha, opcional, 10-12): "realismo" pone la capa de realismo de estilo.py en la toma y el b-roll, debajo
# de los rótulos. Con ella, acabado.py no aplica su grado de marca encima (solo el grano), para no teñir dos veces.
COLOR = F.get('color')
if COLOR and LUT:
    sys.exit('la ficha lleva "lut" y "color" a la vez: es una u otra')
if COLOR == 'realismo':
    VF_LUT += ',' + REALISMO
elif COLOR:
    sys.exit(f'color desconocido en la ficha: {COLOR} (vale "realismo")')

def nuevo(t):
    acc = 0.0
    for a, b in KEEP:
        if a <= t <= b:
            return round(acc + t - a, 3)
        acc += b - a
    return None

LEN = round(sum(b - a for a, b in KEEP), 3)

# ---- 1. toma cortada; voz limpia (DeepFilterNet) con la cadena de voz --------------------------------
# Con muchos cortes, un trim por tramo vuelve a decodificar la toma desde el principio cada vez: el vídeo se
# elige por número de fotograma en una sola pasada, y los cortes se ajustan a fotograma para que la voz no se desfase.
FPS = 30
KEEP = [[round(round(a * FPS) / FPS, 4), round(round(b * FPS) / FPS, 4)] for a, b in KEEP]
LEN = round(sum(b - a for a, b in KEEP), 3)
DESPL = round(sum(b - a for a, b in KEEP[:NG]), 3)   # lo que dura el gancho en el montaje (0 sin gancho)
# 22-12: sin gancho, el select de siempre; con el gancho grabado después del cuerpo, una entrada de la toma por tanda
EXTRA_SRC, VSEL = ganchos.video(KEEP, FPS)
# "cierre" (ficha, opcional, 10-11 marca4): segundos sin voz tras la última palabra. La imagen se queda en su último
# fotograma y el audio en silencio; el b-roll y los rótulos del cierre entran con cue numérica (> fin de la voz).
CIERRE = float(F.get('cierre', 0))
parts = VSEL + (f',tpad=stop_mode=clone:stop_duration={CIERRE}' if CIERRE else '') + VF_LUT + '[v];' + ''.join(
    f'[1:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={round(b - a - 0.015, 3)}:d=0.015[a{i}];'
    for i, (a, b) in enumerate(KEEP))
cat = ''.join(f'[a{i}]' for i in range(len(KEEP))) + f'concat=n={len(KEEP)}:v=0:a=1' + (f',apad=pad_dur={CIERRE}' if CIERRE else '') + '[a]'
LEN = round(LEN + CIERRE, 3)
run('ffmpeg', '-v', 'error', '-y', '-i', str(SRC), '-i', str(VOZ / f'{VN}-limpio.wav'), *['-i', str(SRC)] * EXTRA_SRC, '-filter_complex', parts + cat,
    '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', str(P / 'assets/talk.mp4'))
# "profundidad" (ficha, opcional, 10-12): {"desenfoque": 0-1}. Desenfoca el fondo de la toma según un mapa de
# profundidad (Video Depth Anything, GPU local), en degradado: tú nítido, el campo como con un objetivo abierto.
# Va antes de "detras", que recorta la silueta sobre esta misma toma. Entorno: ~/.venvs/ia.
PROF = F.get('profundidad')
if PROF and PROF.get('desenfoque'):
    _py = pathlib.Path.home() / '.venvs/ia/Scripts/python.exe'
    if not _py.exists():
        _py = pathlib.Path.home() / '.venvs/ia/bin/python'
    run(str(_py), str(SCRIPTS / 'fondo_profundidad.py'), str(P / 'assets/talk.mp4'), str(P / 'assets/talk-prof.mp4'),
        str(float(PROF['desenfoque'])))
    shutil.move(P / 'assets/talk-prof.mp4', P / 'assets/talk.mp4')
run('ffmpeg', '-v', 'error', '-y', '-i', str(P / 'assets/talk.mp4'), '-vn',
    # 30-10: las tomas del DJI saturan (27 golpes en el 76) y la voz cae 20 dB por encima de 2,5 kHz (suena apagada):
    # se reconstruyen los picos recortados, se quita algo de barro y se le devuelve presencia y aire antes del de-esser.
    '-af', 'adeclip,highpass=f=80,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=4,highshelf=f=7000:g=3,'
           'lowpass=f=14000,acompressor=threshold=-20dB:ratio=2:attack=10:release=120,deesser',
    '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', str(P / 'assets/voice.wav'))

# ---- 2. b-roll -----------------------------------------------------------------------------------------
B = list(F.get('broll', [])) + [it for it in F.get('panel', {}).get('broll', [])]
B += [{'id': f'x{i}-{k}', 'file': c[1], 'ss': c[2] if len(c) > 2 else 0}   # clips de la columna de tarjetas
      for i, x in enumerate(F.get('extras', [])) if x['tipo'] == 'tarjetas' for k, c in enumerate(x['clips'])]
B += [{'id': f'x{i}-p', 'file': x['file'], 'ss': x.get('ss', 0)}   # clip de abajo de la pantalla partida (17-11)
      for i, x in enumerate(F.get('extras', [])) if x['tipo'] == 'partida']
for b in B:
    f = CONTENIDO / b['file']
    trc = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_transfer',
                          '-of', 'csv=p=0', str(f)], capture_output=True, text=True).stdout.strip().strip(',').split(',')[0]
    hdr = 'zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,' \
        if trc in ('arib-std-b67', 'smpte2084') else ''
    run('ffmpeg', '-v', 'error', '-y', '-ss', str(b.get('ss', 0)), '-i', str(f), '-t', '8', '-an',
        # "subir" (px, opcional, 01-12 revisor grada30): sube el clip y rellena abajo estirando la última fila; para clips
        # con rótulos dentro (TARJETAS) que caen en el 35 % inferior. Sin la clave, igual que siempre.
        '-vf', hdr + 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920'
        + (f",crop=1080:{1920 - int(b['subir'])}:0:{int(b['subir'])},pad=1080:1920:0:0,fillborders=bottom={int(b['subir'])}:mode=smear"
           if b.get('subir') else '') + ',fps=30' + VF_LUT,
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
        '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', str(P / f"assets/broll/{b['id']}.mp4"))

# ---- 3. palabras ---------------------------------------------------------------------------------------
FIX = F.get('fix', {})
# "borrarPalabras": inicios (s de la toma) de palabras que no van al subtítulo. Whisper a veces estira una muletilla
# sobre la palabra de antes y el "quitar" no la saca (marca3: "es tocamos", el "es" no suena tras el corte).
BORRAR = {round(t, 2) for t in F.get('borrarPalabras', [])}
words = []
for seg in json.load(open(PALABRAS, encoding='utf-8'))[f'{VN}-limpio.wav']:
    for w in seg['words']:
        if round(w['start'], 2) in BORRAR:
            continue
        s, e = nuevo(w['start']), nuevo(w['end'])
        if s is None and e is None:
            continue
        if s is None:   # whisper adelanta el inicio a la pausa que se ha quitado: empieza donde arranca el tramo
            s = next(nuevo(a) for a, b in KEEP if a <= w['end'] <= b)
        if e is None:   # whisper alarga la última palabra antes de un silencio: se recorta al final del tramo
            e = next(nuevo(b) for a, b in KEEP if a <= w['start'] <= b)
        words.append({'word': FIX.get(w['word'], w['word']), 'start': s, 'end': e})
if GANCHO:   # las palabras del gancho vienen de más adelante en la toma: se ordenan por su sitio en el montaje
    words.sort(key=lambda w: w['start'])
norm = lambda x: re.sub(r'[^\wáéíóúüñ]', '', x.lower())

def cue(c):
    return ganchos.cue(c, words, norm, DESPL)

side = {'source': 'assets/voice.wav', 'duration': LEN, 'precision': 'asr-python', 'words': words}
json.dump(side, open(P / 'assets/voice.words.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
(P / 'guion.txt').write_text(' '.join(w['word'] for w in words), encoding='utf-8')

# ---- 4. index.html desde la plantilla ------------------------------------------------------------------
s = (PLANTILLA / 'index.html').read_text(encoding='utf-8')
tag = '<script type="application/json" id="om-cues">'
a = s.index(tag) + len(tag); b = s.index('</script>', a)
cues = json.loads(s[a:b]); cues.update(words=words, duration=LEN)
s = s[:a] + json.dumps(cues, ensure_ascii=False) + s[b:]
s = s.replace('data-duration="43.63"', f'data-duration="{LEN}"')
A = "data-composition-variables='"
i = s.index(A) + len(A); j = s.index("'>", i)
vs = json.loads(s[i:j])
nuevos = {'length': LEN, 'subjectTop': 0.29, 'subjectBottom': 0.50, 'cardBottom': 0.70, 'corner': '', 'stats': '[]', 'keywords': '[]'}
for v in vs:
    if v['id'] in nuevos:
        v['default'] = nuevos.pop(v['id'])
assert not nuevos, nuevos
s = s[:i] + json.dumps(vs, ensure_ascii=False, indent=1) + s[j:]
s = s.replace('@font-face { font-family: "Inter";',
              '@font-face { font-family: "Anton"; src: url("assets/fonts/Anton-Regular.ttf") format("truetype"); }\n'
              '@font-face { font-family: "Playfair"; font-style: italic; src: url("assets/fonts/PlayfairDisplay-Italic.ttf") format("truetype"); }\n'
              '@font-face { font-family: "Inter";')

SUBS = F.get('subsTop', 1040)
# Tarjeta de Seguir (31-10, revisor 41: arriba tapaba la cabeza, y estilo.md prohíbe nada encima de la cabeza): a 300 px
# solo si la toma tiene la cabeza por debajo (medir_toma: <toma>.encuadre.json); si no, va donde el subtítulo y este se oculta.
_enc = SRC.with_suffix('.encuadre.json')
_cab = json.load(open(_enc, encoding='utf-8'))['cabeza_arriba_pct'] * 19.2 if _enc.exists() else 9999
FOLLOW_TOP = F.get('followTop', 300 if _cab > 300 + 132 + 30 else SUBS)
# Lo mismo con los titulares (revisor 43, 31-10): su franja (300-480 px) cae sobre la cabeza si esta empieza arriba;
# entonces van donde el subtítulo y el subtítulo se oculta mientras están. 'topsTop' en la ficha lo fuerza.
TOPS_TOP = F.get('topsTop', 300 if _cab > 480 + 30 else SUBS)
CSS = CSS.replace('top: 1040px; height: 260px', f'top: {SUBS}px; height: 260px').replace('#follow { position: absolute; left: 50%; top: 300px;', f'#follow {{ position: absolute; left: 50%; top: {FOLLOW_TOP}px;').replace('#tops { position: absolute; left: 6%; right: 6%; top: 300px;', f'#tops {{ position: absolute; left: 6%; right: 6%; top: {TOPS_TOP}px;').replace('transform-origin: 50% 42%', f"transform-origin: {F.get('origin', '50% 40%')}")
# Tarjeta de Seguir a un lado (revisor 48x, 14-11: centrada tocaba la barbilla): "followIzq": [izq, ancho] en px, solo
# con followImg. La tarjeta escala a 0,85 desde su centro, así que lo que se ve va de izq + 0,075 * ancho a izq + 0,925 * ancho.
if F.get('followIzq'):
    _fx, _fw = F['followIzq']
    _a = '#follow.ig { display: block; width: 760px; margin-left: -380px;'
    assert _a in CSS, _a
    CSS = CSS.replace(_a, f'#follow.ig {{ display: block; width: {int(_fw)}px; margin-left: 0; left: {int(_fx)}px;')
# Subtítulos grandes (Luismi 04-11, reel 86: "mejora subtítulos"): con "subsGrandes": true, más tamaño y contorno.
if F.get('subsGrandes'):
    CSS = (CSS.replace('#subs .l1 { font: 800 54px/1.15 Inter', '#subs .l1 { -webkit-text-stroke: 1.5px #070D16; paint-order: stroke fill; font: 900 62px/1.12 Inter')
              .replace('#subs .l2 { font: 900 96px/1.02 Inter', '#subs .l2 { font: 900 104px/1.0 Inter')
              .replace('#subs .l2.s { font: italic 600 112px/1.0 Playfair', '#subs .l2.s { font: italic 600 118px/1.0 Playfair'))
# Cuerpo de la línea grande del titular (revisor 84, 05-11): con "topsT2": 72 cabe "NO ES MEJOR QUE TÚ" en una línea.
if F.get('topsT2'):
    CSS = CSS.replace('#tops .t2 { font: 900 112px/1 Inter', f"#tops .t2 {{ font: 900 {int(F['topsT2'])}px/1 Inter")
# "tachadoTop" (ficha, opcional, 17-11 marca6): top en px del tachado; por defecto 1060, que en tomas cerradas cae en la boca.
if F.get('tachadoTop'):
    CSS = CSS.replace('#tachado { position: absolute; left: 0; right: 0; top: 1060px;',
                      f"#tachado {{ position: absolute; left: 0; right: 0; top: {int(F['tachadoTop'])}px;")
# "luego" en el tachado (01-12, revisor grada30): lo que sustituye a lo tachado, en dorado debajo, desde la raya hasta el
# final del tachado (el subtítulo está escondido en esa ventana y si no, la frase buena no sale nunca).
if F.get('tachado', {}).get('luego'):
    CSS += (f"  #tachado2 {{ position: absolute; left: 0; right: 0; top: {int(F.get('tachadoTop', 1060)) + 120}px; text-align: center;"
            " font: 400 120px/1 Anton, sans-serif; color: #E0B83C; text-transform: uppercase; text-shadow: 0 4px 18px #000b; opacity: 0; }\n")
# "tachadoCaja" (ficha, opcional, 20-11 revisor 94: "Fritos" blanco sobre un plato blanco no se leía): la palabra va en
# caja marino y la raya es más gruesa.
if F.get('tachadoCaja'):
    for a_, b_ in [('#tachado span { position: relative; font: 900 92px/1 Inter, sans-serif; color: #fff; text-shadow: 0 4px 18px #000b; }',
                    '#tachado span { position: relative; font: 900 92px/1 Inter, sans-serif; color: #fff; background: #0E1F3A;'
                    ' padding: 12px 30px 16px; border-radius: 14px; box-shadow: 0 8px 24px #0008; }'),
                   ('height: 14px; border-radius: 7px; background: #E5322D;', 'height: 22px; border-radius: 11px; background: #E5322D;')]:
        assert a_ in CSS, a_[:40]
        CSS = CSS.replace(a_, b_)
# "subsCaja" (ficha, opcional, 20-11 revisor 94: el subtítulo blanco se perdía sobre un cielo quemado): la línea blanca
# pequeña va en una caja marino translúcida.
if F.get('subsCaja'):
    _a = '#subs .l1 {'
    assert _a in CSS, _a
    CSS = CSS.replace(_a, '#subs .l1 { display: inline-block; background: rgba(7,13,22,.66); padding: 6px 20px 9px; border-radius: 12px;', 1)
# Dorado en caja marino (revisor marca3, 06-11): con algo dorado al fondo (el trofeo de Radio MARCA) el dorado no se despega.
# Con "doradoEnCaja": true, la línea grande del titular y las claves del subtítulo van en caja marino, como el clip 2.
if F.get('doradoEnCaja'):
    _caja = ' display: inline-block; background: #0E1F3A; padding: 8px 22px 10px; border-radius: 12px; -webkit-text-stroke: 0; text-shadow: none;'
    CSS = (CSS.replace('#tops .t2 { font:', '#tops .t2 {' + _caja + ' font:', 1)
              .replace('#subs .l2 { font:', '#subs .l2 {' + _caja + ' font:', 1))
# Cuerpo de los puntos de la lista (Luismi 05-11, reel 84: "se lee pequeña"): con "listaCuerpo": 88, más grande y en negrita.
if F.get('listaCuerpo'):
    CSS = CSS.replace('font: 600 64px/1.15 Inter, sans-serif; color: #fff; margin-bottom: 22px;',
                      f"font: 800 {int(F['listaCuerpo'])}px/1.12 Inter, sans-serif; color: #fff; margin-bottom: 22px;")
# "listaTop" (px) y "listaCaja" (14-12, revisor marca13ad): a 680 px la lista pisaba la cara en las tomas de Radio MARCA.
# Con listaTop la lista sube por encima de la cabeza; con listaCaja va compacta (cabe en 300-650) y cada punto en caja
# marino translúcida, como el subtítulo, porque el blanco sin caja se leía justo. Con un número (marca13b), ese cuerpo en px.
if F.get('listaTop'):
    _a = '.lst { position: absolute; left: 9%; right: 9%; top: 680px;'
    assert _a in CSS, _a
    CSS = CSS.replace(_a, _a.replace('680px', f"{int(F['listaTop'])}px"))
if F.get('listaCaja'):
    _caja = ' display: inline-block; background: rgba(7,13,22,.66); border-radius: 12px; text-shadow: none;'
    for a_, b_ in [('text-transform: uppercase; margin-bottom: 26px; }', 'text-transform: uppercase; margin-bottom: 12px;' + _caja + ' padding: 6px 20px 8px; }'),
                   ('font: 600 64px/1.15 Inter, sans-serif; color: #fff; margin-bottom: 22px; opacity: 0; }',
                    f"font: {'900' if F['listaCaja'] is not True else '700'} {56 if F['listaCaja'] is True else int(F['listaCaja'])}px/1.1 Inter, sans-serif;"
                    ' color: #fff; margin-bottom: 8px; opacity: 0; width: fit-content;'
                    ' background: rgba(7,13,22,.66); border-radius: 12px; padding: 4px 22px 8px 18px; }')]:
        assert a_ in CSS, a_[:40]
        CSS = CSS.replace(a_, b_)
# Saltos de línea en los titulares (11-11, 63r): un "\n" o un "|" en el texto de un top parte la línea ahí, en vez
# del corte automático. Solo se toca el CSS de la línea que lo usa; sin saltos, el HTML sale igual que antes.
TOPS = [list(t[:2]) + [str(t[2]).replace('|', '\n'), str(t[3]).replace('|', '\n')] + list(t[4:]) for t in F.get('tops', [])]
for k_, cl_ in ((2, 't1'), (3, 't2')):
    if any('\n' in t[k_] for t in TOPS):
        CSS = CSS.replace(f'#tops .{cl_} {{ ', f'#tops .{cl_} {{ white-space: pre-line; ', 1)
# Columna de tarjetas (11-11, 63r): "ancho", "alto", "separacion", "y" (px) y "x" (px, o "6%") en el extra "tarjetas".
# Sin ellos, 190x338, separación 16, y 360 y x 6 %, como siempre. La columna es una regla de CSS para todas: si dos
# columnas de la misma pieza piden medidas distintas, se para aquí.
TCOL_DEF = {'ancho': 190, 'alto': 338, 'separacion': 16, 'y': 360, 'x': '6%'}
TCOL = [{k: x.get(k, v) for k, v in TCOL_DEF.items()} for x in F.get('extras', []) if x['tipo'] == 'tarjetas']
if any(c != TCOL[0] for c in TCOL):
    raise ValueError(f'tarjetas: dos columnas con medidas distintas en la misma pieza ({TCOL})')
TCOL = TCOL[0] if TCOL else TCOL_DEF
_px = lambda v: f'{v}px' if isinstance(v, (int, float)) else str(v)
if TCOL != TCOL_DEF:
    for a_, b_ in [('.tcol { position: absolute; top: 360px; width: 190px; z-index: 6; display: flex; flex-direction: column; gap: 16px; }',
                    f".tcol {{ position: absolute; top: {_px(TCOL['y'])}; width: {_px(TCOL['ancho'])}; z-index: 6; display: flex; flex-direction: column; gap: {_px(TCOL['separacion'])}; }}"),
                   ('.tcol.der { right: 6%; } .tcol.izq { left: 6%; }', f".tcol.der {{ right: {_px(TCOL['x'])}; }} .tcol.izq {{ left: {_px(TCOL['x'])}; }}"),
                   ('.tcol .tc { width: 190px; height: 338px;', f".tcol .tc {{ width: {_px(TCOL['ancho'])}; height: {_px(TCOL['alto'])};")]:
        assert a_ in CSS, a_[:40]
        CSS = CSS.replace(a_, b_)
# Pantalla partida (17-11): solo entra en el HTML de las fichas que la usan. El clip ocupa la mitad de abajo (1080x960,
# recortado al centro) y el título va en caja en la junta (y 960), dorado + marino como la marca, dentro de x 160-920.
if any(x['tipo'] == 'partida' for x in F.get('extras', [])):
    CSS += ('  .prt { position: absolute; inset: 0; z-index: 6; opacity: 0; pointer-events: none; }\n'
            '  .prt .pv { position: absolute; left: 0; top: 960px; width: 1080px; height: 960px; overflow: hidden; background: #070D16; }\n'
            '  .prt .pv video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }\n'
            '  .prt .ptl { position: absolute; left: 50%; top: 960px; transform: translate(-50%, -50%); width: 760px; display: flex;'
            ' flex-direction: column; align-items: center; gap: 8px; filter: drop-shadow(0 14px 30px #0009); }\n'
            '  .prt .ptl span { max-width: 760px; box-sizing: border-box; text-align: center; font: 900 60px/1.05 Inter, sans-serif;'
            ' text-transform: uppercase; padding: 12px 24px 9px; border-radius: 10px; }\n'
            '  .prt .ptl .a { background: #E0B83C; color: #0E1F3A; }\n'
            '  .prt .ptl .b { background: #0E1F3A; color: #FFFFFF; box-shadow: inset 0 -4px 0 #2E6BFF; }\n')
s = s.replace('  #pack { position: absolute; inset: 0; pointer-events: none; }', CSS +'  #pack { position: absolute; inset: 0; pointer-events: none; }')

spans = [[b['id'], cue(b['in']), round(cue(b['out']) + 0.12, 3), b.get('modo', '')] for b in F.get('broll', [])]
_subs_y = []
for a_, b_, dy in sorted((cue(b['in']), round(cue(b['out']) + 0.12, 3), int(b['subsY'])) for b in F.get('broll', []) if b.get('subsY')):
    if _subs_y and a_ <= _subs_y[-1][1] + 0.05 and dy == _subs_y[-1][2]:
        _subs_y[-1][1] = max(_subs_y[-1][1], b_)
    else:
        _subs_y.append([a_, b_, dy])
PN = F.get('panel')
panel = []
if PN:
    panel = [cue(it[0]) for it in PN['items']] + [cue(PN['fin'])]
    for k, it in enumerate(PN['items']):
        spans.append([it[4], panel[k], panel[k + 1], 'card'])
# ---- 5. recursos nuevos (30-10), cada uno un elemento de "extras" en la ficha ----------------------------------
# tinte {color: rojo|azul|verde} · tuit {nombre, usuario, texto con **clave**} · cortinilla {texto: 2-3 palabras, la
# última en dorado} · contador {texto, de} · marca {forma: circulo|flecha, x, y (0-1 de la pantalla), texto} ·
# congelado {texto, destello} · detras {texto, color, y}. Todos llevan in y out.
# ("delante", tú recortado sobre el clip a pantalla completa, se quitó el 30-10: Luismi, "da mal".)
# El "in" es la palabra que dice el rótulo, no la frase: la puerta del plan falla si entra a destiempo.
# Segunda tanda (30-10): lista {titulo, items [[cue, texto con **clave**]]} · pildora {palabras [[cue, palabra]]} ·
# pizarra {jugadores [[cue, x, y]] (0-1 del campo)} · mapa {palabras [[cue, palabra]]} · tarjetas {lado izq|der,
# clips [[cue, file, ss]], y opcional ancho, alto, separacion, y, x en px} · barrido {in; out opcional} · logo {texto}.
e = html.escape
EXTRAS, XHTML, XTALK, TCAJAS = [], [], [], []
for i, x in enumerate(F.get('extras', [])):
    t0 = cue(x['in'])
    t1 = cue(x['out']) if 'out' in x else round(t0 + 0.4, 3)
    tipo = x['tipo']
    subs = [[cue(c[0])] + list(c[1:]) for c in x.get('items') or x.get('palabras') or x.get('clips') or x.get('jugadores') or []]
    EXTRAS.append({**{k: v for k, v in x.items() if k in ('tipo', 'forma', 'color', 'texto', 'lado', 'conSubs', 'sinSubs')}, 'in': t0, 'out': t1,
                   'items': [c[0] for c in subs]})
    pista = f'data-start="{t0}" data-duration="{round(t1 - t0, 3)}" data-media-start="0" data-track-index="{40 + i}" muted playsinline'
    if tipo == 'tinte':
        XHTML.append(f'<div class="tinte {x.get("color", "rojo")}" id="x-{i}"></div>')
    elif tipo == 'tuit':
        tx = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', e(x['texto']))
        XHTML.append(f'<div class="tuit" id="x-{i}"><div class="cab"><div class="av">{e(x["nombre"][:1])}</div><div><div class="nm">{e(x["nombre"])}</div>'
                     f'<div class="hn">{e(x["usuario"])}</div></div></div><div class="tx">{tx}</div></div>')
    elif tipo == 'cortinilla':
        ws = x['texto'].split()
        XHTML.append(f'<div class="cort" id="x-{i}"><div class="bd"></div><div class="ws">'
                     + ''.join(f'<span class="w{" k" if k == len(ws) - 1 else ""}">{e(w)}</span>' for k, w in enumerate(ws)) + '</div></div>')
    elif tipo == 'contador':
        XHTML.append(f'<div class="cont" id="x-{i}"><span class="n">{e(str(x["texto"]))}</span><span class="d">/{e(str(x["de"]))}</span></div>')
    elif tipo == 'marca':
        cx, cy = round(x['x'] * 1080), round(x['y'] * 1920)
        if x.get('forma', 'circulo') == 'circulo':
            r = x.get('r', 130)
            dib = f'<ellipse class="tr" pathLength="1" stroke-dasharray="1" cx="{cx}" cy="{cy}" rx="{r}" ry="{round(r * 0.8)}" transform="rotate(-8 {cx} {cy})"/>'
            ox, oy = cx, cy - r - 30
        else:   # la flecha entra casi en horizontal desde el lado con más sitio (30-10: en diagonal desde arriba cruzaba la cara)
            sx = 1 if cx > 540 else -1
            ox, oy = cx + sx * 340, cy + 40
            ex, ey = cx + sx * 50, cy + 6
            dib = (f'<path class="tr" pathLength="1" stroke-dasharray="1" d="M{ox} {oy} Q{cx + sx * 190} {cy + 90} {ex} {ey}"/>'
                   f'<path class="cb" d="M{ex - sx * 6} {ey} L{ex + sx * 44} {ey - 30} L{ex + sx * 40} {ey + 26} Z"/>')
        if x.get('texto'):
            w_ = 50 + 36 * len(x['texto'])
            ox = min(max(ox, w_ // 2 + 30), 1080 - w_ // 2 - 30)   # el rótulo nunca se sale de la pantalla
            dib += (f'<rect class="cb" x="{ox - w_ // 2}" y="{oy - 100}" width="{w_}" height="86" rx="14"/>'
                    f'<text x="{ox}" y="{oy - 33}" text-anchor="middle">{e(x["texto"].upper())}</text>')
        XHTML.append(f'<svg class="marca" id="x-{i}" viewBox="0 0 1080 1920">{dib}</svg>')
    elif tipo == 'congelado':
        run('ffmpeg', '-v', 'error', '-y', '-ss', str(t0), '-i', str(P / 'assets/talk.mp4'), '-frames:v', '1', '-q:v', '2', str(P / f'assets/x-{i}.jpg'))
        XTALK.append(f'<img class="frz" id="xi-{i}" src="assets/x-{i}.jpg">')
        XHTML.append((f'<div class="flash" id="xf-{i}"></div>' if x.get('destello') else '')
                     + (f'<div class="frzt" id="x-{i}">{e(x["texto"])}</div>' if x.get('texto') else ''))
    elif tipo == 'detras':   # palabra gigante entre el fondo y tu silueta: va dentro del marco de la toma y sigue sus reencuadres
        run(str(PY_SILUETA), str(SCRIPTS / 'palabra_detras.py'), str(P / 'assets/talk.mp4'), str(t0), str(t1), x['texto'].upper(),
            str(P / f'assets/x-{i}.mp4'), x.get('color', '#E0B83C'), str(x.get('y', 580)),   # 30-10: a 430 nada la tapaba
            # 01-12 (grada30): "ancho" (fracción del ancho, 0,92 por defecto) y "encoger" (px que se encoge la silueta)
            *(['-', str(x.get('ancho', 0.92)), str(x.get('encoger', 0)), '0' if x.get('rebote') is False else '1']
              if 'ancho' in x or 'encoger' in x or 'rebote' in x or 'delanteEn' in x else []),
            # "delanteEn" (s desde su entrada, 01-12 grada30): pasa de detrás de la cabeza a delante; antes va a
            # "escalaAtras" con centro "yAtras" (px de la toma). Sin la clave, siempre detrás, como antes.
            *([str(x['delanteEn']), str(x.get('yAtras', x.get('y', 580))), str(x.get('escalaAtras', 1.0))] if 'delanteEn' in x else []))
        XTALK.append(f'<div class="tile" id="x-{i}"><video src="assets/x-{i}.mp4" {pista}></video></div>')
    elif tipo == 'lista':   # puntos sobre el propio plano, cada uno al nombrarlo
        XHTML.append(f'<div class="lst" id="x-{i}">' + (f'<div class="lt">{e(x["titulo"])}</div>' if x.get('titulo') else '')
                     + ''.join(f'<div class="li"><i></i><span>{re.sub(r"[*][*](.+?)[*][*]", r"<b>\1</b>", e(c[1]))}</span></div>' for c in subs) + '</div>')
    elif tipo == 'marcador':   # {izq: [etiqueta, valor], der: [etiqueta, incógnita], palabras: [[cue, valor que la completa]], y}
        iz, de = x['izq'], x['der']
        final = subs[0][1] if subs else de[1]
        XHTML.append(f'<div class="mcd" id="x-{i}"' + (f' style="top:{int(x["y"])}px"' if 'y' in x else '') + '>'
                     f'<div class="cl a"><div class="et">{e(iz[0])}</div><div class="vl"><span>{e(iz[1])}</span></div></div>'
                     f'<div class="cl b"><div class="et">{e(de[0])}</div><div class="vl"><span class="v0">{e(de[1])}</span>'
                     f'<span class="v1">{e(final)}</span></div></div></div>')
    elif tipo == 'pildora':   # una palabra en la píldora, y cambia con cada una que dice
        # "y" (opcional, 17-11 revisor marca5): top en px; por defecto 1090 (estilo.py), como el "y" del marcador
        XHTML.append(f'<div class="pil" id="x-{i}"' + (f' style="top:{int(x["y"])}px"' if 'y' in x else '') + '>' + ''.join(f'<span class="pw">{e(c[1])}</span>' for c in subs) + '</div>')
    elif tipo == 'pizarra':   # campo que se levanta sobre la cabeza; los jugadores salen uno a uno
        js = subs or [[round(t0 + 0.6 + k * 0.25, 3), px, py] for k, (px, py) in enumerate([(.2, .5), (.42, .28), (.42, .72), (.66, .4), (.82, .62)])]
        x_ = EXTRAS[-1]; x_['items'] = [c[0] for c in js]
        XHTML.append(f'<div class="piz" id="x-{i}"><div class="pz3"><svg viewBox="0 0 600 400">'
                     '<rect x="6" y="6" width="588" height="388" rx="18" class="pc"/><line x1="300" y1="6" x2="300" y2="394" class="pl"/>'
                     '<circle cx="300" cy="200" r="54" class="pl"/><rect x="6" y="110" width="82" height="180" class="pl"/>'
                     '<rect x="512" y="110" width="82" height="180" class="pl"/>'
                     + ''.join(f'<circle class="jg" cx="{round(c[1] * 600)}" cy="{round(c[2] * 400)}" r="16"/>' for c in js) + '</svg></div></div>')
    elif tipo == 'mapa':   # palabras en zigzag por encima de la cabeza y una línea discontinua que las va uniendo
        # 30-10: a los lados de la cara, la línea la cruzaba; arriba (y 250-470) va por encima de la cabeza (22-33 % de alto)
        # "xs" (opcional, 16-11 revisor 28x): centro x de cada palabra; con 250/830 una de 14 letras se salía por la derecha.
        # "y" (opcional, 15-11 revisor 73): centro de la primera palabra; a 310 su caja asomaba ~18 px en el 15 % de arriba.
        pos = [(int(x['xs'][k]) if x.get('xs') else (250 if k % 2 == 0 else 830), int(x.get('y', 310)) + k * round(190 / max(1, len(subs) - 1))) for k in range(len(subs))]
        largos = [((pos[k + 1][0] - pos[k][0]) ** 2 + (pos[k + 1][1] - pos[k][1]) ** 2) ** 0.5 for k in range(len(pos) - 1)]
        tot = sum(largos) or 1
        fr = [round(1 - sum(largos[:k]) / tot, 4) for k in range(len(pos))]   # dashoffset al decir la palabra k
        d = 'M' + ' L'.join(f'{px} {py + 34}' for px, py in pos)
        XHTML.append(f'<div class="mapa" id="x-{i}" data-f=\'{json.dumps(fr)}\'><svg viewBox="0 0 1080 1920"><defs><mask id="mm-{i}">'
                     f'<path d="{d}" class="mk" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/></mask></defs>'
                     f'<path d="{d}" class="ml" mask="url(#mm-{i})"/></svg>'
                     + ''.join(f'<div class="mw" style="left:{px}px;top:{py}px">{e(c[1])}</div>' for (px, py), c in zip(pos, subs)) + '</div>')
    elif tipo == 'tarjetas':   # columna de clips verticales a un lado; él sigue hablando en el centro
        # Caja de la columna en px (borde de 3 px por lado incluido), para que la puerta la mida contra la zona segura.
        # Va solo a plan.json (no al HTML): las piezas que no usan las opciones sacan el mismo index.html que antes.
        _x = float(TCOL['x'][:-1]) * 10.8 if isinstance(TCOL['x'], str) else float(TCOL['x'])
        _an, _al = TCOL['ancho'] + 6, TCOL['alto'] + 6
        _x0 = _x if x.get('lado', 'izq') == 'izq' else 1080 - _x - _an
        TCAJAS.append({'in': t0, 'lado': x.get('lado', 'izq'), 'caja': [round(_x0), TCOL['y'], round(_x0 + _an), TCOL['y'] + len(subs) * _al + (len(subs) - 1) * TCOL['separacion']]})
        XHTML.append(f'<div class="tcol {x.get("lado", "izq")}" id="x-{i}">' + ''.join(
            f'<div class="tc"><video src="assets/broll/x{i}-{k}.mp4" data-start="{c[0]}" data-duration="{round(t1 - c[0], 3)}" '
            f'data-media-start="0" data-track-index="{60 + i * 5 + k}" muted playsinline></video></div>' for k, c in enumerate(subs)) + '</div>')
    elif tipo == 'partida':   # pantalla partida (17-11, la de @lucasmarilungo): tú arriba, el clip abajo, título en la junta
        # La toma sube para que la cara quede centrada en la mitad de arriba (centro y 480): sale del encuadre medido
        # (<toma>.encuadre.json, cara entre cabeza y barbilla); "dx"/"dy" en px lo fuerzan.
        if 'dy' in x:
            dy = int(x['dy'])
        elif _enc.exists():
            _en = json.load(open(_enc, encoding='utf-8'))
            dy = round(480 - (_en['cabeza_arriba_pct'] + _en['barbilla_pct']) / 2 * 19.2)
        else:
            dy = -440
        lin = [str(v) for v in (x.get('titulo') or [])][:2]
        EXTRAS[-1].update(dx=int(x.get('dx', 0)), dy=dy, titulo=lin)   # el título va al plan: la puerta lo acepta como gancho
        XHTML.append(f'<div class="prt" id="x-{i}"><div class="pv"><video src="assets/broll/x{i}-p.mp4" data-start="{t0}" '
                     f'data-duration="{round(t1 - t0, 3)}" data-media-start="0" data-track-index="{90 + i}" muted playsinline></video></div>'
                     + (f'<div class="ptl">' + ''.join(f'<span class="{"ab"[k]}">{e(l)}</span>' for k, l in enumerate(lin)) + '</div>' if lin else '')
                     + '</div>')
    elif tipo == 'barrido':   # no lleva capa: anima el plano a cámara
        pass
    elif tipo == 'lottie':   # 14-12: animación Lottie (icono, flecha, check) de <reutilizables>/LOTTIE, con su licencia en LICENCIA.txt
        # {archivo: 'x.json', in, out, x: 0-1, y: 0-1 (centro), ancho: px}. Va incrustada (el render no carga ficheros sueltos).
        src = REUTILIZABLES / 'LOTTIE' / x['archivo']
        if not src.exists():
            raise KeyError(f'extra {i}: no está la animación {src}')
        lic = REUTILIZABLES / 'LOTTIE' / 'LICENCIA.txt'
        if not lic.exists() or x['archivo'] not in lic.read_text(encoding='utf-8'):
            raise KeyError(f"extra {i}: {x['archivo']} no está apuntada en LOTTIE/LICENCIA.txt (autor y licencia: todo puede ir a anuncio)")
        an = int(x.get('ancho', 360))
        XHTML.append(f'<div class="lot" id="x-{i}" style="position:absolute;opacity:0;width:{an}px;height:{an}px;'
                     f'left:{round(x.get("x", 0.5) * 1080 - an / 2)}px;top:{round(x.get("y", 0.3) * 1920 - an / 2)}px">'
                     f'<script type="application/json">{src.read_text(encoding="utf-8").replace("</", "<\\/")}</script></div>')
    elif tipo == 'logo':   # el nombre del programa se revela con un borde de luz
        XHTML.append(f'<div class="logo" id="x-{i}"><span>{e(x.get("texto", "FF360"))}</span><b class="ch"></b></div>')
    else:
        raise KeyError(f'extra {i}: el tipo {tipo!r} no existe')

# ---- 6. pack de recursos 2.0 (11-11): se pintan con capas.py sobre el render (ffmpeg), no en el HTML -----------------
# pack [{tipo: overlay|transicion|elemento, nombre (trozo del nombre del fichero, ver "python pack.py listar <tipo>"),
#   in/out (overlay y elemento) o en (transición: la cue del corte; se centra en su fotograma más luminoso),
#   opacidad, modo (screen|overlay|suma; el del catálogo si no se dice), x, y (0-1, centro del elemento), ancho (px)}]
PACKS = []
for x in F.get('pack', []):
    import pack
    c = pack.buscar(x['tipo'], x['nombre'])
    it = {'tipo': x['tipo'], 'nombre': c['nombre'], 'file': (REUTILIZABLES / c['file']).as_posix(), 'modo': x.get('modo', c.get('modo', 'screen')),
          'opacidad': float(x.get('opacidad', 0.6 if x['tipo'] == 'overlay' else 1.0)), 'estatico': c.get('estatico', False)}
    if x['tipo'] == 'transicion':
        d = min(c['dur'], float(x.get('dur', 1.0)))
        it['en'] = cue(x['en'])
        it.update({'in': round(it['en'] - d / 2, 3), 'out': round(it['en'] + d / 2, 3),
                   'desde': round(max(0.0, min(c.get('pico', d / 2) - d / 2, c['dur'] - d)), 3)})
    else:
        it.update({'in': cue(x['in']), 'out': cue(x['out']) if 'out' in x else round(cue(x['in']) + 2.0, 3)})
    if x['tipo'] == 'elemento':
        an = int(x.get('ancho', 300)); al = round(an * c['h'] / c['w'])
        cx, cy = round(x.get('x', 0.5) * 1080), round(x.get('y', 0.3) * 1920)
        it.update({'ancho': an, 'caja': [cx - an // 2, cy - al // 2, cx - an // 2 + an, cy - al // 2 + al]})
    PACKS.append(it)
# B-roll generado con IA (11-11): biblioteca.json lo marca "ia"; la ficha también tiene que decirlo ("ia": true en su b-roll).
_bib = {b['file']: b for b in json.load(open(DATOS / 'biblioteca.json', encoding='utf-8'))} if (DATOS / 'biblioteca.json').exists() else {}
BROLL_IA = [{'id': b['id'], 'marcado': bool(b.get('ia'))} for b in F.get('broll', []) if _bib.get(b['file'], {}).get('ia') or b.get('ia')]
# 14-12 (spec edicion-excelencia): el índice de b-roll marca los clips donde puede salir una mujer, un niño pequeño o una
# marca. Un b-roll marcado necesita "revisado": true en la ficha (alguien lo ha mirado); si no, la puerta del plan para.
import indice_broll
_idx = {m['file']: m for m in json.load(open(indice_broll.META, encoding='utf-8'))} if indice_broll.META.exists() else {}
BROLL_REVISAR = [{'id': b['id'], 'file': b['file'], 'marcas': indice_broll.marcado(_idx[b['file']]['marcas'])}
                 for b in F.get('broll', []) if not b.get('revisado') and b['file'] in _idx and indice_broll.marcado(_idx[b['file']]['marcas'])]

tiles = '\n'.join(
    f'  <div class="tile {c}" id="t-{k}"><video id="v-{k}" src="assets/broll/{k}.mp4" data-start="{t0}" data-duration="{round(t1 - t0, 3)}" '
    f'data-media-start="0" data-track-index="{2 + n}" muted playsinline></video></div>'
    for n, (k, t0, t1, c) in enumerate(spans))
PANEL_HTML = ''
if PN:
    PANEL_HTML = ('  <div id="panel">' + ''.join(f'<div class="hd"><div class="h1">{it[1]}</div><div class="h2">{it[2]}</div></div>' for it in PN['items'])
                  + '<div class="bl">' + ''.join(f'<div class="b"><i></i>{it[3]}</div>' for it in PN['items']) + '</div></div>')
TC, NU = F.get('tachado'), F.get('num')
# Tarjeta de "Seguir" con el perfil real (Luismi 30-10).
# 12-11 (compartir): sin perfil.json, un compañero sacaba la tarjeta de @nutretufutbol. Ahora para y pide el suyo.
if not (PERFIL / 'perfil.json').exists():
    sys.exit(f'Falta tu perfil para la tarjeta de "Seguir": crea {PERFIL / "perfil.json"} con '
             '{"usuario": "tu_usuario_de_instagram", "nombre": "tu nombre o tu frase"} y, si quieres, foto.jpg al lado')
PF = json.load(open(PERFIL / 'perfil.json', encoding='utf-8'))
AVATAR = PF['usuario'][:1].upper()
if (PERFIL / 'foto.jpg').exists():
    shutil.copy(PERFIL / 'foto.jpg', P / 'assets/perfil.jpg'); AVATAR = '<img src="assets/perfil.jpg">'
FOLLOW_HTML = (f'  <div id="follow"><div class="av">{AVATAR}</div><div class="tx"><div class="nm">{e(PF["usuario"])}</div><div class="hn">{e(PF["nombre"])}</div></div>'
               '<div class="bt b1">Seguir</div><div class="bt b2">Siguiendo</div></div>')
# Con "followImg": true en la ficha, la tarjeta es la captura real del perfil de Instagram (Luismi 04-11: "en el
# sígueme mete lo del pantallazo de Instagram") con el botón Seguir debajo, como en la app.
if F.get('followImg') and (PERFIL / 'perfil-ig.png').exists():
    shutil.copy(PERFIL / 'perfil-ig.png', P / 'assets/perfil-ig.png')
    FOLLOW_HTML = ('  <div id="follow" class="ig"><img class="cap" src="assets/perfil-ig.png">'
                   '<div class="fila"><div class="bt b1">Seguir</div><div class="bt b2">Siguiendo</div></div></div>')
s = s.replace('  <video id="talk" class="clip" data-om-id="talk" data-var-src="talk" data-start="0" data-track-index="0" muted playsinline></video>',
              '  <div id="talkwrap"><video id="talk" class="clip" data-om-id="talk" data-var-src="talk" data-start="0" data-track-index="0" muted playsinline></video>' + ''.join(XTALK) + '</div>\n'
              + PANEL_HTML + '\n' + tiles + '\n  ' + '\n  '.join(XHTML) + '\n  <div id="tops"></div>\n  <div id="subs"></div>\n'
              + (f'  <div id="num">{NU["texto"]}</div>\n' if NU else '')
              + (f'  <div id="tachado"><span>{TC["texto"]}<b></b></span></div>\n' if TC else '')
              + (f'  <div id="tachado2">{html.escape(TC["luego"])}</div>\n' if TC and TC.get('luego') else '')
              + FOLLOW_HTML + '\n  <div id="leak"></div>')

# Reencuadres: un tamaño distinto en cada frase nueva (tras punto, coma larga o empalme), como sus cambios de cámara.
ESC = F.get('esc', [1.0, 1.15, 1.05, 1.22])
zoom, k, last = [[0, F.get('zoom0', 1.12)]], 1, 0
# 22-12 (revisor duelosB): el empalme redondeado a ms (13,067) caía después de su fotograma (13,0667) y el zoom del
# corte entraba un fotograma tarde. Se ajusta al fotograma del corte, 1 ms antes para que el set lo pinte ya en él.
joins = [round(round(sum(b - a for a, b in KEEP[:n]) * FPS) / FPS - 0.001, 4) for n in range(1, len(KEEP))]
# "punch" (ficha): cues donde el plano se acerca de golpe, para no dejar más de 2,5 s de cara igual (revisor 82, 09-11).
PUNCH = sorted(cue(c) for c in F.get('punch', []))
# "reencuadres" (ficha, 10-11 revisor marca4): cues donde el plano alterna de escala (ESC), sin el salto acumulado del punch.
REENC = sorted(cue(c) for c in F.get('reencuadres', []))
SONIDO = {'punch': list(PUNCH), 'reencuadres': list(REENC)}   # 10-11: para los efectos de mezcla.py (solo van a plan.json)
for n, w in enumerate(words[1:], 1):
    while REENC and REENC[0] <= w['start'] + 1e-6:
        last = REENC.pop(0); zoom.append([last, ESC[k % len(ESC)]]); k += 1
    while PUNCH and PUNCH[0] <= w['start'] + 1e-6:
        z = zoom[-1][1] + 0.14   # punch-in; si pasa del tope (zoomMax), va al tope o, si ya está en él, se abre a 1,0
        tope = F.get('zoomMax', 1.3)
        last = PUNCH.pop(0); zoom.append([last, round(z if z <= tope else (tope if tope - zoom[-1][1] >= 0.06 else 1.0), 2)])
    prev = words[n - 1]
    gap = w['start'] - prev['end']
    # Revisor 82 (09-11): tras un empalme el salto caía en la palabra, 4 fotogramas después del corte: va en el corte.
    cut = next((j for j in joins if 0 <= w['start'] - j < 0.2), None)
    nueva = re.search(r'[.,?!]$', prev['word']) or gap > 0.3 or cut is not None
    t = cut if cut is not None and cut > last else w['start']
    # 2,6 y no 3: salta en la palabra siguiente, y la puerta del plan no deja pasar más de 3 s sin un cambio.
    # Si whisper estira una palabra (un "lo..." de 2 s), la siguiente llega tarde: se cambia a mitad de palabra.
    while w['start'] - last > 3.0:
        last = round(last + 2.6, 3); zoom.append([last, ESC[k % len(ESC)]]); k += 1
    if (nueva and w['start'] - last >= 1.8) or w['start'] - last > 2.6 or (cut is not None and F.get('punch') and t - last >= 0.8):
        zoom.append([t, ESC[k % len(ESC)]]); k += 1; last = t
# 22-12: un punch o reencuadre pegado a un empalme (milésimas después, o hasta 0,1 s antes si whisper adelanta la
# palabra al otro lado del corte, duelosC 30,03) va al fotograma del empalme: si no, el plano salta dos veces.
zoom = [[next((j for j in joins if -0.1 <= t_ - j < 0.02), t_), z_] for t_, z_ in zoom]
# "planoQuieto" (ficha, 15-11 revisor 64): [[cue, cue]] tramos sin reencuadres (un titular encima de la cabeza): el plano
# se queda a 1,0 y los cambios de dentro se quitan; al acabar vuelve la escala que tocaba.
for a_, b_ in [(cue(a), cue(b)) for a, b in F.get('planoQuieto', [])]:
    sigue = [z for z in zoom if z[0] <= b_][-1][1]
    zoom = sorted([z for z in zoom if not a_ <= z[0] <= b_] + [[a_, 1.0], [b_, sigue]])
fol = cue(F['follow'])
plan = {
    'spans': spans, 'panel': panel, 'zoom': zoom,
    # "subsY" en un b-roll (px, opcional, 01-12 revisor grada30): mueve el subtítulo mientras está ese b-roll (negativo,
    # arriba), para despegarlo de lo que el clip lleve dentro (TARJETAS). Tramos pegados se juntan en uno.
    'subsY': _subs_y,
    'byn': [cue(F['byn'][0]), cue(F['byn'][1]) + 0.1] if F.get('byn') else None,
    'leaks': [cue(c) for c in F.get('leaks', [])] + ([panel[0], panel[-1]] if panel else []),
    'num': [cue(NU['in']), cue(NU['out']) + 0.3] if NU else None,
    'tachado': [cue(TC['in']), cue(TC['raya']), cue(TC['out'])] if TC else None,
    # La tarjeta entra sola 0,8 s antes de "sígueme" y después de lo que tape la pantalla (revisor 30-10: a 1,6 s la
    # destapaba la cortinilla al salir y se quedaba 3,4 s).
    'follow': [max([fol - 0.8, (panel[-1] + 0.15) if panel else 0]
                   + [x['out'] + 0.1 for x in EXTRAS if x['tipo'] in ('cortinilla', 'logo', 'mapa', 'lista') and x['out'] <= fol]), fol],
    # "sinTarjeta": true (87, 09-11): la tarjeta va fuera de pantalla (followTop 3000) y no debe esconder los subtítulos del CTA.
    'followEnSubs': FOLLOW_TOP != 300 and not F.get('sinTarjeta'), 'topsEnSubs': TOPS_TOP != 300,
    # 22-12 (duelosA, Luismi): índices de "tops" durante los que no sale el subtítulo (el gancho repetía lo mismo debajo)
    'topsSinSubs': [int(k) for k in F.get('topsSinSubs', [])],
    'claves': [norm(x) for x in F.get('claves', [])], 'serif': [norm(x) for x in F.get('serif', [])],
    'tops': [[cue(t[0]), cue(t[1]), t[2], t[3], t[4]] for t in TOPS],
    'extras': EXTRAS,
    'cortes': joins,   # empalmes de la toma: revisar_export.py busca clics y saltos en cada uno
    'pack': PACKS, 'lut': LUT, 'brollIA': BROLL_IA, 'brollRevisar': BROLL_REVISAR, 'subsTop': SUBS,   # 11-11: para capas.py y la puerta del plan
}
# 17-11 marca6 (opcionales, para mezcla.py; sin la clave el plan no cambia): "sfx" [[cue, fichero, dB]] efectos propios de
# la pieza, que sustituyen al automático que caiga a menos de 0,25 s; "musicaCaida" [cue, cue, dB] baja la música en ese tramo.
if F.get('sfx'):
    plan['sfxFicha'] = [[cue(c), f_, db] for c, f_, db in F['sfx']]
if F.get('musicaCaida'):
    plan['musicaCaida'] = [cue(F['musicaCaida'][0]), cue(F['musicaCaida'][1]), F['musicaCaida'][2]]
# 21-12 (opcional, para mezcla.py): "voz" [{tipo: eco|telefono|grave|reverb|corte, in: cue, out: cue, dur}] efectos de
# voz (voz_efectos.py). Solo va a plan.json, no al HTML; una cue que no existe la para la puerta del plan.
import voz_efectos
VOZ_EF = {'voz': voz_efectos.resolver(F['voz'], cue)} if F.get('voz') else {}
JS = JS.replace('\\\\', '\\')   # en build.py el código va dentro de una cadena de Python: su doble barra es una sola en el HTML
# Lo que es opcional en una ficha se protege; la música la pone mezcla.py.
for a_, b_ in [
    ("  tl.set(tw, { filter: 'grayscale(1) contrast(1.1)' }, PLAN.byn[0]).set(tw, { filter: 'none' }, PLAN.byn[1]);",
     "  if (PLAN.byn) tl.set(tw, { filter: 'grayscale(1) contrast(1.1)' }, PLAN.byn[0]).set(tw, { filter: 'none' }, PLAN.byn[1]);"),
    ("  const [p0, p1, p2, p3] = PLAN.panel, pn = $id('panel');\n  tl.set(pn, { opacity: 1 }, p0).set(pn, { opacity: 0 }, p3);",
     "  const PN = PLAN.panel, pn = $id('panel');\n  if (PN.length) tl.set(pn, { opacity: 1 }, PN[0]).set(pn, { opacity: 0 }, PN[PN.length - 1]);"),
    ("  const hds = pn.querySelectorAll('.hd'), bls = pn.querySelectorAll('.b');\n  [p0, p1, p2].forEach((t, i) => {",
     "  const hds = pn ? pn.querySelectorAll('.hd') : [], bls = pn ? pn.querySelectorAll('.b') : [];\n  PN.slice(0, -1).forEach((t, i) => {"),
    ("    if (i < 2) tl.set(hds[i], { opacity: 0 }, [p1, p2][i]);", "    if (i < PN.length - 2) tl.set(hds[i], { opacity: 0 }, PN[i + 1]);"),
    ("  tl.fromTo(num, { opacity: 0, scale: 0.6 }", "  if (PLAN.num) tl.fromTo(num, { opacity: 0, scale: 0.6 }"),
    ("  OM.sfx('thud', PLAN.num[0] + 0.05, { gain: 0.5 });\n", ""),
    ("  tl.fromTo(tc, { opacity: 0, y: 20 }", "  if (PLAN.tachado) tl.fromTo(tc, { opacity: 0, y: 20 }"),
    ("    .set(tc, { opacity: 0 }, PLAN.tachado[2]);",
     "    .set(tc, { opacity: 0 }, PLAN.tachado[2]);\n"
     "  if (PLAN.tachado && $id('tachado2')) tl.fromTo('#tachado2', { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.22, ease: 'back.out(1.8)', immediateRender: false }, PLAN.tachado[1] + 0.12)\n"
     "    .set('#tachado2', { opacity: 0 }, PLAN.tachado[2]);"),
    ("  const ventanas = [[PLAN.tachado[0], PLAN.tachado[2]], [PLAN.num[0], PLAN.num[1]], [p0, p3]];",
     "  const ventanas = [PLAN.tachado && [PLAN.tachado[0], PLAN.tachado[2]], PLAN.num, PN.length && [PN[0], PN[PN.length - 1]],\n"
     "    ...PLAN.extras.filter((x) => ['cortinilla', 'lista', 'mapa', 'logo', 'pildora', 'tuit', 'marcador'].includes(x.tipo) && !x.conSubs || x.sinSubs).map((x) => [x.in, x.out]),\n"
     # 20-11 (revisor 99): con topsEnSubs el subtítulo solo se ocultaba con un set mientras estaba el titular, y el trozo
     # de frase que caía fuera parpadeaba antes o repetía la clave después. Ahora el titular es una ventana más: sus
     # palabras no forman bloque y el bloque anterior se corta en su entrada.
     # 22-12 (duelosA): "topsSinSubs" hace lo mismo solo con esos titulares, aunque vayan arriba.
     "    ...PLAN.tops.filter((t, i) => PLAN.topsEnSubs || (PLAN.topsSinSubs || []).includes(i)).map((t) => [t[0], t[1]])].filter(Boolean);"),
    # 20-11 (revisor 99): un bloque que una ventana CORTA y deja en menos de 0,45 s es un destello: no se pinta.
    # Solo los cortados por una ventana: un bloque corto normal (una palabra suelta) se queda.
    ("    const t1 = Math.min(nb ? nb[0].start : LEN, bk[bk.length - 1].end + 0.6, corte);\n",
     "    const t1 = Math.min(nb ? nb[0].start : LEN, bk[bk.length - 1].end + 0.6, corte);\n"
     "    if (t0 >= 0.02 && t1 === corte && corte < LEN && t1 - t0 < 0.45) { el.remove(); return; }\n"),
    ("  OM.music({ style: 'cinematic', drop: PLAN.num[0], ending: 'button' });\n", ""),
]:
    assert a_ in JS, a_[:60]
    JS = JS.replace(a_, b_)
if any(x['tipo'] == 'lottie' for x in EXTRAS):   # 14-12: el reproductor de Lottie solo en las fichas que lo usan
    s = s.replace('<script src="vendor/om.js"></script>', '<script src="vendor/om.js"></script>\n<script src="vendor/lottie.min.js"></script>')
if any(x['tipo'] == 'partida' for x in EXTRAS):   # 17-11: la pantalla partida (solo en las fichas que la usan)
    JS = JS.replace("'tuit', 'marcador'].includes(x.tipo)", "'tuit', 'marcador', 'partida'].includes(x.tipo)")   # esconde el subtítulo
    _b = "    } else if (x.tipo === 'barrido') {"
    assert _b in JS, _b
    # la toma sube y se mueve (dx, dy) para centrar la cara arriba; en t0 = 0 todo se ve desde el fotograma 0, sin fundido
    JS = JS.replace(_b, "    } else if (x.tipo === 'partida') {\n"
                        "      const tl0 = el.querySelector('.ptl');\n"
                        "      if (t0 < 0.02) {   // un set en 0 no pinta el fotograma 0: se deja puesto de base (CSS translate)\n"
                        "        el.style.opacity = 1; tw.style.translate = `${x.dx}px ${x.dy}px`;\n"
                        "        tl.set(tw, { translate: '0px 0px' }, t1);\n"
                        "      } else tl.set(el, { opacity: 1 }, t0).set(tw, { x: x.dx, y: x.dy }, t0).set(tw, { x: 0, y: 0 }, t1);\n"
                        "      if (tl0 && t0 >= 0.02) tl.fromTo(tl0, { opacity: 0, scale: 0.8 }, { opacity: 1, scale: 1, duration: 0.25, ease: 'back.out(2)', immediateRender: false }, t0);\n"
                        "      sale(el);\n" + _b, 1)
JS = re.sub(r"\n\s*OM\.sfx\([^\n]*", '', JS)   # los efectos van en mezcla.py
JS = JS.replace('__PLAN__', json.dumps(plan, ensure_ascii=False))
s = s.replace("  tl.set({}, {}, LEN);                                            // the film is as long as the talk",
              JS + "\n  OM.music({ off: true });\n  tl.set({}, {}, LEN);                                            // the film is as long as the talk")
(P / 'index.html').write_text(s, encoding='utf-8')
# 22-12: una versión de ganchos.py dice de qué base sale, para que la puerta no compare entre sí las hermanas
GEN = {'generadaDe': F['generadaDe'], 'gancho': [0, DESPL]} if F.get('generadaDe') else {}
json.dump({**plan, **SONIDO, 'tarjetas': TCAJAS, **VOZ_EF, **GEN}, open(P / 'plan.json', 'w', encoding='utf-8'), ensure_ascii=False)
# La plantilla carga assets/sound.wav; con la música apagada no se genera, así que se deja uno en silencio.
run('ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', str(LEN), str(P / 'assets/sound.wav'))
print('LEN', LEN, '| palabras', len(words), '| zoom', len(zoom), '| b-roll', len(spans))
