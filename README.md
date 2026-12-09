# Playground: aprende GitHub jugando

**Un repositorio práctico en el que cada contribución suma puntos.** Abre una incidencia, propone un cambio, revisa el trabajo de otra persona o edita la wiki. Las comprobaciones automáticas responden en uno o dos minutos y muestran cómo corregir los errores.

## Por qué existe

Playground fue creado por [LESdylan](https://github.com/LESdylan), de la comunidad [Univers42](https://github.com/Univers42), para un seminario sobre GitHub y DevOps en la Universidad Rey Juan Carlos. El taller combina una breve explicación con ejercicios prácticos para aprender a colaborar.

Aquí puedes practicar ramas, mensajes de confirmación, solicitudes de cambio, revisiones y comprobaciones automáticas sin poner en riesgo el proyecto. Cada error ofrece una respuesta inmediata y una forma de corregirlo.

## Cómo se juega

1. Elige una incidencia abierta o abre la tuya.
2. Crea una copia del repositorio y una rama `feature/...` a partir de `develop`.
3. Modifica el texto, los estilos, el HTML o el Markdown.
4. Abre una solicitud de cambio hacia `develop` e incluye `Closes #<número>` en la descripción.
5. Corrige los problemas indicados por las comprobaciones hasta que pasen.

Las reglas y los límites de puntuación están en la [guía de contribución](.github/CONTRIBUTING.md#el-juego) y en la [wiki](https://github.com/Univers42/playground/wiki/Contribution-Game).

## Primeros pasos

### Qué archivo cambiar

| Si quieres modificar | Edita |
|:--|:--|
| El texto, las secciones o la estructura del artículo | `napoleon.omd`. También puedes ajustar allí los estilos específicos de la página, en el bloque CSS del final. |
| La cabecera, el pie, el fondo o los efectos de la página | `src/site.css`. |
| Los colores, la tipografía y otros valores de los temas | `src/themes.css`. |

### Previsualizar tus cambios

1. Clona tu copia del repositorio y entra en la carpeta: `cd playground`.
2. Ejecuta `make`. Construye el sitio y lo sirve en <http://localhost:8000>; deja ese terminal abierto.
3. Edita el archivo correspondiente de la tabla. Para ver los cambios, ejecuta `make build` en otro terminal y actualiza la página en el navegador.
4. Cuando termines, vuelve al terminal del servidor y pulsa `Ctrl+C`.

La primera ejecución puede descargar el motor y las herramientas necesarias. La previsualización local necesita las herramientas de control de versiones, Node.js 22 y Python 3. Si el puerto 8000 está ocupado, puedes elegir otro, por ejemplo `make PORT=8001`. En Windows, usa el Subsistema de Windows para Linux; también puedes ejecutar `make docker` si prefieres previsualizar con Docker.

Para comprobar tus cambios antes de proponerlos, ejecuta `make check`. Consulta `make help` para ver todas las órdenes disponibles.

## Qué cuenta la página

La página publicada en <https://univers42.github.io/playground/> presenta la vida de Napoleón Bonaparte (1769–1821). Todo el contenido procede de `napoleon.omd`, que el motor convierte en HTML.

| Año | Punto de inflexión |
|:---:|:--|
| **1769** | Nace en Ajaccio, Córcega. |
| **1799** | El golpe del 18 de brumario lo convierte en primer cónsul. |
| **1804** | Promulga el Código Civil y es coronado emperador. |
| **1815** | Waterloo pone fin a los Cien Días. |
| **1821** | Muere en Santa Elena. |

La página no ofrece una marcha triunfal: junto a las reformas que perduraron, recuerda la censura, la guerra y el restablecimiento de la esclavitud en las colonias.

## Para seguir explorando

- [Napoleon.org — historia del Primer Imperio](https://www.napoleon.org/en/)
- [Encyclopaedia Britannica — Napoleón I](https://www.britannica.com/biography/Napoleon-I)
- Andrew Roberts, *Napoleon: A Life* (2014).
- Philip Dwyer, *Napoleon: The Path to Power, 1769–1799* (2007).
