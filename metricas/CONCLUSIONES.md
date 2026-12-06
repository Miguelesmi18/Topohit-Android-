# Topohit · Conclusiones de las métricas (para la presentación técnica)

El PDF del reto pide que las conclusiones vayan en la **presentación técnica**, no en la vista «Mètriques».
Salen de `03_analisis.py` con la semilla 42 (datos del 06/12/2026). La explicación de cada gráfica y de los modelos está en
[`EXPLICACION.md`](EXPLICACION.md).

## De dónde salen los datos

- **Métricas y gráficas de datos: partidas reales** de la base de datos (`datos/playtest.csv`, descargadas con
  `01_playtest.py`). Son 70 partidas de Infinito de 20 niños; la limpieza quita 3 de prueba con más de 1 error por segundo
  (por ejemplo, 394 errores en 129 s). Quedan **67 partidas**.
- **Modelo: sesiones simuladas.** Con 20 niños no se puede entrenar, y el reto pide simular. Son 500 sesiones de 266 niños,
  con los rangos del playtest, los puntos del juego (`ReglasJuego.kt`) y la regla de frustración del reto (4 o más errores
  por minuto o 2 o más ayudas en la primera partida suben un 75 % la probabilidad de no volver).
- **Ojo:** casi todos los niños reales son compañeros que han probado el juego, así que casi no hay abandono. Las conclusiones
  sobre **por qué** se van salen de la simulación: el modelo encuentra las reglas que programamos. Hay que repetirlo con las
  partidas de las pruebas con Educación Infantil.

## Qué hacen los jugadores (partidas reales)

| Métrica | Valor |
| --- | --- |
| Jugadores (`player_count`) | 20 |
| Vuelven a jugar (`retention_rate`) | 85,0 % (17 jugadores) |
| Solo juegan una vez (`churn_rate`) | 15,0 % (3 jugadores) |
| Duración media de la partida (`average_session_length`) | 75 s |
| Partidas por jugador | 3,4 |
| DAU medio / MAU medio | 1,6 / 8,7 (DAU/MAU = 0,19) |
| Partidas abandonadas desde la pausa | 12 % |
| Ayudas por partida | 0,06 |

**Por dificultad:**

| | Partidas | Abandonadas | Duración | Puntos | Puntos por toque | Errores por minuto | Reacción |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fácil | 30 | **17 %** | 72 s | 1049 | 15,2 | **5,4** | 619 ms |
| Normal | 26 | 12 % | 81 s | 1110 | 14,1 | 3,3 | 612 ms |
| Difícil | 11 | 0 % | 72 s | 1085 | 15,3 | 1,9 | 576 ms |

- **Dónde se quedan:** 5 de los 20 niños no pasan de Fácil, 9 llegan como mucho a Normal y 6 llegan a Difícil.
- **Fácil es donde más se falla y más se deja a medias:** 5,4 errores por minuto (por encima de los 4 de la regla de
  frustración), la reacción más lenta y un 17 % de partidas sin acabar. Es donde empiezan y donde se decide si vuelven.
- **Los 3 niños que no han vuelto:** uno hizo 40,8 errores por minuto en su primera partida (justo el caso de la regla de
  frustración); los otros dos jugaron sin errores, y uno salió al segundo de empezar. 4 de los 20 niños empezaron con
  4 errores por minuto o más.
- **Cada toque vale lo mismo en todas las dificultades** (unos 15 puntos), aunque según `ReglasJuego.kt` en Difícil salen más
  topos enfadados. Con 67 partidas todavía no se nota.
- **Correlaciones:** más toques dan más puntos (0,91) y las partidas largas también (0,79); reaccionar rápido da más puntos
  (−0,45). Casi no se han pedido ayudas (4 partidas con 1 ayuda), así que todavía no se puede ver su efecto con datos reales.

## Por qué dejan de jugar (sesiones simuladas)

| En la primera partida… | No vuelven |
| --- | --- |
| Menos de 2 errores por minuto | 23 % |
| De 2 a 4 errores por minuto | 18 % |
| De 4 a 6 errores por minuto | **92 %** |
| 6 o más errores por minuto | **95 %** |
| 0 ayudas / 1 ayuda | 44 % / 62 % |
| 2 ayudas / 3 o más | **90 % / 100 %** |

Todos los grupos tienen 22 niños o más.

**Modelo** (`DecisionTreeClassifier`, profundidad 3, 212 jugadores para entrenar y 54 para probar):

- accuracy 0,870, precision 0,800 y recall 0,842;
- matriz de confusión: de los 35 que no vuelven acierta 31; de los 19 que vuelven acierta 16;
- las variables que más pesan son **errores por minuto (0,79)** y **ayudas (0,15)**: las dos de la regla de frustración;
- la regresión logística acierta menos (0,796); el random forest, 1 niño más de 54 (0,889), pero no se puede dibujar.

**¿El modelo ha descubierto las reglas de frustración?** Sí:

- La primera pregunta del árbol es «¿errores por minuto ≤ 3,97?»: los 4 errores por minuto que programamos.
- La segunda, por la izquierda, es «¿ayudas ≤ 1,5?»: las 2 ayudas de la regla. Con 2 ayudas o más, no vuelve ninguno
  (8 de 8 niños de entrenamiento).

## Propuestas para mejorar el juego

1. **Primera partida más amable (dificultad).** El abandono se decide en la primera partida en Fácil.
   - Que el primer minuto vaya más lento, con los topos más rato fuera.
   - Que los primeros errores no quiten vida: así nadie llega a 4 errores por minuto antes de entender el juego.
2. **Ayuda antes de que la pidan (ayudas).** Pedir 2 ayudas ya es señal de abandono. Si un niño falla seguido o pide ayuda
   2 veces, enseñar solo la animación de «toca el topo» y bajar la velocidad un momento.
3. **Tutorial antes de la primera partida (tutoriales).** Ahora «Cómo jugar» solo sale si se pulsa el botón «?» del menú.
   Enseñarlo solo la primera vez, con un topo de práctica que no quita vidas.
4. **Que más niños lleguen a Difícil (niveles).** En las partidas reales, 14 de los 20 niños se quedan en Fácil o en Normal,
   que pasa de 3 a 6 agujeros.
   - El tutor ya puede bajar los 500 puntos para abrir Normal si un niño se atasca.
   - Normal podría empezar más lento (aceleración desde el escritorio).
5. **Volver cada día (retención).** DAU/MAU de 0,19 en las partidas reales: cada niño juega pocos días al mes.
   - La clasificación total y el aviso de «¡Has desbloqueado…!» ayudan.
   - Se podría añadir un reto del día.

## Siguiente paso

Repetir `01_playtest.py` → `02_simulacion.py` → `03_analisis.py` cuando haya partidas de las pruebas con Educación Infantil
(ahora ya se guardan las ayudas, `help_clicks`) y comprobar si las conclusiones se mantienen con niños de verdad.
