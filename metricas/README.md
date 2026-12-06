# Topohit · Métricas (reto «Mètriques dels jocs»)

Pipeline en Python que intenta responder a **por qué dejan de jugar los niños**. Solo usa el modo Infinito.

- **Para entender y defender el código, los modelos y cada gráfica: [`EXPLICACION.md`](EXPLICACION.md).**
- Las conclusiones y las propuestas para la presentación técnica: [`CONCLUSIONES.md`](CONCLUSIONES.md).

Se ejecuta desde esta carpeta, en este orden:

| Script | Qué hace | Salida |
| --- | --- | --- |
| `01_playtest.py` | Descarga las partidas reales de Infinito de la API (`GET api/sesiones/todas` con el usuario `profe`, con su `username`) y saca el mínimo, la media y el máximo de cada variable por dificultad | `datos/playtest.csv`, `datos/rangos.csv` |
| `02_simulacion.py` | Genera **500 sesiones** (266 niños) con esos rangos y con la regla de frustración | `datos/sesiones_simuladas.csv` |
| `03_analisis.py` | Inspecciona y limpia los datos; calcula las métricas derivadas y las gráficas de datos con las **partidas reales** (`datos/playtest.csv`); entrena con las **sesiones simuladas** un árbol de decisión que predice `returning_player`, lo compara con regresión logística y random forest; hace **8 gráficas** | `graficas/*.png`, `graficas/metricas.json` |

```
pip install -r requirements.txt
python 01_playtest.py      # con la API arrancada
python 02_simulacion.py
python 03_analisis.py
```

## Cambios del 06/12/2026 (lo obligatorio del reto)

- **Métricas reales, simulación para entrenar:** las métricas derivadas y las 5 gráficas de datos salen de las partidas
  reales de la base de datos (`datos/playtest.csv`: 67 partidas de 20 niños tras limpiar). Las sesiones simuladas solo se
  usan para entrenar el modelo, porque con 20 niños no puede aprender. Es lo mismo que hace la pantalla del escritorio.
- **`username`:** es una métrica común obligatoria. `01_playtest.py` la guarda (la API la da con cada partida) y
  `02_simulacion.py` pone `nino_1`, `nino_2`… a los niños simulados. Ejecutado el 06/12: 70 partidas reales de 20 niños.
- **Exploración y limpieza, como pide el reto:** `inspeccionar()` enseña `info()`, `describe()` y `head()`, y `cargar()` quita
  filas sin datos básicos (`dropna`), `session_id` repetidos, duraciones de 0 s o de más de 30 minutos, puntos o errores
  negativos y partidas con más de 60 errores por minuto (alguien aporreando la pantalla). En el playtest quita 3 partidas de
  prueba (por ejemplo, 394 errores en 129 s).
- Sin curva ROC ni ROC-AUC: los profesores dijeron que no hacen falta.

## Cambios del 04/12/2026 (tras la mesa de validación)

- **Simulación:** 500 sesiones, el máximo del reto. Los que vuelven juegan de 1 a 4 partidas más, así que hay más niños
  y ningún grupo de las gráficas de abandono baja de 27. Además:
  - un niño medio juega como la media del playtest real;
  - los puntos se calculan con las reglas del juego (`ReglasJuego.kt`): en Difícil cada toque da más;
  - solo se juega de lunes a viernes en horario de clase;
  - las ayudas se piden sobre todo en la primera partida.
- **Menos código:** `03_analisis.py` pasa de 956 a unas 450 líneas, de las que más de un tercio son comentarios.
  - Se quitan el generador del informe PDF (ya entregado), `generar_informe()`/`base64` (no los usaba nadie)
    y 4 gráficas que no se entendían o repetían información.
  - Las gráficas de porcentajes van siempre de 0 a 100 %.
  - Fuera la curva ROC y el ROC-AUC, porque no se han dado en clase. El reto acepta «corba ROC i/o matriu de confusió»,
    y el modelo se evalúa con la matriz de confusión, accuracy, precision y recall.
- **Modelo:**
  - 6 variables en lugar de 9; se quitan las que repetían información, como aciertos o errores sin dividir por el tiempo;
  - `max_depth=3` para que el árbol se pueda leer.
- **Comentarios:** cada bloque dice *qué hace* y *por qué*. Cada gráfica dice *qué muestra*, *cómo se lee* y *qué concluimos*.

## Modelo

`DecisionTreeClassifier(max_depth=3, random_state=42)`. Usa estas features de la **primera partida** del jugador:

- duración y puntos;
- errores por minuto;
- ayudas;
- si la abandonó;
- tiempo de reacción.

Los datos se reparten 80 % para entrenar y 20 % para probar, con `train_test_split`, `stratify` y `random_state=42`.

**Resultado (semilla 42):**

- accuracy 0,870, precision 0,800 y recall 0,842 (212 niños para entrenar y 54 para probar);
- regresión logística: accuracy 0,796;
- random forest: accuracy 0,889 (1 niño más de 54), pero no se puede dibujar.

Las variables más importantes son errores por minuto (0,79) y ayudas (0,15). Las dos primeras preguntas del árbol son
«¿errores por minuto ≤ 3,97?» y «¿ayudas ≤ 1,5?», así que el modelo **descubre la regla de frustración**, con sus dos mitades.

## Pestaña «Mètriques» (tablet)

- En la tablet salen **las estadísticas propias del niño** (`app/src/main/python/estadisticas_jugador.py`, con las partidas de
  `GET api/sesiones/mias`).
- **El modelo también va en la tablet:** `app/src/main/python/modelo_abandono.py` hace con numpy el mismo árbol que
  `03_analisis.py`, porque Chaquopy no tiene scikit-learn para la tablet de 32 bits.
  - Usa las mismas 6 features, `max_depth=3`, el mismo reparto 80/20 y `random_state=42`.
  - Se entrena con `app/src/main/python/sesiones_simuladas.csv`, que es una copia de `datos/`.
  - Da los mismos números que scikit-learn (comprobado el 04/12).
- Si se vuelve a generar `datos/sesiones_simuladas.csv`, hay que copiarlo también a `app/src/main/python/`
  y a `GolpeaTopos-Escritorio/TopohitEscritorio/Python/`.

## Escritorio

`GolpeaTopos-Escritorio/TopohitEscritorio/Python/analisis.py` es una **copia exacta** de `03_analisis.py`: si se cambia uno,
hay que cambiar el otro. `metricas_escritorio.py` la usa con las partidas reales de la API y deja los PNG y `resultado.json`.
Ahí van las tarjetas y, por cada gráfica, su texto de «cómo se lee», sin conclusiones, como pide el reto.

## Código externo

Lo que no sale en el vídeo de la optativa lleva encima `# Esta parte es de información externa que no sale en los vídeos`:
- `urllib`;
- `precision_score`, `recall_score` y `confusion_matrix`;
- el backend `Agg` y `__main__`.

El resto sigue el estilo del vídeo de RA1: pasos `# Paso N: Librería - Qué hace`, `pd`/`np`/`plt`, `df`, `X`/`y` y
`train_test_split(test_size=0.2, random_state=42)`.
