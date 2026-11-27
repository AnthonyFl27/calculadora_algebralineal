/* Usa BASE, PLAYWRIGHT_PATH y CHROMIUM_PATH como prueba_web_movil.js. */
const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_PATH || "playwright-core");
const base = process.env.BASE || "http://127.0.0.1:8124";
const rango = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);

// Expectativas de la guía y del criterio de pivote parcial de la calculadora.
const recomendaciones = new Map([
  ...[1, 2, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19]
    .map(n => [n, ["pivoteo"]]),
  ...[3, 4, 6, 17, ...rango(50, 54), ...rango(60, 64)]
    .map(n => [n, ["gauss-jordan"]]),
  ...rango(20, 29).map(n => [n, ["determinante", "inversa"]]),
  [40, ["biseccion", "falsa-posicion"]], [41, ["secante"]], [42, ["newton-raphson"]],
  [43, ["biseccion", "falsa-posicion"]], [44, ["secante"]], [45, ["biseccion"]],
  [47, ["newton-raphson"]], [48, ["biseccion"]],
  ...[55, 57, 58].map(n => [n, ["matrices", "matrices"]]),
  ...[56, 59].map(n => [n, ["matrices", "matrices", "matrices"]]),
]);

const titulos = {
  pivoteo: "Pivoteo", "gauss-jordan": "Gauss-Jordan", determinante: "Determinante",
  inversa: "Vectores y matrices", matrices: "Vectores y matrices",
  biseccion: "Método de bisección", "falsa-posicion": "Método de Regula Falsi",
  secante: "Método de la secante", "newton-raphson": "Método de Newton-Raphson",
};

async function abrirFicha(page, numero) {
  await page.locator('.nav-btn[data-nombre="Ejercicios"]').click();
  await page.getByRole("button", { name: "Banco del Word · 64 ejercicios", exact: true }).click();
  const tarjeta = page.locator("article").filter({
    has: page.getByText("Ejercicio " + numero, { exact: true }),
  });
  await tarjeta.getByRole("button", { name: /Abrir ejercicio|Completar ecuación/ }).click();
}

async function comprobarApartado(page, accion, metodo) {
  const titulo = page.locator("#panel .titulo").and(page.getByText(titulos[metodo], { exact: true }));
  await titulo.waitFor();
  let ruta = metodo;
  let boton = "Calcular raíz";
  const esperados = { ...accion.datos };
  if (metodo === "pivoteo" || metodo === "gauss-jordan") {
    ruta = "sistema";
    boton = "Resolver";
    esperados.metodo = metodo;
  } else if (metodo === "determinante") {
    boton = "Calcular determinante";
    const ultimaCelda = page.locator(".tabla-genérica input").last();
    await ultimaCelda.waitFor();
  } else if (metodo === "inversa") {
    boton = "Calcular inversa";
    assert.equal(await page.locator(".tab-btn.active").innerText(), "Matriz inversa");
  } else if (metodo === "matrices") {
    boton = "Calcular";
    esperados.operacion = accion.operacion;
    assert.equal(await page.locator(".tab-btn.active").innerText(), "Matrices");
  }
  assert.equal(await page.getByText("Ver enunciado", { exact: true }).count(), 0);
  const respuesta = page.waitForResponse(r =>
    r.request().method() === "POST" && new URL(r.url()).pathname === "/api/" + ruta
  );
  await page.getByRole("button", { name: boton, exact: true }).click();
  const r = await respuesta;
  const solicitud = r.request().postDataJSON();
  for (const [clave, valor] of Object.entries(esperados)) {
    assert.deepEqual(solicitud[clave], valor, "Campo " + clave);
  }
  const resultado = await r.json();
  assert.equal(resultado.ok, true, JSON.stringify(resultado));
  if (boton === "Calcular raíz") assert.equal(resultado.resultado.convergio, true);
  await page.locator(".resultado-panel > *").first().waitFor();
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    page.setDefaultTimeout(5000);
    const errores = [];
    page.on("pageerror", error => errores.push(error.message));
    await page.goto(base);
    await page.getByRole("button", { name: "Mostrar menú" }).click();
    const respuesta = await page.request.get(base + "/api/banco-word");
    const { ejercicios } = await respuesta.json();
    assert.deepEqual(ejercicios.map(e => e.numero), rango(1, 64));
    let calculos = 0;
    let faltantes = 0;
    for (const ficha of ejercicios) {
      try {
        await abrirFicha(page, ficha.numero);
        const metodos = recomendaciones.get(ficha.numero);
        if (!metodos) {
          assert.equal(ficha.acciones.length, 0);
          await page.getByLabel(ficha.falta, { exact: true }).waitFor();
          faltantes++;
          continue;
        }
        const rutas = ficha.acciones.map(a => a.variante === "secante" ? "secante" : (a.categoria || a.metodo));
        assert.deepEqual(rutas, metodos);
        for (const [indice, accion] of ficha.acciones.entries()) {
          if (indice) {
            await page.locator(".guia-apartados").getByRole("button", { name: accion.etiqueta, exact: true }).click();
          }
          try {
            await comprobarApartado(page, accion, metodos[indice]);
          } catch (error) {
            throw new Error(accion.etiqueta + ": " + error.message, { cause: error });
          }
          calculos++;
        }
      } catch (error) {
        throw new Error("Ejercicio " + ficha.numero + ": " + error.message, { cause: error });
      }
    }
    assert.equal(faltantes, 12);
    assert.equal(calculos, 71);
    assert.deepEqual(errores, []);
    console.log("64 ejercicios revisados: 71 apartados calculados y 12 fichas con datos faltantes.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
