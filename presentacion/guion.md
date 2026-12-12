# Guion de la presentación (10 minutos + 5 de preguntas)

Ocho diapositivas, alrededor de 75 segundos cada una. Las figuras están en `results/`.

## 1. Título y pregunta (0:00–0:45)

- **Título:** "QAE frente a Monte Carlo en física nuclear: replicación y efecto del ruido de iones atrapados".
- **Pregunta guía:** ¿puede un computador cuántico calcular un valor esperado nuclear con menos muestras que Monte Carlo, y sobrevive esa ventaja al ruido real?

## 2. Por qué importa (0:45–2:00)

- Monte Carlo domina en física de reactores, pero su error baja como $1/\sqrt N$: 10 veces más precisión cuesta 100 veces más historias.
- QAE promete un error que baja como $1/T$.
- El paper: Miao, Jin y Sone (2026), dos casos, $\bar\nu$ y la integral de resonancia del U-238.

## 3. La idea en una diapositiva (2:00–3:30)

- $A|0\rangle$ pone $\mu$ en la amplitud de un qubit auxiliar: $\mu=\sin^2\theta$.
- $Q=AS_0A^\dagger S_\chi$ es la composición de dos reflexiones, es decir, una rotación. Para un qubit, $Q=-R_y(4\theta)$.
- La QPE lee el ángulo: los picos aparecen en $y/M=\tfrac12\pm\theta/\pi$.
- **Mostrar** `w2_histograma_m4.png`.
- **Frase clave:** "acumular la fase coherentemente es el límite de Heisenberg; promediar monedas es el ruido de disparo".

## 4. Circuito del caso de juguete (3:30–4:30)

- **Mostrar** `w2_fig1_circuito_m4.png`: el árbol de $R_y$ con ángulos 1.982, 1.911 y 1.714, y las rotaciones del auxiliar.
- Validaciones: la prueba de la compuerta $T$ y la coincidencia del circuito con el método espectral.

## 5. Replicación (4:30–6:30)

- **Mostrar** `w3_fig2_juguete.png` y `w3_fig3_u238.png`: pendientes de −1.96 y −2.04 para QAE frente a −1 para Monte Carlo.
- Tabla corta:
  - $I_R=120.69$ b reproducido;
  - con $m=14$, error de 0.040 % frente al 0.03 % del paper;
  - $N/T\sim10^3$.
- **Discrepancia:** la separación $\mu$/$C_{\rm phys}$ del paper no sale de sus propias fórmulas, aunque el producto coincide.

## 6. Aporte: iones atrapados (6:30–8:30)

- Base nativa: $R_x, R_y, R_z$ y Mølmer–Sørensen. $Q$ cuesta 37 compuertas $R_{xx}$, y la QPE con $m=6$ casi 3000.
- **Mostrar** `w4_qpe_ruido.png`. El ruido aplana los picos sin moverlos, y la fuga fuera del plano de Grover produce $\hat\mu=1$ con $F_2=99\,\%$.
- **Mostrar** `w4_mlae_ruido.png`: MLAE ideal es unas 70 veces mejor que Monte Carlo, pero con ruido se sesga hacia $p_k\to\tfrac12$.

## 7. ¿Cuánta fidelidad hace falta? (8:30–9:30)

- **Mostrar** `w4_barrido_fidelidad.png`: el umbral para ganarle a Monte Carlo está en $F_2\approx99.95\,\%$.
- Los equipos actuales están en ≈99.5–99.9 %.

## 8. Conclusiones (9:30–10:00)

- La ventaja cuadrática se replica.
- En hardware actual no sobrevive sin modelar el ruido o corregir errores.
- **Trabajo futuro:** MLAE con modelo de decaimiento, y contar el costo incluyendo los disparos.

## Preguntas probables y respuestas cortas

- **¿Por qué el paper usa 8192 disparos si la teoría dice que basta uno?** Para encontrar la moda con certeza en el simulador. La garantía teórica es por ejecución, con probabilidad $\ge8/\pi^2$. Contando los disparos, la ventaja del U-238 desaparece. Con pocas ejecuciones y la mediana, se recupera.
- **¿Por qué los picos están en ½ ± θ/π y no en ±θ/π?** Porque $Q$ se define sin el signo menos, así que sus autovalores son $-e^{\pm2i\theta}$. El $-1$ es una fase global que la QPE sí ve, porque $Q$ va controlada.
- **¿Por qué no hiciste el U-238 a nivel de compuertas?** Requiere 255 rotaciones del árbol y 256 compuertas $R_y$ con 8 controles sobre 9 qubits. El propio paper lo descarta y usa el método espectral, que validé en el caso de juguete.
- **¿Es realista tu modelo de ruido?** Es una cota simple: despolarizante más lectura, con fidelidades de órdenes de magnitud de equipos recientes. No incluye errores coherentes ni calentamiento del modo de movimiento.
- **¿Qué tiene de nuclear?** Las cantidades: $\bar\nu$ y la integral de resonancia son entradas de cálculos de reactores que hoy se obtienen con Monte Carlo.
