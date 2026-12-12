# Semana 1 · Nota: modelo, parámetros y dudas

**Paper:** Miao, Jin y Sone, arXiv:2607.10772 (2026), *Demonstrating Quadratic Monte Carlo Speedup via Quantum Amplitude Estimation: Nuclear Engineering Examples*.

## Modelo

Toda cantidad de Monte Carlo se escribe como $\mu=\mathbb E[f(X)]=\sum_x P(x)f(x)$, con $f\in[0,1]$. Monte Carlo la estima con error cuadrático medio $\sigma_f^2/N$. QAE la codifica en un qubit auxiliar:

$$A|0\rangle=\sum_x\sqrt{P(x)}\,|x\rangle\big(\sqrt{1-f(x)}\,|0\rangle_a+\sqrt{f(x)}\,|1\rangle_a\big),\qquad \mu=\sin^2\theta .$$

El operador de Grover $Q=A\,S_0\,A^\dagger S_\chi$ (con $S_0=I-2|0\rangle\langle0|$ y $S_\chi=I-2\Pi_{\rm bueno}$) rota $2\theta$ en un plano y tiene autovalores $-e^{\pm2i\theta}$.

La QPE con $m$ qubits usa $T=2^m-1$ llamadas a $Q$, mide $y$ y estima $\hat\theta=\pi|y/2^m-\tfrac12|$, $\hat\mu=\sin^2\hat\theta$. El error cumple $|\hat\mu-\mu|\le\pi|\sin2\theta|/T+\pi^2/T^2$, así que el error cuadrático baja como $1/T^2$, frente a $1/N$ en Monte Carlo.

## Parámetros

| Caso | Parámetros |
|---|---|
| Juguete ($\bar\nu$) | $P=(0.1,0.2,0.3,0.4)$, $f(\nu)=\nu/3$, $\mu=2/3$; 2 qubits de estado + 1 auxiliar; árbol de $R_y$: $\theta_1=1.982$, $\theta_{01}=1.911$, $\theta_{11}=1.714$; auxiliar: $\alpha_\nu=2\arcsin\sqrt{\nu/3}$; $m=2$–16, 8192 disparos, moda |
| U-238 | $E_0=6.674$ eV, $\Gamma=0.02452$ eV, $\sigma_{a,\max}=21\,600$ b, $[E_0\pm10\Gamma]$; 256 bins (8 qubits) + 1 auxiliar; $P\propto1/E$; $f$ = Breit–Wigner normalizada al pico; $I_R=\mu\,C_{\rm phys}$; $m=2$–14 |

## Dudas y cómo se resolvieron

1. **Signo de $Q$:** el paper no pone el signo menos delante, así que los picos aparecen en $\tfrac12\pm\theta/\pi$. Eso cambia la fórmula de decodificación.
2. **Simulación del U-238:** construyen $A|0\rangle$ analíticamente y simulan la QPE con la descomposición espectral de $Q$ más FFT, porque la preparación del estado a nivel de compuertas es demasiado costosa.
3. **Duda abierta:** con las fórmulas del paper sale $\mu=0.07601$ y $C_{\rm phys}=1587.9$ b, pero el paper imprime 0.07648 y 1578 b. El producto ($I_R=120.69$ b) coincide en ambos casos. Lo documento como discrepancia.
4. **Duda abierta:** el paper no da el número de repeticiones del Monte Carlo empírico. Aquí uso 200 por cada $N$.

## Criterio de paso

Poder explicar sin mirar el paper:
- por qué $Q$ es una rotación: dos reflexiones forman una rotación;
- por qué la QPE devuelve $\theta$: $A|0\rangle$ es una mezcla de los dos autovectores de $Q$ con fases $\tfrac12\pm\theta/\pi$;
- por qué la ventaja es cuadrática: la fase se acumula coherentemente durante $T$ usos, lo que da el límite de Heisenberg en lugar del ruido de disparo.
