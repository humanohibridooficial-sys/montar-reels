# Efectos de voz de la ficha (21-12): "voz": [{tipo, in, out}], como mucho 3 por pieza y sin solaparse.
#   eco       la palabra clave se repite 3 veces y se apaga (remate). in/out: la palabra ("clave", "clave>").
#   telefono  voz de teléfono o radio para citar a otro (el padre, el míster): banda 300-3400 Hz y algo de saturación.
#   grave     voz más grave (3 semitonos abajo) SIN cambiar la duración: subtítulos y vídeo no se mueven.
#   reverb    reverberación corta de vestuario o estadio, mezcla seca/húmeda moderada.
#   corte     silencio seco de "dur" s (0,3-0,6; 0,4 si no se dice) ANTES de la palabra "in": se calla la cola de lo
#             anterior y la música se para en ese hueco. No mete tiempo: el vídeo dura lo mismo. No lleva "out".
# El efecto solo toca la voz entre in y out (el eco y la reverb dejan su cola después, es lo que son). Sin "voz" en la
# ficha, grafo() devuelve la misma cadena de filtros que mezcla.py antes del 21-12 (tests/test_voz_efectos.py).
import subprocess

TIPOS = ('eco', 'telefono', 'grave', 'reverb', 'corte')
MAX_EFECTOS = 3
CORTE_DUR = (0.3, 0.6)
MAX_DUR = {'eco': 1.5, 'telefono': 5.0, 'grave': 5.0, 'reverb': 3.0}   # el eco va sobre una palabra, no sobre una frase
RAMPA = 0.01   # s de fundido al entrar y salir del efecto: sin clic y sin que se note el empalme
SUSTITUYEN = ('telefono', 'grave', 'corte')   # la voz seca se calla en su tramo; eco y reverb se suman encima


def resolver(voz, cue):
    """Pasa las cues de la ficha a segundos del montaje. Un tramo que no se puede resolver lleva 'error' (lo para la puerta)."""
    out = []
    for x in voz or []:
        r = {'tipo': x.get('tipo'), 'de': [x.get('in'), x.get('out')]}
        try:
            if r['tipo'] == 'corte':
                t = cue(x['in'])
                r.update({'in': round(t - float(x.get('dur', 0.4)), 3), 'out': t})
            else:
                r.update({'in': cue(x['in']), 'out': cue(x['out'])})
        except (KeyError, ValueError) as e:
            r['error'] = str(e).strip('"\'')
        out.append(r)
    return out


def validar(voz, LEN):
    """Fallos de la puerta del plan para los efectos de voz ya resueltos (plan['voz'])."""
    fallos, ok = [], []
    if len(voz) > MAX_EFECTOS:
        fallos.append(f'{len(voz)} efectos de voz; como mucho {MAX_EFECTOS} por pieza (un efecto por motivo, no en cada frase)')
    for x in voz:
        nom = f"efecto de voz {x.get('tipo')!r} ({x['de'][0]})"
        if x.get('tipo') not in TIPOS:
            fallos.append(f"{nom}: tipo desconocido; vale {', '.join(TIPOS)}"); continue
        if 'error' in x:
            fallos.append(f"{nom}: la palabra no está en el montaje ({x['error']})"); continue
        d = x['out'] - x['in']
        if x['tipo'] == 'corte':
            if not CORTE_DUR[0] - 1e-6 <= d <= CORTE_DUR[1] + 1e-6:
                fallos.append(f"{x['out']:.1f} s: {nom} de {d:.2f} s; va de {CORTE_DUR[0]} a {CORTE_DUR[1]} s")
        elif d <= 0:
            fallos.append(f"{x['in']:.1f} s: {nom}: 'in' tiene que ir antes que 'out' (¿falta un '>' en la cue de salida?)")
        elif d > MAX_DUR[x['tipo']]:
            fallos.append(f"{x['in']:.1f} s: {nom} dura {d:.1f} s; como mucho {MAX_DUR[x['tipo']]} s")
        if x['in'] < 0 or x['out'] > LEN + 0.05:
            fallos.append(f"{x['in']:.1f} s: {nom} se sale de la pieza (0-{LEN:.1f} s)")
        ok.append(x)
    ok.sort(key=lambda x: x['in'])
    for a, b in zip(ok, ok[1:]):
        if b['in'] < a['out']:
            fallos.append(f"{b['in']:.1f} s: el efecto de voz {b['tipo']} se solapa con el {a['tipo']} ({a['in']:.1f}-{a['out']:.1f} s)")
    return fallos


def _g(a, b):
    """Expresión de ffmpeg: 1 dentro de [a, b], 0 fuera, con rampas de RAMPA s (para volume con eval=frame)."""
    return f'clip(min((t-{a:.3f})/{RAMPA},({b:.3f}-t)/{RAMPA}),0,1)'


_RUBBERBAND = None
def tiene_rubberband():
    global _RUBBERBAND
    if _RUBBERBAND is None:
        try:
            _RUBBERBAND = ' rubberband ' in subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True).stdout
        except OSError:
            _RUBBERBAND = False
    return _RUBBERBAND


GRAVE = 0.84   # 2^(-3/12): tres semitonos abajo


def efecto(tipo, rubberband=True):
    """Cadena de ffmpeg de cada efecto. Se aplica a la voz ya recortada a su tramo (fuera de él entra silencio)."""
    if tipo == 'eco':   # solo las repeticiones (in_gain 0): la palabra seca no cambia; 3 golpes que caen rápido.
        # Se oye de remate en la última palabra de una frase (con pausa detrás); a mitad de frase la tapa lo que sigue.
        return 'aecho=in_gain=0:out_gain=1:delays=190|380|570:decays=0.6|0.34|0.16,highpass=f=250,lowpass=f=5000'
    if tipo == 'reverb':   # reflexiones tempranas densas y cortas (vestuario), solo la parte húmeda
        return ('aecho=in_gain=0:out_gain=1:delays=23|37|53|71|97|127|163|211|263:'
                'decays=0.32|0.29|0.26|0.23|0.19|0.15|0.11|0.08|0.05,highpass=f=200,lowpass=f=6000')
    if tipo == 'telefono':   # banda de teléfono (dos polos por lado) y saturación suave: +7 dB empujan el tanh y -3,5 dB
        # dejan el tramo al nivel de la voz seca (medido en min60: con +7 a secas sonaba 3,7 dB más fuerte)
        return 'highpass=f=300,highpass=f=300,lowpass=f=3400,lowpass=f=3400,volume=7dB,asoftclip=type=tanh,volume=-3.5dB'
    if tipo == 'grave':   # tono abajo sin tocar la duración
        if rubberband:
            return f'rubberband=pitch={GRAVE}'
        return f'asetrate=48000*{GRAVE},aresample=48000,atempo={round(1 / GRAVE, 4)}'
    raise KeyError(tipo)


def cadena_voz(voz_ganancia, voz=(), rubberband=None):
    """Filtros de la voz hasta [voz][sc]. Con voz vacío, la línea de siempre."""
    base = (f'[1:a]volume={voz_ganancia}dB,highpass=f=90,equalizer=f=3200:t=q:w=1.2:g=3,'
            'acompressor=threshold=-24dB:ratio=2.5:attack=5:release=120:makeup=1.6,')
    if not voz:
        return [base + 'asplit=2[voz][sc]']
    if rubberband is None:
        rubberband = tiene_rubberband()
    humedos = [x for x in voz if x['tipo'] != 'corte']
    fuera = [x for x in voz if x['tipo'] in SUSTITUYEN]
    fc = [base + f'asplit={1 + len(humedos)}[vz]' + ''.join(f'[vw{i}]' for i in range(len(humedos)))]
    seca = '[vz]'
    if fuera:
        fc.append(f"[vz]asetnsamples=n=64,volume='1-({'+'.join(_g(x['in'], x['out']) for x in fuera)})':eval=frame[vzs]")
        seca = '[vzs]'
    for i, x in enumerate(humedos):
        fc.append(f"[vw{i}]asetnsamples=n=64,volume='{_g(x['in'], x['out'])}':eval=frame,{efecto(x['tipo'], rubberband)}[vh{i}]")
    fc.append(seca + ''.join(f'[vh{i}]' for i in range(len(humedos)))
              + f'amix=inputs={1 + len(humedos)}:normalize=0:duration=first,asplit=2[voz][sc]')
    return fc


def corte_musica(voz=()):
    """Trozo para la cadena de la música: se calla en cada corte. Sin cortes, cadena vacía."""
    cortes = [x for x in voz if x['tipo'] == 'corte']
    if not cortes:
        return ''
    return f"asetnsamples=n=64,volume='1-({'+'.join(_g(x['in'], x['out']) for x in cortes)})':eval=frame,"


def grafo(LEN, hay_musica, FONDO_DB, byn, caida, VOZ_GANANCIA, E, SFX_BAJA, voz=(), rubberband=None):
    """El -filter_complex de mezcla.py, entero. E: [(fichero, segundo, dB)] de los efectos de sonido."""
    CAIDA = f"volume={caida[2]}dB:enable='between(t,{caida[0]},{caida[1]})'," if caida else ''
    fc = [
        # música: normalizada, EQ que le quita medios donde vive la voz, ahogada en el blanco y negro, fundido al final
        (f'[2:a]atrim=0:{LEN},asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-2,volume={FONDO_DB}dB,'
         f'equalizer=f=1200:t=o:w=1.4:g=-5,equalizer=f=3000:t=o:w=1.2:g=-3,'
         f"lowpass=f=700:enable='between(t,{byn[0]},{byn[1]})',{CAIDA}{corte_musica(voz)}afade=t=out:st={LEN - 0.8}:d=0.8[mus]") if hay_musica else
        f'[2:a]atrim=0:{LEN},asetpts=PTS-STARTPTS[mus]',   # sin música: silencio, para que el resto del grafo no cambie
        # 05-12 Luismi (d045): "hay partes que no se me oye". La voz entraba tal cual (-33 LUFS en d045) y la música (~-29)
        # quedaba por encima; el ducking (umbral 0.04) ni se enteraba. Se nivela la voz a -20 LUFS con presencia y algo de
        # compresión antes de mezclar: así la música queda ~10 dB bajo ella, como dice la cabecera, y el ducking actúa.
        # makeup es factor lineal: 1.6 = +4 dB, lo que el compresor le quitaba (revisor d046)
        *cadena_voz(VOZ_GANANCIA, voz, rubberband),
        '[mus][sc]sidechaincompress=threshold=0.04:ratio=3:attack=20:release=350:makeup=1[musd]',
    ]
    for i, (f, t, g) in enumerate(E):
        fc.append(f'[{3 + i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g - SFX_BAJA}dB,adelay={int(max(t, 0) * 1000)}:all=1[e{i}]')
    fc.append('[voz][musd]' + ''.join(f'[e{i}]' for i in range(len(E))) + f'amix=inputs={2 + len(E)}:normalize=0:duration=first,'
              'loudnorm=I=-16:TP=-2:LRA=9[out]')
    return fc
