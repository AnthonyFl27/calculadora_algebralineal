"""
Guía para elegir los valores de entrada de los métodos de raíces (spec 022).

El flujo que pide el profesor es: **primero graficar f(x) y, viendo la gráfica,
elegir los valores**. Este módulo pone la lógica de ese paso:

- `previa_funcion(funcion, tipo)`: antes de calcular nada, arma la gráfica de
  f(x) en una ventana útil (alrededor de donde parece haber raíces) y sugiere
  valores iniciales según el tipo de método:
    * cerrados (bisección, Regula Falsi): un intervalo [a, b] con cambio de signo;
    * Newton-Raphson: un x₀ cerca de la raíz, donde f′ no sea ~0;
    * secante: dos valores x₀ y x₁ cerca de la raíz.
  También devuelve la derivada f′(x) simbólica (Newton-Raphson).
- `validar_valores(...)`: revisa lo que el usuario escribió o marcó en la
  gráfica y lo explica en palabras (¿cambia de signo?, ¿f′(x₀) ≈ 0?, ...).

Todo es heurístico (muestreo): ayuda a elegir, no demuestra nada.
Solo usa la librería estándar.
"""

from .continuidad import revisar_continuidad
from .derivada import derivada_de
from .evaluador import compilar, evaluar_numero
from .grafica import datos_grafica
from .intervalos import buscar_intervalos

TIPOS = ("biseccion", "falsa_posicion", "newton_raphson", "secante")
CERRADOS = ("biseccion", "falsa_posicion")

_DERIVADA_MINIMA = 1e-12      # igual que newton_raphson.DERIVADA_MINIMA
_DERIVADA_PEQUENA = 1e-3      # por debajo de esto la tangente casi es horizontal
_VENTANA_POR_DEFECTO = (-10.0, 10.0)
_MAX_SUGERENCIAS = 6


def _funcion(funcion):
    f = compilar(funcion)
    if not f.usa_x:
        raise ValueError("La función debe depender de x (por ejemplo x^2 - 2).")
    return f


def _tipo(tipo):
    if tipo not in TIPOS:
        raise ValueError("Método no reconocido.")
    return tipo


def _ventana(puntos):
    """[x_min, x_max] que muestra los puntos de interés con holgura."""

    if not puntos:
        return _VENTANA_POR_DEFECTO
    lo, hi = min(puntos), max(puntos)
    margen = max(2.0, 0.5 * (hi - lo))
    return lo - margen, hi + margen


def _derivada_en(df, x):
    valor, _ = df.evaluar_seguro(x)
    return valor


def _ampliar(f, intervalos):
    """Intervalos con extremos "redondos" (enteros): [1.5, 1.6] → [1, 2]. Se
    conserva el cambio de signo y que no entre otro intervalo (otra raíz)."""

    import math
    resultado = []
    for k, i in enumerate(intervalos):
        a, b = math.floor(i["a"]), math.ceil(i["b"])
        fa, _ = f.evaluar_seguro(a)
        fb, _ = f.evaluar_seguro(b)
        otros = [o for m, o in enumerate(intervalos) if m != k]
        libre = not any(a <= o["a"] and o["b"] <= b for o in otros)
        if (fa is not None and fb is not None and fa != 0 and fb != 0
                and (fa > 0) != (fb > 0) and libre
                and revisar_continuidad(f, a, b)["sin_senales"]):
            resultado.append({**i, "a": float(a), "b": float(b), "fa": fa, "fb": fb})
        else:
            resultado.append(i)
    return resultado


def _sugerir_abiertos(df, intervalos, raices):
    """Candidatos para x₀ (Newton) y para el par x₀, x₁ (secante)."""

    lista = []
    for i in intervalos:
        x0 = (i["a"] + i["b"]) / 2
        d = _derivada_en(df, x0)
        if d is None or abs(d) < _DERIVADA_PEQUENA:     # tangente casi horizontal
            for extremo in (i["a"], i["b"]):
                d2 = _derivada_en(df, extremo)
                if d2 is not None and abs(d2) >= _DERIVADA_PEQUENA:
                    x0 = extremo
                    break
        lista.append({"x0": x0, "x1": i["b"], "a": i["a"], "b": i["b"],
                      "origen": "cambio_de_signo"})
    for r in raices:
        lista.append({"x0": r + 0.1, "x1": r + 0.2, "a": r, "b": r,
                      "origen": "raiz_exacta", "raiz": r})
    return lista[:_MAX_SUGERENCIAS]


def previa_funcion(funcion, tipo):
    """Gráfica previa de f(x) y valores sugeridos para el método `tipo`."""

    tipo = _tipo(tipo)
    f = _funcion(funcion)
    df = derivada_de(f)

    busqueda = buscar_intervalos(funcion)
    intervalos = _ampliar(f, busqueda["intervalos"])
    raices = busqueda["raices_exactas"]

    puntos = [x for i in intervalos[:_MAX_SUGERENCIAS] for x in (i["a"], i["b"])]
    puntos += raices[:_MAX_SUGERENCIAS]
    x_min, x_max = _ventana(puntos)
    continuidad = revisar_continuidad(f, x_min, x_max)
    grafica = datos_grafica(f, x_min, x_max, continuidad)
    grafica["intervalo"] = None             # aquí el intervalo lo marca el usuario

    if tipo in CERRADOS:
        sugerencias = [{"a": i["a"], "b": i["b"], "fa": i["fa"], "fb": i["fb"],
                        "origen": "cambio_de_signo"} for i in intervalos]
    else:
        sugerencias = _sugerir_abiertos(df, intervalos, raices)

    return {
        "grafica": grafica,
        "sugerencias": sugerencias,
        "derivada": df.texto,
        "raices_exactas": raices,
        "descartados": busqueda["descartados"],
        "agotado": busqueda["agotado"],
        "rango_busqueda": [busqueda["desde"], busqueda["hasta"]],
    }


def _mensaje(nivel, texto):
    return {"nivel": nivel, "texto": texto}


def _valor(f, x, nombre):
    """f(x) o un motivo (en español) por el que no se puede evaluar."""

    v, motivo = f.evaluar_seguro(x)
    if v is None:
        return None, _mensaje("error", f"No se puede evaluar {nombre}: {motivo}.")
    return v, None


def _validar_cerrado(f, a, b):
    mensajes = []
    if a >= b:
        return None, None, [_mensaje("error", "El extremo a debe ser menor que b.")]
    fa, error_a = _valor(f, a, "f(a)")
    fb, error_b = _valor(f, b, "f(b)")
    mensajes += [m for m in (error_a, error_b) if m]
    if fa is None or fb is None:
        return fa, fb, mensajes

    if fa == 0 or fb == 0:
        mensajes.append(_mensaje(
            "aviso", "Un extremo ya es una raíz (f = 0 ahí). Mejor elige un "
            "intervalo donde la curva cruce el eje x entre a y b."))
    elif (fa > 0) == (fb > 0):
        mensajes.append(_mensaje(
            "aviso", "f(a) y f(b) tienen el mismo signo: la curva no cruza el "
            "eje x entre a y b (o lo cruza un número par de veces). Busca en la "
            "gráfica un tramo donde pase de arriba a abajo del eje x, o usa una "
            "sugerencia."))
    else:
        mensajes.append(_mensaje(
            "bien", "f(a) y f(b) tienen signos opuestos: hay al menos una raíz entre a y b "
            "si f es continua."))
        revision = revisar_continuidad(f, a, b)
        if not revision["sin_senales"]:
            mensajes.append(_mensaje(
                "aviso", "Ojo con la continuidad: " + revision["sospechas"][0]["mensaje"]))
    return fa, fb, mensajes


def _validar_newton(f, df, x0):
    mensajes = []
    fx, error = _valor(f, x0, "f(x₀)")
    if error:
        return fx, None, [error]
    d, error_d = _valor(df, x0, "f′(x₀)")
    if error_d:
        return fx, None, [error_d]

    if fx == 0:
        mensajes.append(_mensaje("bien", "x₀ ya es una raíz: f(x₀) = 0."))
    if abs(d) < _DERIVADA_MINIMA:
        mensajes.append(_mensaje(
            "error", "f′(x₀) es cero: la recta tangente es horizontal y no corta el "
            "eje x. Mueve x₀ a un punto donde la curva no esté plana (ni en un máximo "
            "o mínimo)."))
    elif abs(d) < _DERIVADA_PEQUENA:
        mensajes.append(_mensaje(
            "aviso", "f′(x₀) es casi cero: la tangente es casi horizontal y el "
            "primer paso saltaría muy lejos. Prueba un x₀ más cerca de la raíz."))
    elif fx != 0:
        mensajes.append(_mensaje(
            "bien", "f′(x₀) no es cero: se puede trazar la tangente. Mientras más "
            "cerca de la raíz esté x₀, más rápido converge."))
    return fx, d, mensajes


def _validar_secante(f, x0, x1):
    if x0 == x1:
        return None, None, [_mensaje("error", "x₀ y x₁ deben ser distintos.")]
    f0, error0 = _valor(f, x0, "f(x₀)")
    f1, error1 = _valor(f, x1, "f(x₁)")
    mensajes = [m for m in (error0, error1) if m]
    if f0 is None or f1 is None:
        return f0, f1, mensajes
    if f0 == f1:
        mensajes.append(_mensaje(
            "error", "f(x₀) = f(x₁): la recta secante es horizontal y no corta el "
            "eje x. Elige dos puntos con distinta altura."))
    elif (f0 > 0) != (f1 > 0):
        mensajes.append(_mensaje(
            "bien", "x₀ y x₁ están a lados distintos del eje x: la raíz queda entre "
            "ambos. No es obligatorio, pero ayuda a converger."))
    else:
        mensajes.append(_mensaje(
            "bien", "Se puede trazar la secante. No hace falta cambio de signo; "
            "solo procura que x₀ y x₁ estén cerca de la raíz."))
    return f0, f1, mensajes


def validar_valores(funcion, tipo, a=None, b=None, x0=None, x1=None, derivada=""):
    """Revisa los valores elegidos para el método `tipo` y devuelve mensajes
    (`bien` / `aviso` / `error`) más los valores de f en los puntos pedidos."""

    tipo = _tipo(tipo)
    f = _funcion(funcion)
    resultado = {"tipo": tipo, "valores": {}, "mensajes": []}

    if tipo in CERRADOS:
        a = evaluar_numero(a, "El extremo a")
        b = evaluar_numero(b, "El extremo b")
        fa, fb, mensajes = _validar_cerrado(f, a, b)
        resultado["valores"] = {"fa": fa, "fb": fb}
        resultado["puntos"] = {"a": a, "b": b}
    elif tipo == "newton_raphson":
        x0 = evaluar_numero(x0, "El valor inicial x₀")
        texto = str(derivada if derivada is not None else "").strip()
        df = compilar(texto) if texto else derivada_de(f)
        fx, d, mensajes = _validar_newton(f, df, x0)
        resultado["valores"] = {"fx0": fx, "dfx0": d}
        resultado["puntos"] = {"x0": x0}
        resultado["derivada"] = df.texto
        resultado["derivada_origen"] = "manual" if texto else "automatica"
    else:
        x0 = evaluar_numero(x0, "El valor inicial x₀")
        x1 = evaluar_numero(x1, "El valor inicial x₁")
        f0, f1, mensajes = _validar_secante(f, x0, x1)
        resultado["valores"] = {"fx0": f0, "fx1": f1}
        resultado["puntos"] = {"x0": x0, "x1": x1}

    resultado["mensajes"] = mensajes
    resultado["ok"] = not any(m["nivel"] == "error" for m in mensajes)
    return resultado
