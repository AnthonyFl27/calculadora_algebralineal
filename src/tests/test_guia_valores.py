"""Pruebas de la guía para elegir valores de entrada (spec 022)."""

import unittest

from metodos.guia_valores import previa_funcion, validar_valores


class PreviaFuncionTests(unittest.TestCase):

    def test_cerrados_sugieren_intervalo_redondo_con_cambio_de_signo(self):
        r = previa_funcion("x^3 - x - 2", "biseccion")
        (s,) = r["sugerencias"]
        self.assertEqual((s["a"], s["b"]), (1.0, 2.0))
        self.assertLess(s["fa"] * s["fb"], 0)
        self.assertEqual(r["derivada"], "3 * x^2 - 1")
        self.assertEqual(r["grafica"]["iteraciones"], [])
        self.assertIsNone(r["grafica"]["intervalo"])

    def test_abiertos_sugieren_x0_dentro_del_intervalo(self):
        r = previa_funcion("x^3 - x - 2", "newton_raphson")
        s = r["sugerencias"][0]
        self.assertEqual(s["x0"], 1.5)
        self.assertEqual(previa_funcion("x^3 - x - 2", "secante")["sugerencias"][0]["x1"], 2.0)

    def test_x0_evita_derivada_cero(self):
        # x^2 - 2 en [-2, -1] y [1, 2]: el punto medio no es el vértice (x = 0).
        for s in previa_funcion("x^2 - 2", "newton_raphson")["sugerencias"]:
            self.assertNotEqual(s["x0"], 0)

    def test_sin_raices_no_inventa_sugerencias(self):
        self.assertEqual(previa_funcion("x^2 + 1", "newton_raphson")["sugerencias"], [])

    def test_tipo_y_funcion_invalidos(self):
        with self.assertRaises(ValueError):
            previa_funcion("x^2 - 2", "otro")
        with self.assertRaises(ValueError):
            previa_funcion("5", "biseccion")


class ValidarValoresTests(unittest.TestCase):

    def niveles(self, r):
        return [m["nivel"] for m in r["mensajes"]]

    def test_cerrado_signos_opuestos(self):
        r = validar_valores("x^3 - x - 2", "biseccion", a="1", b="2")
        self.assertEqual(self.niveles(r), ["bien"])
        self.assertEqual(r["valores"], {"fa": -2.0, "fb": 4.0})

    def test_cerrado_mismo_signo_avisa(self):
        r = validar_valores("x^3 - x - 2", "falsa_posicion", a="0", b="1")
        self.assertEqual(self.niveles(r), ["aviso"])

    def test_cerrado_a_mayor_que_b_es_error(self):
        r = validar_valores("x^3 - x - 2", "biseccion", a="2", b="1")
        self.assertFalse(r["ok"])

    def test_cerrado_con_polo_avisa_continuidad(self):
        r = validar_valores("1/x", "biseccion", a="-1", b="1")
        self.assertIn("aviso", self.niveles(r))

    def test_newton_derivada_cero_es_error(self):
        r = validar_valores("x^2 - 2", "newton_raphson", x0="0")
        self.assertFalse(r["ok"])
        self.assertEqual(r["derivada"], "2 * x")

    def test_newton_derivada_manual(self):
        r = validar_valores("x^2 - 2", "newton_raphson", x0="1", derivada="2x")
        self.assertTrue(r["ok"])
        self.assertEqual(r["derivada_origen"], "manual")

    def test_secante(self):
        self.assertFalse(validar_valores("x^2 - 2", "secante", x0="1", x1="1")["ok"])
        self.assertFalse(validar_valores("x^2 - 2", "secante", x0="-1", x1="1")["ok"])  # f igual
        self.assertTrue(validar_valores("x^2 - 2", "secante", x0="1", x1="2")["ok"])

    def test_puntos_numericos(self):
        r = validar_valores("x^2 - 2", "secante", x0="pi/2", x1="2")
        self.assertAlmostEqual(r["puntos"]["x0"], 1.5707963, places=5)


if __name__ == "__main__":
    unittest.main()
