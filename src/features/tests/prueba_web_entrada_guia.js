/* Ejecutar con la misma configuración BASE, PLAYWRIGHT_PATH y CHROMIUM_PATH
 * que prueba_web_movil.js, con el servidor local en marcha. */
const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_PATH || "playwright-core");
const base = process.env.BASE || "http://127.0.0.1:8124";

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const page = await browser.newPage();
    const errores = [];
    page.on("pageerror", e => errores.push(e.message));
    const numero = page.getByLabel("Número de ejercicio", { exact: true });
    const funcion = page.getByPlaceholder("x^2 - 2", { exact: true });
    const atajo = page.getByRole("textbox", { name: "Rellenar por número de ejercicio" });
    const titulo = page.locator("#panel > div:not(.guia-apartados) > .titulo");
    async function abrirMetodo(nombre) {
      await page.goto(base);
      await page.locator(".inicio-tarjeta").filter({
        has: page.getByText(nombre, { exact: true }),
      }).click();
      await atajo.waitFor();
    }
    async function porNumero(n) {
      await page.goto(base);
      await numero.fill(String(n));
      await numero.press("Enter");
    }
    async function celdasVacias(selector, cantidad) {
      const celdas = page.locator(selector);
      await celdas.nth(cantidad - 1).waitFor();
      assert.deepEqual(await celdas.evaluateAll(inputs => inputs.map(i => i.value)), Array(cantidad).fill(""));
    }

    for (const width of [320, 375, 1280]) {
      await page.setViewportSize({ width, height: 800 });
      await page.goto(base);
      const escribir = page.getByLabel("Escribir ejercicio", { exact: true });
      const cuadro = page.locator(".guia-entrada-inicio");
      const metodos = page.locator(".inicio-cuadricula").first();
      const areaCuadro = await cuadro.boundingBox();
      const areaMetodos = await metodos.boundingBox();
      assert(areaCuadro.y >= areaMetodos.y + areaMetodos.height);
      assert(areaCuadro.width <= Math.min(areaMetodos.width, 480));
      assert.equal(await escribir.getAttribute("rows"), "1");
      assert((await escribir.boundingBox()).height >= 44);
      await page.locator(".inicio-tarjeta").filter({ hasText: "Vectores y matrices" }).click();
      await atajo.scrollIntoViewIfNeeded();
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert((await atajo.boundingBox()).height >= 44);
      assert.equal(await atajo.getAttribute("placeholder"), null);
      assert.equal(await atajo.getAttribute("title"), null);
      await atajo.fill("55");
      await page.waitForFunction(() => document.querySelector(".tab-contenido.activa .tabla-genérica input")?.value === "1");
      assert.equal(await atajo.inputValue(), "");
      assert.equal(await page.locator(".guia-apartados").count(), 0);
      assert.equal(await page.locator(".tabla-genérica:visible input").first().inputValue(), "1");
      await page.goto(base);
      await numero.scrollIntoViewIfNeeded();
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await numero.fill("4");
      await page.getByText("Añade la segunda cifra", { exact: false }).waitFor();
      await numero.press("End");
      await numero.press("1");
      await page.getByText("Método de la secante", { exact: true }).waitFor();
      await atajo.scrollIntoViewIfNeeded();
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert((await atajo.boundingBox()).height >= 44);
      assert.equal(await funcion.inputValue(), "");
      assert.equal(await page.getByRole("textbox", { name: /^Valor inicial x₀/ }).inputValue(), "");
      assert.equal(await page.getByRole("textbox", { name: /^Valor inicial x₁/ }).inputValue(), "");
    }
    await porNumero(8);
    await page.getByText("Pivoteo", { exact: true }).and(titulo).waitFor();
    await celdasVacias(".grid-matriz input", 20);
    await page.locator(".grid-matriz input").first().fill("3");
    assert.equal(await page.locator(".grid-matriz input").first().inputValue(), "3");

    const banco = await (await page.request.get(base + "/api/banco-word")).json();
    const ficha = banco.ejercicios.find(e => e.numero === 15);
    for (const [origen, numero, destino] of [
      ["Gauss-Jordan", 3, "Gauss-Jordan"],
      ["Pivoteo", 15, "Pivoteo"],
      ["Conversión de bases", 15, "Pivoteo"],
      ["Determinante", 20, "Determinante"],
      ["Bisección", 40, "Método de bisección"],
      ["Regula Falsi", 40, "Método de Regula Falsi"],
      ["Newton-Raphson", 41, "Método de la secante"],
    ]) {
      await abrirMetodo(origen);
      const panelAnterior = await titulo.elementHandle();
      await atajo.fill(String(numero));
      if (numero < 10) await atajo.press("Enter");
      await page.waitForFunction(nodo => !nodo.isConnected, panelAnterior);
      await panelAnterior.dispose();
      await titulo.and(page.getByText(destino, { exact: true })).waitFor();
      await atajo.waitFor();
      const ejercicio = banco.ejercicios.find(e => e.numero === numero);
      const datos = ejercicio.acciones[0].datos;
      if (datos.funcion) {
        assert.equal(await funcion.inputValue(), datos.funcion);
      } else {
        const celdas = page.locator(".grid-matriz input, .tabla-genérica:visible input");
        await celdas.last().waitFor();
        assert.deepEqual(await celdas.evaluateAll(inputs => inputs.map(i => i.value)), datos.matriz.flat());
      }
      assert.equal(await page.getByText("Ver enunciado", { exact: true }).count(), 0);
    }

    await page.goto(base);
    await page.getByLabel("Escribir ejercicio", { exact: true }).fill(
      ficha.lineas.join("\n")
    );
    await page.getByText("Pivoteo", { exact: true }).and(titulo).waitFor();
    assert.equal(await page.getByText("Ver enunciado", { exact: true }).count(), 0);
    assert.equal(await page.getByText(ficha.motivo, { exact: true }).count(), 0);
    assert.equal(await page.getByText("Ejercicio 15 · Pivoteo parcial", { exact: true }).count(), 0);
    assert.deepEqual(await page.locator(".grid-matriz input").evaluateAll(inputs => inputs.map(i => i.value)),
      ficha.acciones[0].datos.matriz.flat());

    await porNumero(40);
    assert.equal(await funcion.inputValue(), "");
    await funcion.fill("x^2 - 4");
    await page.waitForFunction(() => [...document.querySelectorAll("label")]
      .some(l => l.textContent.includes("Extremo b") && Number(l.querySelector("input")?.value) === 7));
    assert.equal(Number(await page.getByLabel("Extremo a").inputValue()), 1);
    await page.getByRole("button", { name: "Calcular raíz" }).click();
    await page.waitForFunction(() => document.querySelector(".resultado-panel")?.textContent.trim().length > 20);

    await porNumero(20);
    await celdasVacias(".tabla-genérica:visible input", 16);
    await page.locator(".guia-apartados").getByRole("button", { name: "Inversa" }).click();
    await celdasVacias(".tabla-genérica:visible input", 16);
    await porNumero(57);
    await page.locator(".guia-apartados").getByRole("button", { name: "A-3B" }).click();
    await celdasVacias(".tabla-genérica:visible input", 16);
    const datosMatriz = page.locator(".tabla-genérica:visible input");
    await datosMatriz.first().fill("99");
    await atajo.fill("65");
    await atajo.press("Enter");
    await page.getByText("El banco contiene los ejercicios del 1 al 64.").waitFor();
    assert.equal(await datosMatriz.first().inputValue(), "99");
    await atajo.fill("57");
    await page.waitForFunction(() => document.querySelector(".tab-contenido.activa .tabla-genérica input")?.value === "1");
    assert.equal(await datosMatriz.nth(8).inputValue(), "-6");
    assert.equal(await page.locator(".resultado-panel").innerText(), "");
    await datosMatriz.first().fill("2");
    const respuesta = page.waitForResponse(r => r.url().endsWith("/api/matrices"));
    await page.getByRole("button", { name: "Calcular", exact: true }).click();
    const calculo = await (await respuesta).json();
    assert.deepEqual(calculo.resultado, [["8", "-9", "-5", "-3"], ["4", "-16", "11", "-12"]]);

    for (const [n, titulo] of [[46, "Método de Regula Falsi"], [49, "Método de bisección"]]) {
      await porNumero(n);
      await page.getByText(titulo, { exact: true }).waitFor();
      assert.equal(await funcion.inputValue(), "");
    }
    await porNumero(30);
    await page.getByText("Falta la ecuación", { exact: false }).waitFor();
    await page.locator("#entrada-guia").fill("x-2=0");
    await page.getByText("Método de bisección", { exact: true }).waitFor();
    await porNumero(65);
    await page.getByText("El banco contiene los ejercicios del 1 al 64.").waitFor();

    await page.goto(base);
    await page.locator("#entrada-guia").fill("Ejercicio 41");
    await page.getByText("Método de la secante", { exact: true }).waitFor();
    assert.equal(await funcion.inputValue(), "");
    await page.goto(base);
    await page.getByLabel("Escribir ejercicio", { exact: true }).fill("e^(-x) + cos(x) = 0.5");
    await page.getByText("Método de la secante", { exact: true }).waitFor();
    assert.notEqual(await funcion.inputValue(), "");
    assert.equal(await page.getByRole("textbox", { name: /^Valor inicial x₀/ }).inputValue(), "1");
    assert.deepEqual(errores, []);
    console.log("OK: entrada manual por número y carga por enunciado en Inicio.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
