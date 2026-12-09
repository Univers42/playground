# Napoleón Bonaparte

**Una página de historia escrita en un solo archivo de texto.** Este proyecto genera una página web sobre Napoleón Bonaparte (1769–1821) a partir de `index.omd`, un documento con marcas sencillas. El motor convierte ese texto en HTML ya maquetado: portada, cifras, capítulos numerados, tarjetas, pestañas, cronología y notas.

Página publicada: <https://univers42.github.io/playground/>

## Qué cuenta la página

| Año | Punto de inflexión |
|:---:|:--|
| **1769** | Nace en Ajaccio, Córcega. |
| **1799** | El golpe del 18 de brumario lo convierte en primer cónsul. |
| **1804** | Código Civil y coronación imperial en Notre-Dame. |
| **1815** | Waterloo pone fin a los Cien Días. |
| **1821** | Muere en Santa Elena; en 1840 sus restos llegan a París. |

La página no ofrece una marcha triunfal: junto a las reformas que perduraron, recuerda la censura, la guerra y el restablecimiento de la esclavitud en las colonias.

## Cómo se construye

- `index.omd` contiene todo el contenido y los retoques de estilo propios de la página.
- El motor de Markdown, fijado a una versión concreta en `.github/workflows/pages.yml`, aporta los bloques y los temas.
- `src/site.css` solo dibuja la cabecera y el pie.

Para generarla en local, con el motor en `vendor/markdown-engine`: `npm run build`. El resultado queda en `dist/index.html`. Cada envío a la rama principal publica la página y pasa el control de calidad de este documento.

## Para seguir explorando

- [Napoleon.org — historia del Primer Imperio](https://www.napoleon.org/en/)
- [Encyclopaedia Britannica — Napoleón I](https://www.britannica.com/biography/Napoleon-I)
- Andrew Roberts, *Napoleon: A Life* (2014).
- Philip Dwyer, *Napoleon: The Path to Power, 1769–1799* (2007).
