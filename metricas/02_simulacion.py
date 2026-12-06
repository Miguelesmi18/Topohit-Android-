# =====================================================================
#  TOPOHIT · Métricas · 2. Simulación de sesiones (data augmentation)
#
#  QUÉ HACE: inventa 500 partidas de Infinito "creíbles" a partir de las partidas reales
#  del playtest (datos/rangos.csv) y las guarda en datos/sesiones_simuladas.csv, con las
#  mismas columnas que la tabla SESION de la base de datos.
#
#  POR QUÉ: con 63 partidas reales de 17 niños no se puede entrenar un modelo ni ver
#  tendencias. El reto pide generar entre 200 y 500 sesiones simuladas con los rangos
#  del playtest y con una regla de frustración programada a propósito, para luego
#  comprobar si el modelo de 03_analisis.py es capaz de "descubrirla".
#
#  POR QUÉ 500: es el máximo que permite el reto. Lo que importa para las gráficas de
#  abandono no son las partidas sino los NIÑOS (cada niño cuenta una vez, por su primera
#  partida). Por eso los que vuelven juegan de 1 a 4 partidas más (no 8): así salen unos
#  250 niños y casi ningún grupo de las gráficas baja de 30 niños.
# =====================================================================

# Paso 1: Pandas - Cargar los rangos del playtest real
# rangos.csv tiene, por dificultad, el mínimo, la media y el máximo de cada variable
# (lo calcula 01_playtest.py). Así los valores inventados no se salen de lo que pasa de verdad.
import pandas as pd

rangos = pd.read_csv("datos/rangos.csv", header=[0, 1], index_col=0)

# Paso 2: NumPy - Las reglas del juego y de la simulación
# np.random.seed(42) hace que el "azar" salga siempre igual: si ejecutamos el script dos
# veces, salen exactamente las mismas partidas (los resultados se pueden repetir).
import numpy as np

np.random.seed(42)

OBJETIVO_SESIONES = 500           # el reto pide de 200 a 500
VIDAS = {"Fácil": 5, "Normal": 3, "Difícil": 3}    # en Infinito la partida acaba al perder las vidas
PUNTOS_DESBLOQUEO = {"Normal": 500, "Difícil": 800}  # puntos en la dificultad anterior para abrirla

# De cada 100 topos GOLPEADOS, cuántos son dorados y, del resto, cuántos enfadados.
# Sale de ReglasJuego.kt (enfadados 15 %, 20 % y 25 %; dorados 4 %; bombas 0 %, 12 % y 22 %)
# quitando las bombas, que no se golpean a propósito. Por eso en Difícil cada toque da más puntos.
DORADOS = {"Fácil": 0.04, "Normal": 0.05, "Difícil": 0.05}
ENFADADOS = {"Fácil": 0.16, "Normal": 0.24, "Difícil": 0.34}

# Regla de frustración (la del reto): si en la PRIMERA partida hace muchos errores por minuto
# o pide muchas ayudas, la probabilidad de no volver sube un 75 %.
PROB_NO_VUELVE = 0.20             # un niño "normal" no vuelve 1 de cada 5 veces
SUBIDA_FRUSTRACION = 0.75         # frustrado: 0,20 + 0,75 = 0,95
SUBIDA_ABANDONO = 0.15            # si deja la primera partida a medias
ERRORES_POR_MINUTO_ALTO = 4
AYUDAS_ALTAS = 2

PRIMER_DIA = pd.Timestamp("2026-10-01")
SEMANAS_DE_ALTAS = 5              # los niños empiezan a jugar a lo largo de 5 semanas


# Un valor del playtest según el nivel del niño (0 = peor, 1 = mejor):
#   - un niño medio (nivel 0,5) saca la MEDIA del playtest;
#   - los peores se acercan al MÍNIMO y los mejores al MÁXIMO (sin llegar casi nunca).
# Se le suma un poco de ruido (np.random.normal) porque nadie juega siempre igual.
def valor(dificultad, variable, nivel):
    minimo = rangos.loc[dificultad, (variable, "min")]
    media = rangos.loc[dificultad, (variable, "mean")]
    maximo = rangos.loc[dificultad, (variable, "max")]
    posicion = np.clip(0.1 + 0.8 * nivel + np.random.normal(0, 0.08), 0, 1)
    if posicion < 0.5:
        return minimo + (media - minimo) * posicion / 0.5
    return media + (maximo - media) * (posicion - 0.5) / 0.5


# Devuelve un día de clase (lunes a viernes) a una hora de clase (de 9:00 a 16:59).
# Los niños de Infantil juegan en el cole, así que no hay partidas en fin de semana.
# Si cae en fin de semana, se pasa a un día cualquiera de la semana siguiente (no siempre
# al lunes, para que los lunes no salgan con el doble de partidas).
def hora_de_clase(dia):
    if dia.day_of_week >= 5:                     # 5 = sábado, 6 = domingo
        dia = dia + pd.Timedelta(days=7 - dia.day_of_week + np.random.randint(0, 5))
    return dia.normalize() + pd.Timedelta(hours=np.random.randint(9, 17), minutes=np.random.randint(0, 60))


# Inventa UNA partida. "habilidad" (0 a 1) decide cómo juega el niño;
# "primera" indica si es su primera partida (en la primera se piden más ayudas).
def crear_partida(usuario, fecha, dificultad, habilidad, primera):
    # Cuanta menos habilidad, más fácil que salga a medias desde la pausa (en el playtest, un 10 %)
    abandonada = np.random.random() < 0.03 + 0.15 * (1 - habilidad)

    # Con más habilidad aguanta más tiempo, golpea más topos y se le escapan menos
    duracion = valor(dificultad, "session_length", habilidad)
    aciertos = valor(dificultad, "hits", habilidad)

    if abandonada:
        # Sale a medias: juega solo una parte de la partida y no ha perdido todas las vidas
        parte = np.random.uniform(0.1, 0.6)
        duracion = duracion * parte
        aciertos = aciertos * parte
        errores = np.random.randint(0, VIDAS[dificultad])
    else:
        # En el playtest, errors_made casi siempre vale las vidas (5 en Fácil, 3 en las otras),
        # porque la partida acaba al perderlas. Los niños con poca habilidad, además,
        # a veces tocan agujeros vacíos de más.
        errores = VIDAS[dificultad] + np.random.poisson(2 * (1 - habilidad))

    duracion = max(15, int(round(duracion)))
    aciertos = int(round(aciertos))
    escapados = int(round(valor(dificultad, "moles_escaped", 1 - habilidad)))
    racha = min(aciertos, int(round(valor(dificultad, "max_combo", habilidad))))

    # Puntos, con las reglas del juego (ReglasJuego.kt): de los topos golpeados, unos son
    # dorados (50 puntos), otros enfadados (25) y el resto normales (10).
    dorados = np.random.binomial(aciertos, DORADOS[dificultad])
    enfadados = np.random.binomial(aciertos - dorados, ENFADADOS[dificultad])
    normales = aciertos - dorados - enfadados
    puntos_base = 10 * normales + 25 * enfadados + 50 * dorados
    # Combo: con 5 aciertos seguidos los puntos valen el doble. Cuanta más habilidad,
    # más rato en combo (entre un 5 % y un 35 % de los aciertos; así un niño medio en Fácil
    # saca unos 17 puntos por topo, como en el playtest real).
    parte_en_combo = np.clip(0.05 + 0.3 * habilidad + np.random.normal(0, 0.03), 0, 0.5)
    puntos = int(round(puntos_base * (1 + parte_en_combo)))

    # Ayudas (?): las piden los que lo pasan mal, y sobre todo en la primera partida,
    # cuando todavía no saben jugar. Como mucho 4.
    media_ayudas = 1.0 * (1 - habilidad)
    if primera:
        media_ayudas = 2.2 * (1 - habilidad)
    ayudas = min(4, np.random.poisson(media_ayudas))

    # Los más hábiles reaccionan antes (menos milisegundos). Sin aciertos no hay reacción.
    reaccion = None
    if aciertos > 0:
        reaccion = int(round(valor(dificultad, "avg_reaction_ms", 1 - habilidad)))

    intentos = aciertos + errores
    precision = None
    if intentos > 0:
        precision = round(aciertos * 100 / intentos, 2)

    # username: métrica común obligatoria del reto. Los niños simulados se llaman nino_1, nino_2...
    return {"user_id": usuario, "username": "nino_" + str(usuario), "date_time": fecha, "difficulty": dificultad,
            "session_length": duracion, "errors_made": errores, "final_score": puntos,
            "n_attempts": intentos, "hits": aciertos, "accuracy": precision,
            "moles_escaped": escapados, "max_combo": racha, "golden_hits": dorados,
            "abandoned": abandonada, "avg_reaction_ms": reaccion, "help_clicks": ayudas}


# Elige la dificultad de la siguiente partida: casi siempre la más alta que tiene abierta
# (como en el juego, Normal se abre con 500 puntos en Fácil y Difícil con 800 en Normal).
def elegir_dificultad(record):
    abiertas = ["Fácil"]
    if record["Fácil"] >= PUNTOS_DESBLOQUEO["Normal"]:
        abiertas.append("Normal")
    if record["Normal"] >= PUNTOS_DESBLOQUEO["Difícil"]:
        abiertas.append("Difícil")
    if np.random.random() < 0.7:
        return abiertas[-1]
    return abiertas[np.random.randint(0, len(abiertas))]


# Paso 3: Simulación - Un niño detrás de otro hasta llegar a 500 partidas
sesiones = []
usuario = 0
while len(sesiones) < OBJETIVO_SESIONES:
    usuario = usuario + 1
    habilidad = np.random.uniform(0, 1)            # cada niño juega mejor o peor
    record = {"Fácil": 0, "Normal": 0, "Difícil": 0}

    # Primera partida: siempre en Fácil, un día de clase de las 5 semanas
    fecha = hora_de_clase(PRIMER_DIA + pd.Timedelta(days=np.random.randint(0, SEMANAS_DE_ALTAS * 7)))
    primera = crear_partida(usuario, fecha, "Fácil", habilidad, primera=True)
    sesiones.append(primera)
    if not primera["abandoned"]:
        record["Fácil"] = primera["final_score"]

    # ¿Vuelve a jugar? Aquí está la REGLA DE FRUSTRACIÓN que el modelo tiene que descubrir
    errores_por_minuto = primera["errors_made"] / (primera["session_length"] / 60)
    frustrado = errores_por_minuto >= ERRORES_POR_MINUTO_ALTO or primera["help_clicks"] >= AYUDAS_ALTAS
    prob_no_vuelve = PROB_NO_VUELVE
    if frustrado:
        prob_no_vuelve = prob_no_vuelve + SUBIDA_FRUSTRACION
    if primera["abandoned"]:
        prob_no_vuelve = prob_no_vuelve + SUBIDA_ABANDONO
    prob_no_vuelve = min(prob_no_vuelve, 0.95)     # nunca es seguro al 100 %

    if np.random.random() >= prob_no_vuelve:
        # Vuelve: juega de 1 a 4 partidas más, con 1 a 7 días entre una y otra,
        # y mejora un poco cada vez porque practica.
        for _ in range(np.random.randint(1, 5)):
            if len(sesiones) >= OBJETIVO_SESIONES:
                break
            habilidad = min(1, habilidad + 0.04)
            fecha = hora_de_clase(fecha + pd.Timedelta(days=np.random.randint(1, 8)))
            dificultad = elegir_dificultad(record)
            partida = crear_partida(usuario, fecha, dificultad, habilidad, primera=False)
            sesiones.append(partida)
            if not partida["abandoned"] and partida["final_score"] > record[dificultad]:
                record[dificultad] = partida["final_score"]

# Paso 4: Pandas - Ordenar por fecha, numerar las partidas y guardar
df = pd.DataFrame(sesiones)
df = df.sort_values("date_time").reset_index(drop=True)
df.insert(0, "session_id", range(1, len(df) + 1))
df.to_csv("datos/sesiones_simuladas.csv", index=False)

print(f"Sesiones simuladas: {len(df)} de {df['user_id'].nunique()} niños")
print(df.groupby("difficulty").size())
