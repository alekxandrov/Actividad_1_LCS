#!/usr/bin/env python3
"""
Actividad 1 - Diseño, análisis y comparación de algoritmos LCS.

Ejecución (único comando):  python main.py
Solo utiliza la biblioteca estándar de Python (>= 3.10).

Genera:
  - resultados.csv          mediciones de todos los experimentos
  - graficas/*.svg          gráficas de tiempo y memoria (SVG escrito a mano)
"""
from __future__ import annotations

import csv
import math
import random
import statistics
import sys
import time
import tracemalloc
from itertools import combinations
from math import comb
from pathlib import Path

# La versión A (recursiva directa) necesita una pila de profundidad ~ m + n.
sys.setrecursionlimit(20000)

SEMILLA = 2024
ALFABETO = "ACGT"
# Exp. 1: tamaños pequeños, para observar el crecimiento exponencial de A.
TAMANOS_EXPONENCIAL = (4, 6, 8, 10, 12)
# Exp. 2 y 3: tamaños grandes (la mayor longitud es >= 1000).
TAMANOS_GRANDES = (1000, 1200, 1400, 1600, 1800)
SALIDA_CSV = Path("resultados.csv")
DIR_GRAFICAS = Path("graficas")


# --------------------------------------------------------------------------
# Versión A - Recursiva directa (sin memorización)
# --------------------------------------------------------------------------
def lcs_recursiva(a: str, b: str, llamadas: list[int] | None = None) -> str:
    """LCS mediante la recurrencia directa, sin tabla ni memorización.

    Si se pasa `llamadas` (lista de un elemento), se acumula en ella el número
    de invocaciones de la función recursiva.
    """
    def resolver(i: int, j: int) -> str:
        if llamadas is not None:
            llamadas[0] += 1
        if i == len(a) or j == len(b):
            return ""
        if a[i] == b[j]:
            return a[i] + resolver(i + 1, j + 1)
        candidata_1 = resolver(i + 1, j)
        candidata_2 = resolver(i, j + 1)
        return candidata_1 if len(candidata_1) >= len(candidata_2) else candidata_2

    return resolver(0, 0)


# --------------------------------------------------------------------------
# Versión B - Divide y conquista (Hirschberg)
# --------------------------------------------------------------------------
def _longitudes_prefijo(a: str, b: str) -> list[int]:
    """Devuelve L[k] = |LCS(a, b[:k])| para todo k, usando una sola fila."""
    anterior = [0] * (len(b) + 1)
    for caracter_a in a:
        actual = [0] * (len(b) + 1)
        for j, caracter_b in enumerate(b, 1):
            if caracter_a == caracter_b:
                actual[j] = anterior[j - 1] + 1
            else:
                actual[j] = max(anterior[j], actual[j - 1])
        anterior = actual
    return anterior


def lcs_hirschberg(a: str, b: str) -> str:
    """Reconstruye una LCS con divide y conquista (Hirschberg)."""
    # b es la cadena más corta: las filas auxiliares miden O(min(m, n)).
    if len(b) > len(a):
        a, b = b, a

    def resolver(x: str, y: str) -> str:
        if not x or not y:
            return ""
        if len(x) == 1:
            return x if x in y else ""

        mitad = len(x) // 2
        izquierda = _longitudes_prefijo(x[:mitad], y)
        derecha = _longitudes_prefijo(x[mitad:][::-1], y[::-1])

        # Punto de corte de y que maximiza la suma de las dos mitades:
        # derecha[len(y) - k] es la LCS de x[mitad:] con y[k:].
        sumas = [i + d for i, d in zip(izquierda, reversed(derecha))]
        corte = sumas.index(max(sumas))
        # Se liberan las filas antes de recursar: así el espacio auxiliar
        # vivo es O(min(m, n)) y no O(min(m, n) * profundidad).
        del izquierda, derecha, sumas
        return resolver(x[:mitad], y[:corte]) + resolver(x[mitad:], y[corte:])

    return resolver(a, b)


# --------------------------------------------------------------------------
# Versión C - Programación dinámica tabular
# --------------------------------------------------------------------------
def lcs_dinamica(a: str, b: str) -> str:
    """LCS tabular: matriz de longitudes y reconstrucción desde la última celda."""
    m, n = len(a), len(b)
    tabla = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                tabla[i][j] = tabla[i - 1][j - 1] + 1
            else:
                tabla[i][j] = max(tabla[i - 1][j], tabla[i][j - 1])

    resultado = []
    i, j = m, n
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            resultado.append(a[i - 1])
            i -= 1
            j -= 1
        elif tabla[i - 1][j] >= tabla[i][j - 1]:
            i -= 1
        else:
            j -= 1
    return "".join(reversed(resultado))


ALGORITMOS = (
    ("A_recursiva_directa", lcs_recursiva),
    ("B_hirschberg", lcs_hirschberg),
    ("C_dinamica_tabular", lcs_dinamica),
)


# --------------------------------------------------------------------------
# Generación de entradas
# --------------------------------------------------------------------------
def cadena_aleatoria(n: int, rng: random.Random) -> str:
    return "".join(rng.choice(ALFABETO) for _ in range(n))


def pareja_aleatoria(n: int, rng: random.Random) -> tuple[str, str]:
    """Dos cadenas independientes de longitud n sobre el alfabeto ACGT."""
    return cadena_aleatoria(n, rng), cadena_aleatoria(n, rng)


def pareja_peor_caso(n: int) -> tuple[str, str]:
    """Cadenas sin ningún símbolo común: ninguna comparación acierta.

    Es el peor caso de A: el árbol de recursión es completo y el número de
    llamadas es exactamente 2*C(2n, n) - 1 (ver memoria, sec. 2.1).
    """
    return "A" * n, "C" * n


def pareja_favorable(n: int) -> tuple[str, str]:
    """Prefijo común de n-1 símbolos y último símbolo distinto.

    Es el único tipo de entrada de tamaño >= 1000 con el que la versión A
    termina: la recursión sigue una rama casi lineal (ver memoria, sec. 5).
    """
    patron = "ACGT"
    a = (patron * ((n + len(patron) - 1) // len(patron)))[:n]
    ultimo_distinto = {"A": "C", "C": "G", "G": "T", "T": "A"}[a[-1]]
    return a, a[:-1] + ultimo_distinto


# --------------------------------------------------------------------------
# Verificación de corrección
# --------------------------------------------------------------------------
def es_subsecuencia(s: str, t: str) -> bool:
    it = iter(t)
    return all(c in it for c in s)


def longitud_referencia(a: str, b: str) -> int:
    """Longitud óptima calculada con un código independiente de A, B y C."""
    return _longitudes_prefijo(a, b)[-1]


def verificar(a: str, b: str, resultado: str, nombre: str) -> None:
    """Comprueba que `resultado` es subsecuencia común de a y b y es óptima."""
    if not (es_subsecuencia(resultado, a) and es_subsecuencia(resultado, b)):
        raise AssertionError(f"{nombre}: no es subsecuencia común (n={len(a)})")
    if len(resultado) != longitud_referencia(a, b):
        raise AssertionError(f"{nombre}: longitud no óptima (n={len(a)})")


def _lcs_fuerza_bruta(a: str, b: str) -> int:
    """Referencia trivial: prueba todas las subsecuencias de a (a muy corta)."""
    mejor = 0
    for k in range(len(a) + 1):
        for indices in combinations(range(len(a)), k):
            if es_subsecuencia("".join(a[i] for i in indices), b):
                mejor = max(mejor, k)
    return mejor


def autocomprobacion() -> int:
    """Pruebas unitarias: casos límite + 200 parejas aleatorias pequeñas."""
    rng = random.Random(SEMILLA)
    casos = [("", ""), ("", "ABC"), ("ABC", ""), ("ABC", "ABC"),
             ("AAAA", "CCCC"), ("A", "A"), ("ABCBDAB", "BDCABA")]
    for _ in range(200):
        casos.append(("".join(rng.choice("ACG") for _ in range(rng.randint(0, 9))),
                      "".join(rng.choice("ACG") for _ in range(rng.randint(0, 9)))))
    for a, b in casos:
        optimo = _lcs_fuerza_bruta(a, b)
        assert longitud_referencia(a, b) == optimo, (a, b)
        for nombre, funcion in ALGORITMOS:
            r = funcion(a, b)
            assert es_subsecuencia(r, a) and es_subsecuencia(r, b), (nombre, a, b)
            assert len(r) == optimo, (nombre, a, b, r)
    return len(casos)


# --------------------------------------------------------------------------
# Medición (tiempo y memoria en ejecuciones separadas)
# --------------------------------------------------------------------------
def medir_tiempo(funcion, a: str, b: str, muestras: int = 5,
                 minimo: float = 0.05) -> float:
    """Tiempo de CPU (s) por llamada: mínimo de `muestras` muestras.

    El mínimo es la estimación menos afectada por otros procesos del sistema.

    Si una llamada dura menos de `minimo` s se repite k veces dentro de la
    misma muestra, para no depender de la resolución del reloj.
    """
    k = 1
    while True:
        inicio = time.process_time()
        for _ in range(k):
            funcion(a, b)
        if time.process_time() - inicio >= minimo or k >= 1 << 16:
            break
        k *= 2
    tiempos = []
    for _ in range(muestras):
        inicio = time.process_time()
        for _ in range(k):
            funcion(a, b)
        tiempos.append((time.process_time() - inicio) / k)
    return min(tiempos)


def medir_memoria(funcion, a: str, b: str) -> float:
    """Pico de memoria asignada por Python (tracemalloc), en MiB.

    Se mide aparte del tiempo: tracemalloc ralentiza mucho el código que
    asigna memoria con frecuencia y falsearía la comparación de tiempos.
    """
    tracemalloc.start()
    funcion(a, b)
    _, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return pico / (1024 * 1024)


def exponente_empirico(puntos: list[tuple[int, float]]) -> float:
    """Pendiente de la regresión log t = p log n + c (t ~ n^p)."""
    xs = [math.log(n) for n, _ in puntos]
    ys = [math.log(t) for _, t in puntos]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    return (sum((x - mx) * (y - my) for x, y in zip(xs, ys))
            / sum((x - mx) ** 2 for x in xs))


def base_exponencial(puntos: list[tuple[int, float]]) -> float:
    """Factor medio por unidad de n en t ~ c * r^n (regresión log t vs n)."""
    xs = [n for n, _ in puntos]
    ys = [math.log(t) for _, t in puntos]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    pendiente = (sum((x - mx) * (y - my) for x, y in zip(xs, ys))
                 / sum((x - mx) ** 2 for x in xs))
    return math.exp(pendiente)


# --------------------------------------------------------------------------
# Gráficas SVG (sin bibliotecas externas)
# --------------------------------------------------------------------------
COLORES = ("#0072B2", "#D55E00", "#009E73")
MARCAS = ("circle", "square", "triangle")
ESTILOS = {"A recursiva": 0, "B Hirschberg": 1, "C dinámica": 2}


def _marca(forma: str, x: float, y: float, color: str) -> str:
    if forma == "circle":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{color}"/>'
    if forma == "square":
        return f'<rect x="{x-4:.1f}" y="{y-4:.1f}" width="8" height="8" fill="{color}"/>'
    return (f'<polygon points="{x:.1f},{y-5:.1f} {x-5:.1f},{y+4:.1f} '
            f'{x+5:.1f},{y+4:.1f}" fill="{color}"/>')


def grafica_svg(ruta: Path, titulo: str, etiqueta_x: str, etiqueta_y: str,
                series: dict[str, list[tuple[float, float]]],
                log_y: bool = False) -> None:
    """Escribe una gráfica de líneas con marcas en `ruta`."""
    ancho, alto = 720, 420
    izq, der, arr, aba = 84, 24, 52, 62
    xs = sorted({x for pts in series.values() for x, _ in pts})
    ys = [y for pts in series.values() for _, y in pts]
    x0, x1 = xs[0], xs[-1]

    if log_y:
        e0 = math.floor(math.log10(min(ys)))
        e1 = math.ceil(math.log10(max(ys)))
        tics_y = [10.0 ** e for e in range(e0, e1 + 1)]
        y0, y1 = tics_y[0], tics_y[-1]
        def ty(v): return math.log10(v / y0) / math.log10(y1 / y0)
    else:
        y0, y1 = 0.0, max(ys) * 1.05
        paso = 10 ** math.floor(math.log10(y1 / 5))
        paso *= next(f for f in (1, 2, 5, 10) if y1 / (paso * f) <= 6)
        tics_y = [i * paso for i in range(int(y1 / paso) + 1)]
        def ty(v): return (v - y0) / (y1 - y0)

    def px(x): return izq + (x - x0) / (x1 - x0) * (ancho - izq - der)
    def py(v): return alto - aba - ty(v) * (alto - aba - arr)

    def fmt(v):
        return f"{v:g}" if v == 0 or v >= 0.01 else f"{v:.0e}"

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" '
         f'width="{ancho}" height="{alto}" font-family="Arial, Helvetica, sans-serif">',
         f'<title>{titulo}</title>',
         f'<rect width="{ancho}" height="{alto}" fill="#ffffff"/>',
         f'<text x="{ancho/2}" y="28" text-anchor="middle" font-size="17" '
         f'font-weight="bold" fill="#222">{titulo}</text>']
    for v in tics_y:
        o.append(f'<line x1="{izq}" x2="{ancho-der}" y1="{py(v):.1f}" y2="{py(v):.1f}" '
                 f'stroke="#d9d9d9"/>')
        o.append(f'<text x="{izq-8}" y="{py(v)+4:.1f}" text-anchor="end" '
                 f'font-size="13" fill="#333">{fmt(v)}</text>')
    for x in xs:
        o.append(f'<line x1="{px(x):.1f}" x2="{px(x):.1f}" y1="{alto-aba}" '
                 f'y2="{alto-aba+5}" stroke="#333"/>')
        o.append(f'<text x="{px(x):.1f}" y="{alto-aba+20}" text-anchor="middle" '
                 f'font-size="13" fill="#333">{x:g}</text>')
    o.append(f'<line x1="{izq}" x2="{izq}" y1="{arr}" y2="{alto-aba}" stroke="#333"/>')
    o.append(f'<line x1="{izq}" x2="{ancho-der}" y1="{alto-aba}" y2="{alto-aba}" stroke="#333"/>')
    o.append(f'<text x="{(izq+ancho-der)/2}" y="{alto-30}" text-anchor="middle" '
             f'font-size="14" fill="#222">{etiqueta_x}</text>')
    o.append(f'<text transform="translate(20,{(arr+alto-aba)/2}) rotate(-90)" '
             f'text-anchor="middle" font-size="14" fill="#222">{etiqueta_y}</text>')

    for idx, (nombre, pts) in enumerate(series.items()):
        # Mismo color y marca para el mismo algoritmo en todas las gráficas.
        estilo = ESTILOS.get(nombre, idx) % 3
        color, forma = COLORES[estilo], MARCAS[estilo]
        trazo = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in pts)
        o.append(f'<polyline points="{trazo}" fill="none" stroke="{color}" stroke-width="2"/>')
        o.extend(_marca(forma, px(x), py(y), color) for x, y in pts)
        lx = izq + 12 + idx * 200
        o.append(f'<line x1="{lx}" x2="{lx+22}" y1="{alto-10}" y2="{alto-10}" '
                 f'stroke="{color}" stroke-width="2"/>')
        o.append(_marca(forma, lx + 11, alto - 10, color))
        o.append(f'<text x="{lx+28}" y="{alto-6}" font-size="13" fill="#222">{nombre}</text>')
    o.append("</svg>")
    ruta.write_text("\n".join(o), encoding="utf-8")


# --------------------------------------------------------------------------
# Experimentos
# --------------------------------------------------------------------------
def ejecutar(experimento: str, tipo: str, a: str, b: str, nombre: str,
             funcion, filas: list[dict]) -> dict:
    """Mide una combinación (algoritmo, entrada), verifica y registra la fila."""
    resultado = funcion(a, b)
    verificar(a, b, resultado, nombre)
    segundos = medir_tiempo(funcion, a, b)
    mib = medir_memoria(funcion, a, b)
    llamadas = ""
    if funcion is lcs_recursiva:
        contador = [0]
        lcs_recursiva(a, b, contador)
        llamadas = contador[0]
    fila = {
        "experimento": experimento, "tipo_entrada": tipo,
        "longitud_cadena_A": len(a), "longitud_cadena_B": len(b),
        "algoritmo": nombre, "longitud_LCS": len(resultado),
        "tiempo_CPU_s": f"{segundos:.9f}", "memoria_pico_MiB": f"{mib:.6f}",
        "llamadas_recursivas": llamadas,
    }
    filas.append(fila)
    extra = f" | llamadas={llamadas}" if llamadas != "" else ""
    print(f"{experimento} {tipo:9s} n={len(a):4d} | {nombre:20s} | "
          f"CPU={segundos:10.6f} s | pico={mib:8.3f} MiB{extra}")
    return fila


def main() -> None:
    print("Actividad 1 - LCS: comparación de tres algoritmos")
    pruebas = autocomprobacion()
    print(f"Autocomprobación superada: {pruebas} casos x 3 algoritmos "
          f"(contra fuerza bruta).")
    print("-" * 92)

    rng = random.Random(SEMILLA)
    filas: list[dict] = []

    # Exp. 1: peor caso de A con tamaños pequeños -> crecimiento exponencial.
    for n in TAMANOS_EXPONENCIAL:
        a, b = pareja_peor_caso(n)
        for nombre, funcion in ALGORITMOS:
            fila = ejecutar("E1", "peor_caso", a, b, nombre, funcion, filas)
            if funcion is lcs_recursiva:
                assert fila["llamadas_recursivas"] == 2 * comb(2 * n, n) - 1


    # Exp. 2: entradas aleatorias grandes -> solo B y C (A no termina).
    for n in TAMANOS_GRANDES:
        a, b = pareja_aleatoria(n, rng)
        for nombre, funcion in ALGORITMOS[1:]:
            ejecutar("E2", "aleatoria", a, b, nombre, funcion, filas)

    # Exp. 3: entradas favorables grandes -> las tres versiones.
    for n in TAMANOS_GRANDES:
        a, b = pareja_favorable(n)
        for nombre, funcion in ALGORITMOS:
            ejecutar("E3", "favorable", a, b, nombre, funcion, filas)

    with SALIDA_CSV.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0].keys()))
        escritor.writeheader()
        escritor.writerows(filas)

    # ----- Análisis y gráficas -----
    def serie(exp: str, alg: str, campo: str) -> list[tuple[int, float]]:
        return [(int(f["longitud_cadena_A"]), float(f[campo]))
                for f in filas if f["experimento"] == exp and f["algoritmo"] == alg]

    print("-" * 92)
    t_a = serie("E1", "A_recursiva_directa", "tiempo_CPU_s")
    r = base_exponencial(t_a)
    print(f"E1: tiempo de A ~ r^n con r = {r:.2f} por símbolo (x{r ** 2:.1f} cada "
          f"+2 símbolos; teoría: C(2n,n) ~ 4^n, r -> 4).")
    for nombre in ("B_hirschberg", "C_dinamica_tabular"):
        p = exponente_empirico(serie("E2", nombre, "tiempo_CPU_s"))
        print(f"E2: {nombre}: tiempo ~ n^{p:.2f} (teoría: n^2).")
    p_c = exponente_empirico(serie("E2", "C_dinamica_tabular", "memoria_pico_MiB"))
    p_b = exponente_empirico(serie("E2", "B_hirschberg", "memoria_pico_MiB"))
    print(f"E2: memoria C ~ n^{p_c:.2f} (teoría: n^2); memoria B ~ n^{p_b:.2f} (teoría: n).")

    DIR_GRAFICAS.mkdir(exist_ok=True)
    nombres = {"A_recursiva_directa": "A recursiva", "B_hirschberg": "B Hirschberg",
               "C_dinamica_tabular": "C dinámica"}
    grafica_svg(DIR_GRAFICAS / "e1_tiempo_exponencial.svg",
                "Exp. 1: tiempo de CPU en el peor caso de A",
                "Longitud n de cada cadena", "Tiempo de CPU (s, escala log.)",
                {nombres[a]: serie("E1", a, "tiempo_CPU_s") for a, _ in ALGORITMOS},
                log_y=True)
    grafica_svg(DIR_GRAFICAS / "e2_tiempo.svg",
                "Exp. 2: tiempo de CPU, cadenas aleatorias grandes",
                "Longitud n de cada cadena", "Tiempo de CPU (s)",
                {nombres[a]: serie("E2", a, "tiempo_CPU_s") for a, _ in ALGORITMOS[1:]})
    grafica_svg(DIR_GRAFICAS / "e2_memoria.svg",
                "Exp. 2: pico de memoria, cadenas aleatorias grandes",
                "Longitud n de cada cadena", "Pico de memoria (MiB, escala log.)",
                {nombres[a]: serie("E2", a, "memoria_pico_MiB") for a, _ in ALGORITMOS[1:]},
                log_y=True)

    print("-" * 92)
    print(f"Correctitud comprobada en {len(filas)} ejecuciones.")
    print(f"Resultados: {SALIDA_CSV.resolve()}  |  Gráficas: {DIR_GRAFICAS.resolve()}")


if __name__ == "__main__":
    main()
