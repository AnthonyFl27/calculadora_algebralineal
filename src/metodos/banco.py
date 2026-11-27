"""Banco de la guía y preparación de ecuaciones escritas desde Inicio."""
import json
from functools import lru_cache
from pathlib import Path
import re

from .continuidad import revisar_continuidad
from .evaluador import compilar
from .intervalos import buscar_intervalos
from .vectores_matrices import parsear_numero


@lru_cache(maxsize=1)
def banco_word():
    archivo = Path(__file__).with_name("banco_word.json")
    fichas = json.loads(archivo.read_text(encoding="utf-8"))
    for ficha in fichas:
        for accion in ficha["acciones"]:
            if accion["metodo"] == "sistema":
                metodo, nombre, motivo = recomendar_sistema(accion["datos"]["matriz"])
                accion.update(metodo=metodo, etiqueta=nombre)
                ficha["motivo"] = motivo
    return fichas


def recomendar_sistema(matriz):
    """Elige el formulario para una matriz aumentada del banco."""
    ecuaciones = len(matriz)
    variables = len(matriz[0]) - 1
    if ecuaciones != variables:
        return ("gauss-jordan", "Gauss-Jordan",
                f"Hay {ecuaciones} ecuaciones y {variables} incógnitas. La forma reducida "
                "permite identificar variables libres o una fila contradictoria.")

    columna = [parsear_numero(fila[0]) for fila in matriz]
    pivote = max(range(ecuaciones), key=lambda i: abs(columna[i]))
    if pivote != 0:
        return ("pivoteo", "Pivoteo parcial",
                f"En la primera columna, el coeficiente de la fila {pivote + 1} "
                f"({columna[pivote]}) tiene mayor valor absoluto que el de la primera "
                f"fila ({columna[0]}). Pivoteo intercambia esas filas antes de eliminar.")
    if columna[0]:
        motivo = ("El primer coeficiente ya tiene el mayor valor absoluto de su columna. "
                  "Puedes comenzar la reducción con esa fila.")
    else:
        motivo = ("La primera columna es cero. La reducción continúa en las columnas "
                  "siguientes para identificar pivotes y variables libres.")
    return "gauss-jordan", "Gauss-Jordan", motivo


def intervalo_practica(funcion, busqueda, positivo=False):
    """Selecciona un intervalo útil para iterar, incluso si se muestreó un cero."""
    f = compilar(funcion)
    raices = busqueda["raices_exactas"]
    candidatos = []
    if 2 in raices:
        candidatos.append((1, 7))
    for raiz in sorted(raices, key=abs)[:8]:
        for ancho in (1, busqueda["paso"]):
            candidatos.append((raiz - ancho, raiz + 2 * ancho))
    for a, b in candidatos:
        if a < busqueda["desde"] or b > busqueda["hasta"] or (positivo and a <= 0):
            continue
        fa, _ = f.evaluar_seguro(a)
        fb, _ = f.evaluar_seguro(b)
        fm, _ = f.evaluar_seguro((a + b) / 2)
        if None not in (fa, fb, fm) and fa and fb and fm and (fa > 0) != (fb > 0):
            if revisar_continuidad(f, a, b)["sin_senales"]:
                return {"a": str(a), "b": str(b)}
    for i in busqueda["intervalos"]:
        a, b = i["a"], i["b"]
        medio, _ = f.evaluar_seguro((a + b) / 2)
        if medio not in (None, 0) and (not positivo or a > 0):
            return {"a": str(a), "b": str(b)}
    return None


def preparar_ecuacion(texto, numero=None):
    if not isinstance(texto, str) or len(texto) > 250:
        raise ValueError("Escribe una ecuación en x de hasta 250 caracteres.")
    guia = next((ej for ej in banco_word() if ej["numero"] == numero and ej.get("falta")), None)
    texto = texto.strip().lower().replace("−", "-").replace("–", "-")
    texto = texto.replace("²", "^2").replace("³", "^3").replace("×", "*").replace("π", "pi")
    texto = re.sub(r"^f\s*\(\s*x\s*\)\s*=", "", texto)
    if guia and "=" not in texto:
        raise ValueError("Completa ambos miembros de la igualdad.")
    partes = texto.split("=")
    if len(partes) > 2 or any(not p.strip() for p in partes):
        raise ValueError("Escribe una sola igualdad completa en x.")
    funcion = partes[0].strip()
    if len(partes) == 2 and partes[1].strip() != "0":
        funcion = f"({funcion}) - ({partes[1].strip()})"
    positivo = numero in (31, 32, 33, 34, 36, 38, 39)
    # Buscar en la semirrecta pedida evita que otras raíces ocupen los primeros candidatos.
    if positivo:
        for limite in (10, 100, 1000):
            busqueda = buscar_intervalos(funcion, 0, limite)
            intervalo = intervalo_practica(funcion, busqueda, positivo=True)
            if intervalo:
                break
    else:
        busqueda = buscar_intervalos(funcion)
        intervalo = intervalo_practica(funcion, busqueda)
    if not intervalo:
        ceros = [x for x in busqueda["raices_exactas"] if not positivo or x > 0]
        if ceros:
            raise ValueError(f"La función vale cero en x = {ceros[0]:g}. No se encontró un intervalo con cambio de signo para practicar el método.")
        raise ValueError("No encontré un intervalo adecuado con cambio de signo. Revisa la ecuación o abre el método desde el menú para introducir tus valores.")
    falsa = numero == 46
    return {
        "metodo": "falsa-posicion" if falsa else "biseccion",
        "etiqueta": "Falsa posición" if falsa else "Bisección",
        "datos": {"funcion": funcion, **intervalo, "tolerancia": "0.000001", "max_iter": "100"},
    }
