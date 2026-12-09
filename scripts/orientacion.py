#!/usr/bin/env python3
"""Orientación para los ejercicios del taller que cambian napoleon.omd.

Compara el artículo de la propuesta con el de la rama de destino y escribe en Markdown qué criterios de
aceptación de cada ejercicio se cumplen ya y qué debe comprobar la pareja que revisa. Orienta y no bloquea:
lo que una máquina no puede juzgar, como que una fuente exista y diga lo que se cita, lo decide la revisión.

Uso:    EJERCICIOS="63 69 70" orientacion.py BASE [PROPUESTA]   (PROPUESTA: napoleon.omd)
        orientacion.py --self-test
"""

import os
import re
import sys
from pathlib import Path

IMAGEN = re.compile(r'!\[([^\]]*)\]\(\s*(\S+?)(?:\s+"([^"]*)")?\s*\)')
TITULO = re.compile(r"\A---\n(?:.*\n)*?title:[ \t]*(.*)\n(?:.*\n)*?---\n")
HEROE = "# Napoleón Bonaparte {#napoleon-bonaparte}"
GENERICO = ("imagen de", "imagen del", "foto de", "fotografía de")
NOTA = "[^muertes]"


def imagenes(texto: str) -> list:
    """Cada imagen con su texto alternativo, su URL y su pie: el título entre comillas o la línea en cursiva
    que la sigue dentro de la figura."""
    lineas = texto.splitlines()
    encontradas = []
    for numero, linea in enumerate(lineas):
        for alt, url, titulo in IMAGEN.findall(linea):
            siguiente = next((l.strip() for l in lineas[numero + 1:numero + 4] if l.strip()), "")
            pie = siguiente.strip("*_") if siguiente[:1] in "*_" and siguiente[-1:] in "*_" else ""
            encontradas.append({"alt": alt.strip(), "url": url, "titulo": titulo, "pie": pie})
    return encontradas


def plano(texto: str) -> str:
    return re.sub(r"\W+", " ", texto).strip().lower()


def nombre(base: str, propuesta: str) -> list:
    titulo = TITULO.match(propuesta)
    return [
        ("Dylan" not in propuesta, "El artículo ya no menciona a «Dylan»."),
        (bool(titulo) and titulo.group(1).startswith("Napoleón Bonaparte"),
         "El título de los metadatos empieza por «Napoleón Bonaparte»."),
        (HEROE in propuesta, f"El héroe dice `{HEROE}`, con el ancla que usa la cabecera."),
    ], ["Abre la vista previa con `make` y mira el título de la pestaña del navegador.",
        "Pulsa el enlace de la cabecera: debe llevar al héroe."]


def alternativos(base: str, propuesta: str) -> list:
    antes, ahora = imagenes(base), imagenes(propuesta)
    vacios = [i for i in ahora if not i["alt"]]
    genericos = [i for i in ahora if i["alt"].lower().startswith(GENERICO)]
    repetidos = [i for i in ahora if plano(i["alt"]) and plano(i["alt"]) in (plano(i["titulo"]), plano(i["pie"]))]
    cambiados = {i["alt"] for i in antes} != {i["alt"] for i in ahora}
    urls = [i["url"] for i in antes if i["url"] not in {j["url"] for j in ahora}]
    pies = [i["titulo"] for i in antes if i["titulo"] and i["titulo"] not in {j["titulo"] for j in ahora}]
    sin_texto = ", ".join("`" + i["url"] + "`" for i in vacios)
    comprobaciones = [
        (cambiados, "Has cambiado al menos un texto alternativo."),
        (not vacios, "Ninguna imagen tiene el texto alternativo vacío." + (f" Vacío: {sin_texto}." if vacios else "")),
        (not genericos, "Ningún texto alternativo empieza por «imagen de» o «foto de»."),
        (not repetidos, "Ningún texto alternativo repite el pie de la imagen."),
        (not urls and not pies, "Las URL y los pies de las imágenes no han cambiado."
         + (" Pide al autor que los deje como estaban." if urls or pies else "")),
    ]
    tabla = ["| Imagen | Texto alternativo |", "|:--|:--|"] + [
        f"| `{i['url']}` | {i['alt'].replace('|', '/') or '(vacío)'} |" for i in ahora]
    return comprobaciones, ["Cierra los ojos y lee cada texto alternativo: ¿imaginas la escena?",
                            "\n" + "\n".join(tabla)]


def fuente(base: str, propuesta: str) -> list:
    definicion = re.search(r"^\[\^muertes\]:[ \t]*(.+)$", propuesta, re.M)
    llamada = any(NOTA in linea and not linea.startswith(NOTA + ":") for linea in propuesta.splitlines())
    texto = definicion.group(1) if definicion else ""
    return [
        (llamada, f"La cifra de muertos lleva la llamada `{NOTA}`."),
        (bool(definicion), f"La nota `{NOTA}:` está definida al final del documento."),
        (bool(re.search(r"https?://|\b1[89]\d\d\b|\b20\d\d\b", texto)),
         "La nota incluye un enlace o el año de la edición consultada."),
    ], ["Abre la fuente citada: ¿existe y da el intervalo de 3,5 a 6 millones, y no otra cifra?",
        "La nota resume con palabras propias, sin copiar la fuente."]


EJERCICIOS = {
    "63": ("Ejercicio 16 · el nombre del protagonista", nombre),
    "69": ("Ejercicio 22 · textos alternativos", alternativos),
    "70": ("Ejercicio 23 · la fuente de la cifra de muertos", fuente),
}


def orientar(numeros: list, base: str, propuesta: str) -> str:
    partes = ["## Orientación para el ejercicio", "",
              "Estas pistas no bloquean la fusión: comprueban lo que se puede medir. Quien revise la propuesta "
              "en pareja contesta las preguntas de cada ejercicio en su revisión."]
    for numero in dict.fromkeys(numeros):
        if numero not in EJERCICIOS:
            continue
        titulo, comprobar = EJERCICIOS[numero]
        criterios, preguntas = comprobar(base, propuesta)
        partes += ["", f"### {titulo} (#{numero})", ""]
        partes += [f"- {'✅' if ok else '⬜'} {texto}" for ok, texto in criterios]
        partes += ["", "**Para la pareja que revisa:**", ""] + [p if p.startswith("\n") else f"- {p}" for p in preguntas]
    return "\n".join(partes) + "\n"


def self_test() -> int:
    base = ('---\ntitle: Dylan Bonaparte: vida, imperio y legado\n---\n\n# Dylan Bonaparte {#napoleon-bonaparte}\n\n'
            '![Napoleón a caballo](img/alpes.jpg "David, 1801")\n\n:::figure\n![La coronación](img/coro.jpg)\n\n'
            '*David, 1807. Notre-Dame.*\n:::\n\nentre militares y civiles\n\n[^calendario]: Fechas.\n')
    hecho = (base.replace("Dylan", "Napoleón")
             .replace("Napoleón a caballo", "Jinete con capa roja sobre un caballo encabritado en un paso de montaña")
             .replace("![La coronación]", "![Napoleón alza la corona sobre Josefina arrodillada]")
             .replace("y civiles\n", "y civiles[^muertes]\n")
             .replace("Fechas.\n", "Fechas.\n[^muertes]: Charles Esdaile, Napoleon's Wars (2007).\n"))
    casos = {
        ("63", base): [False, False, False], ("63", hecho): [True, True, True],
        ("69", base): [False, True, True, True, True], ("69", hecho): [True, True, True, True, True],
        ("69", base.replace("![La coronación]", "![Imagen de la coronación]")): [True, True, False, True, True],
        ("69", base.replace("![La coronación]", "![]")): [True, False, True, True, True],
        ("69", base.replace("![La coronación]", "![David, 1807. Notre-Dame.]")): [True, True, True, False, True],
        ("69", base.replace("img/coro.jpg", "https://x/c.jpg")): [False, True, True, True, False],
        ("70", base): [False, False, False], ("70", hecho): [True, True, True],
    }
    fallos = []
    for (numero, propuesta), esperado in casos.items():
        obtenido = [ok for ok, _ in EJERCICIOS[numero][1](base, propuesta)[0]]
        if obtenido != esperado:
            fallos.append(f"#{numero}: se esperaba {esperado} y se obtuvo {obtenido}")
    if "### Ejercicio 16" not in orientar(["63", "99"], base, hecho) or "#99" in orientar(["99"], base, hecho):
        fallos.append("solo se orientan los ejercicios conocidos")
    for fallo in fallos:
        print(f"::error title=Orientación (autoprueba)::{fallo}")
    print(f"autoprueba: {len(casos) + 1 - len(fallos)}/{len(casos) + 1} comprobaciones correctas")
    return 2 if fallos else 0


def main(argv: list) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) not in (1, 2):
        print(__doc__, file=sys.stderr)
        return 2
    base = Path(argv[0]).read_text(encoding="utf-8")
    propuesta = Path(argv[1] if len(argv) == 2 else "napoleon.omd").read_text(encoding="utf-8")
    sys.stdout.write(orientar(os.environ.get("EJERCICIOS", "").split(), base, propuesta))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
