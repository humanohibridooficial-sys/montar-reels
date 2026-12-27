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

    def test_tres_por_dos_son_seis_con_el_mismo_cta(self):
        p, av = d.revisar(prop([[0], [1], [2]], [[3, 4, 5], [6, 7, 8]], [11]), self.fs)
        v, _ = d.versiones(p, self.fs)
        self.assertEqual([n for n, _, _ in v], ['1A', '1B', '2A', '2B', '3A', '3B'])
        self.assertTrue(all(resto[-1] == 11 for _, _, resto in v))
        self.assertEqual(av, [])

    def test_gancho_dentro_del_cuerpo_no_se_dice_dos_veces(self):
        p, _ = d.revisar(prop([[8]], [[3, 4, 5, 6, 7, 8, 9]]), self.fs)
        self.assertEqual(d.versiones(p, self.fs)[0][0][1:], ([8], [3, 4, 5, 6, 7, 9]))

    def test_gancho_que_abria_el_cuerpo_sigue_desde_ahi(self):
        p, _ = d.revisar(prop([[4]], [[3, 4, 5, 6, 7]]), self.fs)
        self.assertEqual(d.versiones(p, self.fs)[0][0][2], [5, 6, 7])

    def test_cuerpo_que_se_queda_corto_no_sale(self):
        p, _ = d.revisar(prop([[3]], [[3, 4, 5], [6, 7, 8]]), self.fs)
        v, av = d.versiones(p, self.fs)
        self.assertEqual([n for n, _, _ in v], ['1B'])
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
        self.assertEqual(len(d.tramos([3], [4, 5], self.fs, self.ws)), 1)
        self.assertEqual(len(d.tramos([5], [3, 4], self.fs, self.ws)), 2)

    def test_tramos_no_pisan_la_palabra_de_al_lado(self):
        a, z = d.tramos([4], [], self.fs, self.ws)[0]
        self.assertGreaterEqual(a, self.fs[3]['out'])
        self.assertLessEqual(z, self.fs[5]['in'])

    def test_pausa_larga_se_recorta_y_la_del_giro_no(self):
        for hueco, n in ((1.0, 1), (2.0, 2)):
            segs, ws = toma(3, hueco=hueco)
            self.assertEqual(len(d.tramos([0], [1], d.frases(segs), ws)), n)


if __name__ == '__main__':
    unittest.main()
