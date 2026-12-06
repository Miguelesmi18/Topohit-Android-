# Topohit · Métricas explicadas (para defenderlas)

Esta guía es para que cualquiera del equipo pueda explicar el código, los modelos y cada gráfica sin quedarse en blanco.
Los números salen de `python 03_analisis.py` con la semilla 42 (`graficas/metricas.json`, 06/12/2026).

**La pregunta que respondemos:** ¿por qué hay niños que dejan de jugar a Topohit?

---

## 1. Cómo funciona el código, de principio a fin

Son 3 scripts que se ejecutan en orden desde la carpeta `metricas/`:

| Script | Qué hace | Por qué |
| --- | --- | --- |
| `01_playtest.py` | Descarga de la API las partidas **reales** de Infinito (63 de 17 niños) y calcula el mínimo, la media y el máximo de cada variable por dificultad (`datos/rangos.csv`) | Para que la simulación se parezca al juego de verdad |
| `02_simulacion.py` | Inventa **500 partidas** de **252 niños** con esos rangos y con la regla de frustración (`datos/sesiones_simuladas.csv`) | Con 17 niños no se puede entrenar un modelo ni ver tendencias. El reto pide simular de 200 a 500 sesiones |
| `03_analisis.py` | Inspecciona y limpia los datos. Con las partidas **reales** calcula las métricas y dibuja las 5 gráficas de datos; con las **simuladas** entrena el modelo y dibuja sus 3 gráficas (`graficas/`) | Las métricas tienen que ser de niños de verdad; el modelo necesita muchos niños para aprender |

Dentro de `03_analisis.py`, cada paso es una función:

1. `inspeccionar()` y `cargar()`: enseñan `info()`, `describe()` y `head()`, y limpian: quitan filas sin datos básicos (`dropna`),
   `session_id` repetidos, duraciones de 0 s o de más de 30 minutos, puntos o errores negativos y partidas con más de 60 errores
   por minuto (alguien aporreando la pantalla). Añaden `errores_por_minuto`. En el playtest quitan 3 partidas de prueba.
2. `tabla_jugadores()`: hace una fila por niño (con su `username`) con su **primera partida** y `returning_player` (1 si jugó 2 partidas o más).
3. `metricas_derivadas()`: calcula `player_count`, `retention_rate`, `churn_rate`, DAU, MAU…
4. `entrenar_modelo()`: entrena el árbol de decisión y lo evalúa. `comparar_modelos()` lo compara con los otros dos modelos.
5. `crear_graficas()`: dibuja las 8 gráficas.
6. `guardar_todo()`: guarda los PNG y `metricas.json`.

**El escritorio** (pantalla Métricas) usa `GolpeaTopos-Escritorio/TopohitEscritorio/Python/analisis.py`, que es una **copia exacta**
de `03_analisis.py`, a través de `metricas_escritorio.py`:

- `metricas_escritorio.py` recibe las partidas reales de la API.
- Llama a las mismas funciones y deja los PNG y `resultado.json`.
- El C# los pinta: las tarjetas arriba y, debajo de cada gráfica, el texto de cómo se lee.

**La tablet** usa `app/src/main/python/modelo_abandono.py`:

- Hace el mismo árbol con numpy, porque Chaquopy no tiene scikit-learn para 32 bits.
- Usa las mismas 6 variables y `max_depth=3`, y da los mismos números.

---

## 2. Los datos: por qué 500 sesiones y por qué son creíbles

- **Para qué sirven:** solo para **entrenar el modelo**. Las métricas y las gráficas de datos salen de las 60 partidas reales.
- **Por qué 500:** es el máximo que permite el reto. Lo importante para las gráficas de abandono son los **niños**,
  no las partidas, porque cada niño cuenta una vez, por su primera partida.
  - Antes había 401 partidas, pero solo 133 niños, porque los que volvían jugaban hasta 9 veces.
  - En el grupo «3 ayudas» había 17 niños, y por eso la gráfica de ayudas no enseñaba nada claro.
  - Ahora los que vuelven juegan de 1 a 4 partidas más. Salen **252 niños**, y el grupo más pequeño tiene 27.
- **Qué la hace creíble:**
  - Un niño medio saca la **media del playtest real**. En Fácil, la mediana de errores por minuto es 3,5, igual que en las partidas reales.
  - Como en el juego, la partida acaba al perder las vidas: los errores casi siempre valen 5 en Fácil y 3 en Normal y Difícil.
    Los niños con poca habilidad, además, tocan algún agujero vacío de más.
  - Las ayudas las piden los que lo pasan mal, y sobre todo en la primera partida.
  - Solo se juega de lunes a viernes, en horario de clase, y hay de 1 a 7 días entre partidas.
  - Se abren Normal y Difícil con los mismos puntos que en el juego (500 y 800).
  - Los puntos se calculan con las reglas del juego (`ReglasJuego.kt`):
    - topo normal 10, enfadado 25 y dorado 50;
    - con 5 aciertos seguidos (combo), los puntos valen el doble;
    - en Difícil salen más topos enfadados.

    Un niño medio en Fácil saca unos 17 puntos por topo, como en el playtest real.
- **La regla de frustración (la del reto):** si en la primera partida hace **4 errores por minuto o más** o pide **2 ayudas o más**,
  la probabilidad de no volver sube un 75 % (de 0,20 a 0,95). Si la deja a medias, sube un 15 % más.
- **Lo que hay que decir siempre:** las conclusiones sobre el abandono salen de datos **simulados**. El modelo encuentra la regla
  porque la programamos nosotros. Con las partidas de las pruebas con Educación Infantil se repetiría con niños de verdad.

---

## 3. Los modelos: cuál usamos y por qué

**Qué es un modelo de predicción:** un programa que aprende de ejemplos para adivinar algo nuevo. Aquí aprende de los niños
simulados para adivinar si un niño **volverá a jugar**, mirando solo su **primera partida**, que es lo único que sabemos de un niño nuevo.

- **y (lo que adivina):** `returning_player` (1 vuelve, 0 no).
- **X (lo que mira), 6 datos de la primera partida:** duración, puntos, errores por minuto, ayudas, si la abandonó y tiempo de reacción.
- **Entrenamiento y prueba:** aprende con el 80 % de los niños (201) y se examina con el otro 20 % (51), que no ha visto nunca.
  `stratify` hace que las dos partes tengan la misma proporción de niños que vuelven.

### El que usamos: árbol de decisión (`DecisionTreeClassifier`, `max_depth=3`)

**Cómo funciona:** es como el juego «¿Quién es quién?».

- Hace preguntas de sí o no sobre la primera partida («¿más de 4 errores por minuto?»).
- Según la respuesta, el niño baja por un lado o por otro hasta un grupo de niños parecidos.
- Si en ese grupo la mayoría volvió, predice «vuelve».

Para elegir cada pregunta, prueba todas las variables con todos los cortes posibles. Se queda con la que deja los grupos
más «puros», es decir, con casi todos los niños iguales (lo mide con el **gini**: 0 = todos iguales, 0,5 = mitad y mitad).
Nadie le dice qué preguntar: lo encuentra solo.

**Por qué `max_depth=3`:** como mucho 3 preguntas seguidas. Con más, el dibujo no se lee y el árbol empieza a «memorizar»
a los niños de entrenamiento en lugar de aprender reglas generales (eso se llama sobreajuste).

### Por qué el árbol y no los otros dos que vimos en clase

| Modelo | Cómo funciona, en una frase | accuracy | recall |
| --- | --- | --- | --- |
| **Árbol de decisión** | Preguntas de sí o no, en cadena | **0,804** | **0,789** |
| Regresión logística | Suma cada dato multiplicado por un peso y lo convierte en una probabilidad de 0 a 1 | 0,745 | 0,632 |
| Random forest | 100 árboles distintos que votan | 0,784 | 0,737 |

Con nuestros datos el árbol es el que más acierta, aunque la diferencia es pequeña (1 a 3 niños de 51).
Además, es el único que se puede **dibujar y leer**. El reto pregunta si el modelo «ha descubierto la regla de frustración»,
y con el árbol se ve a simple vista: su primera pregunta es «¿errores por minuto ≤ 3,97?».

- Con la regresión logística solo tendríamos unos pesos.
- Con el random forest serían 100 árboles imposibles de enseñar.

Los números de la tabla salen de `comparar_modelos()` y se pueden repetir.

---

## 4. Los resultados del modelo (51 niños de prueba)

La **matriz de confusión** cuenta aciertos y fallos en 4 casillas:

| | Dice «no vuelve» | Dice «vuelve» |
| --- | --- | --- |
| **No volvió (32)** | 26 ✔ (verdaderos negativos) | 6 ✘ (falsos positivos) |
| **Volvió (19)** | 4 ✘ (falsos negativos) | 15 ✔ (verdaderos positivos) |

Todos los indicadores salen de esas 4 casillas:

| Indicador | Qué mide | Cuenta | Valor |
| --- | --- | --- | --- |
| accuracy | De todos los niños, cuántos acierta | (26 + 15) / 51 | **0,804** |
| precision | Cuando dice «vuelve», cuántas veces es verdad | 15 / (15 + 6) | **0,714** |
| recall | De los que vuelven de verdad, cuántos encuentra | 15 / (15 + 4) | **0,789** |

**Importancia de las variables** (suman 1):

- errores por minuto: **0,80**
- puntos: 0,13
- ayudas: 0,06
- reacción: 0,01
- las demás: 0

---

## 5. Las gráficas, una a una

Las conclusiones **no** salen en la pantalla «Mètriques», porque el reto lo prohíbe. Allí solo se explica qué muestra la gráfica
y cómo se lee. Las conclusiones están aquí y en los comentarios de `03_analisis.py`.

### 1. ¿Cuánto dura una partida? (`duracion.png`, histograma)
- **Qué muestra:** eje X, la duración en segundos, por tramos; eje Y, cuántas partidas duran eso.
- **Cómo se lee:** la barra más alta es la duración más habitual.
- **Conclusión (partidas reales):**
  - Duran de 14 s a algo más de 3 minutos, con una media de 82 s y la mitad por debajo de 68 s: partidas cortas, a la medida de un niño de Infantil.
  - Las muy cortas son niños que pierden las vidas enseguida o salen a medias.

### 2. ¿Más toques dan más puntos? (`toques_puntos.png`, dispersión)
- **Qué muestra:** cada punto es una partida. Eje X, los toques en la pantalla (`n_attempts` = aciertos + errores); eje Y, los puntos.
  El color es la dificultad: verde Fácil, ámbar Normal y rojo Difícil (lo dice el pie de la gráfica).
- **Cómo se lee:** si los puntos suben hacia la derecha, más toques dan más puntos.
- **Conclusión (partidas reales):**
  - Sí: a más toques, más puntos (correlación de 0,90), porque cada topo suma.
  - Los colores van mezclados: con 60 partidas todavía no se nota que en Difícil cada toque valga más (unos 15 puntos por toque en las tres),
    aunque según `ReglasJuego.kt` allí salen más topos enfadados (25 puntos).

### 3. ¿Cuántos niños juegan cada día? (`actividad_diaria.png`, línea)
- **Qué muestra:** cada punto es un día de clase; su altura, los niños distintos que jugaron ese día (DAU).
- **Cómo se lee:** si la línea sube, ese día jugaron más niños.
- **Conclusión (partidas reales):**
  - En octubre y noviembre juega 1 niño casi todos los días (las pruebas del equipo); los picos de 3 a 5 niños son los días de playtest
    (10-11/11, 25/11 y 1/12).
  - DAU/MAU = 0,20: cada niño juega pocos días al mes.

### 4. ¿En qué dificultad se dejan las partidas a medias? (`abandonadas_dificultad.png`, barras de 0 a 100 %)
- **Qué muestra:** de cada 100 partidas de cada dificultad, cuántas se dejan a medias desde la pausa.
- **Cómo se lee:** cuanto más alta la barra, más se abandona.
  El eje va siempre de 0 a 100 % para no exagerar diferencias pequeñas.
- **Conclusión (partidas reales):**
  - Se abandona poco: Fácil 12 %, Normal 13 % y Difícil 0 %.
  - Normal es donde más se deja a medias: es el salto de 3 a 6 agujeros.

### 5. ¿Cuántas partidas juega cada niño? (`partidas_por_nino.png`, barras) ⭐ la más importante
- **Qué muestra:** los niños, agrupados por las partidas que han jugado en total (1, 2, 3, 4 y 5 o más).
  El total de niños (17 reales) es el 100 %. Cada barra es el % de ese total que hay en su grupo; encima sale el % y,
  entre paréntesis, cuántos niños son. Todas las barras juntas suman 100 %.
- **Cómo se lee:** la barra de «1» son los niños que **no han vuelto** (churn); las demás, los que sí.
  El eje va de 0 a 100 %.
- **Por qué no hay barra de 0 partidas:** el análisis solo recibe partidas, y un niño que no ha jugado nunca no tiene ninguna.
- **Conclusión (partidas reales):**
  - Solo 1 de los 17 niños (6 %) jugó una vez y no volvió; los demás juegan de 2 a 5 partidas o más (3,5 de media).
  - **Ojo:** casi todos son compañeros que prueban el juego, así que aquí casi no hay abandono.
  - El que no volvió hizo 40,8 errores por minuto en su primera partida: justo el caso de la regla de frustración.
  - Por qué se van lo estudia el modelo con las sesiones simuladas (gráficas 6 a 8). Las cifras por grupo de ayudas y de errores están en `CONCLUSIONES.md`.

### 6. Modelo: aciertos y fallos (`matriz_confusion.png`)
- **Qué muestra:** los 51 niños de prueba en 4 casillas. Filas: lo que pasó de verdad; columnas: lo que dijo el modelo.
- **Cómo se lee:** la diagonal (26 y 15) son los aciertos; las otras dos casillas (6 y 4), los fallos.
- **Conclusión:** acierta 41 de 51 niños (4 de cada 5) solo con su primera partida.

### 7. Modelo: ¿qué datos usa para decidir? (`importancias.png`)
- **Qué muestra:** una barra por dato de la primera partida; su largo es cuánto lo usa el árbol (de 0 a 1).
- **Cómo se lee:** la barra más larga es el dato que más pesa.
- **Conclusión:**
  - El 80 % del peso está en los **errores por minuto**, la variable principal de la regla de frustración.
  - Los puntos (0,13) y las ayudas (0,06) pesan poco. Los niños que piden muchas ayudas suelen ser también los que hacen pocos
    puntos, así que esas dos variables le dan al árbol casi la misma información, y a veces usa una y a veces la otra.

### 8. Modelo: el árbol de decisión (`arbol.png`)
- **Qué muestra:** las preguntas que ha aprendido. En cada caja:
  - la pregunta;
  - `samples`: los niños de entrenamiento que llegan;
  - `value`: cuántos [no vuelven, vuelven];
  - `class`: lo que predice.
- **Cómo se lee:**
  - Se empieza arriba. Si la respuesta es sí (True), se baja a la izquierda; si es no (False), a la derecha.
  - Azul: la mayoría vuelve. Naranja: la mayoría no vuelve.
- **Conclusión:**
  - Primera pregunta: «¿errores por minuto ≤ 3,97?». Es casi exactamente la regla programada (4 errores por minuto).
    - Por la derecha (más de 3,97) casi todos acaban en «no vuelve»: de 103 niños, solo vuelven 6.
    - Por la izquierda (menos de 4 errores por minuto), los que además hacen más de 1324 puntos forman el grupo más grande
      que vuelve (59 de 68).
  - Más abajo aparece «¿ayudas ≤ 1,5?», la otra mitad de la regla (2 ayudas): con 2 ayudas o más, «no vuelve».
  - **El modelo ha descubierto la regla de frustración él solo**, sobre todo la de los errores por minuto.

---

## 6. Preguntas que puede hacer el evaluador

- **¿Por qué datos simulados?** Solo para el modelo: con 17 niños reales no puede aprender, y el reto pide simular de 200 a 500 sesiones con los rangos del playtest.
  Las métricas y las gráficas de datos son de las partidas reales de la base de datos.
- **¿No es trampa que el modelo encuentre una regla que habéis puesto vosotros?** Es justo lo que pide el reto: comprobar que el modelo
  es capaz de descubrirla. Sirve para validar el método; las conclusiones reales llegarán con datos reales.
- **¿Por qué la primera partida?** Porque es lo único que sabemos de un niño nuevo, y lo que queremos es avisar **antes** de que se vaya.
- **¿Por qué errores *por minuto* y no errores?** Porque en Infinito la partida acaba al perder las vidas: casi todos tienen 5 errores en Fácil.
  Lo que cambia es **lo rápido** que los hacen. 5 errores en 30 s es frustración; en 3 minutos, no.
- **¿Por qué el árbol pregunta por los puntos si la regla no habla de puntos?** Porque los niños que lo pasan mal hacen pocos puntos
  **y** piden ayudas a la vez. Para el árbol, «pocos puntos» y «muchas ayudas» señalan a los mismos niños, y a veces usa una
  pista y a veces la otra. Por eso las ayudas salen con poca importancia, aunque con 2 ayudas no vuelva el 90 % (`CONCLUSIONES.md`).
- **¿Qué es `random_state=42`?** Una semilla: hace que el «azar» salga siempre igual, para que cualquiera pueda repetir los mismos números.
- **¿Qué mejoraríais del juego?** Ver `CONCLUSIONES.md`:
  - una primera partida más amable;
  - ayuda automática si falla seguido;
  - un tutorial la primera vez;
  - un paso intermedio entre Fácil y Normal.
