"""Pruebas rápidas de la biblioteca contra los números del paper. Correr desde la raíz del proyecto."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from qiskit.quantum_info import Operator
from qae_nuclear import SEED, core, toy, resonance

ok = True
def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""))

# Caso de juguete
th1, th01, th11, alphas = toy.tree_angles()
check("ángulos del árbol", np.allclose([th1, th01, th11], [1.982, 1.911, 1.714], atol=1e-3), f"{th1:.4f} {th01:.4f} {th11:.4f}")
check("ángulos del auxiliar", np.allclose(alphas, [0, 1.231, 1.911, np.pi], atol=1e-3), str(np.round(alphas, 4)))
psi = toy.initial_state()
mask = toy.good_mask()
check("P(auxiliar=1) = 2/3", abs(np.sum(np.abs(psi[mask]) ** 2) - 2 / 3) < 1e-12)
probs_nu = [np.sum(np.abs(psi[[nu, nu + 4]]) ** 2) for nu in range(4)]
check("distribución de ν cargada", np.allclose(probs_nu, toy.P_NU), str(np.round(probs_nu, 4)))
Qc = toy.Q_matrix()
Qs = core.grover_from_state(psi, mask)
check("Q del circuito = Q analítica", np.allclose(Qc, Qs, atol=1e-10))
lam = np.linalg.eigvals(Qc)
theta = np.arcsin(np.sqrt(2 / 3))
targets = [-np.exp(2j * theta), -np.exp(-2j * theta)]
check("autovalores -e^{±2iθ} presentes", all(np.min(np.abs(lam - t)) < 1e-9 for t in targets))

# QPE: circuito frente a método espectral (m = 4)
m = 4
Pex = core.qpe_distribution(Qc, psi, m)
counts = toy.counts_to_array(toy.run_counts(toy.qpe_circuit(toy.build_A(), Qc, m), 200_000, SEED), m)
tvd = 0.5 * np.abs(counts / counts.sum() - Pex).sum()
check("QPE circuito ≈ método espectral (TVD)", tvd < 0.01, f"TVD={tvd:.4f}")
ymode = int(np.argmax(Pex))
print("     m=4 moda y =", ymode, " mû =", round(float(core.decode(ymode, m)), 4), " ν̄ =", round(3 * float(core.decode(ymode, m)), 4))

# Prueba de QPE con la compuerta T: φ = 1/8 -> y = 1
from qiskit import QuantumCircuit
prepX = QuantumCircuit(1); prepX.x(0)
Tm = np.diag([1, np.exp(1j * np.pi / 4)])
ct = toy.counts_to_array(toy.run_counts(toy.qpe_circuit(prepX, Tm, 3), 1000, SEED), 3)
check("QPE de la compuerta T da y = 1", ct[1] == 1000, str(ct))

# Resonancia
P, f, mu, C, IR = resonance.problem()
check("I_R ≈ 120.69 b (paper)", abs(IR - 120.69) < 0.01, f"{IR:.4f}")
check("I_R discreto ≈ integral continua", abs(IR - resonance.integral_reference()) < 0.01)
print(f"     DISCREPANCIA documentada: mu = {mu:.5f} y C_phys = {C:.1f} b con las fórmulas del paper; "
      f"el paper imprime 0.07648 y ≈1578 b (mismo producto).")
print("     integral continua (Simpson):", round(resonance.integral_reference(), 4), "b")
psiR = resonance.initial_state()
QR = core.grover_from_state(psiR, resonance.good_mask())
check("Q de la resonancia es unitaria", np.allclose(QR @ QR.conj().T, np.eye(512), atol=1e-10))
m = 14
PR = core.qpe_distribution(QR, psiR, m)
y = int(np.argmax(PR))
muh = float(core.decode(y, m))
print(f"     m=14: y={y}, mû={muh:.5f}, I_R={muh*C:.2f} b, error rel={abs(muh*C-IR)/IR*100:.3f}%, SE={(muh-mu)**2:.3e}")
check("m=14: error relativo de I_R < 0.1 % (paper: 0.03 %)", abs(muh * C - IR) / IR < 1e-3)
print("\nTODO OK" if ok else "\nHAY FALLOS")
