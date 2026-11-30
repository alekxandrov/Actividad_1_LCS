# Actividad 1 – Diseño, análisis y comparación de algoritmos (LCS)

Tres algoritmos para la subsecuencia común más larga (LCS):

- **A** – recursión directa, sin memorización.
- **B** – divide y conquista de Hirschberg.
- **C** – programación dinámica tabular.

## Requisitos
- Python 3.10 o superior. Solo biblioteca estándar: no hay dependencias ni se necesita Internet.

## Ejecución (un único comando)
Desde esta carpeta:

```bash
python main.py
```

Tarda unos 2 minutos. El programa:

1. Ejecuta una **autocomprobación**: 207 casos (límite + aleatorios) de A, B y C contra una referencia de fuerza bruta.
2. Lanza tres experimentos y **verifica cada resultado** (subsecuencia común de ambas cadenas y de longitud óptima).
3. Escribe `resultados.csv` y las gráficas en `graficas/` (SVG generado con código propio).

## Experimentos
| Exp. | Entradas | Algoritmos | Objetivo |
|------|----------|-----------|----------|
| E1 | Peor caso de A (cadenas sin símbolos comunes), n = 4…12 | A, B, C | Mostrar el crecimiento exponencial de A y contrastar su número de llamadas con la fórmula 2·C(2n,n) − 1 |
| E2 | Cadenas aleatorias (ACGT), n = 1.000…1.800 | B, C | Comparar el comportamiento a gran escala (A no termina) |
| E3 | Prefijo común de n−1 símbolos y último distinto, n = 1.000…1.800 | A, B, C | Único caso grande en el que A termina; **no** representa su peor caso |

La semilla aleatoria es fija (2024), por lo que las entradas son reproducibles.

## Archivos
- `main.py`: implementaciones, pruebas, experimentos, medición y gráficas.
- `resultados.csv`: mediciones (columnas: experimento, tipo de entrada, longitudes, algoritmo, longitud de la LCS, tiempo de CPU en s, pico de memoria en MiB y llamadas recursivas de A).
- `graficas/`: `e1_tiempo_exponencial.svg`, `e2_tiempo.svg`, `e2_memoria.svg`.
- `Memoria_Actividad_1_LCS.pdf`: memoria de la actividad.

## Metodología de medición
- **Tiempo**: `time.process_time` (CPU). Se toma el mínimo de 5 muestras; las llamadas de menos de 50 ms se repiten dentro de la muestra.
- **Memoria**: pico de `tracemalloc`, en una ejecución **separada** de la de tiempo (`tracemalloc` ralentiza el código y falsearía los tiempos). Solo contabiliza objetos Python: no incluye los marcos de pila de la recursión, así que la memoria de A queda infravalorada.
- Los valores absolutos dependen del equipo y de la versión de Python; las tendencias (pendientes) no.
