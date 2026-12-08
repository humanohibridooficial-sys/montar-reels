# python -m unittest discover tests   (desde la raíz del repo)
# La elección de Luismi llega a la Fábrica (spec hh-kpi 2026-11-27-contenido-crear-publicar-analizar, F2): la orden la
# nombra y manda, y una pieza que esperó en la cola ya no pierde su motivo.
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "puente"))
import puente as p  # noqa: E402  (sin efectos al importar: el servidor arranca solo con __main__)


class Orden(unittest.TestCase):
    def setUp(self):
        self.o = p.orden_fabrica("pieza", "c-1", "C:/x/_puente/c-1.json")

    def test_la_eleccion_manda(self):
        self.assertIn("Si la pieza trae 'eleccion', MANDA y no eliges otra", self.o)
        self.assertIn("en 'avatar' del relleno va ese mismo punto", self.o)
        self.assertIn("eleccion.angulo", self.o)
        self.assertIn("eleccion.momento", self.o)

    def test_al_padre(self):
        self.assertIn("Se le habla siempre al padre", self.o)

    def test_el_motivo_tambien_en_pieza_nueva(self):
        self.assertIn("Si el pedido trae 'motivo', es la indicación de Luismi", self.o)

    def test_control_lo_de_siempre_sigue(self):
        self.assertIn("Sigue la sección 8 de KAIZEN.md", self.o)
        self.assertIn("Nada de instagram.com", self.o)


class Cola(unittest.TestCase):
    def test_pieza_en_cola_lleva_su_motivo(self):
        fuente = open(p.__file__, encoding="utf-8").read()
        self.assertIn('lanzar_fabrica("pieza", corrida, hueco, s.get("pieza"), s.get("motivo"))', fuente)
        self.assertNotIn('lanzar_fabrica("pieza", corrida, hueco, s.get("pieza"), None)', fuente)


if __name__ == "__main__":
    unittest.main()
