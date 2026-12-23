# python -m unittest discover tests   (desde la raíz del repo)
# El encargo de un reel ganador mide más de 1.500 letras y el puente lo cortaba a 300: a la Fábrica no le llegaba qué
# conservar (medido el 22-12 en los 6 pedidos "Otra versión de un reel TUYO" de _puente).
import json, os, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "puente"))
import puente as p  # noqa: E402


class Motivo(unittest.TestCase):
    def pedido(self, motivo):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(p, "SALIDA_FABRICA", d), \
                mock.patch.object(p, "bajar_avatar"), mock.patch.object(p, "lanzar", return_value="t"):
            p.lanzar_fabrica("pieza", "c-1", "h-1", {}, motivo)
            with open(os.path.join(d, "_puente", "c-1.json"), encoding="utf-8") as f:
                return json.load(f)["motivo"]

    def test_llega_entero(self):
        m = "Otra versión de un reel TUYO. " + "x" * 1800 + " FIN"
        self.assertEqual(self.pedido(m), m)

    def test_vacio_y_tope(self):
        self.assertIsNone(self.pedido("  "))
        self.assertEqual(len(self.pedido("x" * 9000)), 4000)


if __name__ == "__main__":
    unittest.main()
