# python -m unittest discover -s tests   (desde la raíz del repo)
# Spec 2026-12-22-una-toma-varios-ganchos: de una ficha base con "ganchos" salen las fichas de trial, una por gancho, y
# montar.py pone el gancho delante del cuerpo. Una pieza SIN ganchos tiene que montarse exactamente igual que antes.
# Sin render: funciones puras, y ganchos.py por línea de órdenes con un config.json de prueba (MOTOR_CONFIG).
import json, os, pathlib, re, subprocess, sys, tempfile, unittest

MOTOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "motor")
sys.path.insert(0, MOTOR)
import ganchos as g  # noqa: E402  (no lee config.json al importar)

norm = lambda x: re.sub(r'[^\wáéíóúüñ]', '', x.lower())


def cue_de_antes(c, words):
    """La cue de montar.py antes del 22-12, copiada literal: sin gancho tiene que dar lo mismo."""
    if isinstance(c, (int, float)):
        return float(c)
    fin = c.endswith('>')
    c = c.rstrip('>')
    w, _, n = c.partition('#')
    n = int(n or 1)
    hits = [x for x in words if norm(x['word']) == norm(w)]
    if len(hits) < n:
        raise KeyError(f'cue {c!r}: sale {len(hits)} veces')
    return round(hits[n - 1]['end' if fin else 'start'], 3)


def guardar(ruta, dato):
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(dato, f, ensure_ascii=False)


def palabras(*trozos):
    """palabras.json de una toma: trozos (inicio, "texto"), 0,3 s por palabra."""
    segs = []
    for t0, texto in trozos:
        ws = [{'word': w, 'start': round(t0 + 0.3 * i, 2), 'end': round(t0 + 0.3 * i + 0.25, 2)} for i, w in enumerate(texto.split())]
        segs.append({'start': ws[0]['start'], 'end': ws[-1]['end'], 'text': texto, 'words': ws})
    return segs


CUERPO = ' '.join(['el', 'cuerpo', 'del', 'reel', 'habla', 'de', 'la', 'grada'] * 10)   # 80 palabras, 24 s
TOMA = palabras((0.5, CUERPO), (27.0, '¿Sufres tú más el partido que tu hijo?'),
                (32.5, 'Desde la grada lo ves todo'), (38.0, 'Lo que gritas no le llega'))
BASE = {'titulo': 'La grada', 'video': 'VID_1.mp4', 'keep': [[0.4, 24.6]], 'tops': [[0, 'reel>', 'Arriba', 'Abajo', False]],
        'follow': 'grada#10', 'origenReel': 'DhHtl6mK1hK',
        'ganchos': [{'in': 26.9, 'out': 29.7}, {'in': 32.4, 'out': 34.4, 'texto': 'Desde la grada lo ves todo.'},
                    {'in': 37.9, 'out': 39.9, 'tops': [[0, 'llega>', 'Otro', 'rótulo', False]]}]}


class Video(unittest.TestCase):
    def test_sin_gancho_el_filtro_de_siempre(self):
        keep = [[0.4, 3.2], [3.6, 10.0], [12.5, 24.6]]
        sel = '+'.join(f'between(n,{round(a * 30)},{round(b * 30) - 1})' for a, b in keep)
        self.assertEqual(g.video(keep, 30), (0, f"[0:v]fps=30,select='{sel}',setpts=N/30/TB"))

    def test_gancho_grabado_despues_va_en_otra_entrada(self):
        extra, f = g.video([[27.0, 29.6], [0.4, 10.0], [12.5, 24.6]], 30)
        self.assertEqual(extra, 1)
        self.assertIn("[0:v]fps=30,select='between(n,810,887)',setpts=N/30/TB[t0];", f)
        self.assertIn("[2:v]fps=30,select='between(n,12,299)+between(n,375,737)',setpts=N/30/TB[t1];", f)   # la 1 es la voz
        self.assertTrue(f.endswith('[t0][t1]concat=n=2:v=1:a=0'))

    def test_gancho_grabado_antes_sigue_en_una_pasada(self):
        self.assertEqual(g.video([[1.0, 3.0], [5.0, 20.0]], 30)[0], 0)


class Cue(unittest.TestCase):
    W = [{'word': 'Hola', 'start': 0.1, 'end': 0.4}, {'word': 'grada,', 'start': 0.5, 'end': 0.9},
         {'word': 'la', 'start': 3.0, 'end': 3.2}, {'word': 'grada', 'start': 3.3, 'end': 3.7},
         {'word': 'grada.', 'start': 5.0, 'end': 5.4}]

    def test_sin_gancho_igual_que_antes(self):
        for c in (0, 2.5, 7, 'hola', 'grada', 'grada#2', 'grada#3>', 'la>'):
            self.assertEqual(g.cue(c, self.W, norm), cue_de_antes(c, self.W), c)
        with self.assertRaises(KeyError):
            g.cue('grada#4', self.W, norm)

    def test_con_gancho_las_cues_son_del_cuerpo(self):
        self.assertEqual(g.cue(0, self.W, norm, 2.0), 0.0)              # el titular de gancho sigue en el fotograma 0
        self.assertEqual(g.cue(2.5, self.W, norm, 2.0), 4.5)            # un segundo del cuerpo se corre lo que dura el gancho
        self.assertEqual(g.cue('grada', self.W, norm, 2.0), 3.3)        # el "grada" del gancho no cuenta
        self.assertEqual(g.cue('grada#2>', self.W, norm, 2.0), 5.4)
        with self.assertRaises(KeyError):
            g.cue('hola', self.W, norm, 2.0)                            # solo está en el gancho


class Versiones(unittest.TestCase):
    def test_una_ficha_por_gancho(self):
        fs = g.versiones('grada1', BASE, TOMA)
        self.assertEqual(list(fs), ['grada1a', 'grada1b', 'grada1c'])
        a = fs['grada1a']
        self.assertEqual(a['gancho'], [26.9, 29.7])
        self.assertEqual((a['vozDe'], a['generadaDe']), ('grada1', 'grada1'))
        self.assertEqual(a['trial']['cambio'], 'gancho a: ¿Sufres tú más el partido que tu hijo?')
        self.assertNotIn('ganchos', a)
        self.assertEqual((a['keep'], a['tops'], a['follow']), (BASE['keep'], BASE['tops'], BASE['follow']))   # mismo cuerpo
        self.assertEqual(fs['grada1b']['trial']['cambio'], 'gancho b: Desde la grada lo ves todo.')         # el texto escrito gana
        self.assertEqual(fs['grada1c']['tops'][0][2], 'Otro')                                              # lo propio del gancho
        self.assertEqual(fs['grada1c']['trial']['cambio'], 'gancho c: Lo que gritas no le llega')

    def test_la_base_no_cambia(self):
        antes = json.dumps(BASE, sort_keys=True)
        g.versiones('grada1', BASE, TOMA)
        self.assertEqual(json.dumps(BASE, sort_keys=True), antes)

    def test_paradas(self):
        casos = {
            'se pisa con el cuerpo': {**BASE, 'ganchos': [{'in': 20.0, 'out': 23.0}]},
            'como mucho 6': {**BASE, 'ganchos': [{'in': 26.9 + i, 'out': 27.5 + i} for i in range(7)]},
            'se pisan': {**BASE, 'ganchos': [{'in': 26.9, 'out': 29.7}, {'in': 29.0, 'out': 31.0}]},
            'no tiene palabras': {**BASE, 'ganchos': [{'in': 30.5, 'out': 32.0}]},
            'necesita "in" y "out"': {**BASE, 'ganchos': [{'in': 26.9}]},
            'dura': {**BASE, 'ganchos': [{'in': 26.9, 'out': 26.95}]},
            'al menos un gancho': {**BASE, 'ganchos': []},
        }
        for motivo, base in casos.items():
            with self.assertRaises(ValueError, msg=motivo) as e:
                g.versiones('grada1', base, TOMA)
            self.assertIn(motivo, str(e.exception))

    def test_una_version_no_lleva_ganchos(self):
        v = g.versiones('grada1', BASE, TOMA)['grada1a']
        with self.assertRaises(ValueError):
            g.versiones('grada1a', {**v, 'ganchos': BASE['ganchos']}, TOMA)


class Escribir(unittest.TestCase):
    def test_no_pisa_una_ficha_a_mano_y_si_una_generada(self):
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t)
            fs = g.versiones('grada1', BASE, TOMA)
            g.escribir(d, fs)
            self.assertEqual(json.loads((d / 'grada1b.json').read_text(encoding='utf-8'))['generadaDe'], 'grada1')
            g.escribir(d, fs)                                          # otra vez: se rehacen
            (d / 'grada1a.json').write_text('{"titulo": "a mano"}', encoding='utf-8')
            with self.assertRaises(ValueError):
                g.escribir(d, fs)

    def test_seco_no_escribe_y_avisa_de_las_que_sobran(self):
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t)
            g.escribir(d, g.versiones('grada1', BASE, TOMA))
            avisos = g.escribir(d, g.versiones('grada1', {**BASE, 'ganchos': BASE['ganchos'][:2]}, TOMA), seco=True)
            self.assertTrue(any('grada1c.json' in a for a in avisos))


class Proponer(unittest.TestCase):
    def test_ganchos_grabados_despues_del_cuerpo(self):
        r = g.proponer(TOMA, [[0.4, 40.0]])                            # borrador de preparar.py: keep = la toma entera
        self.assertEqual([b['texto'] for b in r['ganchos']],
                         ['¿Sufres tú más el partido que tu hijo?', 'Desde la grada lo ves todo', 'Lo que gritas no le llega'])
        self.assertEqual(r['dudas'], [])
        self.assertAlmostEqual(r['cuerpo'][0], 0.5)
        e = g.entrada(r['ganchos'][0])
        self.assertTrue(e['in'] < 27.0 and e['out'] > r['ganchos'][0]['out'])

    def test_con_el_cuerpo_marcado_son_los_trozos_de_fuera(self):
        r = g.proponer(TOMA, BASE['keep'])
        self.assertEqual(len(r['ganchos']), 3)

    def test_ganchos_grabados_antes(self):
        toma = palabras((0.5, 'Antes de echarle la culpa al míster'), (5.0, 'mira esto'), (9.0, CUERPO))
        r = g.proponer(toma)
        self.assertEqual([b['texto'] for b in r['ganchos']], ['Antes de echarle la culpa al míster', 'mira esto'])

    def test_sin_silencios_no_hay_ganchos(self):
        # una toma de un tirón (como la del minuto 60: el hueco más largo, 0,64 s) no se trocea a ciegas
        r = g.proponer(palabras((0.0, CUERPO)))
        self.assertEqual(r['ganchos'], [])

    def test_un_trozo_corto_entre_el_cuerpo_es_una_duda(self):
        toma = palabras((0.5, CUERPO), (26.0, 'y ojo'), (28.0, CUERPO), (55.0, 'El gancho suelto'))
        r = g.proponer(toma)
        self.assertEqual([b['texto'] for b in r['ganchos']], ['El gancho suelto'])
        self.assertEqual([b['texto'] for b in r['dudas']], ['y ojo'])


class Orden(unittest.TestCase):
    """ganchos.py expandir, como lo llama montar.sh, con datos de prueba."""

    def correr(self, *args):
        return subprocess.run([sys.executable, os.path.join(MOTOR, 'ganchos.py'), *args], capture_output=True, text=True,
                              encoding='utf-8', env={**os.environ, 'MOTOR_CONFIG': str(self.cfg), 'PYTHONIOENCODING': 'utf-8'})

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        d = pathlib.Path(self.t.name)
        (d / 'datos/fichas').mkdir(parents=True)
        self.fichas = d / 'datos/fichas'
        guardar(self.fichas / 'grada1.json', BASE)
        guardar(self.fichas / '75.json', {k: v for k, v in BASE.items() if k != 'ganchos'})
        guardar(d / 'datos/palabras.json', {'grada1-limpio.wav': TOMA})
        self.cfg = d / 'config.json'
        guardar(self.cfg, {k: str(d) for k in ('carpeta_contenido', 'carpeta_tomas', 'carpeta_reutilizables', 'carpeta_render',
                                               'carpeta_salida', 'om')} | {'carpeta_datos': str(d / 'datos')})

    def tearDown(self):
        self.t.cleanup()

    def test_sin_ganchos_pasa_tal_cual(self):
        r = self.correr('expandir', '75', 'noexiste', 'min60a')
        self.assertEqual((r.returncode, r.stdout.strip()), (0, '75 noexiste min60a'))
        self.assertEqual(sorted(p.name for p in self.fichas.iterdir()), ['75.json', 'grada1.json'])   # no escribe nada

    def test_con_ganchos_sus_versiones_en_orden(self):
        r = self.correr('expandir', '75', 'grada1')
        self.assertEqual(r.stdout.strip(), '75 grada1a grada1b grada1c')
        self.assertTrue((self.fichas / 'grada1c.json').exists())

    def test_ganchos_mal_se_para_esa_pieza_y_las_demas_siguen(self):
        guardar(self.fichas / 'grada1.json', {**BASE, 'ganchos': [{'in': 20.0, 'out': 23.0}]})
        r = self.correr('expandir', 'grada1', '75')
        self.assertEqual(r.stdout.strip(), '75')
        self.assertIn('grada1 GANCHOS PARADOS', r.stderr)

    def test_proponer_no_escribe(self):
        guardar(self.fichas / 'grada1.json', {**{k: v for k, v in BASE.items() if k != 'ganchos'}, 'keep': [[0.4, 40.0]]})
        r = self.correr('proponer', 'grada1')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('"texto": "Lo que gritas no le llega"', r.stdout)
        self.assertEqual(sorted(p.name for p in self.fichas.iterdir()), ['75.json', 'grada1.json'])


if __name__ == '__main__':
    unittest.main()
