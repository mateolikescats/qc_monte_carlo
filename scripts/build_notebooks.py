"""Genera los notebooks de las semanas 2, 3 y 4 en notebooks/. Correr desde la raíz del proyecto.

Los notebooks se escriben desde aquí para que su contenido quede versionado como texto.
Después, scripts/run_all.py los ejecuta de principio a fin.
"""
import pathlib
import nbformat as nbf

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks"
OUT.mkdir(exist_ok=True)

SETUP = r'''import sys, pathlib, json, time
ROOT = pathlib.Path.cwd().parent if pathlib.Path.cwd().name == "notebooks" else pathlib.Path.cwd()
sys.path.insert(0, str(ROOT))
import numpy as np
import matplotlib.pyplot as plt
from qae_nuclear import SEED, core, toy, resonance, noise
RES = ROOT / "results"
RES.mkdir(exist_ok=True)
rng = np.random.default_rng(SEED)
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 160, "font.size": 10})
print("Semilla global:", SEED)'''


def nb(cells):
    book = nbf.v4.new_notebook()
    book.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    book.cells = [nbf.v4.new_markdown_cell(c[1]) if c[0] == "md" else nbf.v4.new_code_cell(c[1]) for c in cells]
    return book


# --------------------------------------------------------------------------------------------
W2 = [
("md", r'''# Semana 2 · Implementación mínima: QAE del caso de juguete en Qiskit

Replicación de Miao, Jin y Sone, *Demonstrating Quadratic Monte Carlo Speedup via Quantum Amplitude Estimation: Nuclear Engineering Examples*, arXiv:2607.10772 (sec. 3.1, Fig. 1).

**Objetivo:** construir el circuito completo de QAE para el número medio de neutrones por fisión $\bar\nu$ y comprobar cada pieza contra el paper. El notebook corre de principio a fin con la semilla fija `SEED = 2026`.'''),
("code", SETUP),
("md", r'''## 1. El problema

$\nu\in\{0,1,2,3\}$ con $P=(0.1,0.2,0.3,0.4)$. Para que la cantidad quede en $[0,1]$ se usa $f(\nu)=\nu/3$, así que $\mu=\mathbb E[f]=2/3$ y $\bar\nu=3\mu=2.0$.'''),
("code", r'''print("P(ν) =", toy.P_NU, "  f(ν) =", np.round(toy.F_NU, 4))
print(f"mu = {toy.MU_TRUE:.6f}   ν̄ = {toy.NUBAR_TRUE:.4f}")
print(f"σ_f² = Var[f] = {core.mc_variance(toy.P_NU, toy.F_NU):.6f}   (varianza de Monte Carlo por muestra)")'''),
("md", r'''## 2. El operador $A$

**Etapa 1:** un árbol binario de $R_y$ carga $\sqrt{P(\nu)}$. **Etapa 2:** rotaciones $R_y(\alpha_\nu)$ en el auxiliar q2, controladas por $|\nu\rangle$, con $\alpha_\nu=2\arcsin\sqrt{f(\nu)}$. El paper usa compuertas X alrededor de los controles en $|0\rangle$; aquí se usa `ctrl_state`, que es equivalente.'''),
("code", r'''th1, th01, th11, alphas = toy.tree_angles()
paper = {"θ1": 1.982, "θ01": 1.911, "θ11": 1.714, "α1": 1.23, "α2": 1.91, "α3": np.pi}
ours = {"θ1": th1, "θ01": th01, "θ11": th11, "α1": alphas[1], "α2": alphas[2], "α3": alphas[3]}
for k in paper:
    print(f"{k:4s} paper = {paper[k]:.3f}   obtenido = {ours[k]:.4f}")
A = toy.build_A()
fig = A.draw("mpl", fold=-1)
fig.savefig(RES / "w2_operador_A.png", bbox_inches="tight")
fig'''),
("code", r'''psi = toy.initial_state()
mask = toy.good_mask()
p_nu = [np.sum(np.abs(psi[[nu, nu + 4]]) ** 2) for nu in range(4)]
p_good = np.sum(np.abs(psi[mask]) ** 2)
print("P(ν) cargada por A:", np.round(p_nu, 6))
print(f"P(auxiliar = 1) = {p_good:.6f}  (debe ser mu = 2/3)")
assert np.allclose(p_nu, toy.P_NU) and abs(p_good - 2 / 3) < 1e-12'''),
("md", r'''## 3. El operador de Grover $Q=A\,S_0\,A^\dagger S_\chi$

Con la convención del paper, $S_0=I-2|0\rangle\langle 0|$ y $S_\chi=I-2\Pi_{\text{bueno}}$, sin signo menos delante. Por eso los autovalores son $-e^{\pm 2i\theta}$ y las fases quedan en $\varphi_\pm=\tfrac12\pm\theta/\pi$.

Se comprueban dos cosas:
- el circuito de $Q$ coincide con la fórmula de rango 1 de la sec. 3.2;
- los autovalores son los esperados.'''),
("code", r'''Qc = toy.Q_matrix()
Qs = core.grover_from_state(psi, mask)
print("Q del circuito == (I - 2|ψ><ψ|) diag(s):", np.allclose(Qc, Qs, atol=1e-10))
theta = np.arcsin(np.sqrt(toy.MU_TRUE))
lam = np.linalg.eigvals(Qc)
c = np.abs(np.linalg.eig(Qc)[1].conj().T @ psi) ** 2
for l, w in sorted(zip(lam, c), key=lambda z: -z[1])[:3]:
    print(f"autovalor {l: .4f}  fase/2π = {np.angle(l) / (2 * np.pi) % 1:.5f}   peso de ψ = {w:.4f}")
print(f"esperado: fases 1/2 ± θ/π = {0.5 - theta / np.pi:.5f}, {0.5 + theta / np.pi:.5f}")'''),
("md", r'''**Lectura:** el estado inicial tiene peso 1/2 en cada uno de los dos autovectores relevantes. El resto del espacio no participa, porque $A|0\rangle$ vive exactamente en el plano de rotación de $Q$.'''),
("md", r'''## 4. Prueba de QPE con un caso conocido: la compuerta $T$

$T|1\rangle=e^{2\pi i/8}|1\rangle$, así que $\varphi=1/8$ y con $m=3$ la QPE debe dar $y=1$ siempre. La misma función `qpe_circuit` se usa después para QAE, así que esto valida el orden de bits y la QFT inversa.'''),
("code", r'''from qiskit import QuantumCircuit
prep = QuantumCircuit(1); prep.x(0)
Tm = np.diag([1, np.exp(1j * np.pi / 4)])
ct = toy.counts_to_array(toy.run_counts(toy.qpe_circuit(prep, Tm, 3), 2000, SEED), 3)
print("Conteos por y:", ct)
assert ct[1] == 2000'''),
("md", r'''## 5. QPE completa con $m=4$ (Fig. 1 del paper)

$Q^{2^k}$ se obtiene con $k$ cuadrados sucesivos de la matriz $8\times8$, como en el paper. Se toman 8192 disparos y se decodifica la moda con la ec. 2: $\hat\theta=\pi\,|y/2^m-1/2|$ y $\hat\mu=\sin^2\hat\theta$.'''),
("code", r'''m = 4
qc = toy.qpe_circuit(A, Qc, m)
fig = qc.draw("mpl", fold=-1)
fig.savefig(RES / "w2_fig1_circuito_m4.png", bbox_inches="tight")
fig'''),
("code", r'''shots = 8192
counts = toy.counts_to_array(toy.run_counts(qc, shots, SEED), m)
P_exact = core.qpe_distribution(Qc, psi, m)
y_hat = int(np.argmax(counts))
mu_hat = float(core.decode(y_hat, m))
M = 2 ** m
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.bar(np.arange(M), counts / shots, color="#0b4f8a", alpha=.75, label=f"circuito Qiskit Aer ({shots} disparos)")
ax.plot(np.arange(M), P_exact, "o", color="#c1121f", label="exacta (autovalores + FFT)")
for f in (0.5 - theta / np.pi, 0.5 + theta / np.pi):
    ax.axvline(f * M, ls="--", color="k", lw=.8)
ax.set_xlabel("resultado y"); ax.set_ylabel("probabilidad"); ax.set_xticks(range(M)); ax.legend(fontsize=8)
ax.set_title("QPE del caso de juguete, m = 4: picos en y/M = 1/2 ± θ/π")
fig.tight_layout(); fig.savefig(RES / "w2_histograma_m4.png", bbox_inches="tight")
tvd = 0.5 * np.abs(counts / shots - P_exact).sum()
print(f"moda y = {y_hat} -> mû = {mu_hat:.4f} -> ν̄ = 3 mû = {3 * mu_hat:.4f}   (verdadero 2.0)")
print(f"error |mû - mu| = {abs(mu_hat - toy.MU_TRUE):.4f}  <= cota ec. 3 = {core.qae_bound(toy.MU_TRUE, M - 1):.4f}")
print(f"distancia de variación total circuito vs exacta: {tvd:.4f}")'''),
("code", r'''summary = {"m": m, "shots": shots, "y_mode": y_hat, "mu_hat": mu_hat, "nubar_hat": 3 * mu_hat,
           "tvd_circuit_vs_exact": tvd, "counts": counts.tolist()}
(RES / "w2_resumen_m4.json").write_text(json.dumps(summary, indent=2))
print("Guardado en results/w2_resumen_m4.json")'''),
("md", r'''## Conclusión de la semana 2

- El circuito reproduce los ángulos del paper y la distribución cargada.
- $Q$ tiene los autovalores $-e^{\pm2i\theta}$.
- La QPE pasa la prueba de la compuerta $T$.
- Con $m=4$ da $\hat{\bar\nu}\approx2.07$.
- El histograma del circuito coincide con la distribución exacta, lo que valida el método espectral que se usa para el U-238 en la semana 3.'''),
]

# --------------------------------------------------------------------------------------------
W3 = [
("md", r'''# Semana 3 · Replicación: Figs. 2 y 3 y tabla de replicación

Se reproducen los dos experimentos de escalamiento del error y los números de la sec. 3.2 del paper (arXiv:2607.10772).

- **QAE:** error cuadrático de la moda decodificada frente a $T=2^m-1$ llamadas al oráculo.
- **Monte Carlo clásico:** MSE empírico (200 repeticiones por $N$) y la recta teórica $\sigma_f^2/N$.

A diferencia del paper, que usa dos ejes horizontales con escalas distintas, aquí $T$ y $N$ comparten el mismo eje. Así la comparación es "a igual costo".'''),
("code", SETUP),
("md", r'''## A. Caso de juguete: Fig. 2

Se usa el circuito real de Qiskit Aer para $m=2,\dots,16$ (hasta 19 qubits), con 8192 disparos y la moda decodificada con la ec. 2. La curva analítica es la moda de la distribución exacta.'''),
("code", r'''A = toy.build_A(); Qc = toy.Q_matrix(); psi = toy.initial_state(); MU = toy.MU_TRUE
rows = []
t0 = time.time()
for m in range(2, 17):
    counts = toy.counts_to_array(toy.run_counts(toy.qpe_circuit(A, Qc, m), 8192, SEED + m), m)
    y = int(np.argmax(counts)); mu_hat = float(core.decode(y, m))
    P = core.qpe_distribution(Qc, psi, m); y_an = int(np.argmax(P)); mu_an = float(core.decode(y_an, m))
    rows.append(dict(m=m, T=2 ** m - 1, y=y, y_an=y_an, mu_hat=mu_hat, mu_an=mu_an, se=(mu_hat - MU) ** 2, se_an=(mu_an - MU) ** 2,
                     tvd=0.5 * np.abs(counts / 8192 - P).sum()))
    print(f"m={m:2d} T={2**m-1:6d}  y={y:6d} (analítica {y_an:6d} o su gemelo {(2**m - y_an) % 2**m:6d})  mû={mu_hat:.6f}  ν̄={3*mu_hat:.5f}  SE={rows[-1]['se']:.2e}")
print(f"tiempo: {time.time() - t0:.1f} s")
match = sum(np.isclose(r["mu_hat"], r["mu_an"]) for r in rows)
print(f"El μ̂ decodificado del circuito coincide con el de la moda analítica en {match}/{len(rows)} valores de m.")
print("(Los dos picos y y M-y tienen la misma probabilidad y dan el mismo μ̂; por eso se compara μ̂ y no y.)")'''),
("code", r'''N_list = np.unique(np.logspace(1, 9, 25).astype(np.int64))
var_toy = core.mc_variance(toy.P_NU, toy.F_NU)
mc_toy = core.mc_mse(toy.P_NU, toy.F_NU, N_list, 200, rng)

def scaling_plot(rows, N_list, mc, var, mu, title, fname):
    T = np.array([r["T"] for r in rows]); se = np.array([r["se"] for r in rows]); se_an = np.array([r["se_an"] for r in rows])
    Tg = np.logspace(0.4, np.log10(T.max() * 1.2), 200)
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.loglog(N_list, var / N_list, "-", color="#1f5fa8", label=r"MC teoría $\sigma_f^2/N$")
    ax.loglog(N_list, mc, "o", color="#1f5fa8", ms=4, label="MC empírico (200 repeticiones)")
    ax.loglog(Tg, (np.pi * abs(np.sin(2 * np.arcsin(np.sqrt(mu)))) / Tg) ** 2, "--", color="#c1121f", lw=1, label=r"cota QAE $(\pi|\sin2\theta|/T)^2$")
    ax.step(T, np.maximum(se_an, 1e-16), where="mid", color="#c1121f", lw=1.2, label="QAE moda analítica")
    ax.loglog(T, np.maximum(se, 1e-16), "s", color="#c1121f", ms=5, label="QAE simulación (8192 disparos)")
    ax.set_xlabel("costo: llamadas al oráculo T = 2^m - 1 (QAE)  /  muestras N (MC)")
    ax.set_ylabel(r"error cuadrático en $\hat\mu$"); ax.set_title(title); ax.grid(True, which="both", alpha=.25)
    ax.legend(fontsize=8, loc="upper right"); fig.tight_layout(); fig.savefig(RES / fname, bbox_inches="tight")
    sl_q = np.polyfit(np.log10(T), np.log10(np.maximum(se, 1e-30)), 1)[0]
    sl_c = np.polyfit(np.log10(N_list), np.log10(mc), 1)[0]
    return fig, sl_q, sl_c

fig, sl_q, sl_c = scaling_plot(rows, N_list, mc_toy, var_toy, MU, "Caso de juguete: QAE frente a Monte Carlo", "w3_fig2_juguete.png")
print(f"pendiente ajustada QAE = {sl_q:.2f}  (teoría -2)   pendiente MC = {sl_c:.2f}  (teoría -1)")
fig'''),
("md", r'''**Lectura:** el error de QAE baja en escalones, porque la moda solo puede caer en múltiplos de $1/M$, pero su envolvente sigue la pendiente $-2$. Monte Carlo sigue $-1$. A igual costo, QAE gana a partir de unas pocas decenas de llamadas.'''),
("md", r'''## B. Integral de resonancia del U-238: Fig. 3

Resonancia de 6.674 eV con $\Gamma=0.02452$ eV y $\sigma_{a,\max}=21\,600$ b, sobre 256 bins en $[E_0\pm10\Gamma]$, con $P(x)\propto1/E_x$ y $f$ = forma de Breit–Wigner normalizada al pico. Como en el paper, $A|0\rangle$ se construye analíticamente (512 componentes) y la QPE se simula con la descomposición espectral de $Q$ más FFT.'''),
("code", r'''P_E, f_E, mu_R, C_phys, IR = resonance.problem()
E, dE = resonance.grid()
print(f"ΔE = {dE:.6e} eV,  E en [{E[0]:.5f}, {E[-1]:.5f}] eV")
print(f"mu_true = {mu_R:.6f}   (paper: 0.07648)")
print(f"C_phys  = {C_phys:.2f} b (paper: ≈1578 b)")
print(f"I_R     = {IR:.4f} b (paper: 120.69 b)")
print(f"integral continua (Simpson, 2·10^6 puntos) = {resonance.integral_reference():.4f} b")
levels = resonance.ry_tree_angles(P_E)
print("rotaciones del árbol por nivel:", [len(l) for l in levels], "-> total", sum(len(l) for l in levels))
fig, ax = plt.subplots(1, 2, figsize=(9, 3))
ax[0].plot(E, SIGMA := resonance.SIGMA_MAX * f_E, color="#c1121f"); ax[0].set_xlabel("E (eV)"); ax[0].set_ylabel(r"$\sigma_a$ (b)"); ax[0].set_title("Breit–Wigner, 256 bins")
ax[1].plot(E, P_E, color="#0b4f8a"); ax[1].set_xlabel("E (eV)"); ax[1].set_ylabel("P(x)"); ax[1].set_title(r"espectro $1/E$ normalizado")
fig.tight_layout(); fig.savefig(RES / "w3_resonancia_entrada.png", bbox_inches="tight"); fig'''),
("md", r'''**Discrepancia detectada:** con las fórmulas escritas en el paper, $\mu=0.07601$ y $C_{\rm phys}=1587.9$ b, aunque su producto da exactamente $I_R=120.69$ b. El paper imprime $\mu=0.07648$ y $C_{\rm phys}\approx1578$ b, cuyo producto también es 120.69 b. Probé bordes de bin, `linspace` y espectro uniforme, y ninguna variante reproduce esa separación. Lo más probable es un detalle de normalización no descrito o una errata. No cambia $I_R$, pero sí el $\mu$ de referencia con el que se mide el error.'''),
("code", r'''psiR = resonance.initial_state(); QR = core.grover_from_state(psiR, resonance.good_mask())
print("Q (512x512) unitaria:", np.allclose(QR @ QR.conj().T, np.eye(512), atol=1e-10))
var_R = core.mc_variance(P_E, f_E)
rows_R = []
for m in range(2, 15):
    P = core.qpe_distribution(QR, psiR, m)
    y, _ = core.sample_mode(P, 8192, rng); y_an = int(np.argmax(P))
    mu_hat = float(core.decode(y, m)); mu_an = float(core.decode(y_an, m))
    rows_R.append(dict(m=m, T=2 ** m - 1, y=y, y_an=y_an, mu_hat=mu_hat, IR_hat=mu_hat * C_phys,
                       se=(mu_hat - mu_R) ** 2, se_an=(mu_an - mu_R) ** 2))
    print(f"m={m:2d} T={2**m-1:6d}  mû={mu_hat:.6f}  I_R={mu_hat*C_phys:8.3f} b  error rel={abs(mu_hat*C_phys-IR)/IR*100:7.3f}%  SE={rows_R[-1]['se']:.2e}")
mc_R = core.mc_mse(P_E, f_E, N_list, 200, rng)
fig, sl_qR, sl_cR = scaling_plot(rows_R, N_list, mc_R, var_R, mu_R, "U-238, resonancia de 6.674 eV: QAE frente a Monte Carlo", "w3_fig3_u238.png")
print(f"pendiente QAE = {sl_qR:.2f}   pendiente MC = {sl_cR:.2f}")
fig'''),
("code", r'''r14 = rows_R[-1]
N_eq = var_R / r14["se"]
print(f"m = 14: T = {r14['T']}, mû = {r14['mu_hat']:.5f}, I_R = {r14['IR_hat']:.2f} b, error relativo = {abs(r14['IR_hat']-IR)/IR*100:.3f} %")
print(f"SE = {r14['se']:.3e};  Monte Carlo equivalente N = σ_f²/SE = {N_eq:,.0f}  ->  N/T = {N_eq / r14['T']:,.0f}")
mu_paper = 0.07648
print(f"Con el mu de referencia del paper (0.07648): mû_paper(m=14) = 0.07645 -> SE = {(0.07645-mu_paper)**2:.2e}")'''),
("md", r'''## C. Tabla de replicación'''),
("code", r'''import csv
toy_m4 = next(r for r in rows if r["m"] == 4)
table = [
    ("Juguete: θ1, θ01, θ11 (rad)", "1.982, 1.911, 1.714", f"{toy.tree_angles()[0]:.3f}, {toy.tree_angles()[1]:.3f}, {toy.tree_angles()[2]:.3f}"),
    ("Juguete: α1, α2, α3 (rad)", "1.23, 1.91, π", ", ".join(f"{a:.3f}" for a in toy.tree_angles()[3][1:])),
    ("Juguete: μ = E[ν/3]", "2/3", f"{MU:.6f}"),
    ("Juguete: autovalores de Q", "−e^{±2iθ}", "−e^{±2iθ} (verificado)"),
    ("Juguete: ν̄ estimado con m = 4", "no reportado", f"{3*toy_m4['mu_hat']:.4f}"),
    ("Juguete: μ̂ del circuito = moda analítica (m = 2–16)", "sí, en todos", f"{match}/{len(rows)}"),
    ("Juguete: ν̄ estimado con m = 16", "no reportado", f"{3*rows[-1]['mu_hat']:.5f}"),
    ("Juguete: pendiente QAE / MC", "−2 / −1", f"{sl_q:.2f} / {sl_c:.2f}"),
    ("U-238: μ_true", "0.07648", f"{mu_R:.5f}"),
    ("U-238: C_phys (b)", "≈ 1578", f"{C_phys:.1f}"),
    ("U-238: I_R verdadero (b)", "120.69", f"{IR:.2f}"),
    ("U-238: μ̂ con m = 14", "0.07645", f"{r14['mu_hat']:.5f}"),
    ("U-238: Î_R con m = 14 (b)", "120.65", f"{r14['IR_hat']:.2f}"),
    ("U-238: error relativo con m = 14", "0.03 %", f"{abs(r14['IR_hat']-IR)/IR*100:.3f} %"),
    ("U-238: SE en μ̂ con m = 14", "6.86e-10", f"{r14['se']:.2e}"),
    ("U-238: N equivalente de MC", "≈ 49 400 000", f"{N_eq:,.0f}"),
    ("U-238: razón N/T", "≈ 3016", f"{N_eq/r14['T']:,.0f}"),
    ("U-238: pendiente QAE / MC", "−2 / −1", f"{sl_qR:.2f} / {sl_cR:.2f}"),
]
with open(RES / "tabla_replicacion.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["cantidad", "paper", "obtenido"]); w.writerows(table)
md = "| Cantidad | Paper | Obtenido |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} |" for a, b, c in table)
(RES / "tabla_replicacion.md").write_text(md, encoding="utf-8")
json.dump({"toy": rows, "u238": rows_R, "slopes": dict(toy_qae=sl_q, toy_mc=sl_c, u238_qae=sl_qR, u238_mc=sl_cR),
           "u238_ref": dict(mu=mu_R, C_phys=C_phys, IR=IR, var=var_R, N_eq=N_eq)}, open(RES / "w3_resultados.json", "w"), indent=1)
from IPython.display import Markdown
Markdown(md)'''),
("md", r'''## D. Análisis de las discrepancias

1. **$\mu_{\rm true}$ y $C_{\rm phys}$ del U-238.** Las fórmulas del paper dan 0.07601 y 1587.9 b, y el paper imprime 0.07648 y 1578 b. El producto, $I_R=120.69$ b, coincide en ambos casos, así que la cantidad física está replicada. La separación impresa no se pudo reproducir con ninguna variante razonable de la malla (ver sección B).
2. **Error con $m=14$.** El error relativo obtenido y el SE dependen de dónde cae $M\theta/\pi$ respecto de la malla $y/M$. Basta un cambio de $5\times10^{-4}$ en $\mu$ para mover la moda un escalón. Por eso un 0.03 % frente a un 0.04 % es la misma precisión, dentro de la resolución $\sim\pi/M$.
3. **Equivalente de Monte Carlo.** $N=\sigma_f^2/\mathrm{SE}$ depende de un solo valor de SE, que fluctúa por escalones. Lo robusto es el orden de magnitud, $N/T\sim10^3$, no la cifra exacta.
4. **Conclusiones del paper.** Dicen "un orden de magnitud" menos evaluaciones, mientras que la sec. 3.2 da $N/T\approx3000$ (tres órdenes). Nuestros números apoyan los tres órdenes de magnitud.'''),
]

# --------------------------------------------------------------------------------------------
W4 = [
("md", r'''# Semana 4 · Aporte propio: QAE con ruido de iones atrapados

**Pregunta:** ¿sobrevive la ventaja cuadrática de QAE al ruido de un computador de iones atrapados, o aparece un piso de error? ¿A partir de cuántas llamadas Monte Carlo clásico vuelve a ganar?

**Método:**
- Caso de juguete a nivel de compuertas, compilado a la base nativa de iones: $R_x, R_y, R_z$ (virtual) y Mølmer–Sørensen $R_{xx}$.
- Ruido despolarizante fijado por la fidelidad media de compuerta, más error de lectura.
- Dos estimadores:
  1. QPE canónica (la del paper), con $Q$ controlada a nivel de compuertas;
  2. MLAE (Suzuki et al. 2020), sin QFT y con circuitos $Q^kA|0\rangle$ cortos.

Las probabilidades se calculan exactas con matriz densidad, y los disparos se muestrean de forma binomial con semilla fija.'''),
("code", SETUP),
("code", r'''A = toy.build_A(); Q = toy.build_Q(A)
A_ion = noise.to_ion_basis(A, SEED); Q_ion = noise.to_ion_basis(Q, SEED); cQ_ion = noise.to_ion_basis(noise.controlled_Q(A), SEED)
print("Compuertas de 2 qubits (R_xx) tras compilar a la base de iones:")
print(f"  A: {noise.count_2q(A_ion)}   Q: {noise.count_2q(Q_ion)}   Q controlada: {noise.count_2q(cQ_ion)}")
print("\nModelos de ruido (fidelidad 1q, fidelidad 2q, error de lectura):")
for k, v in noise.PRESETS.items():
    print(f"  {k:14s} F1={v[0]:.5f}  F2={v[1]:.4f}  lectura={v[2]:.3f}")'''),
("md", r'''## 1. QPE canónica con ruido

La QPE necesita $2^m-1$ aplicaciones de $Q$ controlada, cada una con unas 46 compuertas $R_{xx}$. Se simula $m=2,\dots,6$ con cada modelo y se toman 8192 disparos de la distribución exacta con ruido.

Fuera del plano de Grover, $Q$ tiene autovalores $\pm1$ (tres de cada uno en el caso de juguete). Si el ruido saca al estado de ese plano, la QPE lee la fase 0 ($y=0$, $\hat\mu=1$) o la fase ½ ($y=M/2$, $\hat\mu=0$). Por eso se mide también el **peso de fuga** en esos dos resultados.'''),
("code", r'''MU = toy.MU_TRUE
print("autovalores de Q:", np.round(sorted(np.linalg.eigvals(toy.Q_matrix()), key=np.angle), 3))
qpe_rows = []
t0 = time.time()
for name, (F1, F2, e) in noise.PRESETS.items():
    for m in range(2, 7):
        M = 2 ** m
        P, n2q = noise.noisy_qpe_distribution(A, Q, m, F1, F2, e, SEED)
        Pid = core.qpe_distribution(toy.Q_matrix(), toy.initial_state(), m)
        y_id = int(np.argmax(Pid)); peaks = {y_id, (M - y_id) % M}
        y, _ = core.sample_mode(P, 8192, rng); mu_hat = float(core.decode(y, m))
        qpe_rows.append(dict(model=name, m=m, T=M - 1, n2q=n2q, y=y, mu_hat=mu_hat, se=(mu_hat - MU) ** 2,
                             p_peaks=float(sum(P[j] for j in peaks)), p_ideal_peaks=float(sum(Pid[j] for j in peaks)),
                             p_leak=float(P[0] + P[M // 2])))
        r = qpe_rows[-1]
        print(f"{name:14s} m={m}  R_xx={n2q:5d}  moda={y:2d}  mû={mu_hat:.4f}  SE={r['se']:.2e}  "
              f"P(picos correctos)={r['p_peaks']:.3f} (ideal {r['p_ideal_peaks']:.3f})  P(fuga y=0, M/2)={r['p_leak']:.3f}")
print(f"tiempo: {time.time() - t0:.1f} s")'''),
("code", r'''colors = {"ideal": "#10131a", "ion optimista": "#0b4f8a", "ion típico": "#c1121f", "ion ruidoso": "#e09f3e"}
fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.6))
for name in noise.PRESETS:
    rr = [r for r in qpe_rows if r["model"] == name]
    ax[0].plot([r["n2q"] for r in rr], [r["p_peaks"] for r in rr], "o-", color=colors[name], label=name)
    ax[1].plot([r["n2q"] for r in rr], [r["p_leak"] for r in rr], "o-", color=colors[name], label=name)
for a, t in zip(ax, ["probabilidad en los picos correctos", "probabilidad de fuga (y = 0 o M/2)"]):
    a.set_xscale("log"); a.xaxis.set_minor_formatter(plt.NullFormatter()); a.set_xlabel(r"compuertas $R_{xx}$ en el circuito (m = 2…6)"); a.set_title(t, fontsize=10); a.grid(True, which="both", alpha=.25)
ax[0].legend(fontsize=8); fig.tight_layout(); fig.savefig(RES / "w4_qpe_ruido.png", bbox_inches="tight"); fig'''),
("md", r'''## 2. MLAE: circuitos cortos y máxima verosimilitud

Se usa el programa exponencial $k\in\{0,1,2,4,\dots,2^{K-1}\}$ con 100 disparos por circuito, y se varía $K$ (la profundidad máxima). El costo, en la convención de Suzuki et al., es $N_q=\sum_k 100\,(2k+1)$ llamadas a $A$. El estimador maximiza

$$\mathcal L(\theta)=\prod_k p_k^{h_k}(1-p_k)^{100-h_k},\qquad p_k=\sin^2\!\big((2k+1)\theta\big),$$

que **no** incluye el ruido. Es la versión estándar, la misma que usan Lal et al.'''),
("code", r'''k_all = [0] + [2 ** j for j in range(0, 8)]          # 0,1,2,4,...,128
SHOTS, TRIALS = 100, 60
circs = noise.mlae_circuits(A_ion, Q_ion, k_all, toy.ANCILLA)
p_by_model = {name: noise.good_probabilities(circs, *v, SEED) for name, v in noise.PRESETS.items()}
mlae_rows = []
for name, p in p_by_model.items():
    for K in range(1, len(k_all) + 1):
        ks = k_all[:K]
        mse, sem = noise.mlae_trials(p[:K], ks, SHOTS, TRIALS, rng, MU)
        mlae_rows.append(dict(model=name, K=K, kmax=ks[-1], Nq=noise.mlae_oracle_calls(ks, SHOTS), mse=mse, sem=sem,
                              depth_2q=noise.count_2q(A_ion) + ks[-1] * noise.count_2q(Q_ion)))
    best = min((r for r in mlae_rows if r["model"] == name), key=lambda r: r["mse"])
    print(f"{name:14s} mejor MSE = {best['mse']:.2e} con k_max = {best['kmax']} (N_q = {best['Nq']}, R_xx en el circuito más profundo = {best['depth_2q']})")
print("\nprobabilidad del estado bueno p_k (ideal frente a ion típico):")
print("  k     :", k_all)
print("  ideal :", np.round(p_by_model["ideal"], 3))
print("  típico:", np.round(p_by_model["ion típico"], 3))'''),
("code", r'''fig, ax = plt.subplots(figsize=(7.4, 4.8))
Ng = np.logspace(2, 5.6, 100)
var = core.mc_variance(toy.P_NU, toy.F_NU)
ax.loglog(Ng, var / Ng, "-", color="#777", label=r"Monte Carlo clásico $\sigma_f^2/N$")
for name in noise.PRESETS:
    rr = [r for r in mlae_rows if r["model"] == name]
    ax.errorbar([r["Nq"] for r in rr], [r["mse"] for r in rr], yerr=[r["sem"] for r in rr], fmt="o-", ms=4, lw=1.3,
                color=colors[name], label=f"MLAE, {name}")
ax.axhline((MU - 0.5) ** 2, ls=":", color="#c1121f", lw=1)
ax.text(1.3e2, (MU - 0.5) ** 2 * 1.25, r"piso $(\mu-1/2)^2$: el ruido lleva $p_k\to 1/2$", fontsize=8, color="#c1121f")
ax.set_xlabel(r"llamadas al oráculo $N_q$ (MLAE) / muestras $N$ (MC)"); ax.set_ylabel(r"MSE en $\hat\mu$")
ax.set_title("MLAE con ruido de iones atrapados (caso de juguete)"); ax.grid(True, which="both", alpha=.25); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(RES / "w4_mlae_ruido.png", bbox_inches="tight"); fig'''),
("md", r'''## 3. Sensibilidad: ¿qué fidelidad de 2 qubits hace falta?

Se barre $F_2$, con $F_1=0.9999$ y lectura 0.1 %. Para cada profundidad $K$ se calcula la **ventaja** = MSE de Monte Carlo con las mismas llamadas / MSE de MLAE. Ventaja > 1 significa que QAE gana. Se reporta la mejor ventaja sobre todas las profundidades.'''),
("code", r'''F2_list = [0.99, 0.995, 0.997, 0.998, 0.999, 0.9995, 0.9997, 0.9998, 0.9999, 0.99999]
sweep = []
for F2 in F2_list:
    p = noise.good_probabilities(circs, 0.9999, F2, 0.001, SEED)
    res = []
    for K in range(1, len(k_all) + 1):
        ks = k_all[:K]; mse, _ = noise.mlae_trials(p[:K], ks, SHOTS, 40, rng, MU)
        Nq = noise.mlae_oracle_calls(ks, SHOTS)
        res.append(dict(mse=mse, Nq=Nq, kmax=ks[-1], ventaja=(var / Nq) / mse))
    best = max(res, key=lambda r: r["ventaja"])
    sweep.append(dict(F2=F2, **best, all=res))
    print(f"F2 = {F2:.5f}: mejor ventaja = {best['ventaja']:7.2f}  con k_max = {best['kmax']:3d} (N_q = {best['Nq']:6d}, MSE = {best['mse']:.2e})")
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.loglog([1 - s["F2"] for s in sweep], [s["ventaja"] for s in sweep], "o-", color="#c1121f")
ax.axhline(1, color="#777", ls="--", lw=1); ax.text(2e-5, 1.15, "QAE = Monte Carlo", fontsize=8, color="#555")
ax.invert_xaxis(); ax.set_xlabel(r"infidelidad de 2 qubits $1-F_2$"); ax.set_ylabel("mejor ventaja MSE_MC / MSE_MLAE")
ax.set_title("¿Cuánta fidelidad hace falta para ganarle a Monte Carlo?"); ax.grid(True, which="both", alpha=.25)
fig.tight_layout(); fig.savefig(RES / "w4_barrido_fidelidad.png", bbox_inches="tight"); fig'''),
("code", r'''for name in noise.PRESETS:
    rr = [r for r in mlae_rows if r["model"] == name]
    adv = max(rr, key=lambda r: (var / r["Nq"]) / r["mse"])
    print(f"{name:14s} mejor ventaja sobre MC = {(var/adv['Nq'])/adv['mse']:8.2f} (k_max = {adv['kmax']}, N_q = {adv['Nq']})")
thr = next((s["F2"] for s in sweep if s["ventaja"] > 1), None)
print(f"\nmenor F2 del barrido con ventaja > 1: {thr}")
json.dump({"qpe": qpe_rows, "mlae": mlae_rows, "sweep": [{k: v for k, v in s.items() if k != 'all'} for s in sweep],
           "p_k": {k: v.tolist() for k, v in p_by_model.items()}, "k_all": k_all, "shots": SHOTS}, open(RES / "w4_resultados.json", "w"), indent=1)
print("Guardado en results/w4_resultados.json")'''),
("md", r'''## Conclusiones del aporte

Los números exactos están en las salidas de arriba y en `results/w4_resultados.json`.

- **QPE canónica:** el ruido despolarizante no corre los picos, solo los aplana. Con un modelo optimista o típico la moda sigue siendo correcta, pero su probabilidad cae con el número de compuertas, y con disparos finitos acaba hundida en el fondo. Con el modelo ruidoso, la fuga fuera del plano de Grover hace que la moda salte a $y=0$ ($\hat\mu=1$): un error sistemático, no solo ruido.
- **MLAE:** el ruido empuja $p_k\to1/2$, y el estimador, que no modela el ruido, se sesga. Hay una profundidad óptima: más allá de ella, más llamadas empeoran el resultado.
- **Requisito de hardware:** en este problema, MLAE solo le gana a Monte Carlo con fidelidades de 2 qubits mejores que las de los equipos actuales (ver barrido).
- **Siguiente paso:** incluir el decaimiento por ruido en la verosimilitud, por ejemplo $p_k=\tfrac12+D e^{-\gamma k}(\sin^2((2k+1)\theta)-\tfrac12)$, o usar mitigación de errores.'''),
]

for name, cells in [("semana2_circuito_juguete.ipynb", W2), ("semana3_replicacion.ipynb", W3), ("semana4_ruido_iones.ipynb", W4)]:
    nbf.write(nb(cells), OUT / name)
    print("escrito", OUT / name)
