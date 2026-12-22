# python -m unittest discover tests   (desde la raíz del repo)
# Efectos de voz de la ficha (21-12, motor/voz_efectos.py). Sin render: funciones puras y, si hay ffmpeg, un grafo de
# 3 s con tonos sintéticos para comprobar que ffmpeg lo acepta.
import os, shutil, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "motor"))
import voz_efectos as v  # noqa: E402


def grafo_de_antes(LEN, MUSICA, FONDO_DB, byn, caida, VOZ_GANANCIA, E, SFX_BAJA):
    """Copia literal de mezcla.py antes del 21-12 (commit b102072). No tocar: es la referencia."""
    CAIDA = f"volume={caida[2]}dB:enable='between(t,{caida[0]},{caida[1]})'," if caida else ''
    fc = [
        (f'[2:a]atrim=0:{LEN},asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-2,volume={FONDO_DB}dB,'
         f'equalizer=f=1200:t=o:w=1.4:g=-5,equalizer=f=3000:t=o:w=1.2:g=-3,'
         f"lowpass=f=700:enable='between(t,{byn[0]},{byn[1]})',{CAIDA}afade=t=out:st={LEN - 0.8}:d=0.8[mus]") if MUSICA else
        f'[2:a]atrim=0:{LEN},asetpts=PTS-STARTPTS[mus]',
        f'[1:a]volume={VOZ_GANANCIA}dB,highpass=f=90,equalizer=f=3200:t=q:w=1.2:g=3,'
        'acompressor=threshold=-24dB:ratio=2.5:attack=5:release=120:makeup=1.6,asplit=2[voz][sc]',
        '[mus][sc]sidechaincompress=threshold=0.04:ratio=3:attack=20:release=350:makeup=1[musd]',
    ]
    for i, (f, t, g) in enumerate(E):
        fc.append(f'[{3 + i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g - SFX_BAJA}dB,adelay={int(max(t, 0) * 1000)}:all=1[e{i}]')
    fc.append('[voz][musd]' + ''.join(f'[e{i}]' for i in range(len(E))) + f'amix=inputs={2 + len(E)}:normalize=0:duration=first,'
              'loudnorm=I=-16:TP=-2:LRA=9[out]')
    return fc


CASOS = [
    (43.63, True, -15, [12.4, 13.6], None, 4.2, [('SFX-P-subida.wav', 0.0, -8), ('SFX-boom.wav', 7.31, -5)], 10),
    (30.0, True, -18, [-1, -1], [3.0, 5.5, -6], -2.0, [], 4),
    (21.5, False, -15, [-1, -1], None, 15.0, [('SFX-P-tic.wav', 2.1, -8)], 10),
]


class SinVozNadaCambia(unittest.TestCase):
    def test_misma_cadena_que_antes(self):
        for c in CASOS:
            self.assertEqual(v.grafo(*c), grafo_de_antes(*c))
            self.assertEqual(v.grafo(*c, voz=[]), grafo_de_antes(*c))

    def test_no_llama_a_ffmpeg_sin_voz(self):
        # sin efectos no hace falta saber si hay rubberband
        self.assertEqual(v.cadena_voz(3.0), [grafo_de_antes(*CASOS[0])[1].replace('volume=4.2dB', 'volume=3.0dB')])


def ef(tipo, a, b):
    return {'tipo': tipo, 'in': a, 'out': b, 'de': ['x', 'y']}


class Validar(unittest.TestCase):
    def test_bien(self):
        self.assertEqual(v.validar([ef('eco', 2.0, 2.5), ef('telefono', 5.0, 7.0), ef('corte', 9.6, 10.0)], 20), [])
        self.assertEqual(v.validar([], 20), [])

    def test_tipo_desconocido(self):
        self.assertIn('tipo desconocido', v.validar([ef('robot', 1, 2)], 20)[0])

    def test_palabra_que_no_existe(self):
        x = {'tipo': 'eco', 'de': ['zapato', 'zapato>'], 'error': "cue 'zapato': sale 0 veces"}
        self.assertIn('no está en el montaje', v.validar([x], 20)[0])

    def test_in_antes_que_out(self):
        self.assertIn("'in' tiene que ir antes que 'out'", v.validar([ef('grave', 5.0, 5.0)], 20)[0])
        self.assertTrue(v.validar([ef('reverb', 6.0, 5.0)], 20))

    def test_como_mucho_tres(self):
        f = v.validar([ef('eco', 1, 1.3), ef('eco', 3, 3.3), ef('eco', 5, 5.3), ef('eco', 7, 7.3)], 20)
        self.assertTrue(any('como mucho 3' in x for x in f))

    def test_sin_solaparse(self):
        f = v.validar([ef('telefono', 2.0, 4.0), ef('eco', 3.5, 3.9)], 20)
        self.assertTrue(any('se solapa' in x for x in f))
        self.assertEqual(v.validar([ef('telefono', 2.0, 4.0), ef('eco', 4.0, 4.4)], 20), [])   # pegados, no solapados

    def test_corte_entre_03_y_06(self):
        self.assertTrue(v.validar([ef('corte', 5.0, 5.2)], 20))
        self.assertTrue(v.validar([ef('corte', 5.0, 5.8)], 20))
        self.assertEqual(v.validar([ef('corte', 5.0, 5.3)], 20), [])

    def test_fuera_de_la_pieza_y_largo(self):
        self.assertTrue(v.validar([ef('telefono', 18.0, 21.0)], 20))
        self.assertTrue(v.validar([ef('eco', 1.0, 3.0)], 20))   # el eco va sobre una palabra


class Resolver(unittest.TestCase):
    PAL = {'semana': (10.78, 11.06), 'pero': (11.36, 11.88)}

    def cue(self, c):
        fin = c.endswith('>')
        w = c.rstrip('>')
        if w not in self.PAL:
            raise KeyError(f'cue {w!r}: sale 0 veces')
        return self.PAL[w][1 if fin else 0]

    def test_tramos(self):
        r = v.resolver([{'tipo': 'eco', 'in': 'semana', 'out': 'semana>'}, {'tipo': 'corte', 'in': 'pero', 'dur': 0.3}], self.cue)
        self.assertEqual((r[0]['in'], r[0]['out']), (10.78, 11.06))
        self.assertEqual((r[1]['in'], r[1]['out']), (11.06, 11.36))   # el hueco acaba donde empieza "pero"
        self.assertEqual(v.validar(r, 30), [])
        # con 0,5 s el corte se come el final de "semana", que lleva el eco: la puerta lo para
        r = v.resolver([{'tipo': 'eco', 'in': 'semana', 'out': 'semana>'}, {'tipo': 'corte', 'in': 'pero', 'dur': 0.5}], self.cue)
        self.assertTrue(any('se solapa' in x for x in v.validar(r, 30)))

    def test_corte_por_defecto_04(self):
        r = v.resolver([{'tipo': 'corte', 'in': 'pero'}], self.cue)
        self.assertAlmostEqual(r[0]['out'] - r[0]['in'], 0.4, places=3)

    def test_palabra_mala_no_rompe_y_la_para_la_puerta(self):
        r = v.resolver([{'tipo': 'telefono', 'in': 'zapato', 'out': 'pero>'}], self.cue)
        self.assertIn('error', r[0])
        self.assertTrue(v.validar(r, 30))


class ConVoz(unittest.TestCase):
    VOZ = [ef('eco', 1.0, 1.4), ef('grave', 1.6, 2.2), ef('corte', 2.3, 2.7)]

    def test_corte_para_la_musica_solo_si_hay_corte(self):
        con = v.grafo(3.0, True, -15, [-1, -1], None, 2.0, [], 10, self.VOZ, rubberband=True)
        self.assertIn("volume='1-(clip(min((t-2.300)/", con[0])
        sin = v.grafo(3.0, True, -15, [-1, -1], None, 2.0, [], 10, [ef('eco', 1.0, 1.4)], rubberband=True)
        self.assertEqual(sin[0], grafo_de_antes(3.0, True, -15, [-1, -1], None, 2.0, [], 10)[0])

    def test_grave_sin_rubberband(self):
        fc = ';'.join(v.grafo(3.0, True, -15, [-1, -1], None, 2.0, [], 10, self.VOZ, rubberband=False))
        self.assertIn('asetrate=48000*0.84', fc)
        self.assertNotIn('rubberband', fc)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'sin ffmpeg')
    def test_ffmpeg_acepta_el_grafo(self):
        voz = [ef('eco', 0.4, 0.7), ef('telefono', 0.8, 1.3), ef('grave', 1.4, 1.9), ef('corte', 2.0, 2.35), ef('reverb', 2.4, 2.7)]
        for rb in (False, v.tiene_rubberband()):
            fc = v.grafo(3.0, True, -15, [-1, -1], None, 2.0, [], 10, voz, rubberband=rb)
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, 'o.wav')
                r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
                                    '-f', 'lavfi', '-i', 'sine=f=220:r=48000:d=3', '-f', 'lavfi', '-i', 'sine=f=440:r=48000:d=3',
                                    '-filter_complex', ';'.join(fc), '-map', '[out]', '-t', '3', out], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr[-800:])
                self.assertGreater(os.path.getsize(out), 100000)


if __name__ == '__main__':
    unittest.main()
