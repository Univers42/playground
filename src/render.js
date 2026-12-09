import source from "../napoleon.omd?raw";
import { docsPreset } from "../vendor/markdown-engine/markdown/docsPreset.ts";
import { parse } from "../vendor/markdown-engine/markdown/parser.ts";
import { renderDocument } from "../vendor/markdown-engine/markdown/renderers/renderDocument.ts";

// The front matter is flat `key: value` lines; ponytail: no YAML parser until a page needs nesting.
function readMeta(text) {
  return Object.fromEntries(
    text.split("\n").map((line) => line.match(/^(\w+):\s*(.*)$/)).filter(Boolean).map((m) => [m[1], m[2]]),
  );
}

/** The article's HTML and the page's front matter (title, description, image). */
export function renderArticle() {
  const { html, frontMatter } = renderDocument(parse(source), docsPreset({
    wrapperClass: "markdown-body md-numbered",
    styleBlocks: true,
    frontMatter: readMeta,
  }));
  return { html, meta: frontMatter?.data ?? {} };
}
