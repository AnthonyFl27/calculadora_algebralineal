Estado: implementado

# Spec 022 — Gráfica primero y guía para elegir los valores de entrada

Problema: en bisección, Regula Falsi, Newton-Raphson y secante no era claro qué poner en los extremos a y b, en x₀ y f′(x) (Newton) ni en x₀ y x₁ (secante); la secante traía 1 y 2 por defecto. El profesor pide **graficar f(x) primero y elegir los valores mirando la gráfica**.

## Qué hace

- Al escribir f(x) (800 ms después) aparece la **gráfica previa** de f(x), antes de calcular. La arma Python (`metodos/guia_valores.py`, `POST /api/previa-funcion`): ventana alrededor de las raíces halladas, curva en tramos y discontinuidades.
- **Un clic o toque** en la gráfica rellena los campos: cerrados, a y luego b (se reordenan si quedan al revés); Newton, x₀; secante, x₀ y luego x₁. Las rayas y la banda [a, b] se dibujan sobre la gráfica. Mover y zoom siguen funcionando (un clic sin arrastrar elige).
- **Valores sugeridos** (botones): intervalos con extremos enteros y cambio de signo para bisección y Regula Falsi (p. ej. [1, 2], no [1.5, 1.6]); x₀ en el punto medio, evitando f′ ≈ 0, para Newton; x₀ y x₁ para la secante. Si no hay raíz real visible se dice, sin inventar valores.
- **Sin valores por defecto engañosos**: los campos arrancan vacíos (con «Elígelo en la gráfica») y se rellenan con la sugerencia mientras el usuario no los haya tocado. Lo escrito, clicado o cargado desde un ejercicio nunca se sobrescribe.
- **Explicación en vivo** (`POST /api/validar-valores`): muestra f(a), f(b) (o f(x₀), f′(x₀), f(x₁)) y dice en palabras si sirve: signos opuestos, mismo signo, discontinuidad, f′(x₀) = 0 o casi, x₀ = x₁, f(x₀) = f(x₁).
- **Derivada**: se muestra f′(x) calculada sola (y queda como texto de ayuda del campo); si el usuario escribe la suya, se indica.
- Texto de guía por método: cerrado (necesita intervalo con cruce del eje x) frente a abierto (basta un valor cerca de la raíz).
- Al elegir un ejercicio de práctica se muestra su gráfica sin cambiar los datos cargados.

Es heurístico (muestreo): ayuda a elegir, no demuestra existencia de raíces ni continuidad. La web no calcula: solo dibuja y redondea el punto clicado según el zoom.
