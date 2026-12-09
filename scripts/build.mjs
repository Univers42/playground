import { copyFile, cp, mkdir, readFile, writeFile } from "node:fs/promises";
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
  const { html: article, meta } = renderArticle();
  const attr = (text) => String(text ?? "").replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
  const html = `<!doctype html>
<html lang="es" data-color-scheme="imperial">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta
      name="description"
      content="${attr(meta.description)}"
    />
    <meta name="theme-color" content="#1a1114" />
    <meta property="og:title" content="${attr(meta.title)}" />
    <meta property="og:image" content="${attr(meta.image)}" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      rel="stylesheet"
      href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,700;1,500&family=Inter:wght@400;600&display=swap"
    />
    <link rel="preload" as="image" href="${attr(meta.image)}" />
    <title>${attr(meta.title)}</title>
    <style>
${stylesheet}
    </style>
  </head>
  <body>
    <header class="site-header">
      <div class="site-header-inner">
      <a class="brand" href="#napoleon-bonaparte"><span class="brand-mark" aria-hidden="true">N</span> Napoleón <small>1769–1821</small></a>
      <label class="scheme-picker" for="color-scheme">
        <span>Esquema de color</span>
        <select id="color-scheme" name="color-scheme">
          <option value="imperial">Imperial</option>
          <option value="midnight">Medianoche</option>
          <option value="parchment">Papiro</option>
        </select>
      </label>
      </div>
      <div class="reading-progress" aria-hidden="true"></div>
    </header>
    <main id="article">
${article}
    </main>
    <footer class="site-footer">
      <div class="site-footer-inner">
        <span>Generado desde <code>napoleon.omd</code> con <a href="https://github.com/Univers42/markdown-engine">MarkEngine</a>.</span>
        <span>Imagen: Jacques-Louis David, 1801 (dominio público).</span>
      </div>
    </footer>
    <script type="module" src="./src/theme.js"></script>
  </body>
</html>
`;

  await mkdir(output, { recursive: true });
  await writeFile(`${output}/index.html`, html);
  await mkdir(`${output}/src`, { recursive: true });
  await cp(`${root}/public`, output, { recursive: true });
  await Promise.all(
    [
      ...["CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "SUPPORT.md"].map(
        (file) => copyFile(`${root}/.github/${file}`, `${output}/${file}`),
      ),
      copyFile(`${root}/LICENSE`, `${output}/LICENSE`),
      copyFile(`${root}/src/theme.js`, `${output}/src/theme.js`),
    ],
  );
  console.log("Generated dist/index.html from napoleon.omd.");
} finally {
  await server.close();
}
