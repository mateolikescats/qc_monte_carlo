# QAE frente a Monte Carlo en física nuclear: replicación de arXiv:2607.10772

Replicación de **J. Miao, M. Jin y A. Sone, *Demonstrating Quadratic Monte Carlo Speedup via Quantum Amplitude Estimation: Nuclear Engineering Examples*, arXiv:2607.10772 (2026)**, más un aporte propio: el mismo algoritmo bajo ruido de un computador de iones atrapados.

- **Caso 1 (juguete):** número medio de neutrones por fisión, $\bar\nu = 2.0$, con QAE basada en QPE en un circuito de Qiskit de hasta 19 qubits.
- **Caso 2:** integral de resonancia del U-238 (resonancia de 6.674 eV, Breit–Wigner) en 256 bins, simulada con el método espectral del paper (descomposición de $Q$ más FFT).
- **Aporte (semana 4):** QPE canónica y MLAE compiladas a compuertas nativas de iones ($R_x, R_y, R_z, R_{xx}$), con ruido despolarizante y error de lectura.

## Entregables

| Entregable | Dónde |
|---|---|
| Informe final (paper corto, 8 páginas) | [`informe/informe.pdf`](informe/informe.pdf), fuente en [`informe/informe.md`](informe/informe.md) |
| Presentación de 10 minutos | [`presentacion/`](presentacion/): guion con preguntas probables y diapositivas |
| Código | este repositorio; corre desde cero con semilla fija (ver abajo) |
| Nota de la semana 1 | [`docs/semana1_nota.md`](docs/semana1_nota.md) |

## Resultados principales

| Resultado | Paper | Este trabajo |
|---|---|---|
| Juguete: pendiente del error QAE / Monte Carlo | −2 / −1 | −1.96 / −0.99 |
| U-238: integral de resonancia $I_R$ | 120.69 b | 120.69 b |
| U-238: $\hat I_R$ con $m=14$ (error relativo) | 120.65 b (0.03 %) | 120.74 b (0.040 %) |
| Iones: fidelidad de 2 qubits para que MLAE le gane a Monte Carlo | — | ≥ 99.95 % |

La tabla completa y el análisis de discrepancias están en `results/tabla_replicacion.md` y en el informe.

## Cómo correrlo desde cero

Requisitos: Python 3.11 o superior (probado con 3.15.2 en Windows 11).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\check_core.py      # pruebas rápidas contra los números del paper (~1 min)
.\.venv\Scripts\python.exe scripts\run_all.py         # ejecuta los 3 notebooks de principio a fin (~9 min)
.\.venv\Scripts\python.exe scripts\build_informe.py   # opcional: regenera informe/informe.pdf (necesita Edge o Chrome)
```

En Linux o macOS, usa `.venv/bin/python` en lugar de `.\.venv\Scripts\python.exe`.

- **Semilla:** todo usa `SEED = 2026` (`qae_nuclear/__init__.py`): disparos de Aer, Monte Carlo y el transpilador. Dos corridas dan los mismos números.
- **Notebooks:** se generan con `scripts/build_notebooks.py`, de modo que su contenido vive como texto versionable. Si editas un notebook a mano, no vuelvas a correr ese script o sobrescribirá tus cambios.
- **Resultados:** figuras, tablas y JSON quedan en `results/`.

## Estructura

| Ruta | Qué contiene |
|---|---|
| `qae_nuclear/core.py` | Decodificación (ec. 2), cota (ec. 3), $Q$ de rango 1, QPE exacta por autovalores + FFT, Monte Carlo |
| `qae_nuclear/toy.py` | Operador $A$ (árbol de $R_y$ + rotaciones del auxiliar), $Q$ como circuito, QPE con Qiskit Aer |
| `qae_nuclear/resonance.py` | Malla de energía, $P\propto1/E$, Breit–Wigner, $C_{\rm phys}$, estado $A|0\rangle$ de 512 componentes |
| `qae_nuclear/noise.py` | Base de iones, modelo de ruido, $Q$ controlada barata, MLAE, QPE con ruido |
| `notebooks/semana2_circuito_juguete.ipynb` | Semana 2: circuito completo del caso de juguete (Fig. 1) |
| `notebooks/semana3_replicacion.ipynb` | Semana 3: Figs. 2 y 3, tabla de replicación y discrepancias |
| `notebooks/semana4_ruido_iones.ipynb` | Semana 4: QPE y MLAE con ruido de iones, barrido de fidelidad |
| `scripts/check_core.py` | Pruebas de cada pieza contra el paper |
| `docs/semana1_nota.md` | Nota de la semana 1: modelo, parámetros y dudas |
| `docs/guia_teorica_semana1.html` | Guía teórica: Pauli, Stern–Gerlach, iones atrapados, QPE y QAE |
| `informe/informe.md`, `informe.pdf` | Informe final (paper corto) |
| `scripts/build_informe.py` | Convierte el informe de Markdown a PDF |
| `presentacion/` | Guion de la presentación de 10 minutos y diapositivas exportadas |
| `results/` | Figuras (`.png`), `tabla_replicacion.md/.csv`, resultados en JSON |

## Convenciones (iguales al paper)

- $Q = A S_0 A^\dagger S_\chi$, con $S_0 = I - 2|0\rangle\langle 0|$ y $S_\chi = I - 2\Pi_{\rm bueno}$. Sus autovalores son $-e^{\pm 2i\theta}$, con $\mu=\sin^2\theta$.
- El qubit de conteo $k$ controla $Q^{2^k}$ (orden de Qiskit, LSB primero). La decodificación es $\hat\theta = \pi|y/2^m - 1/2|$ y $\hat\mu = \sin^2\hat\theta$.
- El costo es $T = 2^m - 1$ llamadas a $Q$. En MLAE se usa la convención de Suzuki et al.: $N_q = \sum_k N_{\rm shots}(2k+1)$.
