"""Aporte propio (semana 4): QAE bajo ruido de iones atrapados.

Modelo de ruido inspirado en iones atrapados:
  * Base nativa: rotaciones de 1 qubit (rx, ry, rz) y Mølmer–Sørensen (rxx).
  * rz es "virtual" (cambio de fase del láser): sin error.
  * Despolarización en rx/ry (1 qubit) y en rxx (2 qubits), fijada por la fidelidad media de compuerta.
  * Error de lectura simétrico, aplicado de forma analítica a las probabilidades.

Para un canal despolarizante E(ρ) = (1-λ)ρ + λ I/d, la fidelidad media es F = 1 - λ(d-1)/d,
así que λ = (1-F) d/(d-1), con d = 2 (1 qubit) o d = 4 (2 qubits).
"""
import numpy as np
from scipy.optimize import minimize_scalar
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error

ION_BASIS = ["rx", "ry", "rz", "rxx"]

# (fidelidad 1 qubit, fidelidad 2 qubits, error de lectura): órdenes de magnitud de equipos recientes.
PRESETS = {
    "ideal": (1.0, 1.0, 0.0),
    "ion optimista": (0.99999, 0.999, 0.001),
    "ion típico": (0.9998, 0.997, 0.003),
    "ion ruidoso": (0.9995, 0.990, 0.010),
}


def depol_param(F, d):
    return (1 - F) * d / (d - 1)


def ion_noise_model(F1, F2):
    nm = NoiseModel(basis_gates=ION_BASIS)
    if F1 < 1:
        nm.add_all_qubit_quantum_error(depolarizing_error(depol_param(F1, 2), 1), ["rx", "ry"])
    if F2 < 1:
        nm.add_all_qubit_quantum_error(depolarizing_error(depol_param(F2, 4), 2), ["rxx"])
    return nm


def to_ion_basis(qc, seed, level=3):
    return transpile(qc, basis_gates=ION_BASIS, optimization_level=level, seed_transpiler=seed)


def controlled_Q(A):
    """Q controlada barata: c-Q = A (c-S0) A^dagger (c-S_chi).

    Si el control está en |0>, A A^dagger = I, así que solo hay que controlar las dos
    reflexiones, no A ni A^dagger. Qubit 0 = control, qubits 1..n = sistema.
    """
    n = A.num_qubits
    qc = QuantumCircuit(n + 1, name="cQ")
    sys_q = list(range(1, n + 1))
    qc.cz(0, n)                                   # c-S_chi: Z controlado en el auxiliar
    qc.compose(A.inverse(), sys_q, inplace=True)
    qc.x(sys_q)                                   # c-S0 = X · (Z multicontrolada) · X
    qc.h(n)
    qc.mcx([0] + sys_q[:-1], n)
    qc.h(n)
    qc.x(sys_q)
    qc.compose(A, sys_q, inplace=True)
    return qc


def count_2q(qc):
    return qc.count_ops().get("rxx", 0)


def readout(p1, e):
    """Error de lectura simétrico sobre un bit: P(leer 1) = p1(1-e) + (1-p1)e."""
    return p1 * (1 - e) + (1 - p1) * e


def readout_register(P, m, e):
    """Aplica un error de lectura independiente a cada uno de los m bits de un registro."""
    if e == 0:
        return P
    T = P.reshape([2] * m)
    for axis in range(m):
        T = (1 - e) * T + e * np.flip(T, axis=axis)
    return T.reshape(-1)


# ---------- MLAE: estimación de amplitud por máxima verosimilitud (Suzuki et al. 2020) ----------

def mlae_circuits(A_ion, Q_ion, ks, ancilla):
    """Un circuito Q^k A|0> por cada k, con save_probabilities sobre el qubit auxiliar."""
    circs = []
    for k in ks:
        qc = QuantumCircuit(A_ion.num_qubits)
        qc.compose(A_ion, inplace=True)
        for _ in range(k):
            qc.compose(Q_ion, inplace=True)
        qc.save_probabilities([ancilla])
        circs.append(qc)
    return circs


def good_probabilities(circs, F1, F2, e_read, seed):
    """Probabilidad exacta (matriz densidad) de medir el estado bueno, con ruido y lectura."""
    sim = AerSimulator(method="density_matrix", noise_model=ion_noise_model(F1, F2), seed_simulator=seed)
    res = sim.run(circs, shots=1).result()
    p1 = np.array([res.data(i)["probabilities"][1] for i in range(len(circs))])
    return readout(np.clip(p1, 0, 1), e_read)


def mlae_estimate(ks, hits, shots):
    """Maximiza la verosimilitud  Π_k p_k^{h_k} (1-p_k)^{N-h_k},  p_k = sin²((2k+1)θ)."""
    ks = np.asarray(ks)
    hits = np.asarray(hits)

    def nll(th):
        p = np.clip(np.sin((2 * ks + 1) * th) ** 2, 1e-12, 1 - 1e-12)
        return -np.sum(hits * np.log(p) + (shots - hits) * np.log(1 - p))

    grid = np.linspace(1e-6, np.pi / 2 - 1e-6, 20 * (2 * ks.max() + 1) * 50 + 1)
    p = np.clip(np.sin(np.outer(2 * ks + 1, grid)) ** 2, 1e-12, 1 - 1e-12)
    ll = hits @ np.log(p) + (shots - hits) @ np.log(1 - p)
    t0 = grid[np.argmax(ll)]
    dt = grid[1] - grid[0]
    t = minimize_scalar(nll, bounds=(max(t0 - 2 * dt, 0), min(t0 + 2 * dt, np.pi / 2)), method="bounded").x
    return np.sin(t) ** 2


def mlae_oracle_calls(ks, shots):
    """Convención de Suzuki et al.: cada disparo de Q^k A|0> cuesta 2k+1 llamadas a A."""
    return int(np.sum(shots * (2 * np.asarray(ks) + 1)))


def mlae_trials(p_good, ks, shots, trials, rng, mu_true):
    """Repite MLAE `trials` veces muestreando binomialmente desde las probabilidades exactas."""
    errs = []
    for _ in range(trials):
        hits = rng.binomial(shots, p_good)
        errs.append((mlae_estimate(ks, hits, shots) - mu_true) ** 2)
    return np.mean(errs), np.std(errs) / np.sqrt(trials)


# ---------- QPE canónica con ruido (caso de juguete, compuertas reales) ----------

def noisy_qpe_distribution(A, Q, m, F1, F2, e_read, seed):
    """Distribución del registro de QPE con Q controlada a nivel de compuertas y ruido de iones."""
    n = A.num_qubits
    cQ = to_ion_basis(controlled_Q(A), seed)
    A_ion = to_ion_basis(A, seed)
    qc = QuantumCircuit(m + n)
    system = list(range(m, m + n))
    qc.compose(A_ion, system, inplace=True)
    qc.h(range(m))
    for k in range(m):
        for _ in range(2 ** k):
            qc.compose(cQ, [k] + system, inplace=True)
    qc.append(QFTGate(m).inverse(), range(m))
    qc = to_ion_basis(qc, seed, level=1)   # las piezas ya están optimizadas; nivel 1 basta y es rápido
    n2q = count_2q(qc)
    qc.save_probabilities(list(range(m)))
    sim = AerSimulator(method="density_matrix", noise_model=ion_noise_model(F1, F2), seed_simulator=seed)
    P = np.array(sim.run(qc, shots=1).result().data(0)["probabilities"])
    return readout_register(P / P.sum(), m, e_read), n2q
