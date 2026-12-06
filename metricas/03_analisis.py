# =====================================================================
#  TOPOHIT · Métricas · 3. Análisis y modelo de predicción
#
#  LA PREGUNTA QUE QUEREMOS RESPONDER: ¿por qué hay niños que dejan de jugar?
#
#  QUÉ HACE, EN ORDEN:
#   1. Carga las partidas y las limpia                      (pandas)
#   2. Hace una tabla con una fila por niño                 (pandas)
#   3. Calcula las métricas derivadas: retention, churn...  (pandas)
#   4. Entrena un árbol de decisión que adivina si un niño
#      volverá a jugar mirando solo su PRIMERA partida      (scikit-learn)
#   5. Dibuja las gráficas                                  (matplotlib)
#   6. Lo guarda todo en graficas/ (PNG) y graficas/metricas.json
#
#  QUIÉN LO USA:
#   - Nosotros, ejecutándolo:  python 03_analisis.py
#   - El escritorio (C#): metricas_escritorio.py importa este archivo (allí se llama
#     analisis.py, es una COPIA: si se cambia uno, hay que cambiar el otro).
#
#  La explicación larga (modelos, cada gráfica y sus conclusiones) está en EXPLICACION.md.
# =====================================================================

import os
import json

# ---------------------------------------------------------------------
# Paso 1: Pandas - Cargar y limpiar las partidas
# ---------------------------------------------------------------------
# QUÉ HACE: lee el CSV (una fila = una partida) en un DataFrame (una tabla de pandas)
#   y lo prepara: quita filas repetidas o imposibles, convierte la fecha y añade
#   columnas nuevas que vamos a necesitar.
# POR QUÉ: el reto pide limpiar los datos antes de analizarlos. Si hay una partida
#   de 0 segundos, por ejemplo, al dividir entre la duración saldría un error.
import pandas as pd
import numpy as np

# Las columnas de la PRIMERA partida que mira el modelo para adivinar si el niño vuelve.
# Son 6, y cada una es fácil de explicar:
FEATURES = ["session_length",       # cuánto duró la partida (s)
            "final_score",          # puntos
            "errores_por_minuto",   # errores / minutos jugados (la calculamos nosotros)
            "help_clicks",          # veces que pulsó la ayuda (?)
            "abandoned",            # 1 si salió a medias desde la pausa
            "avg_reaction_ms"]      # lo que tarda de media en golpear un topo (ms)


# Una partida dura como mucho esto (s). Más es absurdo: la tablet se ha quedado encendida
# en pausa o el dato está mal guardado.
DURACION_MAXIMA = 30 * 60
# Errores por minuto como mucho (1 por segundo). Más es absurdo para un niño.
ERRORES_MINUTO_MAXIMO = 60


def cargar(ruta_csv):
    df = pd.read_csv(ruta_csv)

    # Limpieza (lo pide el reto: valores vacíos, repetidos e imposibles):
    # - sin filas a las que les falte lo básico (dropna)
    df = df.dropna(subset=["session_id", "user_id", "date_time", "session_length",
                           "errors_made", "final_score"])
    # - sin partidas repetidas (el mismo session_id dos veces)
    df = df.drop_duplicates("session_id")
    # - sin valores imposibles: duración de 0 s o absurda, puntos o errores negativos
    df = df[(df["session_length"] > 0) & (df["session_length"] <= DURACION_MAXIMA)]
    df = df[(df["final_score"] >= 0) & (df["errors_made"] >= 0)].copy()

    # La fecha llega como texto: la pasamos a fecha de verdad para poder agrupar por día y por mes.
    # (format="ISO8601" acepta fechas con y sin milisegundos, que es como llegan de la API)
    df["date_time"] = pd.to_datetime(df["date_time"], format="ISO8601")
    df["dia"] = df["date_time"].dt.normalize()           # el día, sin la hora
    df["mes"] = df["date_time"].dt.to_period("M")        # el mes (2026-10, 2026-11...)

    # Errores por minuto: 5 errores en 30 s no es lo mismo que 5 errores en 3 minutos.
    # Es la variable de la "regla de frustración" del reto.
    df["errores_por_minuto"] = df["errors_made"] / (df["session_length"] / 60)
    # Valor anómalo: más de 1 error por segundo no es un niño jugando, es alguien aporreando
    # la pantalla (en el playtest hay una partida de prueba con 394 errores en 129 s)
    df = df[df["errores_por_minuto"] <= ERRORES_MINUTO_MAXIMO].copy()

    # Si un niño no golpea ningún topo no tiene tiempo de reacción (valor vacío).
    # El modelo no acepta vacíos, así que ponemos la media de todos (fillna).
    df["avg_reaction_ms"] = df["avg_reaction_ms"].fillna(df["avg_reaction_ms"].mean())

    # True/False -> 1/0, porque el modelo solo entiende números
    df["abandoned"] = df["abandoned"].astype(int)
    return df


# ---------------------------------------------------------------------
# Paso 2: Pandas - Una fila por niño
# ---------------------------------------------------------------------
# QUÉ HACE: ordena las partidas por fecha y, por cada niño (user_id), se queda con su
#   PRIMERA partida, cuántas ha jugado en total y si ha vuelto (returning_player).
# POR QUÉ: la pregunta es sobre NIÑOS, no sobre partidas. Y el reto pide predecir si
#   vuelve con los datos de su primera partida (lo único que sabemos de un niño nuevo).
#   returning_player = 1 si ha jugado 2 partidas o más; 0 si solo ha jugado una.
def tabla_jugadores(df):
    df = df.sort_values("date_time")
    partidas = df.groupby("user_id").size()          # cuántas partidas tiene cada niño
    jugadores = df.groupby("user_id").first()        # su primera partida
    jugadores["sesiones"] = partidas
    jugadores["returning_player"] = (partidas >= 2).astype(int)
    return jugadores


# ---------------------------------------------------------------------
# Paso 3: Pandas - Métricas derivadas
# ---------------------------------------------------------------------
# QUÉ HACE: calcula los números que pide el reto juntando todas las partidas.
# POR QUÉ: son el "resumen" del juego que sale en las tarjetas del escritorio.
#   - player_count: niños distintos.
#   - retention_rate: % de niños que vuelven.  churn_rate: % que solo juegan una vez.
#   - DAU: niños distintos que juegan cada día (hacemos la media de todos los días).
#   - MAU: lo mismo por mes.  DAU/MAU: qué parte de los niños del mes juega un día
#     cualquiera (cerca de 1 = juegan casi todos los días; cerca de 0 = de vez en cuando).
def metricas_derivadas(df, jugadores):
    dau = df.groupby("dia")["user_id"].nunique()
    mau = df.groupby("mes")["user_id"].nunique()
    player_count = len(jugadores)
    vuelven = int(jugadores["returning_player"].sum())
    return {
        "sesiones": int(len(df)),
        "player_count": int(player_count),
        "returning_players": vuelven,
        "retention_rate": round(vuelven * 100 / player_count, 2),
        "churn_rate": round((player_count - vuelven) * 100 / player_count, 2),
        "average_session_length": round(float(df["session_length"].mean()), 1),
        "dau_medio": round(float(dau.mean()), 2),
        "mau_medio": round(float(mau.mean()), 2),
        "dau_mau": round(float(dau.mean() / mau.mean()), 3),
        "partidas_abandonadas": round(float(df["abandoned"].mean() * 100), 2),
        "ayudas_por_partida": round(float(df["help_clicks"].mean()), 2),
    }


# ---------------------------------------------------------------------
# Paso 4: Scikit-learn - El modelo: ¿volverá a jugar?
# ---------------------------------------------------------------------
# QUÉ HACE: enseña a un ÁRBOL DE DECISIÓN a adivinar returning_player (y) a partir de
#   las FEATURES de la primera partida (X). Lo entrena con el 80 % de los niños y lo
#   examina con el 20 % que no ha visto nunca.
# POR QUÉ UN ÁRBOL (y no regresión logística o random forest, que también se vieron en
#   clase): el árbol se puede DIBUJAR y leer como preguntas de sí o no
#   ("¿más de 4 errores por minuto?"). Así podemos comprobar con nuestros ojos si ha
#   descubierto la regla de frustración que programamos, que es lo que pide el reto.
#   comparar_modelos() (más abajo) lo comprueba: con nuestros datos el árbol acierta igual o
#   más que los otros dos, así que no perdemos nada por elegir el que se puede explicar.
# POR QUÉ max_depth=3: como mucho 3 preguntas seguidas. Con más, el dibujo no se lee y
#   el árbol empieza a "memorizar" a los niños de entrenamiento en vez de aprender reglas.
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score

# Esta parte es de información externa que no sale en los vídeos
# (precision, recall y matriz de confusión: el PDF de Métricas los pide
#  y en el vídeo de la optativa solo sale accuracy_score)
from sklearn.metrics import precision_score, recall_score, confusion_matrix

PROFUNDIDAD = 3


# Separa X (las preguntas) e y (la respuesta) en entrenamiento (80 %) y prueba (20 %).
# stratify=y: las dos partes tienen la misma proporción de niños que vuelven y que no.
# random_state=42: la separación sale siempre igual, para que los números se puedan repetir.
def separar(jugadores):
    X = jugadores[FEATURES]
    y = jugadores["returning_player"]
    return train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)


def entrenar_modelo(jugadores):
    X_train, X_test, y_train, y_test = separar(jugadores)

    modelo = DecisionTreeClassifier(max_depth=PROFUNDIDAD, random_state=42)
    modelo.fit(X_train, y_train)                         # aquí "aprende"

    y_pred = modelo.predict(X_test)                      # lo que adivina: 0 o 1

    # Cuánto usa el árbol cada variable para decidir (entre todas suman 1)
    importancias = pd.DataFrame({"feature": FEATURES, "importancia": modelo.feature_importances_})

    return {
        "modelo": modelo,
        # accuracy: de todos los niños de prueba, qué parte acierta
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 3),
        # precision: cuando dice "vuelve", qué parte de las veces es verdad
        "precision": round(float(precision_score(y_test, y_pred)), 3),
        # recall: de los que vuelven de verdad, qué parte encuentra
        "recall": round(float(recall_score(y_test, y_pred)), 3),
        # matriz de confusión: [[no vuelve bien, no vuelve mal], [vuelve mal, vuelve bien]]
        "matriz": confusion_matrix(y_test, y_pred),
        "importancias": importancias,
        "jugadores_entrenamiento": int(len(X_train)),
        "jugadores_prueba": int(len(X_test)),
    }


# QUÉ HACE: entrena los otros dos modelos que se vieron en clase con LOS MISMOS niños
#   y compara su accuracy y su recall con los del árbol.
# POR QUÉ: para poder decir con números, y no solo "porque sí", por qué elegimos el árbol.
#   Solo se ejecuta al lanzar este script (no lo usa la pantalla del escritorio).
def comparar_modelos(jugadores):
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier

    X_train, X_test, y_train, y_test = separar(jugadores)
    modelos = {
        "Árbol de decisión (max_depth=3)": DecisionTreeClassifier(max_depth=PROFUNDIDAD, random_state=42),
        # max_iter=5000: le damos más vueltas para que termine de aprender (si no, avisa)
        "Regresión logística": LogisticRegression(max_iter=5000),
        "Random forest (100 árboles)": RandomForestClassifier(n_estimators=100, random_state=42),
    }
    comparacion = {}
    for nombre in modelos:
        modelo = modelos[nombre]
        modelo.fit(X_train, y_train)
        y_pred = modelo.predict(X_test)
        comparacion[nombre] = {"accuracy": round(float(accuracy_score(y_test, y_pred)), 3),
                               "recall": round(float(recall_score(y_test, y_pred)), 3)}
    return comparacion


# ---------------------------------------------------------------------
# Paso 5: Matplotlib - Las gráficas
# ---------------------------------------------------------------------
# QUÉ HACE: dibuja 7 gráficas. Cada una responde a UNA pregunta del reto.
# POR QUÉ ESTAS Y NO MÁS: el evaluador pidió "menos pero mejor". Cada gráfica tiene
#   encima su comentario con QUÉ MUESTRA, CÓMO SE LEE y QUÉ CONCLUIMOS.
#   Las conclusiones solo van aquí y en EXPLICACION.md: el reto prohíbe ponerlas en la
#   pantalla «Mètriques». Allí solo sale el texto de LECTURA (qué muestra y cómo se lee).
import matplotlib

# Esta parte es de información externa que no sale en los vídeos
# (backend Agg: dibujar sin abrir ventanas; hace falta porque el escritorio ejecuta el script por debajo)
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.tree import plot_tree

DIFICULTADES = ["Fácil", "Normal", "Difícil"]
# Verde, ámbar y rojo como un semáforo (comprobados para daltonismo)
COLORES = {"Fácil": "#2F7D32", "Normal": "#D98E04", "Difícil": "#A8322D"}
AZUL = "#3B7DD8"

# Nombres en castellano de las features, para que se lean en las gráficas del modelo
NOMBRES_FEATURES = {"session_length": "Duración (s)", "final_score": "Puntos",
                    "errores_por_minuto": "Errores por minuto", "help_clicks": "Ayudas pedidas",
                    "abandoned": "Abandonó (0/1)", "avg_reaction_ms": "Reacción (ms)"}

# Texto de "qué muestra y cómo se lee" de cada gráfica, SIN conclusiones.
# Es el que enseña la pantalla Métricas del escritorio debajo de cada gráfica.
LECTURA = {
    "duracion": "Cada barra es un tramo de segundos; su altura, cuántas partidas duraron eso.",
    "toques_puntos": "Cada punto es una partida: a la derecha, más toques; arriba, más puntos. Verde: Fácil · ámbar: Normal · rojo: Difícil.",
    "actividad_diaria": "Cada punto es un día de clase; su altura, cuántos niños distintos jugaron ese día (DAU).",
    "abandonadas_dificultad": "De cada 100 partidas de esa dificultad, cuántas se dejan a medias desde la pausa.",
    "partidas_por_nino": "Todos los niños son el 100 %. Cada barra: % de ellos que ha jugado esas partidas (1 = no ha vuelto). Entre paréntesis, cuántos son.",
    "matriz_confusion": "Filas: lo que pasó de verdad. Columnas: lo que dijo el modelo. La diagonal son los aciertos.",
    "importancias": "Cuánto usa el árbol cada dato de la primera partida para decidir. Suman 1 entre todas.",
    "arbol": "Cada caja es una pregunta: si se cumple, a la izquierda. Azul: la mayoría vuelve; naranja: no vuelve.",
}


# Pone encima de cada barra un texto (por ejemplo "n=33")
def etiquetas(ejes, barras, textos):
    for barra, texto in zip(barras, textos):
        ejes.text(barra.get_x() + barra.get_width() / 2, barra.get_height() + 2, texto,
                  ha="center", fontsize=9, color="#333333")


def crear_graficas(df, jugadores, resultado):
    graficas = []

    # 1. DURACIÓN DE LAS PARTIDAS (histograma) · pregunta del reto: ¿cómo se distribuyen los datos?
    # QUÉ MUESTRA: eje X = segundos que dura una partida (en tramos); eje Y = cuántas partidas.
    # CÓMO SE LEE: la barra más alta es la duración más habitual.
    # CONCLUSIÓN (60 partidas reales): duran de 14 s a algo más de 3 minutos, con una media de 82 s
    #   y la mitad por debajo de 68 s: partidas cortas, a la medida de la atención de un niño de
    #   Infantil. Las muy cortas son niños que pierden las vidas enseguida o salen a medias.
    fig = plt.figure(figsize=(8, 5))
    plt.hist(df["session_length"], bins=20, color=AZUL, edgecolor="white")
    plt.xlabel("Duración de la partida (segundos)")
    plt.ylabel("Partidas")
    plt.title("¿Cuánto dura una partida?")
    graficas.append(("duracion", fig))

    # 2. TOQUES Y PUNTUACIÓN (dispersión) · pregunta del reto: ¿hay correlaciones?
    #    (el reto pone de ejemplo justo esta: "relació entre intents i puntuació")
    # QUÉ MUESTRA: cada punto es una partida. Eje X = toques en la pantalla (n_attempts =
    #   aciertos + errores); eje Y = puntos. Color = dificultad: verde Fácil, ámbar Normal,
    #   rojo Difícil (lo explica el pie de la gráfica).
    # CÓMO SE LEE: si los puntos suben hacia la derecha, más toques dan más puntos. Con los
    #   mismos toques, el color que queda más arriba es la dificultad que da más puntos por toque.
    # CONCLUSIÓN (partidas reales): a más toques, más puntos (correlación de 0,90; es lógico:
    #   cada topo suma). Los colores van mezclados: con 60 partidas todavía no se nota que en
    #   Difícil cada toque valga más (15,0 puntos por toque en Fácil, 14,0 en Normal y 15,3
    #   en Difícil), aunque según ReglasJuego.kt allí salen más topos enfadados (25 puntos).
    fig = plt.figure(figsize=(8, 5))
    for dificultad in DIFICULTADES:
        filas = df[df["difficulty"] == dificultad]
        plt.scatter(filas["n_attempts"], filas["final_score"], alpha=0.5, s=25, color=COLORES[dificultad])
    plt.xlabel("Toques en la partida (aciertos + errores)")
    plt.ylabel("Puntuación final")
    plt.xlim(left=0)
    plt.ylim(bottom=0)
    plt.title("¿Más toques dan más puntos?")
    graficas.append(("toques_puntos", fig))

    # 3. ACTIVIDAD DIARIA (líneas) · pregunta del reto: ¿cómo evoluciona la actividad?
    # QUÉ MUESTRA: eje X = días; eje Y = niños distintos que juegan ese día (DAU).
    #   (No dibujamos también las partidas por día porque salía la misma línea: un niño
    #   casi nunca juega dos veces el mismo día.) Solo salen días de clase.
    # CÓMO SE LEE: cada punto es un día; si la línea sube, ese día jugaron más niños.
    # CONCLUSIÓN (partidas reales): en octubre y noviembre juega 1 niño casi todos los días
    #   (son las pruebas del equipo); los picos de 3 a 5 niños son los días de playtest
    #   (10-11/11, 25/11 y 1/12). DAU/MAU = 0,20: cada niño juega pocos días al mes.
    dau = df.groupby("dia")["user_id"].nunique()
    fig = plt.figure(figsize=(10, 4.5))
    plt.plot(dau.index, dau.values, marker="o", markersize=4, color=AZUL, linewidth=2)
    plt.xlabel("Día")
    plt.ylabel("Niños que juegan ese día (DAU)")
    plt.ylim(bottom=0)
    plt.title("¿Cuántos niños juegan cada día?")
    fig.autofmt_xdate()
    graficas.append(("actividad_diaria", fig))

    # 4. PARTIDAS ABANDONADAS POR DIFICULTAD (barras) · pregunta del reto: ¿en qué punto abandonan?
    # QUÉ MUESTRA: eje X = dificultad; eje Y = % de partidas que se dejan a medias (de 0 a 100 %).
    # CÓMO SE LEE: cuanto más alta la barra, más partidas de esa dificultad se dejan sin acabar.
    # CONCLUSIÓN (partidas reales): se abandona poco (1 de cada 10): un 12 % en Fácil, un 13 % en
    #   Normal y ninguna en Difícil. Más en Fácil y Normal porque ahí están los que acaban de
    #   empezar y el salto de 3 a 6 agujeros.
    abandonadas = (df.groupby("difficulty")["abandoned"].mean() * 100).reindex(DIFICULTADES).fillna(0)
    partidas = df.groupby("difficulty").size().reindex(DIFICULTADES).fillna(0)
    fig, ejes = plt.subplots(figsize=(8, 5))
    barras = ejes.bar(DIFICULTADES, abandonadas.values, color=[COLORES[d] for d in DIFICULTADES])
    etiquetas(ejes, barras, [str(round(v)) + " %  (de " + str(int(n)) + ")" for v, n in zip(abandonadas, partidas)])
    ejes.set_ylim(0, 100)                   # siempre de 0 a 100 %, para no exagerar diferencias
    ejes.set_ylabel("% de partidas dejadas a medias")
    ejes.set_title("¿En qué dificultad se dejan las partidas a medias?")
    graficas.append(("abandonadas_dificultad", fig))

    # 5. ¿CUÁNTAS PARTIDAS JUEGA CADA NIÑO? (barras) · la pregunta principal del reto
    # QUÉ MUESTRA: los niños agrupados por las partidas que han jugado en total: 1, 2, 3, 4 y
    #   5 o más. El total de niños es el 100 %; cada barra es el % de ese total que hay en su
    #   grupo (eje Y de 0 a 100 %). Encima: el % y, entre paréntesis, cuántos niños son.
    #   Todas las barras juntas suman 100 %.
    #   (Los niños con 0 partidas no salen: aquí solo llegan las partidas, y un niño que no ha
    #   jugado nunca no tiene ninguna.)
    # CÓMO SE LEE: la barra de "1" son los niños que NO vuelven (churn); las demás, los que sí.
    # CONCLUSIÓN (partidas reales): solo 1 de los 17 niños (6 %) jugó una vez y no volvió; los
    #   demás juegan de 2 a 5 partidas o más (3,5 de media). OJO: casi todos son compañeros que
    #   prueban el juego, así que aquí casi no hay abandono. Por qué se va un niño lo estudia el
    #   modelo con las sesiones simuladas (gráficas 6 a 8), que sí tienen la regla de frustración.
    partidas_nino = jugadores["sesiones"].clip(upper=5)          # 5, 6, 7... se juntan en "5 o más"
    grupos = [1, 2, 3, 4, 5]
    ninos = partidas_nino.value_counts().reindex(grupos, fill_value=0)
    total = len(jugadores)                           # todos los niños = 100 %
    porcentaje = ninos * 100 / total                 # el % del total que hay en cada grupo
    fig, ejes = plt.subplots(figsize=(8, 5))
    barras = ejes.bar(["1 (no vuelve)", "2", "3", "4", "5 o más"], porcentaje.values, color=AZUL)
    etiquetas(ejes, barras, [str(round(v)) + " %  (" + str(n) + ")" for v, n in zip(porcentaje, ninos)])
    ejes.set_ylim(0, 100)                            # siempre de 0 a 100 %
    ejes.set_xlabel("Partidas jugadas en total")
    ejes.set_ylabel("% del total de niños")
    ejes.set_title("¿Cuántas partidas juega cada niño? (total: " + str(total) + " niños = 100 %)")
    graficas.append(("partidas_por_nino", fig))

    # 6. MODELO: MATRIZ DE CONFUSIÓN · pregunta del reto: ¿acierta el modelo?
    # QUÉ MUESTRA: los niños de prueba (que el modelo no ha visto) en 4 casillas.
    #   Filas = lo que pasó de verdad; columnas = lo que dijo el modelo.
    # CÓMO SE LEE: la diagonal (arriba-izquierda y abajo-derecha) son los aciertos;
    #   las otras dos casillas, los fallos. Cuanto más oscuro, más niños.
    # CONCLUSIÓN: la mayoría de los niños caen en la diagonal: el modelo acierta unos 4 de cada 5
    #   solo con la primera partida. Ver los números exactos en las tarjetas.
    matriz = resultado["matriz"]
    fig = plt.figure(figsize=(5.5, 5))
    plt.imshow(matriz, cmap="Blues")
    for fila in range(2):
        for columna in range(2):
            color = "black"
            if matriz[fila][columna] > matriz.max() / 2:
                color = "white"          # en las casillas oscuras el número va en blanco
            plt.text(columna, fila, str(matriz[fila][columna]), ha="center", va="center",
                     fontsize=18, color=color)
    plt.xticks([0, 1], ["No vuelve", "Vuelve"])
    plt.yticks([0, 1], ["No vuelve", "Vuelve"])
    plt.xlabel("Lo que dice el modelo")
    plt.ylabel("Lo que pasó de verdad")
    plt.title("Modelo: aciertos y fallos")
    graficas.append(("matriz_confusion", fig))

    # 7. MODELO: IMPORTANCIA DE LAS VARIABLES · pregunta del reto: ¿ha descubierto la regla?
    # QUÉ MUESTRA: una barra por dato de la primera partida; su largo = cuánto lo usa el
    #   árbol para decidir (de 0 a 1, suman 1 entre todas).
    # CÓMO SE LEE: la barra más larga es el dato que más pesa.
    # CONCLUSIÓN: casi todo el peso está en los errores por minuto (la variable de la regla de
    #   frustración). Los puntos y las ayudas pesan poco: los niños que piden muchas ayudas suelen
    #   ser también los que hacen pocos puntos, y el árbol usa a veces una y a veces la otra
    #   porque le dan casi la misma información.
    importancias = resultado["importancias"].sort_values("importancia")
    fig = plt.figure(figsize=(8, 5))
    plt.barh([NOMBRES_FEATURES[f] for f in importancias["feature"]], importancias["importancia"], color=AZUL)
    plt.xlim(0, 1)
    plt.xlabel("Importancia (0 a 1)")
    plt.title("Modelo: ¿qué datos usa para decidir?")
    graficas.append(("importancias", fig))

    # 8. MODELO: EL ÁRBOL DIBUJADO · para enseñar CÓMO decide
    # QUÉ MUESTRA: las preguntas que ha aprendido el árbol. En cada caja: la pregunta, cuántos
    #   niños de entrenamiento llegan (samples), cuántos [no vuelven, vuelven] (value) y lo
    #   que predice (class).
    # CÓMO SE LEE: se empieza arriba; si la respuesta es Sí (True) se baja a la izquierda,
    #   si es No (False) a la derecha. Azul = la mayoría vuelve; naranja = la mayoría no.
    # CONCLUSIÓN: la primera pregunta es "¿errores por minuto ≤ 3,97?", casi exactamente los
    #   4 errores por minuto de la regla programada; y más abajo aparece "¿ayudas ≤ 1,5?", que es
    #   la otra mitad de la regla (2 ayudas). El árbol las ha encontrado él solo mirando los datos.
    fig = plt.figure(figsize=(16, 8))
    plot_tree(resultado["modelo"], feature_names=[NOMBRES_FEATURES[f] for f in FEATURES],
              class_names=["No vuelve", "Vuelve"], filled=True, rounded=True, fontsize=10,
              impurity=False)
    plt.title("Modelo: el árbol de decisión (Sí = izquierda, No = derecha)", fontsize=14)
    graficas.append(("arbol", fig))

    return graficas


# ---------------------------------------------------------------------
# Paso 6: Guardar las gráficas y los números
# ---------------------------------------------------------------------
# QUÉ HACE: ejecuta los pasos 1 a 5 y guarda las gráficas en graficas/*.png y los números
#   en graficas/metricas.json. También enseña por pantalla la comparación de modelos.
# DE DÓNDE SALE CADA COSA:
#   - Métricas y gráficas de datos: las partidas REALES de la base de datos
#     (datos/playtest.csv, que descarga 01_playtest.py de la API). Son los niños de verdad.
#   - Modelo: las sesiones SIMULADAS (datos/sesiones_simuladas.csv). Con 17 niños reales
#     no puede aprender (y el reto pide simular de 200 a 500 sesiones con los rangos reales).
#   Es lo mismo que hace la pantalla Métricas del escritorio.
# POR QUÉ: así tenemos las imágenes para la presentación y los números para EXPLICACION.md.
def inspeccionar(ruta_csv):
    # Inspeccionar los datos antes de limpiarlos (lo pide el reto): columnas, tipos,
    # valores vacíos (info), resumen de cada número (describe) y las primeras filas (head)
    crudo = pd.read_csv(ruta_csv)
    crudo.info()
    print(crudo.describe())
    print(crudo.head())
    df = cargar(ruta_csv)
    print(ruta_csv + ": " + str(len(crudo)) + " partidas al cargar, " + str(len(df)) + " después de limpiar")
    return df


def guardar_todo(ruta_reales, ruta_simuladas):
    df = inspeccionar(ruta_reales)                       # partidas reales: métricas y gráficas
    jugadores = tabla_jugadores(df)
    metricas = metricas_derivadas(df, jugadores)

    simuladas = tabla_jugadores(inspeccionar(ruta_simuladas))   # niños simulados: el modelo
    resultado = entrenar_modelo(simuladas)
    comparacion = comparar_modelos(simuladas)

    os.makedirs("graficas", exist_ok=True)
    for nombre, fig in crear_graficas(df, jugadores, resultado):
        fig.savefig("graficas/" + nombre + ".png", dpi=100, bbox_inches="tight")
        plt.close(fig)

    modelo = {}
    for clave in ["accuracy", "precision", "recall", "jugadores_entrenamiento", "jugadores_prueba"]:
        modelo[clave] = resultado[clave]
    modelo["matriz"] = resultado["matriz"].tolist()
    modelo["importancias"] = {}
    for _, fila in resultado["importancias"].iterrows():
        modelo["importancias"][fila["feature"]] = round(float(fila["importancia"]), 3)

    datos = {"metricas": metricas, "modelo": modelo, "comparacion_modelos": comparacion,
             "datos": {"metricas_y_graficas": "partidas reales (" + ruta_reales + ")",
                       "modelo": "sesiones simuladas (" + ruta_simuladas + ")"}}
    with open("graficas/metricas.json", "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)

    print(json.dumps(datos, ensure_ascii=False, indent=2))
    print("Guardado: graficas/*.png y graficas/metricas.json")


# Esta parte es de información externa que no sale en los vídeos
# (__main__: lo de dentro solo se ejecuta al lanzar este archivo con python; cuando el
#  escritorio lo importa con "import analisis", no se ejecuta)
if __name__ == "__main__":
    guardar_todo("datos/playtest.csv", "datos/sesiones_simuladas.csv")
