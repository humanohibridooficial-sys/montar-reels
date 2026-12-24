# python -m unittest discover tests   (desde la raíz del repo)
# Spec 2026-12-21-trial-en-serie, fase 1: cada versión de prueba en SU carpeta de 2 TRIAL, con el nombre y el
# QUE-CAMBIA.txt que lee la carga de las 07:10 de Negocio (hh-kpi scripts/que-subir-hoy.mjs y lanzadera-cola.ts).
# Sin render y sin config.json: solo las funciones puras y una carpeta temporal.
import os, pathlib, re, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "motor"))
import destino as d  # noqa: E402  (no lee config.json al importar)

BASE = {"titulo": "Fundido en el minuto 60", "tema": "minuto 60"}
FICHA = {"titulo": "Fundido en el minuto 60",
         "trial": {"cambio": "rotulo nuevo", "detalle": "el gancho dice 'Entrena bien toda la semana'", "origenReel": "DhHtl6mK1hK"}}
# Lo mismo que lee hh-kpi (lib/contenido/lanzadera-cola.ts): la línea de la versión y la del reel original.
LINEA_HHKPI = re.compile(r"^\s*TRIAL\s+([A-Z])\s*[-–—:]\s*(.+?)\s*$", re.I)


class Partir(unittest.TestCase):
    def test_version_de_una_pieza(self):
        self.assertEqual(d.partir("min60a", lambda k: k == "min60"), ("min60", "a"))
        self.assertEqual(d.partir("min60f", lambda k: k == "min60"), ("min60", "f"))

    def test_reel_normal(self):
        self.assertEqual(d.partir("min60", lambda k: k == "min60"), ("min60", None))
        self.assertEqual(d.partir("47x", lambda k: True), ("47x", None))

    def test_una_palabra_que_acaba_en_letra_no_es_version(self):
        self.assertEqual(d.partir("vuelta", lambda k: False), ("vuelta", None))

    def test_g_no_es_letra_de_trial(self):
        self.assertEqual(d.partir("min60g", lambda k: True), ("min60g", None))


class Ficha(unittest.TestCase):
    def test_datos(self):
        t = d.trial_de(FICHA, BASE)
        self.assertEqual((t["cambio"], t["origen"], t["tema"]), ("rotulo nuevo", "DhHtl6mK1hK", "minuto 60"))

    def test_sin_cambio_no_se_entrega(self):
        with self.assertRaises(ValueError):
            d.trial_de({"titulo": "x"}, BASE)

    def test_origen_en_la_base_y_tema_del_titulo(self):
        t = d.trial_de({"trial": {"cambio": "sin musica"}}, {"titulo": "Fundido en el minuto 60", "origenReel": "DhHtl6mK1hK"})
        self.assertEqual((t["origen"], t["tema"]), ("DhHtl6mK1hK", "fundido en el minuto 60"))

    def test_origen_que_no_es_codigo(self):
        with self.assertRaises(ValueError):
            d.trial_de({"trial": {"cambio": "x", "origenReel": "https://instagram.com/reel/abc"}}, BASE)

    def test_caracteres_de_windows_fuera(self):
        t = d.trial_de({"trial": {"cambio": 'b/n: "al inicio"?'}}, BASE)
        self.assertEqual(t["cambio"], "b n al inicio")


class QueCambia(unittest.TestCase):
    def test_formato_que_lee_hhkpi(self):
        txt = d.que_cambia("a", d.trial_de(FICHA, BASE))
        lineas = txt.splitlines()
        self.assertEqual(lineas[0], "TRIAL A - rotulo nuevo: el gancho dice 'Entrena bien toda la semana'")
        self.assertEqual(lineas[1], "ORIGEN: DhHtl6mK1hK")
        m = LINEA_HHKPI.match(lineas[0])
        self.assertEqual((m.group(1), m.group(2)), ("A", "rotulo nuevo: el gancho dice 'Entrena bien toda la semana'"))
        self.assertIsNone(LINEA_HHKPI.match(lineas[1]), "la línea ORIGEN no se confunde con una versión")

    def test_sin_detalle_ni_origen(self):
        self.assertEqual(d.que_cambia("d", {"cambio": "sin musica", "detalle": "", "origen": "", "tema": "x"}), "TRIAL D - sin musica\n")


class Plan(unittest.TestCase):
    def test_carpeta_y_ficheros(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = pathlib.Path(tmp)
            base = raiz / "5 SUBIDOS" / "min60 - fundido-en-el-minuto-60"
            base.mkdir(parents=True)
            (base / "PORTADA - fundido-en-el-minuto-60.jpg").write_bytes(b"jpg")
            (base / "CAPTION - fundido-en-el-minuto-60.txt").write_text("Fundido en el 60.", encoding="utf-8")
            hallada = d.carpeta_base([raiz / "2 PARA SUBIR", raiz / "5 SUBIDOS"], "min60")
            self.assertEqual(hallada, base)
            carpeta, mp4, extra = d.plan_trial(raiz / "2 PARA SUBIR", "b", d.trial_de({"trial": {"cambio": "empieza con tu cara"}}, BASE), "2026-12-22", hallada)
            self.assertEqual(carpeta.relative_to(raiz).as_posix(), "2 PARA SUBIR/2 TRIAL/2026-12-22 - minuto 60 - TRIAL B - empieza con tu cara")
            self.assertEqual(mp4.name, "REEL - minuto 60 TRIAL B.mp4")
            self.assertTrue(re.match(r"^REEL\b", mp4.name, re.I), "la carga busca /^REEL\\b/ y .mp4")
            nombres = {p.name: v for p, v in extra.items()}
            self.assertEqual(nombres["PORTADA - minuto 60 TRIAL B.jpg"], base / "PORTADA - fundido-en-el-minuto-60.jpg")
            self.assertEqual(nombres["CAPTION - minuto 60 TRIAL B.txt"], base / "CAPTION - fundido-en-el-minuto-60.txt")
            self.assertEqual(nombres["QUE-CAMBIA.txt"], "TRIAL B - empieza con tu cara\n")

    def test_sin_base_se_avisa(self):
        _, _, extra = d.plan_trial("salida", "a", d.trial_de(FICHA, BASE), "2026-12-22", None)
        self.assertEqual(sorted(p.name for p, v in extra.items() if v is None), ["CAPTION - minuto 60 TRIAL A.txt", "PORTADA - minuto 60 TRIAL A.jpg"])

    def test_la_base_no_es_otra_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = pathlib.Path(tmp)
            (raiz / "2 TRIAL" / "min60 - trial viejo").mkdir(parents=True)
            self.assertIsNone(d.carpeta_base([raiz], "min60"))


if __name__ == "__main__":
    unittest.main()
