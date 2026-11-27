"""Verifica los datos de la guía con las rutas que usan los formularios."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import server
from metodos.banco import banco_word, preparar_ecuacion


class BancoWordTests(unittest.TestCase):
    def test_numeracion_y_datos_omitidos_en_el_original(self):
        fichas = banco_word()
        self.assertEqual([f["numero"] for f in fichas], list(range(1, 65)))
        self.assertEqual([f["numero"] for f in fichas if not f["acciones"]],
                         [*range(30, 40), 46, 49])

    def test_apartados_en_los_metodos(self):
        for ficha in banco_word():
            for accion in ficha["acciones"]:
                with self.subTest(numero=ficha["numero"], apartado=accion["etiqueta"]):
                    metodo = accion["metodo"]
                    datos = dict(accion["datos"])
                    if metodo in ("gauss-jordan", "pivoteo"):
                        datos["metodo"] = metodo
                        metodo = "sistema"
                    elif metodo == "vectores-matrices":
                        metodo = accion["categoria"]
                        if metodo == "matrices":
                            datos["operacion"] = accion["operacion"]
                    elif accion.get("variante") == "secante":
                        metodo = "secante"
                    resultado = server.RUTAS["/api/" + metodo](datos)
                    json.dumps(resultado, allow_nan=False)
                    if metodo in ("biseccion", "falsa-posicion", "newton-raphson", "secante"):
                        self.assertTrue(resultado["resultado"]["convergio"])

    def test_recomendaciones_de_la_guia(self):
        fichas = {f["numero"]: f for f in banco_word()}
        for numero, metodo in [(1, "pivoteo"), (3, "gauss-jordan"), (8, "pivoteo"),
                               (12, "pivoteo"), (20, "determinante"), (40, "biseccion"),
                               (41, "newton-raphson"), (50, "gauss-jordan"),
                               (57, "vectores-matrices"), (64, "gauss-jordan")]:
            with self.subTest(numero=numero):
                self.assertEqual(fichas[numero]["acciones"][0]["metodo"], metodo)
        self.assertEqual(fichas[41]["acciones"][0]["variante"], "secante")
        self.assertIn("fila 4", fichas[8]["motivo"])

    def test_intervalo_de_practica(self):
        for funcion in ("x² − 4 = 0", "2x = 4"):
            d = preparar_ecuacion(funcion)["datos"]
            self.assertEqual((d["a"], d["b"]), ("1", "7"))
        with self.assertRaises(ValueError):
            preparar_ecuacion("(x-2)^2=0")
        with self.assertRaises(ValueError):
            preparar_ecuacion("1/(x-2)=0")
        with self.assertRaises(ValueError):
            preparar_ecuacion("sqrt(x)", 49)

    def test_fracciones_del_ejercicio_12(self):
        datos = banco_word()[11]["acciones"][0]["datos"]
        r = server.RUTAS["/api/sistema"]({**datos, "metodo": "gauss-jordan"})
        self.assertIn("-1/3", r["matriz_inicial"][0])
