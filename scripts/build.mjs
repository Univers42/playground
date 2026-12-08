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
  const [{ renderArticle }, template, stylesheet] = await Promise.all([
    server.ssrLoadModule("/src/render.js"),
    readFile(`${root}/index.html`, "utf8"),
    readFile(`${root}/src/style.css`, "utf8"),
  ]);
  const html = template
    .replace("<!-- README_CONTENT -->\n      <p class=\"loading\">Cargando el artículo…</p>", renderArticle())
    .replace('    <link rel="stylesheet" href="/src/style.css" />', `    <style>\n${stylesheet}\n    </style>`)
    .replace('    <script type="module" src="/src/main.js"></script>\n', "");

  await mkdir(output, { recursive: true });
  await writeFile(`${output}/index.html`, html);
  await mkdir(`${output}/src`, { recursive: true });
  await Promise.all(
    [
      ...["CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "SUPPORT.md", "LICENSE"].map(
        (file) => copyFile(`${root}/${file}`, `${output}/${file}`),
      ),
      copyFile(`${root}/src/theme.js`, `${output}/src/theme.js`),
    ],
  );
  console.log("Generated dist/index.html from README.md.");
} finally {
  await server.close();
}
