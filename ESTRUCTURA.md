# Estructura · Topohit Android

Qué hay en cada carpeta de la app y **por qué** está ahí. Base: `clase/estructura-base.md` del repo [conocimiento](https://github.com/BorjaD-Dev/conocimiento).
Las normas de código están en [`REGLAS_CODIGO.md`](REGLAS_CODIGO.md). Si se crea, se mueve o se borra una
carpeta, se cambia aquí en el mismo commit.

Actualizado: 02/12/2026.

## Árbol

```
Topohit-Android-/
├── app/src/main/
│   ├── java/com/groundstudio/topohit/
│   │   ├── activities/   Login, Registro, Menu, Dificultad, Partida, Resultado, Ranking, Perfil,
│   │   │                 Ajustes, ComoJugar, Metricas (…Activity) + PantallaBase
│   │   ├── adapters/     Avatares, Dificultades, Graficas, Historial, Ranking (…Adapter)
│   │   ├── api/          ApiXxx + RetrofitXxxClient por llamada (Login, Registro, AddSesion,
│   │   │                 GetDificultades, GetPartidas, GetRanking, GetRankingTotal, SetAvatar)
│   │   ├── datamodel/    Agujero, Partida, SesionNueva, LoginPeticion/Respuesta, Tematica, …
│   │   └── (raíz)        SharedData, GestorSesion, GestorAjustes, Avisos, Avatares, Sonidos,
│   │                     Tematicas, Cifrado, ReglasJuego
│   ├── res/              layout/, values/, drawable-nodpi/, raw/…
│   ├── python/           estadisticas_jugador.py, modelo_abandono.py, sesiones_simuladas.csv
│   └── AndroidManifest.xml
├── metricas/             01_playtest.py, 02_simulacion.py, 03_analisis.py, datos/, graficas/,
│                         EXPLICACION.md, CONCLUSIONES.md, informe_metricas.pdf
├── documentos/           copias de los documentos del proyecto
├── gradle/, build.gradle.kts, settings.gradle.kts, gradle.properties, gradlew
├── REGLAS_CODIGO.md
└── instalar_librerias.bat
```

## Carpeta por carpeta

| Carpeta | Qué contiene | Por qué existe | De clase o nuestra |
| --- | --- | --- | --- |
| `activities/` | Una Activity por pantalla. `PantallaBase` es la madre de todas: carga los ajustes, controla la música y pinta el título con la temática | El reto pide más de una Activity; `PantallaBase` evita repetir lo común | Clase (REGLA-0489-058); `PantallaBase` es nuestra |
| `adapters/` | Un adapter por cada `RecyclerView` | El reto pide al menos un RecyclerView | Clase (REGLA-0489-058) |
| `api/` | Por cada llamada, la interfaz Retrofit (`ApiXxx`) y su cliente (`RetrofitXxxClient`) | Así lo enseñan en los vídeos de API: una pareja por llamada | Clase (0489_04, vídeos 35–38) |
| `datamodel/` | `data class` del JSON (`SesionNueva`, `LoginRespuesta`) y clases del juego (`Agujero`, `Tematica`) | Los datos con tipos, separados de las pantallas | Clase (REGLA-0489-058) |
| raíz del paquete | Utilidades de toda la app: `SharedData` (URL de la API), `GestorSesion` y `GestorAjustes` (archivos en `filesDir`), `Avisos` (Toasts), `Sonidos`, `Tematicas`, `Avatares`, `Cifrado` (bcrypt), `ReglasJuego` | Lo que usan varias pantallas, escrito una vez | Clase (en el vídeo `FilesManager` se queda en la raíz) |
| `res/` | Layouts, textos (`strings.xml`), colores, medidas, imágenes y sonidos | Nada de textos ni colores escritos en el código | Clase (REGLA-0489-015) |
| `python/` | Scripts que ejecuta Chaquopy dentro de la app | Pestaña «Mètriques» (opcional del reto) | Nuestra · externo |
| `metricas/` | El reto de Métricas: partidas reales (01), simulación (02), análisis y modelo (03), gráficas e informe | Es un entregable aparte, pero usa los datos del juego | Nuestra (Python: módulo OPT) |
| `documentos/` | Copias de los documentos del proyecto | Tenerlos a mano en el repositorio | Nuestra |
| `gradle/` y `*.gradle.kts` | Configuración de la compilación y las librerías | Lo crea Android Studio | Android Studio |

## En qué se aparta de la estructura base

- El nombre del repositorio (`Topohit-Android-`, con guion al final): en proyectos nuevos, `<Proyecto>-Android`.
- `documentos/` duplica la de la raíz del proyecto: en proyectos nuevos, solo en la raíz.
- El código externo está en la tabla del apartado 9 de `REGLAS_CODIGO.md`, sin ruta ni ID: falta pasarlo a `CODIGO-EXTERNO.md`.
