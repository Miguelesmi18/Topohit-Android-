# Topohit · Conclusiones de las métricas (para la presentación técnica)

El PDF del reto pide que las conclusiones vayan en la **presentación técnica**, no en la vista «Mètriques».
Salen de `03_analisis.py` con la semilla 42 (datos del 06/12/2026). La explicación de cada gráfica y de los modelos está en
[`EXPLICACION.md`](EXPLICACION.md).

## De dónde salen los datos

- **Métricas y gráficas de datos: partidas reales** de la base de datos (`datos/playtest.csv`, descargadas con
  `01_playtest.py`). Son 63 partidas de Infinito de 17 niños; la limpieza quita 3 de prueba con más de 1 error por segundo
  (por ejemplo, 394 errores en 129 s). Quedan **60 partidas**.
- **Modelo: sesiones simuladas.** Con 17 niños no se puede entrenar, y el reto pide simular. Son 500 sesiones de 252 niños,
  con los rangos del playtest, los puntos del juego (`ReglasJuego.kt`) y la regla de frustración del reto (4 o más errores
  por minuto o 2 o más ayudas en la primera partida suben un 75 % la probabilidad de no volver).
- **Ojo:** casi todos los niños reales son compañeros que han probado el juego, así que casi no hay abandono. Las conclusiones
  sobre **por qué** se van salen de la simulación: el modelo encuentra las reglas que programamos. Hay que repetirlo con las
  partidas de las pruebas con Educación Infantil.

## Qué hacen los jugadores (partidas reales)

| Métrica | Valor |
| --- | --- |
| Jugadores (`player_count`) | 17 |
| Vuelven a jugar (`retention_rate`) | 94,1 % (16 jugadores) |
| Solo juegan una vez (`churn_rate`) | 5,9 % (1 jugador) |
| Duración media de la partida (`average_session_length`) | 82 s |
| Partidas por jugador | 3,5 |
| DAU medio / MAU medio | 1,6 / 7,7 (DAU/MAU = 0,20) |
| Partidas abandonadas desde la pausa | 10 % |
| Ayudas por partida | 0,07 |

**Por dificultad:**

| | Partidas | Abandonadas | Duración | Puntos | Puntos por toque | Errores por minuto | Reacción |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fácil | 26 | 12 % | 79 s | 1152 | 15,0 | **6,3** | 609 ms |
| Normal | 23 | **13 %** | 89 s | 1218 | 14,0 | 3,8 | 601 ms |
| Difícil | 11 | 0 % | 72 s | 1085 | 15,3 | 1,9 | 576 ms |

- **Dónde se quedan:** 3 de los 17 niños no pasan de Fácil, 8 llegan como mucho a Normal y 6 llegan a Difícil.
- **Fácil es donde más se falla:** 6,3 errores por minuto, por encima de los 4 de la regla de frustración, y la reacción más
  lenta. Es donde empiezan y donde se decide si vuelven.
- **Normal es donde más se deja la partida a medias** (13 %): es el salto de 3 a 6 agujeros.
- **El único niño que no ha vuelto** hizo 40,8 errores por minuto en su primera partida: justo el caso de la regla de frustración.
  4 de los 17 niños empezaron con 4 errores por minuto o más.
- **Cada toque vale lo mismo en todas las dificultades** (unos 15 puntos), aunque según `ReglasJuego.kt` en Difícil salen más
  topos enfadados. Con 60 partidas todavía no se nota.
- **Correlaciones:** más toques dan más puntos (0,90) y las partidas largas también (0,75); reaccionar rápido da más puntos
  (−0,44). Casi no se han pedido ayudas (4 partidas con 1 ayuda), así que todavía no se puede ver su efecto con datos reales.

## Por qué dejan de jugar (sesiones simuladas)

| En la primera partida… | No vuelven |
| --- | --- |
| Menos de 2 errores por minuto | 33 % |
| De 2 a 4 errores por minuto | 29 % |
| De 4 a 6 errores por minuto | **94 %** |
| 6 o más errores por minuto | **93 %** |
| 0 ayudas / 1 ayuda | 46 % / 56 % |
| 2 ayudas / 3 o más | **90 % / 94 %** |

Todos los grupos tienen 27 niños o más.

**Modelo** (`DecisionTreeClassifier`, profundidad 3, 201 jugadores para entrenar y 51 para probar):

- accuracy 0,804, precision 0,714 y recall 0,789;
- matriz de confusión: de los 32 que no vuelven acierta 26; de los 19 que vuelven acierta 15;
- la variable que más pesa es, con diferencia, **errores por minuto (0,80)**; después, puntos (0,13) y ayudas (0,06);
- la regresión logística (0,745) y el random forest (0,784) aciertan un poco menos, y además no se pueden dibujar.

**¿El modelo ha descubierto las reglas de frustración?** Sí:

- La primera pregunta del árbol es «¿errores por minuto ≤ 3,97?»: los 4 errores por minuto que programamos.
- Más abajo aparece «¿ayudas ≤ 1,5?», es decir, las 2 ayudas de la regla.
- Las ayudas pesan menos en el modelo porque los que piden ayuda también hacen pocos puntos, y el árbol a veces usa los puntos
  en su lugar. Aun así, si agrupamos a los niños por ayudas, con 2 o más no vuelve el 90 % (tabla de arriba).

## Propuestas para mejorar el juego

1. **Primera partida más amable (dificultad).** El abandono se decide en la primera partida en Fácil.
   - Que el primer minuto vaya más lento, con los topos más rato fuera.
   - Que los primeros errores no quiten vida: así nadie llega a 4 errores por minuto antes de entender el juego.
2. **Ayuda antes de que la pidan (ayudas).** Pedir 2 ayudas ya es señal de abandono. Si un niño falla seguido o pide ayuda
   2 veces, enseñar solo la animación de «toca el topo» y bajar la velocidad un momento.
3. **Tutorial antes de la primera partida (tutoriales).** Ahora «Cómo jugar» solo sale si se pulsa el botón «?» del menú.
   Enseñarlo solo la primera vez, con un topo de práctica que no quita vidas.
4. **Un paso entre Fácil y Normal (niveles).** En las partidas reales, Normal es donde más se deja la partida a medias (13 %):
   pasa de 3 a 6 agujeros.
   - El tutor ya puede bajar los 500 puntos para abrir Normal si un niño se atasca.
   - Normal podría empezar más lento (aceleración desde el escritorio).
5. **Volver cada día (retención).** DAU/MAU de 0,20 en las partidas reales: cada niño juega pocos días al mes.
   - La clasificación total y el aviso de «¡Has desbloqueado…!» ayudan.
   - Se podría añadir un reto del día.

## Siguiente paso

Repetir `01_playtest.py` → `02_simulacion.py` → `03_analisis.py` cuando haya partidas de las pruebas con Educación Infantil
(ahora ya se guardan las ayudas, `help_clicks`) y comprobar si las conclusiones se mantienen con niños de verdad.
