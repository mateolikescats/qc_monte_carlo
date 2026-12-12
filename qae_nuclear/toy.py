"""Caso de juguete (sec. 3.1): número medio de neutrones por fisión.

ν ∈ {0,1,2,3} con P = (0.1, 0.2, 0.3, 0.4), f(ν) = ν/3, mu = 2/3 y ν̄ = 3 mu = 2.0.
Qubits del sistema: q0 (LSB) y q1 (MSB) codifican ν; q2 es el auxiliar (estado bueno = |1>).
"""
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import RYGate, QFTGate, UnitaryGate
from qiskit.quantum_info import Operator, Statevector
from qiskit_aer import AerSimulator

P_NU = np.array([0.1, 0.2, 0.3, 0.4])
NU = np.arange(4)
F_NU = NU / 3.0
MU_TRUE = float(P_NU @ F_NU)          # 2/3
NUBAR_TRUE = 3 * MU_TRUE              # 2.0
ANCILLA = 2


def tree_angles():
    """Ángulos del árbol binario de R_y (etapa 1) y de las rotaciones del auxiliar (etapa 2)."""
    th1 = 2 * np.arcsin(np.sqrt(P_NU[2] + P_NU[3]))
    th01 = 2 * np.arcsin(np.sqrt(P_NU[1] / (P_NU[0] + P_NU[1])))
    th11 = 2 * np.arcsin(np.sqrt(P_NU[3] / (P_NU[2] + P_NU[3])))
    alphas = 2 * np.arcsin(np.sqrt(F_NU))
    return th1, th01, th11, alphas


def build_A():
    """Operador A: carga P(ν) (árbol de R_y) y codifica f(ν) en la amplitud del auxiliar."""
    th1, th01, th11, alphas = tree_angles()
    qc = QuantumCircuit(3, name="A")
    qc.ry(th1, 1)                                               # P(q1=1) = 0.7
    qc.append(RYGate(th01).control(1, ctrl_state=0), [1, 0])    # P(q0=1 | q1=0) = 2/3
    qc.append(RYGate(th11).control(1, ctrl_state=1), [1, 0])    # P(q0=1 | q1=1) = 4/7
    for nu in range(4):                                         # R_y(α_ν) en q2 controlada por |ν>
        if alphas[nu] > 0:
            # ctrl_state=ν: el bit 0 de ν corresponde a q0 y el bit 1 a q1 (orden de Qiskit).
            qc.append(RYGate(alphas[nu]).control(2, ctrl_state=nu), [0, 1, 2])
    return qc


def build_Q(A):
    """Q = A S0 A^dagger S_chi como circuito (el primer operador aplicado es S_chi)."""
    n = A.num_qubits
    qc = QuantumCircuit(n, name="Q")
    qc.z(n - 1)                        # S_chi = I - 2|1><1| en el auxiliar = Z
    qc.compose(A.inverse(), inplace=True)
    qc.x(range(n))                     # S0 = I - 2|000><000| = X⊗3 · CCZ · X⊗3
    qc.h(n - 1)
    qc.mcx(list(range(n - 1)), n - 1)
    qc.h(n - 1)
    qc.x(range(n))
    qc.compose(A, inplace=True)
    return qc


def initial_state():
    return Statevector(build_A()).data


def good_mask(n=3, ancilla=ANCILLA):
    idx = np.arange(2 ** n)
    return ((idx >> ancilla) & 1) == 1


def controlled_matrix(U):
    """|0><0|⊗I + |1><1|⊗U con el control como primer qubit de la lista (bit menos significativo)."""
    d = U.shape[0]
    P0 = np.array([[1, 0], [0, 0]])
    P1 = np.array([[0, 0], [0, 1]])
    return np.kron(np.eye(d), P0) + np.kron(U, P1)


def qpe_circuit(A, Umat, m, measure=True):
    """QPE canónica: m qubits de conteo, U^(2^k) controlada por el qubit k y QFT inversa.

    U^(2^k) se obtiene con k cuadrados sucesivos de la matriz, como en el paper.
    """
    n = A.num_qubits
    qc = QuantumCircuit(m + n, m if measure else 0)
    system = list(range(m, m + n))
    qc.compose(A, system, inplace=True)
    qc.h(range(m))
    U = np.array(Umat, dtype=complex)
    for k in range(m):
        qc.append(UnitaryGate(controlled_matrix(U), label=f"c-Q^{2**k}"), [k] + system)
        U = U @ U
    qc.append(QFTGate(m).inverse(), range(m))
    if measure:
        qc.measure(range(m), range(m))
    return qc


def run_counts(qc, shots, seed):
    sim = AerSimulator(seed_simulator=seed)
    tqc = transpile(qc, sim, seed_transpiler=seed)
    return sim.run(tqc, shots=shots).result().get_counts()


def counts_to_array(counts, m):
    arr = np.zeros(2 ** m, dtype=int)
    for key, v in counts.items():
        arr[int(key.replace(" ", ""), 2)] += v
    return arr


def Q_matrix():
    return Operator(build_Q(build_A())).data
