# Estimación cuántica de amplitud frente a Monte Carlo en física nuclear: replicación y efecto del ruido de iones atrapados

**Mateo Quiceno** · Proyecto de replicación, Computación cuántica · Prof. Alcides Montoya Cañola · Diciembre de 2026

*Código y datos: github.com/mateolikescats/qc_monte_carlo. Todos los valores salen de `results/` (semilla 2026) y se reproducen con `scripts/run_all.py`.*

## Resumen

Repliqué la estimación cuántica de amplitud (QAE) basada en QPE de Miao, Jin y Sone (arXiv:2607.10772) para dos cantidades nucleares. En el caso de juguete, $\bar\nu$, el circuito completo en Qiskit Aer ($m=2$–16) da pendientes de $-1.96$ (QAE) y $-0.99$ (Monte Carlo), y $\hat{\bar\nu}=2.00005$ con $m=16$. En la integral de resonancia del U-238 reproduje $I_R=120.69$ b, y con $m=14$ obtuve $\hat I_R=120.74$ b, un error de 0.040 % frente al 0.03 % del paper. También encontré una inconsistencia en la separación $\mu$/$C_{\rm phys}$ que imprime el paper. Como aporte compilé el caso de juguete a compuertas nativas de iones atrapados, con ruido despolarizante. La moda de la QPE canónica resiste el ruido típico hasta $m=6$, pero su peso cae de 0.47 a 0.06. Con fidelidad de 2 qubits de 99 % la fuga fuera del plano de Grover produce $\hat\mu=1$. MLAE sin modelo de ruido solo supera a Monte Carlo cuando $F_2\ge99.95\,\%$.

## 1. Introducción

Monte Carlo es el método de referencia en física de reactores: estima un valor esperado promediando muestras aleatorias, y su error cuadrático medio cae como $\sigma_f^2/N$. Diez veces más precisión cuesta cien veces más historias de partículas. La estimación cuántica de amplitud (QAE; Brassard et al., 2002) promete un error cuadrático que cae como $1/T^2$ en el número $T$ de llamadas al oráculo, es decir, una ventaja cuadrática (Montanaro, 2015).

Miao, Jin y Sone (arXiv:2607.10772) demuestran esa ventaja en un simulador de Qiskit para dos cantidades nucleares: el número medio de neutrones por fisión $\bar\nu$ y la integral de resonancia del U-238. Elegí este paper por tres razones:

- conecta un algoritmo cuántico central (QPE) con una cantidad de ingeniería nuclear real;
- es pequeño y se puede replicar en una semana;
- deja abierta la pregunta práctica que el propio paper menciona como trabajo futuro: qué pasa en hardware ruidoso.

El aporte de este trabajo responde esa pregunta para un computador de iones atrapados.

## 2. Modelo y métodos

### 2.1 Codificación

Toda cantidad se escribe como $\mu=\sum_xP(x)f(x)$, con $f\in[0,1]$. El operador $A$ carga $\sqrt{P(x)}$ en un registro y $\sqrt{f(x)}$ en la amplitud de un qubit auxiliar:

$$A|0\rangle=\sum_x\sqrt{P(x)}|x\rangle\big(\sqrt{1-f(x)}|0\rangle_a+\sqrt{f(x)}|1\rangle_a\big),\qquad\mu=\sin^2\theta.$$

### 2.2 Operador de Grover y QPE

El operador de Grover es $Q=AS_0A^\dagger S_\chi$, con $S_0=I-2|0\rangle\langle0|$ y $S_\chi=I-2\Pi_{\rm bueno}$. Son dos reflexiones, así que $Q$ es una rotación de ángulo $2\theta$ en el plano que contiene a $A|0\rangle$. Con esta convención sus autovalores son $-e^{\pm2i\theta}$. En el caso de un qubit, $A=R_y(2\theta)$ y la cuenta da $Q=-R_y(4\theta)=-e^{-i2\theta\sigma_y}$.

La QPE con $m$ qubits de conteo aplica $Q^{2^k}$ controlada por el qubit $k$ y luego la QFT inversa. Usa $T=2^m-1$ llamadas a $Q$. La distribución del registro tiene dos picos en $y/2^m=\tfrac12\pm\theta/\pi$, y la moda se decodifica como $\hat\theta=\pi|y/2^m-\tfrac12|$, $\hat\mu=\sin^2\hat\theta$, con

$$|\hat\mu-\mu|\le\frac{\pi|\sin2\theta|}{T}+\frac{\pi^2}{T^2}.$$

### 2.3 Casos de estudio

- **Juguete:** $\nu\in\{0,1,2,3\}$, $P=(0.1,0.2,0.3,0.4)$, $f=\nu/3$, $\mu=2/3$. $A$ es un árbol binario de $R_y$ (ángulos 1.982, 1.911 y 1.714 rad) seguido de $R_y(2\arcsin\sqrt{\nu/3})$ en el auxiliar, controladas por $|\nu\rangle$. Se simula el circuito completo en Qiskit Aer con $m=2$–16 y 8192 disparos.
- **U-238:** resonancia de 6.674 eV con $\Gamma=0.02452$ eV y $\sigma_{a,\max}=21\,600$ b, en $[E_0\pm10\Gamma]$ y 256 bins. $P(x)\propto1/E_x$ y $f$ es la Breit–Wigner normalizada al pico. Entonces $I_R=\mu\,C_{\rm phys}$, con $C_{\rm phys}=\sigma_{\max}\Delta E\sum_x1/E_x$.
  - Como en el paper, $A|0\rangle$ (512 componentes) se construye analíticamente y $Q=(I-2|\psi\rangle\langle\psi|)\,{\rm diag}(s)$.
  - La QPE se calcula exactamente: se diagonaliza $Q$ con la descomposición de Schur y la suma sobre potencias se evalúa con una FFT.
  - Este método se validó contra el circuito del caso de juguete.
- **Monte Carlo:** 200 repeticiones por cada $N$. Los conteos se toman de una multinomial, que es equivalente a muestrear $N$ veces.

### 2.4 Aporte: ruido de iones atrapados

- **Compilación:** el caso de juguete se compiló a la base nativa de iones, $\{R_x,R_y,R_z,R_{xx}\}$, donde $R_{xx}$ es la compuerta de Mølmer–Sørensen y $R_z$ es virtual. $Q$ controlada se construyó controlando solo las dos reflexiones, porque $AA^\dagger=I$ cuando el control está apagado.
- **Ruido:** despolarizante en compuertas de 1 y 2 qubits, fijado por su fidelidad media ($\lambda=(1-F)d/(d-1)$), más error de lectura. Se usaron cuatro modelos: ideal, optimista, típico y ruidoso.
- **Estimadores:** QPE canónica, y MLAE (Suzuki et al., 2020) con $k\in\{0,1,2,4,\dots\}$, 100 disparos por circuito y costo $N_q=\sum100(2k+1)$.
- **Simulación:** las probabilidades se calculan exactamente con matriz densidad, y los disparos se muestrean de forma binomial con semilla fija.

## 3. Replicación

### 3.1 Caso de juguete

El operador $A$ carga exactamente $P(\nu)$ y da $P(\text{auxiliar}=1)=2/3$. El circuito de $Q$ coincide con la fórmula de rango 1 hasta $10^{-10}$, y sus autovalores son $-e^{\pm2i\theta}$ más tres $+1$ y tres $-1$ fuera del plano de Grover. La QPE pasó la prueba de la compuerta $T$ ($y=1$ en todos los disparos).

![Figura 1. Circuito de QPE del caso de juguete con $m=4$: 4 qubits de conteo, 2 de sistema y 1 auxiliar.](../results/w2_fig1_circuito_m4.png)

Con $m=4$ (Fig. 1 del paper) la moda es $y=3$ o $13$ (son gemelas), lo que da $\hat\mu=0.6913$ y $\hat{\bar\nu}=2.074$. La distancia de variación total entre el histograma del circuito y la distribución espectral es de ~0.01, que es ruido de muestreo con 8192 disparos.

En el barrido $m=2$–16 (Fig. 2), el $\hat\mu$ del circuito coincide con el de la moda analítica en los 15 valores de $m$. Las pendientes ajustadas son $-1.96$ para QAE y $-0.99$ para Monte Carlo.

![Figura 2. Caso de juguete: error cuadrático frente al costo. QAE (circuito completo, 8192 disparos) frente a Monte Carlo (200 repeticiones por $N$).](../results/w3_fig2_juguete.png)

### 3.2 U-238

La Fig. 3 reproduce la Fig. 3 del paper. Con $m=14$:

- $\hat\mu=0.07604$, $\hat I_R=120.74$ b;
- error relativo 0.040 %, SE $=9.4\times10^{-10}$;
- Monte Carlo necesitaría $N=\sigma_f^2/\mathrm{SE}\approx3.6\times10^7$ muestras para el mismo error, es decir, $N/T\approx2200$.

![Figura 3. Resonancia de 6.674 eV del U-238: error cuadrático en $\hat\mu$ frente al costo. El error de QAE baja en escalones porque la moda cae en una malla de ángulos.](../results/w3_fig3_u238.png)

### 3.3 Tabla de replicación

| Cantidad | Paper | Obtenido |
|---|---|---|
| Juguete: θ1, θ01, θ11 (rad) | 1.982, 1.911, 1.714 | 1.982, 1.911, 1.714 |
| Juguete: α1, α2, α3 (rad) | 1.23, 1.91, π | 1.231, 1.911, 3.142 |
| Juguete: μ̂ del circuito = moda analítica (m = 2–16) | sí, en todos | 15/15 |
| Juguete: ν̄ estimado con m = 16 | no reportado | 2.00005 |
| Juguete: pendiente QAE / MC | −2 / −1 | −1.96 / −0.99 |
| U-238: μ_true | 0.07648 | 0.07601 |
| U-238: C_phys (b) | ≈ 1578 | 1587.9 |
| U-238: I_R verdadero (b) | 120.69 | 120.69 |
| U-238: μ̂ con m = 14 | 0.07645 | 0.07604 |
| U-238: Î_R con m = 14 (b) | 120.65 | 120.74 |
| U-238: error relativo con m = 14 | 0.03 % | 0.040 % |
| U-238: SE en μ̂ con m = 14 | 6.86e-10 | 9.39e-10 |
| U-238: N equivalente de MC | ≈ 49 400 000 | ≈ 35 600 000 |
| U-238: razón N/T | ≈ 3016 | ≈ 2175 |
| U-238: pendiente QAE / MC | −2 / −1 | −2.04 / −1.00 |

### 3.4 Discrepancias

1. **$\mu_{\rm true}$ y $C_{\rm phys}$.** Las fórmulas escritas en el paper dan 0.07601 y 1587.9 b, y el paper imprime 0.07648 y 1578 b. Ambos productos dan 120.69 b, que además coincide con la integral continua (Simpson, 120.695 b). Ninguna variante razonable de la malla reproduce la separación impresa (bordes de bin, `linspace`, espectro uniforme o ventana de $\pm9.95\Gamma$). Lo atribuyo a una errata o a una normalización no descrita.
2. **0.03 % frente a 0.040 %.** Las dos cifras son la misma precisión: la moda solo puede tomar valores en una malla de paso $\sim\pi/2^m$ en $\theta$, y desplazar $\mu$ en $5\times10^{-4}$ cambia el escalón en que cae.
3. **$N/T$.** Depende de un único SE que salta por escalones, así que la cifra exacta (2175 frente a 3016) no es robusta. Su orden de magnitud sí lo es. Además, las conclusiones del paper dicen "un orden de magnitud", mientras que su sección 3.2 dice "tres órdenes". Los datos apoyan los tres órdenes.

## 4. Aporte propio: ruido de iones atrapados

### 4.1 Costo en compuertas

Compilado a $\{R_x,R_y,R_z,R_{xx}\}$:

- $A$ usa 16 compuertas $R_{xx}$, $Q$ usa 37 y $Q$ controlada usa 46.
- Controlar solo las reflexiones reduce $Q$ controlada de unas 560 a 46 compuertas.
- La QPE completa con $m=4$ ya tiene 718 compuertas $R_{xx}$, y con $m=6$ tiene 2938.

### 4.2 QPE canónica con ruido

| Modelo ($F_2$) | Moda correcta hasta | P(picos) con $m=4$ | P(picos) con $m=6$ (ideal 0.469) | Fuga con $m=4$ |
|---|---|---|---|---|
| ideal | $m=6$ | 0.943 | 0.469 | 0.003 |
| optimista (99.9 %) | $m=5$ (con $m=6$ cae en el bin vecino) | 0.555 | 0.154 | 0.084 |
| típico (99.7 %) | $m=6$ | 0.246 | 0.063 | 0.144 |
| ruidoso (99.0 %) | nunca: moda en $y\approx0$ | 0.135 | 0.034 | 0.147 |

El ruido despolarizante no corre los picos: los aplana hacia una distribución uniforme. Por eso la moda sigue siendo correcta mientras el pico sobresalga del fondo de $1/M$. Pero hay un segundo efecto, la **fuga**. El ruido saca al estado del plano de Grover, y fuera de él $Q$ tiene autovalores $\pm1$, que la QPE lee como $y=0$ ($\hat\mu=1$) o $y=M/2$ ($\hat\mu=0$). Con $F_2=99\,\%$ esa fuga domina y la QPE devuelve $\hat\mu\approx1$, un error sistemático y no aleatorio.

![Figura 4. QPE canónica con ruido de iones ($m=2$–6): probabilidad en los picos correctos (izquierda) y probabilidad de fuga a $y=0$ o $M/2$ (derecha), frente al número de compuertas $R_{xx}$.](../results/w4_qpe_ruido.png)

### 4.3 MLAE con ruido (Fig. 5)

- **Ideal:** MLAE alcanza un MSE de $3\times10^{-8}$ con $N_q=51\,900$, unas 70 veces mejor que Monte Carlo con el mismo costo.
- **Con ruido:** $p_k$ tiende a ½ al crecer $k$ (con el modelo típico, $p_{64}=0.500$ cuando el valor ideal es 0.429). El estimador, que supone $p_k=\sin^2((2k+1)\theta)$, se sesga hacia el piso $(\mu-\tfrac12)^2=0.028$, que el modelo ruidoso alcanza.
- **Ventaja sobre Monte Carlo** (mejor valor sobre todas las profundidades): 0.74 con el modelo optimista, 0.57 con el típico y 0.28 con el ruidoso. Ninguno gana. Incluso sin amplificación ($k=0$), las 16 compuertas $R_{xx}$ de $A$ y el error de lectura ya sesgan la estimación.

![Figura 5. MLAE con los cuatro modelos de ruido frente a Monte Carlo con el mismo número de llamadas (60 repeticiones por punto; barras: error estándar).](../results/w4_mlae_ruido.png)

### 4.4 Barrido de fidelidad (Fig. 6)

Con $F_1=0.9999$ y lectura de 0.1 %, la mejor ventaja sobre Monte Carlo es:

| $F_2$ | 0.99 | 0.995 | 0.998 | 0.999 | 0.9995 | 0.9997 | 0.9999 | 0.99999 |
|---|---|---|---|---|---|---|---|---|
| Mejor ventaja | 0.38 | 0.36 | 0.44 | 0.60 | 1.45 | 3.8 | 5.7 | 8.4 |

**El umbral está entre 99.9 % y 99.95 %.** Es mejor que el ≈99.5–99.9 % de los equipos actuales. Además, la ventaja con ruido (≤ 8) queda lejos del ×70 ideal.

![Figura 6. Mejor ventaja de MLAE sobre Monte Carlo (máximo sobre la profundidad) frente a la infidelidad de 2 qubits.](../results/w4_barrido_fidelidad.png)

## 5. Discusión

- **Costo real con disparos.** El paper cuenta $T=2^m-1$ llamadas, que es el costo de *una* ejecución de QPE. Esa es la cantidad que garantiza el teorema: una sola ejecución cae dentro de la cota con probabilidad $\ge8/\pi^2$. Pero toma 8192 disparos para encontrar la moda. Contando esos disparos, el U-238 con $m=14$ cuesta $8192\times16\,383\approx1.3\times10^8$ llamadas, más que las $3.6\times10^7$ muestras de Monte Carlo equivalentes. La ventaja es real si se usan pocas ejecuciones (por ejemplo, la mediana de 5 a 10), pero es menor que el $N/T$ que se reporta.
- **Límites del simulador.**
  - Las probabilidades con ruido se calcularon exactamente (matriz densidad) y los disparos se muestrearon de forma binomial, lo que es equivalente a disparos reales.
  - El modelo de ruido es despolarizante: no incluye errores coherentes, calentamiento del modo de movimiento, desfase dependiente del tiempo ni diafonía.
  - La compilación es la de Qiskit, no la de un fabricante, y supone conectividad total.
- **Límites del método.** El U-238 no se puede llevar a compuertas en esta escala (9 qubits de sistema, 255 rotaciones del árbol y 256 rotaciones con 8 controles), como reconoce el paper. El aporte con ruido se hizo solo en el caso de juguete.
- **Presentación del paper.** Sus Figs. 2 y 3 usan dos ejes horizontales con escalas distintas para $T$ y $N$. Aquí se dibujaron sobre un solo eje de costo, lo que hace la comparación más directa.

## 6. Conclusiones

- **Replicación:** la ventaja cuadrática de QAE sobre Monte Carlo es exactamente la diferencia entre acumular fase coherentemente (error $\propto1/T$, límite de Heisenberg) y promediar ensayos independientes (error $\propto1/\sqrt N$). La replicación la confirma en ambos casos del paper.
- **Ruido:** esa ventaja es frágil. Con fidelidades de iones actuales, ni la QPE canónica ni MLAE estándar le ganan a Monte Carlo en este problema, y el ruido introduce sesgos sistemáticos, no solo dispersión. Para ganar hace falta $F_2\gtrsim99.95\,\%$, o una verosimilitud que modele el decaimiento, o corrección de errores.
- **Qué cambiaría:** contaría el costo incluyendo los disparos desde el principio y probaría una MLAE con modelo de ruido, $p_k=\tfrac12+De^{-\gamma k}(\sin^2((2k+1)\theta)-\tfrac12)$.

## 7. Referencias

1. J. Miao, M. Jin, A. Sone, *Demonstrating Quadratic Monte Carlo Speedup via Quantum Amplitude Estimation: Nuclear Engineering Examples*, arXiv:2607.10772 (2026).
2. G. Brassard, P. Høyer, M. Mosca, A. Tapp, *Quantum Amplitude Amplification and Estimation*, Contemp. Math. 305, 53–74 (2002).
3. A. Montanaro, *Quantum speedup of Monte Carlo methods*, Proc. R. Soc. A 471, 20150301 (2015).
4. Y. Suzuki et al., *Amplitude estimation without phase estimation*, Quantum Inf. Process. 19, 75 (2020).
5. A. Lal, A. Khan, R. Lineswala, A. Chopra, *Maximum-Likelihood Amplitude Estimation for Quantum Monte Carlo Integration on Trapped-Ion Hardware*, arXiv:2609.25992 (2026).
6. K. Mølmer, A. Sørensen, *Multiparticle entanglement of hot trapped ions*, Phys. Rev. Lett. 82, 1835 (1999).
7. S. F. Mughabghab, *Atlas of Neutron Resonances*, 5.ª ed., Elsevier (2006).
8. Qiskit 2.6.3 y Qiskit Aer 0.18.4; NumPy 2.5.5; SciPy 1.18.1.
