"""Integral de resonancia del U-238 (sec. 3.2): resonancia de 6.674 eV, Breit–Wigner de un nivel.

I_R = ∫ σ_a(E)/E dE  en [E0 - 10Γ, E0 + 10Γ],  σ_a(E) = σ_max f(E),
f(E) = (Γ/2)² / ((E-E0)² + (Γ/2)²)   (forma normalizada al pico, f(E0) = 1).

Discretización: 256 bins uniformes en energía (8 qubits), P(x) ∝ 1/E_x,
mu = Σ P(x) f(x)  e  I_R = mu * C_phys,  C_phys = σ_max ΔE Σ 1/E_x.
"""
import numpy as np

E0 = 6.674          # eV
GAMMA = 0.02452     # eV, ancho total
SIGMA_MAX = 21600.0 # b
N_QUBITS_E = 8
N_BINS = 2 ** N_QUBITS_E


def grid():
    Emin, Emax = E0 - 10 * GAMMA, E0 + 10 * GAMMA
    dE = (Emax - Emin) / N_BINS
    E = Emin + (np.arange(N_BINS) + 0.5) * dE
    return E, dE


def problem():
    """Devuelve P(x), f(x), mu, C_phys e I_R exactos del problema discretizado."""
    E, dE = grid()
    P = (1 / E) / np.sum(1 / E)
    f = (GAMMA / 2) ** 2 / ((E - E0) ** 2 + (GAMMA / 2) ** 2)
    mu = float(P @ f)
    C_phys = SIGMA_MAX * dE * np.sum(1 / E)
    return P, f, mu, C_phys, mu * C_phys


def initial_state():
    """ψ = A|0> analítico (512 componentes). Auxiliar = qubit 8 (el más significativo):
    índice x       -> auxiliar |0>, amplitud sqrt(P(x)(1 - f(x)))
    índice 256 + x -> auxiliar |1>, amplitud sqrt(P(x) f(x))
    """
    P, f, *_ = problem()
    return np.concatenate([np.sqrt(P * (1 - f)), np.sqrt(P * f)]).astype(complex)


def good_mask():
    return np.arange(2 * N_BINS) >= N_BINS


def ry_tree_angles(P):
    """Ángulos del árbol binario de R_y (ec. 5): θ = 2 arcsin sqrt(P(hijo derecho)/P(padre)).

    Se devuelven por nivel; el nivel l tiene 2^l rotaciones (255 en total para 8 qubits).
    """
    levels = []
    probs = np.asarray(P)
    n = int(np.log2(len(probs)))
    for l in range(n):
        blocks = probs.reshape(2 ** l, -1)
        half = blocks.shape[1] // 2
        right = blocks[:, half:].sum(axis=1)
        parent = blocks.sum(axis=1)
        levels.append(2 * np.arcsin(np.sqrt(np.divide(right, parent, out=np.zeros_like(right), where=parent > 0))))
    return levels


def integral_reference(n_points=2_000_001):
    """La integral continua (regla de Simpson), para comparar con la suma discreta del paper."""
    Emin, Emax = E0 - 10 * GAMMA, E0 + 10 * GAMMA
    E = np.linspace(Emin, Emax, n_points)
    g = SIGMA_MAX * (GAMMA / 2) ** 2 / ((E - E0) ** 2 + (GAMMA / 2) ** 2) / E
    h = E[1] - E[0]
    return h / 3 * (g[0] + g[-1] + 4 * g[1:-1:2].sum() + 2 * g[2:-1:2].sum())
