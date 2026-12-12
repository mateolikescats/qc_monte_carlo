"""Piezas comunes: decodificación, cota de error, operador de Grover, QPE exacta y Monte Carlo.

Convenciones del paper (arXiv:2607.10772, sec. 2):
    Q = A S0 A^dagger S_chi,  S0 = I - 2|0><0|,  S_chi = I - 2 * (proyector del estado bueno)
    Autovalores de Q: -e^{±2iθ}, con mu = sin^2 θ  ->  picos en y/M = 1/2 ± θ/π
    Decodificación (ec. 2): θ̂ = π |y/M - 1/2|,  mû = sin^2 θ̂
    Llamadas al oráculo: T = 2^m - 1
"""
import numpy as np
from scipy.linalg import schur


def decode(y, m):
    """Ec. 2 del paper: resultado medido y (entero) -> estimación de mu."""
    M = 2 ** m
    theta = np.pi * np.abs(np.asarray(y) / M - 0.5)
    return np.sin(theta) ** 2


def qae_bound(mu, T):
    """Ec. 3 del paper: |mû - mu| <= π|sin 2θ|/T + π²/T²."""
    theta = np.arcsin(np.sqrt(mu))
    T = np.asarray(T, dtype=float)
    return np.pi * np.abs(np.sin(2 * theta)) / T + np.pi ** 2 / T ** 2


def grover_from_state(psi, good_mask):
    """Q = (I - 2|ψ><ψ|) diag(s), con s = -1 en los estados buenos (como en la sec. 3.2).

    Es lo mismo que A S0 A^dagger S_chi, porque A S0 A^dagger = I - 2|ψ><ψ| cuando ψ = A|0>.
    """
    psi = np.asarray(psi, dtype=complex)
    s = np.where(good_mask, -1.0, 1.0)
    return np.diag(s).astype(complex) - 2 * np.outer(psi, psi.conj() * s)


def qpe_distribution(Q, psi, m, tol=1e-14):
    """Distribución exacta del registro de QPE, sin compuertas (método de la sec. 3.2).

    1. Descomposición de Schur de Q (para Q unitaria es una diagonalización con
       autovectores ortonormales, también cuando hay autovalores repetidos).
    2. Amplitud del resultado y:  (1/M) Σ_t e^{-2πi t y/M} Q^t ψ
       = Σ_k c_k |v_k> g_k(y),  con g_k(y) = (1/M) Σ_t λ_k^t e^{-2πi t y/M}.
    3. g_k se calcula para todos los y a la vez con una FFT sobre t ("batched").
    4. P(y) = Σ_k |c_k|² |g_k(y)|²  (los v_k son ortonormales, no hay términos cruzados).
    """
    Tmat, Z = schur(np.asarray(Q, dtype=complex), output="complex")
    lam = np.diag(Tmat)
    c = Z.conj().T @ np.asarray(psi, dtype=complex)
    w = np.abs(c) ** 2
    keep = w > tol
    M = 2 ** m
    t = np.arange(M)
    X = np.exp(1j * np.outer(np.angle(lam[keep]), t))   # λ_k^t, una fila por autovector
    G = np.fft.fft(X, axis=1) / M                        # G[k, y] = g_k(y)
    P = (w[keep, None] * np.abs(G) ** 2).sum(axis=0)
    return P / P.sum()


def sample_mode(P, shots, rng):
    """Simula `shots` mediciones del registro y devuelve el resultado más frecuente (la moda)."""
    counts = rng.multinomial(shots, P)
    return int(np.argmax(counts)), counts


def mc_variance(probs, values):
    """σ_f² = E[f²] - E[f]² para una variable discreta."""
    probs, values = np.asarray(probs), np.asarray(values)
    mu = probs @ values
    return probs @ values ** 2 - mu ** 2


def mc_mse(probs, values, N_list, trials, rng):
    """Monte Carlo clásico: MSE empírico de la media muestral para cada N.

    Muestrear N veces una variable discreta equivale a sacar los conteos de una
    multinomial, lo que permite N grandes sin guardar todas las muestras.
    """
    probs, values = np.asarray(probs), np.asarray(values)
    mu = probs @ values
    out = []
    for N in N_list:
        counts = rng.multinomial(int(N), probs, size=trials)
        est = counts @ values / N
        out.append(np.mean((est - mu) ** 2))
    return np.array(out)
