# Cómo contribuir

Gracias por ayudar a mejorar este resumen educativo sobre Napoleón Bonaparte y la era napoleónica.

## Qué puedes aportar

Son útiles las correcciones de errores factuales, las mejoras de claridad o accesibilidad, la incorporación de fuentes fiables para lecturas adicionales y las correcciones de Markdown o enlaces.

Mantén los cambios centrados en el tema y distingue los hechos establecidos de las interpretaciones y los debates históricos. Respalda las afirmaciones factuales nuevas con fuentes fiables, preferiblemente fuentes primarias o estudios académicos y obras de referencia reconocidas. No copies textos de las fuentes: resúmelos con tus propias palabras e incluye un enlace.

## Cómo proponer un cambio

1. Abre un issue o elige uno abierto, y comenta en él que lo tomas. Debate allí los cambios importantes antes de dedicarles mucho trabajo.
2. Haz un fork, clónalo y crea tu rama desde `develop` (ver [Ramas y mensajes de commit](#ramas-y-mensajes-de-commit)).
3. Haz un cambio concreto y comprueba que el Markdown se muestre correctamente.
4. Revisa las fechas, los nombres, los enlaces, la ortografía y las afirmaciones factuales que hayas modificado.
5. Abre una solicitud de cambios (pull request) hacia `develop` que explique qué cambiaste y por qué, y que enlace el issue con `Closes #<número>`. Incluye las fuentes de las correcciones o aportaciones factuales.

Cada solicitud de cambios pasa por un control automático de calidad de `README.md`. El control comprueba la estructura del Markdown, la ortografía y la gramática, que todo el texto esté en español, que no haya palabras vulgares ni coloquiales, y que no haya contenido oculto (HTML, comentarios, caracteres invisibles o emojis). El archivo no puede desactivar ninguna comprobación, y las reglas se leen siempre de la rama de destino, nunca de tu propuesta. En `napoleon.omd`, el mismo control revisa solo las líneas que añades: no admite palabras vulgares, emojis ni caracteres invisibles o de otros alfabetos.

Antes de enviar tu propuesta, pasa en tu equipo las mismas comprobaciones que la integración continua. Cada error llega con la forma de corregirlo:

```sh
make check
```

Necesitas Java 17 o posterior, Node.js 22, Python 3.12 y `pipx`. Si te falta alguno, `make` te dice dónde conseguirlo, y `make docker-check` hace lo mismo dentro de un contenedor.

Si un nombre propio o un título correcto aparece como error ortográfico, pide que se añada a `vocabulary` en `.github/readme-gate.toml`. El control no entiende el sentido de las frases: revisa también que lo que escribes sea cierto y comprueba los enlaces que añadas.

## Ramas y mensajes de commit

Seguimos gitflow. `main` contiene lo publicado y `develop`, lo que saldrá en la próxima versión. Nadie escribe directamente en ninguna de las dos: todo entra por pull request.

| Rama | Sale de | Se fusiona en | Ejemplo |
|---|---|---|---|
| `feature/<tema>` | `develop` | `develop` | `feature/12-fecha-de-lodi` |
| `bugfix/<tema>` | `develop` | `develop` | `bugfix/enlace-roto` |
| `release/<x.y.z>` | `develop` | `main` | `release/1.1.0` |
| `hotfix/<tema>` | `main` | `main` | `hotfix/1.0.1` |

El tema va en minúsculas, con guiones y sin tildes. Las ramas `release/` y `hotfix/` son cosa de los organizadores; después de cada una, `main` se fusiona de vuelta en `develop`.

```sh
git remote add upstream https://github.com/Univers42/playground.git
git fetch upstream
git switch -c feature/12-fecha-de-lodi upstream/develop
```

Si prefieres [git-flow](https://github.com/petervanderdoes/gitflow-avh), crea antes la rama `main` local con `git branch main upstream/main`. Después, `git flow init -d` y `git flow feature start 12-fecha-de-lodi` dan a la rama el nombre correcto.

Cada commit sigue [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/):

```text
tipo(ámbito): Descripción que empieza en mayúscula y no termina en punto
```

- `tipo` es uno de `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` o `revert`, en minúsculas.
- El `ámbito` es obligatorio y nombra la parte que cambias: `readme`, `wiki`, `css`, `gate`…
- La descripción tiene entre 25 y 170 caracteres.
- El mensaje no contiene `WIP`, `debug`, `temporary`, `fixup!` ni `squash!`.

Ejemplo: `docs(readme): Corrige la fecha de la batalla de Lodi`.

Activa los hooks en cada clon con `make hooks`. Comprueba que `git config --get core.hooksPath` muestre `.githooks`. El hook `commit-msg` revisa el mensaje al crear el commit. El hook `pre-push` bloquea los envíos a `main` y `develop` y comprueba el nombre de la rama de destino y los commits que aportaría su pull request. Necesita Python 3, Node.js y acceso a commitlint mediante `npx`. Usa `git fetch upstream` (u `origin` en un clon directo) para actualizar las referencias de comparación.

En cada pull request, la comprobación `conventions` aplica las mismas reglas con [commitlint](https://commitlint.js.org/) al título y a cada commit, revisa el nombre y el destino de la rama, y pide que la descripción enlace el issue que resuelve. Si un commit no cumple, corrígelo con `git commit --amend` (o `git rebase -i` para los anteriores) y vuelve a enviar tu rama con `git push --force-with-lease`. Reescribir tu propia rama está permitido; reescribir `develop` o `main`, no.

## El juego

Durante el seminario, cada acción que te enseña GitHub suma puntos. El [marcador](https://github.com/Univers42/playground/issues/33) se actualiza solo uno o dos minutos después de cada acción, y explica cuántos puntos vale cada una.

1. Elige un issue, el que quieras, y comenta que lo tomas. Puedes cambiar cualquier cosa: el texto, los estilos, el HTML, el Markdown…
2. Abre una pull request y consigue que pase todas las comprobaciones.
3. Intenta engañarlas: faltas de ortografía, palabrotas, otro idioma, un nombre de rama inventado, un commit sin formato. Que te pillen suma puntos; corregirlo hasta que todo salga en verde suma más.
4. Revisa las pull requests de los demás, edita la [wiki](https://github.com/Univers42/playground/wiki/Contribution-Game) y participa en las discusiones.
5. Si encuentras un fallo real en las comprobaciones, cuéntalo en un issue. Si los organizadores lo confirman, le ponen la etiqueta `hole-found`, que es lo que más puntos da.

Los organizadores no juegan, y cada acción cuenta solo hasta un tope, así que repetir lo mismo deja de sumar enseguida. La primera vez que abres una pull request, un organizador tiene que aprobar que se ejecuten las comprobaciones: avisa si tarda. Las palabrotas son para poner a prueba el control y nunca van dirigidas a una persona: el [código de conducta](./CODE_OF_CONDUCT.md) se aplica también al juego.

## Condiciones para contribuir

Al enviar una contribución, confirmas que la has creado tú o que tienes permiso para enviarla. Las contribuciones están sujetas a la [LICENCIA](./LICENSE) del repositorio; el envío no transfiere los derechos de autor ni concede derechos distintos de los establecidos en ella.

## Revisión antes de la fusión

Abre el issue con el formulario que corresponda. Para corregir un dato histórico, cita el pasaje de la obra y la fuente que lo contradice. Para un fallo del marcador o de la página, incluye los pasos que permiten reproducirlo. En la pull request describe la comprobación que hiciste y su resultado.

Tanto `main` como `develop` exigen dos aprobaciones, todas las conversaciones resueltas y las comprobaciones `gate`, `conventions` y `build` en verde con la rama al día. Una actualización del cambio invalida las aprobaciones anteriores. Alguien distinto de quien hizo el último envío debe aprobarlo. Los cambios en los controles de CI, los hooks, los scripts y las herramientas de construcción requieren también la aprobación de una persona indicada en `.github/CODEOWNERS`.

El job `build` comprueba la sintaxis de los workflows con actionlint y ejecuta la autoprueba del marcador antes de construir la página. Las acciones de GitHub se fijan a un commit completo para que una etiqueta que cambie no altere el código que ejecuta CI.
