# python -m unittest discover -s tests   (spec 2026-12-27-despiece-de-una-toma). Sin IA ni ffmpeg: las reglas puras.
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'motor'))
import despiece as d  # noqa: E402


def toma(n, largo=5.0, hueco=0.3):
    """n frases de `largo` s, de dos palabras, separadas por `hueco` s."""
    ws, t = [], 0.5
    for i in range(n):
        ws += [{'word': f'a{i}', 'start': t, 'end': t + largo / 2}, {'word': f'b{i}.', 'start': t + largo / 2, 'end': t + largo}]
        t += largo + hueco
    return [{'words': ws}], ws


def prop(ganchos, cuerpos, cta=()):
    return {'ganchos': [{'frases': g, 'porque': ''} for g in ganchos], 'cuerpos': [{'frases': c, 'idea': ''} for c in cuerpos],
            'cta': list(cta), 'aviso': ''}


class Despiece(unittest.TestCase):
    def setUp(self):
        segs, self.ws = toma(12)
        self.fs = d.frases(segs)

    def test_frases_por_punto_y_por_pausa(self):
        self.assertEqual(len(self.fs), 12)
        ws = [{'word': 'uno', 'start': 0, 'end': 1}, {'word': 'dos', 'start': 1.7, 'end': 2}]
        self.assertEqual([f['texto'] for f in d.frases([{'words': ws}])], ['uno', 'dos'])

    def test_frase_sin_puntos_se_parte_por_su_pausa(self):
        ws, t = [], 0.0
        for i in range(20):                       # 10 s sin puntos, con una pausa de 0,4 s tras la palabra 12
            ws.append({'word': f'p{i}', 'start': t, 'end': t + 0.5})
            t += 0.9 if i == 11 else 0.5
        self.assertEqual([len(f['ws']) for f in d.frases([{'words': ws}])], [12, 8])

    def test_se_cambia_una_cosa_cada_vez(self):
        p, av = d.revisar(prop([[0], [1], [2]], [[3, 4, 5], [6, 7, 8]], [11]), self.fs)
        v, _ = d.versiones(p, self.fs)
        self.assertEqual([n for n, _, _ in v], ['1A', '2A', '3A'])
        self.assertEqual({tuple(r) for _, _, r in v}, {(3, 4, 5, 11)})
        self.assertEqual(d.versiones(p, self.fs, 2)[0], [('2B', [1], [6, 7, 8, 11])])
        self.assertEqual(av, [])

    def test_gancho_flojo_no_se_monta(self):
        q = prop([[0], [1]], [[3, 4, 5]])
        q['ganchos'][0]['fuerza'] = 'flojo'
        self.assertEqual([n for n, _, _ in d.versiones(d.revisar(q, self.fs)[0], self.fs)[0]], ['2A'])

    def test_rotulo_solo_con_palabras_de_la_toma(self):
        q = prop([[0], [1]], [[3, 4, 5]])
        q['ganchos'][0]['rotulo'], q['ganchos'][1]['rotulo'] = 'a0 b1', 'palabra inventada'
        p, av = d.revisar(q, self.fs)
        self.assertEqual([g['rotulo'] for g in p['ganchos']], ['a0 b1', ''])
        self.assertIn('no son palabras de la toma', av[-1])

    def test_frase_para_grabar_con_cifra_fuera(self):
        q = prop([[0]], [[3, 4, 5]])
        q['grabar'] = [{'parte': 'gancho', 'texto': t, 'porque': ''} for t in ('El 80 % de los goles', 'Tu hijo tiene 17 años')]
        self.assertEqual([x['texto'] for x in d.revisar(q, self.fs)[0]['grabar']], ['Tu hijo tiene 17 años'])

    def test_varias_tomas_cada_tramo_sale_de_la_suya(self):
        segs = d.juntar([toma(4)[0], [{'words': [{'word': 'nuevo.', 'start': 0.0, 'end': 3.0}]}]])
        ws, fs = [w for s in segs for w in s['words']], d.frases(segs)
        self.assertEqual(len(fs), 5)
        o = d.orden_ffmpeg(['uno.mp4', 'dos.mp4'], d.tramos([4], fs, ws, True), d.tramos([0, 1], fs, ws), 'x.mp4')
        ent = [(o[i + 1], o[i + 5]) for i, x in enumerate(o) if x == '-ss']
        self.assertEqual(ent, [('0.000', 'dos.mp4'), ('0.400', 'uno.mp4')])
        f = d.orden_ffmpeg(['uno.mp4', 'dos.mp4'], d.tramos([4], fs, ws, True), d.tramos([0, 1], fs, ws), 'x.mp4', niveles=[-25, -18])
        f = f[f.index('-filter_complex') + 1]
        self.assertLess(f.index('volume=-2.0dB'), f.index('volume=5.0dB'))      # la toma baja sube y la alta baja

    def test_la_hoja_dice_que_falta_y_los_dos_pasos(self):
        q = prop([[0]], [[3, 4, 5], [6, 7, 8]])
        q['grabar'] = [{'parte': 'gancho', 'texto': 'Vuelve callado', 'porque': 'falta uno'}]
        t = d.hoja(d.revisar(q, self.fs)[0], self.fs, [], 'x')
        for x in ('TE FALTA GRABAR', 'Vuelve callado', 'PASO 1', '1A', 'PASO 2'):
            self.assertIn(x, t)

    def test_rotulo_en_dos_lineas_parejas(self):
        self.assertEqual(d.lineas('no lo gana el más grande'), ['NO LO GANA', 'EL MÁS GRANDE'])

    def test_gancho_dentro_del_cuerpo_no_se_dice_dos_veces(self):
        p, _ = d.revisar(prop([[8]], [[3, 4, 5, 6, 7, 8, 9]]), self.fs)
        self.assertEqual(d.versiones(p, self.fs)[0][0][1:], ([8], [3, 4, 5, 6, 7, 9]))

    def test_gancho_que_abria_el_cuerpo_sigue_desde_ahi(self):
        p, _ = d.revisar(prop([[4]], [[3, 4, 5, 6, 7]]), self.fs)
        self.assertEqual(d.versiones(p, self.fs)[0][0][2], [5, 6, 7])

    def test_cuerpo_que_se_queda_corto_no_sale(self):
        p, _ = d.revisar(prop([[3], [0]], [[3, 4, 5]]), self.fs)
        v, av = d.versiones(p, self.fs)
        self.assertEqual([n for n, _, _ in v], ['2A'])
        self.assertIn('1A no sale', av[0])

    def test_el_gancho_pierde_el_pero(self):
        ws = [{'word': w, 'start': i, 'end': i + 1} for i, w in enumerate('Pero el duelo no.'.split())]
        self.assertEqual(d.sin_muletilla(ws)[0]['word'], 'el')

    def test_fuera_lo_que_no_cumple_y_dice_por_que(self):
        p, av = d.revisar(prop([[0], [0, 1], [99]], [[3, 4, 5], [3, 4, 5, 6]], [11]), self.fs)
        self.assertEqual((len(p['ganchos']), len(p['cuerpos'])), (1, 1))
        self.assertEqual(len(av), 3)
        self.assertIn('casi igual', av[-1])

    def test_sin_nada_que_montar_para(self):
        with self.assertRaises(ValueError):
            d.revisar(prop([[99]], [[3, 4, 5]]), self.fs)

    def test_tramos_unen_lo_seguido_y_cortan_el_salto(self):
        self.assertEqual(len(d.tramos([3, 4, 5], self.fs, self.ws)), 1)
        self.assertEqual(len(d.tramos([5, 3, 4], self.fs, self.ws)), 2)

    def test_tramos_no_pisan_la_palabra_de_al_lado(self):
        a, z = d.tramos([4], self.fs, self.ws)[0]
        self.assertGreaterEqual(a, self.fs[3]['out'])
        self.assertLessEqual(z, self.fs[5]['in'])

    def test_pausa_larga_se_recorta_y_la_del_giro_no(self):
        for hueco, n in ((1.0, 1), (2.0, 2)):
            segs, ws = toma(3, hueco=hueco)
            self.assertEqual(len(d.tramos([0, 1], d.frases(segs), ws)), n)


if __name__ == '__main__':
    unittest.main()
