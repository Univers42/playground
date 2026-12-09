import { copyFile, mkdir, readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { createServer } from "vite";

const root = fileURLToPath(new URL("../", import.meta.url));
const output = `${root}/dist`;
const server = await createServer({
  configFile: false,
  root,
  appType: "custom",
  server: { middlewareMode: true },
});

try {
  // Themes give the --md-* variables their values, the engine's stylesheet reads them.
  const styles = ["src/themes.css", "vendor/markdown-engine/styles/markengine.css", "src/site.css"];
  const [{ renderArticle }, ...sheets] = await Promise.all([
    server.ssrLoadModule("/src/render.js"),
    ...styles.map((file) => readFile(`${root}/${file}`, "utf8")),
  ]);
  const stylesheet = sheets.join("\n");
  const html = `<!doctype html>
<html lang="es" data-color-scheme="midnight">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta
      name="description"
      content="Una introducción a la vida, el imperio y el legado de Napoleón Bonaparte."
    />
    <meta name="theme-color" content="#0b1220" />
    <title>Napoleón Bonaparte: vida, imperio y legado</title>
    <style>
${stylesheet}
    </style>
  </head>
  <body>
    <header class="color-controls">
      <label class="scheme-picker" for="color-scheme">
        <span>Esquema de color</span>
        <select id="color-scheme" name="color-scheme">
          <option value="midnight">Medianoche</option>
          <option value="parchment">Papiro</option>
          <option value="imperial">Imperial</option>
        </select>
      </label>
    </header>
    <main id="article">
${renderArticle()}
    </main>
    <script type="module" src="./src/theme.js"></script>
  </body>
</html>
`;

  await mkdir(output, { recursive: true });
  await writeFile(`${output}/index.html`, html);
  await mkdir(`${output}/src`, { recursive: true });
  await Promise.all(
    [
      ...["CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "SUPPORT.md"].map(
        (file) => copyFile(`${root}/.github/${file}`, `${output}/${file}`),
      ),
      copyFile(`${root}/LICENSE`, `${output}/LICENSE`),
      copyFile(`${root}/src/theme.js`, `${output}/src/theme.js`),
    ],
  );
  console.log("Generated dist/index.html from index.omd.");
} finally {
  await server.close();
}
