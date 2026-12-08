import readme from "../README.md?raw";
import { parse } from "../vendor/markdown-engine/markdown/parser.ts";
import { renderHtml } from "../vendor/markdown-engine/markdown/renderers/html.ts";

export function renderArticle() {
  const blocks = parse(readme);
  return renderHtml(blocks, {
    wrapperClass: "markdown-body",
    mode: "reading",
    externalLinks: true,
  });
}
