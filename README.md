# Playground: aprende GitHub jugando

**Un repositorio de prácticas en el que cada contribución puntúa.** Abrir una incidencia, proponer un cambio, revisar el trabajo de otra persona o editar la wiki suma puntos en el [marcador](https://github.com/Univers42/playground/issues/33). Las comprobaciones automáticas contestan en uno o dos minutos y dicen qué corregir. Intentar engañarlas también forma parte del juego.

## Por qué existe

Lo construyó [LESdylan](https://github.com/LESdylan), de la comunidad [Univers42](https://github.com/Univers42), para el seminario sobre GitHub y la mentalidad DevOps que imparte junto con Seyed Mostafa Hashemian y Diego Barba en la Universidad Rey Juan Carlos: dos horas de charla y de ejercicios guiados para una treintena de estudiantes.

Explicar GitHub no basta: hay que equivocarse delante de una integración continua que contesta. Aquí equivocarse sale barato, porque cada error se ve al momento, llega con su solución y no rompe nada. Al terminar sabrás trabajar en equipo sobre un mismo proyecto: ramas, mensajes de confirmación claros, solicitudes de cambio, revisiones y comprobaciones automáticas.

## Cómo se juega

1. Elige una incidencia abierta o abre la tuya.
2. Haz tu copia del repositorio y crea una rama `feature/...` a partir de `develop`.
3. Cambia lo que quieras: el texto, los estilos, el HTML o el Markdown.
4. Propón el cambio a `develop` y escribe `Closes #<número>` en la descripción.
5. Lee lo que dicen las comprobaciones, corrige y vuelve a enviarlo hasta que todo quede en verde.

Las reglas, los puntos y sus límites están en la [guía de contribución](.github/CONTRIBUTING.md#el-juego) y en la [wiki](https://github.com/Univers42/playground/wiki/Contribution-Game).

## Primeros pasos

Clona tu copia, entra en la carpeta y ejecuta `make`. La primera vez descarga el motor y las herramientas; después genera la página y la sirve en <http://localhost:8000>. Para verla necesitas `git`, Node.js 22 y Python 3. Para revisarla, también Java 17 y `pipx`.

| Orden | Qué hace |
|:--|:--|
| `make` | Genera la página y la sirve en tu equipo. |
| `make check` | Pasa las comprobaciones de la integración continua y explica cómo corregir cada error. |
| `make docker` | Hace lo mismo dentro de un contenedor, por si te falta alguna herramienta. |
| `make help` | Muestra todas las órdenes. |

Si falta una herramienta, `make` dice cuál y dónde conseguirla. Si prefieres no instalar nada, basta con Docker: escribe `make docker` para ver la página y `make docker-check` para revisarla. La primera revisión tarda unos minutos, porque descarga el corrector LanguageTool. En Windows, trabaja dentro de WSL.

## Qué cuenta la página

La página publicada en <https://univers42.github.io/playground/> recorre la vida de Napoleón Bonaparte (1769–1821). Todo su contenido sale de `index.omd`, un único archivo de texto que el motor convierte en HTML maquetado.

| Año | Punto de inflexión |
|:---:|:--|
| **1769** | Nace en Ajaccio, Córcega. |
| **1799** | El golpe del 18 de brumario lo convierte en primer cónsul. |
| **1804** | Código Civil y coronación imperial en Notre-Dame. |
| **1815** | Waterloo pone fin a los Cien Días. |
| **1821** | Muere en Santa Elena; en 1840 sus restos llegan a París. |

La página no ofrece una marcha triunfal: junto a las reformas que perduraron, recuerda la censura, la guerra y el restablecimiento de la esclavitud en las colonias.

## Para seguir explorando

- [Napoleon.org — historia del Primer Imperio](https://www.napoleon.org/en/)
- [Encyclopaedia Britannica — Napoleón I](https://www.britannica.com/biography/Napoleon-I)
- Andrew Roberts, *Napoleon: A Life* (2014).
- Philip Dwyer, *Napoleon: The Path to Power, 1769–1799* (2007).
