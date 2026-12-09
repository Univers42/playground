# Cómo contribuir

Gracias por ayudar a mejorar este resumen educativo sobre Napoleón Bonaparte y la era napoleónica.

## Qué puedes aportar

Son útiles las correcciones de errores factuales, las mejoras de claridad o accesibilidad, la incorporación de fuentes fiables para lecturas adicionales y las correcciones de Markdown o enlaces.

Mantén los cambios centrados en el tema y distingue los hechos establecidos de las interpretaciones y los debates históricos. Respalda las afirmaciones factuales nuevas con fuentes fiables, preferiblemente fuentes primarias o estudios académicos y obras de referencia reconocidas. No copies textos de las fuentes: resúmelos con tus propias palabras e incluye un enlace.

## Cómo proponer un cambio

1. Abre un issue para debatir los cambios importantes antes de dedicarles mucho trabajo.
2. Haz un cambio concreto y comprueba que el Markdown se muestre correctamente.
3. Revisa las fechas, los nombres, los enlaces, la ortografía y las afirmaciones factuales que hayas modificado.
4. Abre una solicitud de cambios (pull request) que explique qué cambiaste y por qué. Incluye las fuentes de las correcciones o aportaciones factuales.

Cada solicitud de cambios pasa por un control automático de calidad de `README.md`. El control comprueba la estructura del Markdown, la ortografía y la gramática, que todo el texto esté en español, que no haya palabras vulgares ni coloquiales, y que no haya contenido oculto (HTML, comentarios, caracteres invisibles o emojis). El archivo no puede desactivar ninguna comprobación, y las reglas se leen siempre de la rama `main`.

Para ejecutarlo antes de enviar tu propuesta necesitas Java 17 o posterior, Node.js y `pipx`:

```sh
pipx run scripts/readme_gate.py
```

Si un nombre propio o un título correcto aparece como error ortográfico, pide que se añada a `vocabulary` en `readme-gate.toml`. El control no entiende el sentido de las frases: revisa también que lo que escribes sea cierto y comprueba los enlaces que añadas.

## Condiciones para contribuir

Al enviar una contribución, confirmas que la has creado tú o que tienes permiso para enviarla. Las contribuciones están sujetas a la [LICENCIA](./LICENSE) del repositorio; el envío no transfiere los derechos de autor ni concede derechos distintos de los establecidos en ella.
